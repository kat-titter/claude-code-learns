#!/usr/bin/env python3
"""UserPromptSubmit hook: when the user's prompt reads as an advice question ("should I", "is it normal", "which is
better", "worth it"), add one line of context asking for a worked case, its assumptions, the opposite argued and how
sure the answer is. Quiet otherwise. Never blocks the prompt.

It no longer guesses whether a prompt is dictated or terse. Every prompt gets organized into its gist, typed or
dictated, so that is a standing line in CLAUDE.md, read every session, and not a detector: the old test (lowercase
start or no end mark) fired on 132 of 139 prompts for a person who types in lowercase, which is "always" by accident
(2026-12-09).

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
# complete on its own: a default install ships prompt-practice without the example skills
ADVICE_NOTE = ("Advice question: run one worked case with its numbers, list the assumptions it rests on, argue the "
               "opposite in a line, and say how sure the answer is.")
ADVICE = re.compile(
    r"\b(should (i|we|you)|is it (normal|ok|okay|safe|wise|worth|better|bad|fine|a good idea)|"
    r"are (they|these|those) (normal|safe|worth)|which (is|one is|would be) (better|best)|"
    r"what('s| is) (the )?(best|better)|worth it|do i (need|have) to|would you (recommend|suggest)|"
    r"good idea to|how (much|often|long) should)\b", re.I)
# phones and dictation type curly quotes; the readings below are written with straight ones
STRAIGHT = str.maketrans({'’': "'", '‘': "'", '“': '"', '”': '"'})


def in_word_range(text):
    return 3 <= len(text.split()) <= 300


def advice(text):
    return in_word_range(text) and bool(ADVICE.search(text))


def note_for(prompt):
    """The one line of context for a prompt, or '' when it gets none: harness text and slash commands never do."""
    text = prompt.strip().translate(STRAIGHT)
    if not text or text.startswith('/') or HARNESS.search(text):
        return ''
    return ADVICE_NOTE if advice(text) else ''


CASES = [  # prompt, reads as advice
    ('In the bedroom, is it normal to sleep with the curtains kind of wide open?', True),
    ('should i repot the fern now or wait till spring', True),
    ('Which is better for a small room, a heater or a heat pump?', True),
    ('Is the extended warranty worth it?', True),
    ('How often should I water a cactus in winter?', True),
    ('fix the failing test in checks.sh', False),
    ('Render the deck at phone width and check the labels.', False),
    ('What is a sip and puff?', False),
    ('make the readme better and check it all still holds up', False),
]
NOTE_CASES = [  # prompt, the line note_for must return
    ('should i repot the fern now or wait till spring', ADVICE_NOTE),
    ('What’s the best time to plant tulips?', ADVICE_NOTE),
    ('Render the deck at phone width and check the labels.', ''),
    ('<system-reminder> should i merge this', ''),
    ('/review should i merge', ''),
    ('', ''),
]


def selftest():
    bad = [f'{p!r}: expected advice={a}, got {advice(p)}' for p, a in CASES if advice(p) != a]
    bad += [f'{p!r}: note_for returned {note_for(p)!r}' for p, want in NOTE_CASES if note_for(p) != want]
    for line in bad:
        print(f'FAIL {line}')
    if not bad:
        print(f'self-test ok: {len(CASES)} readings, {len(NOTE_CASES)} notes')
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
