#!/usr/bin/env python3
"""UserPromptSubmit hook: when the user's prompt reads as dictated or terse (starts in lowercase or ends without
punctuation, 3 to 300 words), add one line of context asking the session to rewrite it silently into a brief
(prompt-practice section 1). When it reads as an advice question ("should I", "is it normal", "which is better",
"worth it"), the same line asks for a worked case, a devil's advocate and a confidence (work-practice section 4).
Quiet otherwise. Never blocks the prompt.

Install: {"type": "command", "command": "python3 ~/.claude/skills/prompt-practice/scripts/prompt-nudge.py"} under
UserPromptSubmit in settings.json. Reads the hook's JSON on stdin. --test runs the self-test.
"""
import json, re, sys

# text the harness injects as a "user" turn; kept in step with capture-lesson/scripts/lessonlib.py HARNESS
# (copied, not imported, so prompt-practice stands alone)
HARNESS = re.compile(
    r'This session is being continued|The user sent a new message while you were working|Base directory for this skill|'
    r'<task-notification>|<system-reminder>|<command-name>|<local-command-|<side-sessions-event>|<ci-monitor-event>|'
    r'^Background \(from the session|<agent-message |<cross-session-message |<scheduled-task |\[Subagent hand-back\]|\[SYSTEM NOTIFICATION|\[Request interrupted')
NOTE = ("Terse or dictated prompt: rewrite it silently into a brief first (prompt-practice §1): outcome, deliverable, "
        "context, the field's words, prior work, a check that can fail, the skills that apply. Say the reading only if it changes the work.")
ADVICE_NOTE = ("Advice question: run one worked case with its numbers and assumptions, argue the opposite in a line, "
               "and give a confidence (work-practice §4, references/reasoning-trace.md).")
ADVICE = re.compile(
    r"\b(should (i|we|you)|is it (normal|ok|okay|safe|wise|worth|better|bad|fine|a good idea)|"
    r"are (they|these|those) (normal|safe|worth)|which (is|one is|would be) (better|best)|"
    r"what('s| is) (the )?(best|better)|worth it|do i (need|have) to|would you (recommend|suggest)|"
    r"good idea to|how (much|often|long) should)\b", re.I)


def sized(text):
    return not text.startswith('/') and 3 <= len(text.split()) <= 300


def terse(prompt):
    text = prompt.strip()
    if not sized(text):
        return False
    first = next((c for c in text if c.isalpha()), '')
    return first.islower() or text[-1] not in '.?!)"\'`'


def advice(prompt):
    text = prompt.strip()
    return sized(text) and bool(ADVICE.search(text))


def note_for(prompt):
    if not prompt or HARNESS.search(prompt):
        return ''
    return ' '.join(n for n, hit in ((NOTE, terse(prompt)), (ADVICE_NOTE, advice(prompt))) if hit)


CASES = [  # prompt, reads as terse, reads as advice
    ('In the bedroom, is it normal to sleep with the curtains kind of wide open?', False, True),
    ('should i repot the fern now or wait till spring', True, True),
    ('Which is better for a small room, a heater or a heat pump?', False, True),
    ('Is the extended warranty worth it?', False, True),
    ('How often should I water a cactus in winter?', False, True),
    ('fix the failing test in checks.sh', True, False),
    ('Render the deck at phone width and check the labels.', False, False),
    ('What is a sip and puff?', False, False),
    ('make the readme better and check it all still holds up', True, False),
    ('/review should i merge', False, False),
]


def selftest():
    bad = [(p, t, a) for p, t, a in CASES if (terse(p), advice(p)) != (t, a)]
    for p, t, a in bad:
        print(f'FAIL {p!r}: expected terse={t} advice={a}, got terse={terse(p)} advice={advice(p)}')
    if not bad:
        print(f'self-test ok: {len(CASES)} cases')
    return 1 if bad else 0


def main():
    try:
        data = json.loads(sys.stdin.read() or '{}')
    except Exception:
        return
    note = note_for(str(data.get('prompt', '')))
    if note:
        print(json.dumps({'hookSpecificOutput': {'hookEventName': 'UserPromptSubmit', 'additionalContext': note}}))


if sys.argv[1:2] in (['-h'], ['--help']):
    print(__doc__)
    sys.exit(0)
if '--test' in sys.argv[1:]:
    sys.exit(selftest())
if sys.stdin.isatty():
    print('prompt-nudge.py: no hook input on stdin (it runs as a UserPromptSubmit hook); --help for more', file=sys.stderr)
    sys.exit(0)
try:
    main()
except Exception:
    pass
sys.exit(0)
