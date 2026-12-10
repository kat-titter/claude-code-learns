#!/usr/bin/env python3
"""UserPromptSubmit hook, two notes, each one line of context, and quiet otherwise (most prompts add nothing):

1. The typed message reads like feedback (a correction, a preference, a style note, surprise at a result): ask the
   session to route the lesson: general skill, personal style skill, or project memory.
2. An earlier message in this session read like feedback and no skill or memory file has been edited since: remind
   once, so the lesson is captured before the session's work ends. A new piece of feedback can earn a new reminder.

Never blocks the prompt.

Test it: echo '{"prompt": "no, from now on keep legends outside the plot"}' | python3 feedback-nudge.py
         python3 feedback-nudge.py --open TRANSCRIPT.jsonl     (how many feedback prompts wait uncaptured)
"""
import json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lessonlib import CONFIG, FEEDBACK, HARNESS, read_hook_input, style_skill, typed

STATE = os.path.join(CONFIG, 'feedback-reminder.json')
KEEP_SESSIONS = 200
WRITERS = {'Edit', 'Write', 'MultiEdit', 'NotebookEdit'}
CAPTURED = re.compile(r'/skills/|/memory/|MEMORY\.md|CLAUDE\.md|lessons-inbox')    # where a lesson can land


def text_of(obj):
    """The typed text of a transcript line, or '' for tool results, injected text and harness messages."""
    if obj.get('type') != 'user' or obj.get('isMeta') or 'toolUseResult' in obj:
        return ''
    content = (obj.get('message') or {}).get('content', '')
    if isinstance(content, list):
        content = ' '.join(b.get('text', '') for b in content if isinstance(b, dict) and b.get('type') == 'text')
    text = typed(content)
    return '' if HARNESS.search(text) else text


def wrote_lesson(obj):
    """True when a transcript line holds an edit to a skill, a memory file or the inbox."""
    if obj.get('type') != 'assistant':
        return False
    blocks = (obj.get('message') or {}).get('content') or []
    return any(isinstance(b, dict) and b.get('type') == 'tool_use' and b.get('name') in WRITERS
               and CAPTURED.search(str((b.get('input') or {}).get('file_path', ''))) for b in blocks)


def uncaptured(lines):
    """How many feedback prompts came after the last edit to a skill or memory file. Pure: lines in, a count out."""
    count = 0
    for line in lines:
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        if wrote_lesson(obj):
            count = 0
        elif FEEDBACK.search(text_of(obj)):
            count += 1
    return count


def read_lines(path, tail_bytes=2_000_000):
    try:
        with open(path, 'rb') as f:
            f.seek(0, os.SEEK_END)
            f.seek(max(0, f.tell() - tail_bytes))
            return f.read().decode('utf-8', 'replace').splitlines()
    except OSError:
        return []


def reminder(data):
    """The second note, or '' when nothing waits or this count was already reminded in this session."""
    waiting = uncaptured(read_lines(data.get('transcript_path', '')))
    session = str(data.get('session_id', ''))
    if not waiting or not session:
        return ''
    try:
        state = json.load(open(STATE, encoding='utf-8'))
    except (OSError, ValueError):
        state = {}
    if state.get(session) == waiting:
        return ''
    state[session] = waiting
    with open(STATE, 'w', encoding='utf-8') as f:
        json.dump(dict(list(state.items())[-KEEP_SESSIONS:]), f)
    return (f"{waiting} earlier message(s) in this session read like feedback, and no skill or memory file has been "
            "edited since. Before this session's work ends, capture what a future task would use (capture-lesson: the "
            "principle at the level of what was wrong, the case as its example) and leave the rest in the inbox.")


def main():
    data = read_hook_input(sys.stdin)
    prompt = typed(data.get('prompt', ''))
    if not prompt or HARNESS.search(prompt):
        return
    if FEEDBACK.search(prompt):
        note = ("This message may carry reusable feedback. After acting on it, ask: does it apply beyond this task? "
                "If it does, route it with the capture-lesson skill: a general guideline goes into the matching general skill, "
                f"personal taste into the {style_skill()} skill, and a project fact into the project's memory. Phrase it as a "
                "positive guideline with an example, and mention the update in one line of the reply.")
    else:
        note = reminder(data)
    if note:
        print(json.dumps({'hookSpecificOutput': {'hookEventName': 'UserPromptSubmit', 'additionalContext': note}}))


if __name__ == '__main__':
    if sys.argv[1:2] in (['-h'], ['--help']):
        print(__doc__.strip())
        sys.exit(0)
    if sys.argv[1:2] == ['--open']:
        print(uncaptured(read_lines(sys.argv[2] if len(sys.argv) > 2 else '')))
        sys.exit(0)
    try:
        main()
    except Exception:
        pass            # a hook must never break the session
    sys.exit(0)
