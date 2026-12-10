#!/usr/bin/env python3
"""PreToolUse hook (Edit|Write|MultiEdit|NotebookEdit|Bash): route a skill by what the work touches, not by its words.

Words are a weak signal: people name one task a dozen ways, and a strongly matching skill loaded on its own about 1 time
in 5 on one library. What a turn edits or runs is exact: an .svg being written is figure work, a `git push` is GitHub
work. So before an edit or a command, this hook looks up the file path or command in a short table and, the first time
in a session that a pattern fires, adds one line naming the skill. It never blocks, prints at most one line, names only
skills that are installed, skips the personal style skill, and stays quiet once that skill has been suggested in the
session. Reading a file never fires: opening an .svg to look at it is not figure work.

Routes: the table below, or ~/.claude/touch-routes.json if present (a list of [tool regex, target regex, skill]).
Keep the table small: a pattern earns a row only when it almost always means that skill, since each false fire costs
context on every later call. harness-trials.py shows whether a route pays for itself.

Test it: python3 touch-router.py --test
"""
import json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lessonlib import CONFIG, SKILLS, read_hook_input

STATE = os.path.join(CONFIG, 'touch-router.json')        # {session_id: [skills already suggested]}
OVERRIDE = os.path.join(CONFIG, 'touch-routes.json')
EDIT = r'Edit|Write|MultiEdit|NotebookEdit'
ROUTES = [                                                # (tool, target the tool touches, skill)
    (EDIT, r'\.svg$', 'figure-design'),
    (EDIT, r'(?:^|/)(?:slides?|deck)[^/]*/.*\.html$|deck[^/]*\.html$', 'html-slide-deck'),
    (EDIT, r'(?:^|/)SKILL\.md$', 'capture-lesson'),
    (EDIT, r'(?:^|/)README\.md$', 'github-practice'),
    (EDIT, r'\.py$', 'code-practice'),
    ('Bash', r'\bgit\s+push\b|\bgh\s+pr\s+create\b|\bgh\s+repo\s+edit\b.*--visibility', 'github-practice'),
]


# ---- the core: pure ---------------------------------------------------------------------------------------------

def target(tool, tool_input):
    """The thing a call touches: a file path for edits, the command for Bash."""
    if tool == 'Bash':
        return str(tool_input.get('command', ''))
    return str(tool_input.get('file_path') or tool_input.get('notebook_path') or '')


def route(tool, tool_input, routes, suggested, installed):
    """The first skill whose pattern matches this call, that is installed, not yet suggested and not a style skill."""
    t = target(tool, tool_input)
    if not t:
        return None
    for tool_re, target_re, skill in routes:
        if (re.fullmatch(tool_re, tool) and re.search(target_re, t) and skill in installed
                and skill not in suggested and not skill.endswith('-style')):
            return skill
    return None


def note(skill, tool, tool_input):
    what = os.path.basename(target(tool, tool_input)) if tool != 'Bash' else target(tool, tool_input).split()[0:2]
    what = ' '.join(what) if isinstance(what, list) else what
    return f"Skill by touch: this {('command' if tool == 'Bash' else 'edit')} ({what}) is `{skill}` work. Load it first if it is not loaded."


def self_test():
    have = {'figure-design', 'html-slide-deck', 'capture-lesson', 'github-practice', 'code-practice', 'jo-style'}
    cases = [
        ('Write', {'file_path': '/p/figs/fig3.svg'}, set(), 'figure-design'),
        ('Read', {'file_path': '/p/figs/fig3.svg'}, set(), None),                  # looking is not editing
        ('Edit', {'file_path': '/p/figs/fig3.svg'}, {'figure-design'}, None),       # once a session
        ('Edit', {'file_path': '/p/deck/index.html'}, set(), 'html-slide-deck'),
        ('Edit', {'file_path': '/p/site/index.html'}, set(), None),                 # a page, not a deck
        ('Edit', {'file_path': '/p/skills/x/SKILL.md'}, set(), 'capture-lesson'),
        ('Bash', {'command': 'git push -u origin main'}, set(), 'github-practice'),
        ('Bash', {'command': 'git status'}, set(), None),
        ('Edit', {'file_path': '/p/a.py'}, set(), 'code-practice'),
        ('Edit', {'file_path': '/p/a.py'}, set(), None),                            # not installed below
    ]
    for i, (tool, ti, seen, want) in enumerate(cases):
        installed = have - {'code-practice'} if i == len(cases) - 1 else have
        got = route(tool, ti, ROUTES, seen, installed)
        assert got == want, (i, tool, ti, got, want)
    print(f'self-test ok: {len(cases)} cases (edits route, reads and repeats stay quiet)')


# ---- the shell: hook input, state, output -----------------------------------------------------------------------

def main():
    d = read_hook_input(sys.stdin)
    tool, ti, sid = d.get('tool_name', ''), d.get('tool_input') or {}, d.get('session_id', '')
    try:
        routes = [tuple(r) for r in json.load(open(OVERRIDE))]
    except (OSError, ValueError):
        routes = ROUTES
    installed = {n for n in os.listdir(SKILLS) if os.path.isfile(os.path.join(SKILLS, n, 'SKILL.md'))} if os.path.isdir(SKILLS) else set()
    try:
        state = json.load(open(STATE))
    except (OSError, ValueError):
        state = {}
    skill = route(tool, ti, routes, set(state.get(sid, [])), installed)
    if not skill:
        return
    state[sid] = state.get(sid, []) + [skill]
    with open(STATE, 'w') as f:
        json.dump(dict(list(state.items())[-200:]), f)
    print(json.dumps({'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'additionalContext': note(skill, tool, ti)}}))


if __name__ == '__main__':
    if sys.argv[1:2] in (['-h'], ['--help']):
        print(__doc__.strip()); sys.exit(0)
    if sys.argv[1:2] == ['--test']:
        self_test(); sys.exit(0)
    try:
        main()
    except Exception:
        pass            # a hook must never break the session
    sys.exit(0)
