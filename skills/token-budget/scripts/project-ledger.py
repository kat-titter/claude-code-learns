#!/usr/bin/env python3
"""A running ledger per project: is it ongoing, how much time, how many human prompts, how many tokens.

Usage: project-ledger.py [--days 365] [--week 7] [--ongoing 14] [--idle 10] [--out FILE] [--json]
       project-ledger.py --test
Reads Claude Code's session transcripts (~/.claude/projects/<folder>/*.jsonl). A project is the folder Claude Code
ran in. Per project: sessions, active hours, human prompts, output tokens, all tokens processed (input, cache write and
cache read included), the list cost at usage.py's prices, the first and last day, and a status: ongoing when the last
activity is within --ongoing days, else paused. The same numbers for the last --week days sit beside the totals, for a
weekly progress report.

Active time sums the gaps between consecutive messages in a session, each gap capped at --idle minutes, so a session
left open overnight counts the work, not the night. Human prompts are the person's typed messages: tool results,
injected skill text and subagent turns are left out. Everything stays on this machine; --out writes a markdown table
(ex. ~/.claude/project-ledger.md) that a daily or weekly task can read.
"""
import argparse, datetime as dt, glob, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from importlib import import_module
    usage = import_module('usage')
    PRICES, price, cost = usage.PRICES, usage.price, usage.cost
except Exception:                                         # usage.py missing: costs read as 0
    PRICES, price, cost = {}, (lambda m, p: None), (lambda u, p: 0.0)

CONFIG = os.environ.get('CLAUDE_CONFIG_DIR') or os.path.expanduser('~/.claude')


# ---- the core: pure functions of plain records -----------------------------------------------------------------

def session_row(events, idle_min):
    """events: [(datetime, kind, usage dict, model)], kind 'prompt' | 'assistant' | 'other'. One session's totals."""
    if not events:
        return None
    events = sorted(events, key=lambda e: e[0])
    active = sum(min((b[0] - a[0]).total_seconds(), idle_min * 60) for a, b in zip(events, events[1:]))
    out = tot = 0
    usd = 0.0
    for _, kind, u, model in events:
        if kind == 'assistant' and u:
            out += u.get('output_tokens', 0)
            tot += sum(u.get(k, 0) for k in ('input_tokens', 'output_tokens', 'cache_creation_input_tokens',
                                             'cache_read_input_tokens'))
            usd += cost(u, price(model, PRICES))
    return dict(start=events[0][0], end=events[-1][0], active_s=active,
                prompts=sum(e[1] == 'prompt' for e in events), out=out, tokens=tot, usd=usd)


def ledger(rows_by_project, today, ongoing_days, week_days=7):
    """{project: [session rows]} -> one summary per project, newest activity first."""
    out = []
    for proj, rows in rows_by_project.items():
        rows = [r for r in rows if r]
        if not rows:
            continue
        last = max(r['end'] for r in rows).date()
        wk = [r for r in rows if (today - r['end'].date()).days < week_days]
        out.append(dict(project=proj, status='ongoing' if (today - last).days <= ongoing_days else 'paused',
                        sessions=len(rows), hours=round(sum(r['active_s'] for r in rows) / 3600, 1),
                        prompts=sum(r['prompts'] for r in rows), output_tokens=sum(r['out'] for r in rows),
                        tokens=sum(r['tokens'] for r in rows), usd=round(sum(r['usd'] for r in rows), 2),
                        first=min(r['start'] for r in rows).date().isoformat(), last=last.isoformat(),
                        week_sessions=len(wk), week_hours=round(sum(r['active_s'] for r in wk) / 3600, 1),
                        week_prompts=sum(r['prompts'] for r in wk), week_tokens=sum(r['tokens'] for r in wk)))
    return sorted(out, key=lambda r: r['last'], reverse=True)


def table(rows):
    head = ('| project | status | week: hours, prompts, tokens | total hours | total prompts | output tokens | all tokens '
            '| list $ | first | last |')
    lines = [head, '|' + '---|' * 10]
    for r in rows:
        week = f"{r['week_hours']} h, {r['week_prompts']}, {r['week_tokens']:,}" if r['week_sessions'] else '-'
        lines.append(f"| {r['project']} | {r['status']} | {week} | {r['hours']} | {r['prompts']} | "
                     f"{r['output_tokens']:,} | {r['tokens']:,} | {r['usd']:,.2f} | {r['first']} | {r['last']} |")
    return '\n'.join(lines)


def self_test():
    t0 = dt.datetime(2026, 12, 1, 9, 0)
    m = lambda mins: t0 + dt.timedelta(minutes=mins)
    u = {'output_tokens': 100, 'input_tokens': 10, 'cache_read_input_tokens': 1000}
    s1 = session_row([(m(0), 'prompt', None, ''), (m(2), 'assistant', u, 'x'), (m(5), 'prompt', None, ''),
                      (m(600), 'assistant', u, 'x')], idle_min=10)          # a 595-minute gap counts as 10
    assert s1['prompts'] == 2 and s1['active_s'] == (2 + 3 + 10) * 60 and s1['out'] == 200 and s1['tokens'] == 2220, s1
    rows = ledger({'a': [s1], 'b': [dict(s1, start=m(-60 * 24 * 40), end=m(-60 * 24 * 40))], 'c': []},
                  dt.date(2026, 12, 5), 14)
    assert [(r['project'], r['status']) for r in rows] == [('a', 'ongoing'), ('b', 'paused')], rows
    assert rows[0]['week_prompts'] == 2 and rows[1]['week_sessions'] == 0, rows
    print('self-test ok: idle gaps capped, prompts and tokens summed, ongoing vs paused, this week apart')


# ---- the shell: transcripts in, a table out ---------------------------------------------------------------------

def when(e):
    try:
        return dt.datetime.fromisoformat(str(e.get('timestamp', '')).replace('Z', '+00:00')).replace(tzinfo=None)
    except ValueError:
        return None


def typed(e):
    """True for a message the person typed: not a tool result, not injected or meta, not a subagent turn."""
    if e.get('type') != 'user' or e.get('isSidechain') or e.get('isMeta'):
        return False
    c = (e.get('message') or {}).get('content')
    if isinstance(c, str):
        return bool(c.strip()) and not c.lstrip().startswith('<')
    return any(isinstance(b, dict) and b.get('type') == 'text' and not str(b.get('text', '')).lstrip().startswith('<')
               for b in c or []) and not any(isinstance(b, dict) and b.get('type') == 'tool_result' for b in c or [])


def name_of(folder):
    """Claude Code names a project folder after its path with / turned into -: keep the last part."""
    return folder.rstrip('-').split('-')[-1] or folder


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--days', type=int, default=365, help='only sessions touched in this many days')
    ap.add_argument('--week', type=int, default=7, help='days in the this-week columns')
    ap.add_argument('--ongoing', type=int, default=14, help='days since last activity that still count as ongoing')
    ap.add_argument('--idle', type=int, default=10, help='minutes a gap counts at most')
    ap.add_argument('--out', help='also write the table to this file')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    cutoff = dt.datetime.now().timestamp() - a.days * 86400
    by_project = {}
    for path in glob.glob(os.path.join(CONFIG, 'projects', '*', '*.jsonl')):
        if os.path.getmtime(path) < cutoff:
            continue
        events = []
        for line in open(path, errors='ignore'):
            try:
                e = json.loads(line)
            except ValueError:
                continue
            t = when(e)
            if not t:
                continue
            if typed(e):
                events.append((t, 'prompt', None, ''))
            elif e.get('type') == 'assistant' and not e.get('isSidechain'):
                msg = e.get('message') or {}
                events.append((t, 'assistant', msg.get('usage'), msg.get('model', '')))
            else:
                events.append((t, 'other', None, ''))
        by_project.setdefault(name_of(os.path.basename(os.path.dirname(path))), []).append(session_row(events, a.idle))
    rows = ledger(by_project, dt.date.today(), a.ongoing, a.week)
    if a.json:
        print(json.dumps(rows, indent=1)); return
    md = table(rows) if rows else 'no sessions found under ' + os.path.join(CONFIG, 'projects')
    print(md)
    if a.out and rows:
        with open(os.path.expanduser(a.out), 'w') as f:
            f.write(f'# Project ledger, {dt.date.today().isoformat()}\n\n{md}\n')


if __name__ == '__main__':
    if sys.argv[1:] == ['--test']:
        self_test()
    else:
        main()
