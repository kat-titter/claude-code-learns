#!/usr/bin/env python3
"""Is each harness change helping or hurting? A trial ledger for the weekly watch.

Usage: harness-trials.py [--skills ~/.claude/skills] [--days 42] [--window 14] [--json]
       harness-trials.py --self-test
Every commit in the skills folder (a git repo) is a change on trial. For each skill a commit touched, it compares the
sessions that used that skill in the WINDOW days before the commit with those after: how often the person corrected
Claude (typed prompts the feedback pattern matches, per prompt). The verdict needs evidence: at least MIN_SESSIONS
sessions on each side, and a change in the rate of at least MIN_DELTA (absolute) before it says helping or hurting;
anything less is "too early" or "no clear change". The trial closes once WINDOW days have passed after the commit.

What it cannot see: corrections are a proxy (a hard task draws more of them whatever the skill says), sessions are
not randomized, and two changes in one window share their sessions. Treat a verdict as a reason to look, and a
"hurting" verdict as a candidate revert for the person to judge, with a real ablation (revert for one window) when it
matters. Reads only; exits 0, and says so when there is no git history or usage log.

Sources: "run evals before and after applying the audits' suggested changes, and compare score and cost"
(https://claude.dev/blog/unhobbling-agent-harnesses/, 2026-12-08, via
https://x.com/ben_mathes/status/2130746042379624838).
"""
import argparse, datetime as dt, glob, json, os, subprocess, sys
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lessonlib import CONFIG, FEEDBACK, SKILLS, user_prompts

MIN_SESSIONS = 5     # sessions on each side before a verdict
MIN_DELTA = 0.05     # an absolute change in corrections per prompt that counts (5 points)


# ---- the core: pure functions of plain data ---------------------------------------------------------------------

def rate(sessions):
    """Corrections per typed prompt over a list of (date, prompts, corrections)."""
    prompts = sum(s[1] for s in sessions)
    return sum(s[2] for s in sessions) / prompts if prompts else None


def verdict(before, after, closed):
    """'helping', 'hurting', 'no clear change' or 'too early', from two session lists."""
    if len(before) < MIN_SESSIONS or len(after) < MIN_SESSIONS:
        return 'too early' if not closed else 'too few sessions'
    b, a = rate(before), rate(after)
    if b is None or a is None:
        return 'too few sessions'
    if a <= b - MIN_DELTA:
        return 'helping'
    if a >= b + MIN_DELTA:
        return 'hurting'
    return 'no clear change'


def trials(changes, sessions_by_skill, today, window):
    """changes: [(sha, date, subject, [skills])]; sessions_by_skill: {skill: [(date, prompts, corrections)]}."""
    out = []
    for sha, day, subject, skills in changes:
        for sk in skills:
            ss = sessions_by_skill.get(sk, [])
            before = [s for s in ss if day - dt.timedelta(days=window) <= s[0] < day]
            after = [s for s in ss if day <= s[0] < day + dt.timedelta(days=window)]
            closed = today >= day + dt.timedelta(days=window)
            rb, ra = rate(before), rate(after)
            out.append(dict(sha=sha[:8], date=day.isoformat(), skill=sk, subject=subject[:80],
                            before=len(before), after=len(after),
                            rate_before=None if rb is None else round(rb, 3),
                            rate_after=None if ra is None else round(ra, 3),
                            verdict=verdict(before, after, closed), closed=closed))
    return out


def self_test():
    d = dt.date(2026, 12, 1)
    good = [(d - dt.timedelta(days=i), 10, 3) for i in range(1, 7)] + [(d + dt.timedelta(days=i), 10, 1) for i in range(6)]
    bad = [(d - dt.timedelta(days=i), 10, 1) for i in range(1, 7)] + [(d + dt.timedelta(days=i), 10, 3) for i in range(6)]
    thin = [(d - dt.timedelta(days=1), 10, 5), (d + dt.timedelta(days=1), 10, 0)]
    got = trials([('a' * 40, d, 'x', ['good', 'bad', 'thin'])], dict(good=good, bad=bad, thin=thin),
                 d + dt.timedelta(days=3), 14)
    v = {t['skill']: t['verdict'] for t in got}
    assert v == dict(good='helping', bad='hurting', thin='too early'), v
    print('self-test ok: helping, hurting and too early on fixed sessions')


# ---- the shell: git, transcripts, the usage log ------------------------------------------------------------------

def changes_from_git(skills_dir, since):
    try:
        log = subprocess.run(['git', '-C', skills_dir, 'log', f'--since={since.isoformat()}', '--name-only',
                              '--format=@@%H|%ad|%s', '--date=short'], capture_output=True, text=True, check=True).stdout
    except Exception:
        return None
    out = []
    for block in log.split('@@')[1:]:
        head, *paths = block.strip().split('\n')
        sha, day, subject = head.split('|', 2)
        skills = sorted({p.split('/')[0] for p in paths if '/' in p})
        if skills:
            out.append((sha, dt.date.fromisoformat(day), subject, skills))
    return out


def sessions_from_logs(since):
    """{skill: [(date, prompts, corrections)]}, joining skill-usage.log's session ids to transcripts."""
    used = defaultdict(set)
    try:
        for line in open(os.path.join(CONFIG, 'skill-usage.log'), encoding='utf-8'):
            parts = line.rstrip('\n').split('\t')
            if len(parts) >= 4:
                used[parts[3]].add(parts[1])
    except OSError:
        return None
    out = defaultdict(list)
    for p in glob.glob(os.path.join(CONFIG, 'projects', '*', '*.jsonl')):
        sid = os.path.basename(p)[:-6]
        day = dt.date.fromtimestamp(os.path.getmtime(p))
        if sid not in used or day < since:
            continue
        prompts = user_prompts(p)
        if not prompts:
            continue
        row = (day, len(prompts), sum(bool(FEEDBACK.search(x)) for x in prompts))
        for sk in used[sid]:
            out[sk].append(row)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--skills', default=SKILLS)
    ap.add_argument('--days', type=int, default=42, help='changes this recent are listed (default: %(default)s)')
    ap.add_argument('--window', type=int, default=14, help='days on each side of a change (default: %(default)s)')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    today = dt.date.today()
    since = today - dt.timedelta(days=a.days)
    changes = changes_from_git(a.skills, since)
    sessions = sessions_from_logs(since - dt.timedelta(days=a.window))
    if changes is None or sessions is None:
        print('no trials: ' + ('the skills folder has no git history' if changes is None else 'no skill-usage.log yet'))
        return
    rows = trials(changes, sessions, today, a.window)
    if a.json:
        print(json.dumps(rows, indent=1))
        return
    print(f'## Trials: {len(rows)} skill changes in {a.days} days, {a.window}-day windows')
    print('verdict | skill | change | sessions before/after | corrections per prompt before -> after')
    for r in sorted(rows, key=lambda r: ('hurting', 'helping').index(r['verdict'])
                    if r['verdict'] in ('hurting', 'helping') else 2):
        f = lambda x: '-' if x is None else f'{x:.2f}'
        print(f"{r['verdict']} | {r['skill']} | {r['date']} {r['sha']} {r['subject']} | {r['before']}/{r['after']} | "
              f"{f(r['rate_before'])} -> {f(r['rate_after'])}" + ('' if r['closed'] else ' (open)'))


if __name__ == '__main__':
    if sys.argv[1:] == ['--self-test']:
        self_test()
    else:
        main()
