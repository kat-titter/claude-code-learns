#!/usr/bin/env python3
"""Model floor: say so the moment a session runs below the model you meant to use, and count how often it happened.

Hook (SessionStart and UserPromptSubmit; reads the hook's JSON on stdin, never blocks). The model comes from the
event's "model" field when Claude Code sends one, else from the last reply in the transcript, so a session that
started low or was switched down mid-way is caught by the next prompt. Below the floor it shows the person a one-line
warning and asks the session to say it in the first line of its reply. Once per session and model, so a choice made
on purpose (a cheaper model for a chore) is named once, not nagged.

Report: model-guard.py --report [--days N] reads the session transcripts and prints, per day, how many sessions and
replies ran below the floor, so a slip shows up even when nobody saw the warning.

Floor: opus-5.5 unless <config>/model-floor (one line, such as "fable-5.2") or MODEL_FLOOR says otherwise. Families
rank haiku < sonnet < opus < fable, then by version; a name with no version (an alias) is never judged.

Why: a model picker that silently remembers an older model is easy to miss. On one machine, 16 of 25 sessions in a
day started on an older Opus and 79% of that day's replies came from it before anyone noticed (2026-12-01).

Install: {"type": "command", "command": "python3 ~/.claude/skills/prompt-practice/scripts/model-guard.py"} under
SessionStart and under UserPromptSubmit in settings.json. Standard library only; copies, not imports, so
prompt-practice stands alone.
"""
import datetime, glob, json, os, re, sys, tempfile

CONFIG = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
STATE = os.path.join(CONFIG, '.model-guard.json')
RANK = {'haiku': 0, 'sonnet': 1, 'opus': 2, 'fable': 3}
DEFAULT_FLOOR = 'opus-5.5'
# family then version; a dated suffix (8 digits) and [1m] are not part of the version
MODEL_ID = re.compile(r'(haiku|sonnet|opus|fable)-(\d{1,2}(?:[-.]\d{1,2})*)(?!\d)')


def parse(name):
    """'claude-opus-4-8-20260101' -> ('opus', (4, 8)); an alias or unknown name -> None."""
    m = MODEL_ID.search((name or '').lower())
    if not m:
        return None
    return m.group(1), tuple(int(p) for p in re.split(r'[-.]', m.group(2)))


def floor():
    text = os.environ.get('MODEL_FLOOR', '')
    if not text:
        try:
            with open(os.path.join(CONFIG, 'model-floor')) as f:
                text = f.readline().strip()
        except OSError:
            text = ''
    return text or DEFAULT_FLOOR, parse(text) or parse(DEFAULT_FLOOR)


def below(model, fl):
    m = parse(model)
    return m is not None and (RANK[m[0]], m[1]) < (RANK[fl[0]], fl[1])


def last_reply_model(path, tail_bytes=1_000_000):
    """The model of the newest main-thread reply in a transcript, or None."""
    try:
        with open(path, 'rb') as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - tail_bytes))
            lines = f.read().decode('utf-8', 'ignore').splitlines()
    except (OSError, TypeError):
        return None
    for line in reversed(lines):
        if '"assistant"' not in line:
            continue
        try:
            e = json.loads(line)
        except ValueError:
            continue
        model = (e.get('message') or {}).get('model') if e.get('type') == 'assistant' else None
        if model and model != '<synthetic>' and not e.get('isSidechain'):
            return model
    return None


def seen(session, model, state_path):
    """True if this session was already warned about this model; records it otherwise."""
    try:
        with open(state_path) as f:
            state = json.load(f)
    except (OSError, ValueError):
        state = {}
    warned = state.pop(session, [])
    first = model not in warned
    state[session] = warned + [model] if first else warned   # re-inserted last, so the oldest sessions trim first
    state = dict(list(state.items())[-300:])
    try:
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(state_path))
        with os.fdopen(fd, 'w') as f:
            json.dump(state, f)
        os.replace(tmp, state_path)
    except OSError:
        pass
    return not first


def check(event, state_path=STATE):
    """The hook's JSON reply for one event, or None to stay quiet."""
    name = event.get('hook_event_name') or 'UserPromptSubmit'
    model = event.get('model')
    if isinstance(model, dict):
        model = model.get('id') or model.get('display_name')
    if not parse(model):
        model = last_reply_model(event.get('transcript_path'))
    text, fl = floor()
    if not model or not below(model, fl):
        return None
    if seen(event.get('session_id') or '?', model, state_path):
        return None
    return {
        'systemMessage': f'Model floor: this session runs {model}, below {text}. Switch in the model picker '
                         f'(or /model) unless that is on purpose.',
        'hookSpecificOutput': {
            'hookEventName': name,
            'additionalContext': f'Model floor: this session is answering on {model}, below the floor ({text}). Say '
                                 f'so in the first line of your reply, in one sentence with how to switch (the model '
                                 f'picker or /model), then carry on with the request.'}}


def report(days):
    """Per local day: sessions, sessions below the floor, replies, replies below the floor, models seen."""
    text, fl = floor()
    start = (datetime.date.today() - datetime.timedelta(days=days - 1)).isoformat()
    cutoff = datetime.datetime.combine(datetime.date.fromisoformat(start), datetime.time()).timestamp()
    rows = {}
    newest = None
    for path in glob.glob(os.path.join(CONFIG, 'projects', '*', '*.jsonl')):
        if os.path.getmtime(path) < cutoff:
            continue
        per_day = {}
        with open(path, errors='ignore') as f:
            for line in f:
                if '"assistant"' not in line:
                    continue
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                model = (e.get('message') or {}).get('model')
                if e.get('type') != 'assistant' or e.get('isSidechain') or not parse(model):
                    continue
                try:
                    when = datetime.datetime.fromisoformat(e['timestamp'].replace('Z', '+00:00')).astimezone()
                except (KeyError, ValueError):
                    continue
                day = when.date().isoformat()
                if day < start:
                    continue
                d = per_day.setdefault(day, {'n': 0, 'low': 0, 'models': set()})
                d['n'] += 1
                d['low'] += below(model, fl)
                d['models'].add(model)
                m = parse(model)
                if newest is None or (RANK[m[0]], m[1]) > (RANK[newest[1][0]], newest[1][1]):
                    newest = (model, m)
        for day, d in per_day.items():
            r = rows.setdefault(day, [0, 0, 0, 0, set()])
            r[0] += 1
            r[1] += d['low'] > 0
            r[2] += d['n']
            r[3] += d['low']
            r[4] |= d['models']
    print(f'floor {text}; main sessions only (subagents not counted); last {days} days')
    print(f'{"day":<11} {"sessions":>8} {"below":>6} {"replies":>8} {"below":>6}  models')
    for day in sorted(rows):
        s, sl, n, nl, models = rows[day]
        print(f'{day:<11} {s:>8} {sl:>6} {n:>8} {nl:>6}  {", ".join(sorted(models))}')
    if newest and (RANK[newest[1][0]], newest[1][1]) > (RANK[fl[0]], fl[1]):
        print(f'newest model seen: {newest[0]}, above the floor')
    return 0


def selftest():
    import shutil
    t = tempfile.mkdtemp()
    state = os.path.join(t, 'state.json')

    def transcript(name, *models):
        p = os.path.join(t, name)
        with open(p, 'w') as f:
            for m in models:
                f.write(json.dumps({'type': 'assistant', 'message': {'model': m, 'content': []}}) + '\n')
            f.write(json.dumps({'type': 'assistant', 'isSidechain': True, 'message': {'model': 'claude-haiku-4-5'}}) + '\n')
        return p

    os.environ['MODEL_FLOOR'] = 'opus-5.5'
    cases = [  # (label, event, want a warning)
        ('start low, event field', {'hook_event_name': 'SessionStart', 'session_id': 'a', 'model': 'claude-opus-4-8'}, True),
        ('same model, next prompt', {'session_id': 'a', 'transcript_path': transcript('a', 'claude-opus-4-8')}, False),
        ('switched to another low model', {'session_id': 'a', 'transcript_path': transcript('a2', 'claude-sonnet-5-5')}, True),
        ('on the floor', {'session_id': 'b', 'transcript_path': transcript('b', 'claude-opus-5-5-20261001')}, False),
        ('above the floor', {'session_id': 'c', 'model': 'claude-fable-5-2'}, False),
        ('opus 5 is below 5.5', {'session_id': 'd', 'model': 'claude-opus-5[1m]'}, True),
        ('alias is not judged', {'session_id': 'e', 'model': 'opus'}, False),
        ('first prompt, no reply yet', {'session_id': 'f', 'transcript_path': os.path.join(t, 'none.jsonl')}, False),
        ('subagent replies ignored', {'session_id': 'g', 'transcript_path': transcript('g', 'claude-opus-5-5')}, False),
        ('provider id', {'session_id': 'h', 'model': 'us.anthropic.claude-opus-4-8-v1:0'}, True),
    ]
    bad = [label for label, ev, want in cases if (check(ev, state) is not None) != want]
    out = check({'hook_event_name': 'SessionStart', 'session_id': 'z', 'model': 'claude-opus-4-8'}, state)
    if not out or out['hookSpecificOutput']['hookEventName'] != 'SessionStart':
        bad.append('reply names its event')
    os.environ['MODEL_FLOOR'] = 'fable-5.2'
    if check({'session_id': 'y', 'model': 'claude-opus-5-5'}, state) is None:
        bad.append('a raised floor flags opus 5.5')
    shutil.rmtree(t)
    print('ok' if not bad else 'FAIL: ' + '; '.join(bad))
    return 1 if bad else 0


def main(argv):
    if '--test' in argv:
        return selftest()
    if '--report' in argv:
        days = int(argv[argv.index('--days') + 1]) if '--days' in argv else 7
        return report(days)
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return 0
    out = check(event) if isinstance(event, dict) else None
    if out:
        print(json.dumps(out))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
