#!/usr/bin/env python3
"""Model ladder: the strongest model plans, the next one is the floor for any work, and fan-out goes smaller.

The ladder is two models in <config>/.model-ladder.json: the top (plans) and the floor (any work). Families rank
haiku < sonnet < opus < fable, then by version. Only a model stronger than the top moves it, and only once it has
answered a reply: it becomes the top and the old top becomes the floor, with no edit. An older model never moves
either, and a mistyped model name never answers, so it cannot.

Hook, on four events (reads the hook's JSON on stdin, never blocks, exits 0):
  SessionStart, UserPromptSubmit  below the floor: you see one line and the session says so first. Starting a
                                  session, or in plan mode, below the top: one softer line (fine if the top is out
                                  of tokens).
  PostModelSwitch                 the floor line for you the moment the picker drops below it; the next prompt
                                  tells the session, judged on the model switched to.
  PreToolUse (Agent|Task)         a subagent with no model named inherits the session's: once per session, a line
                                  asking for the smallest model its check allows.
Each line shows once per session, so a choice made on purpose is named once, not nagged.

Report: model-guard.py --report [--days N] prints the ladder, then per day the sessions and replies below the floor
and the subagent replies per model, so a slip, or a fan-out left on the top model, shows even when nobody saw it.

To pin a floor, edit "floor" in <config>/.model-ladder.json; it holds until a stronger top arrives. A family
Anthropic adds goes into "families" there; until then its models are listed in the report, never judged.

Why: a model picker remembered an older model without a word; the day this was written, 18 of 23 sessions and 82% of
replies ran below the floor before anyone noticed (the README's model ladder section).

Install: {"type": "command", "command": "python3 ~/.claude/skills/prompt-practice/scripts/model-guard.py"} under
SessionStart, UserPromptSubmit, PostModelSwitch and PreToolUse (matcher "Agent|Task") in settings.json. Standard
library only; copies, not imports, so prompt-practice stands alone.
"""
import contextlib, datetime, glob, io, json, os, re, sys, tempfile

CONFIG = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
STATE = os.path.join(CONFIG, '.model-guard.json')
LADDER = os.path.join(CONFIG, '.model-ladder.json')
FAMILIES = ['haiku', 'sonnet', 'opus', 'fable']   # weakest to strongest
SEED = {'top': 'fable-5.2', 'floor': 'opus-5.5'}   # current on 2026-12-01; a stronger release moves both
# family, then version; a dated suffix (8 digits), [1m] and a provider's prefix or -v1:0 are not part of it
MODEL_ID = re.compile(r'(?:claude-)?([a-z]+)-(\d{1,2}(?:[-.]\d{1,2})*)(?!\d)')


def parse(name):
    """'claude-opus-4-8-20260101' -> 'opus-4.8'; an alias ('opus') or anything else -> None."""
    m = MODEL_ID.search((name or '').lower().replace('claude-', ' claude-'))
    if not m or m.group(1) in ('v', 'claude'):
        return None
    return f'{m.group(1)}-' + '.'.join(str(int(p)) for p in re.split(r'[-.]', m.group(2)))


def rank(model, families):
    """Sortable strength of a parsed model, or None when its family is not on the ladder."""
    family, version = model.rsplit('-', 1)
    if family not in families:
        return None
    return families.index(family), tuple(int(p) for p in version.split('.'))


def load_ladder(path):
    """{'families', 'top', 'floor', 'note'}: a top or floor that does not parse falls back to the seed, with a note."""
    try:
        with open(path) as f:
            ladder = json.load(f)
    except (OSError, ValueError):
        ladder = {}
    ladder = ladder if isinstance(ladder, dict) else {}
    families = ladder.get('families')
    if not (isinstance(families, list) and families and all(isinstance(f, str) for f in families)):
        families = list(FAMILIES)
    out, notes = {'families': families, 'moved': ladder.get('moved')}, []
    for tier in ('top', 'floor'):
        text = str(ladder.get(tier) or SEED[tier])
        model = parse(text)
        if model and rank(model, families):
            out[tier] = model
        else:
            out[tier] = SEED[tier]
            notes.append(f'the {tier} "{text}" in .model-ladder.json was not understood, so it is {SEED[tier]}')
    out['note'] = f' ({"; ".join(notes)})' if notes else ''
    return out


def learn(model, ladder, path):
    """A model stronger than the top becomes the top, and the old top the floor; anything else changes nothing."""
    if rank(model, ladder['families']) <= rank(ladder['top'], ladder['families']):
        return
    ladder['floor'], ladder['top'] = ladder['top'], model
    ladder['moved'] = datetime.date.today().isoformat()
    save({k: ladder[k] for k in ('families', 'top', 'floor', 'moved')}, path)


def save(obj, path):
    try:
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path))
        with os.fdopen(fd, 'w') as f:
            json.dump(obj, f, indent=1)
        os.replace(tmp, path)
    except OSError:
        pass


def reply_model(entry):
    """The parsed model of a main-thread reply, or None for anything else."""
    if entry.get('type') != 'assistant' or entry.get('isSidechain'):
        return None
    return parse((entry.get('message') or {}).get('model'))


def last_reply_model(path, tail_bytes=1_000_000):
    try:
        with open(path, 'rb') as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - tail_bytes))
            lines = f.read().decode('utf-8', 'ignore').splitlines()
    except (OSError, TypeError):
        return None
    for line in reversed(lines):
        if '"assistant"' in line:
            try:
                model = reply_model(json.loads(line))
            except ValueError:
                continue
            if model:
                return model
    return None


def load_state(path):
    try:
        with open(path) as f:
            state = json.load(f)
    except (OSError, ValueError):
        state = {}
    return state if isinstance(state, dict) else {}


def remember(session, path, tag=None, switched=None, take_switch=False):
    """Records what one session has been told. Returns (first time this tag, the model a picker switch chose, if
    take_switch and one is waiting; it is used once). The newest 300 sessions are kept."""
    state = load_state(path)
    rec = state.pop(session, None)
    rec = rec if isinstance(rec, dict) else {'tags': rec if isinstance(rec, list) else []}
    new = bool(tag) and tag not in rec['tags']
    if new:
        rec['tags'].append(tag)
    if switched:
        rec['switched'] = switched
    waiting = rec.pop('switched', None) if take_switch else None
    state[session] = rec
    save(dict(list(state.items())[-300:]), path)
    return new, waiting


def first_time(session, tag, path):
    return remember(session, path, tag=tag)[0]


def reply(name, user, context):
    out = {}
    if user:
        out['systemMessage'] = user
    if context and name != 'PostModelSwitch':   # a switch tells you; the next prompt tells the session
        out['hookSpecificOutput'] = {'hookEventName': name, 'additionalContext': context}
    return out


def check(event, state=STATE, ladder_path=LADDER):
    """The hook's JSON reply for one event, or None to stay quiet."""
    name = event.get('hook_event_name') or 'UserPromptSubmit'
    session = event.get('session_id') or '?'
    if name == 'PreToolUse':
        tool = event.get('tool_input') or {}
        if tool.get('model') or tool.get('subagent_type') not in (None, '', 'general-purpose') \
                or not first_time(session, 'fanout', state):   # other agent types may set their own model
            return None
        return reply(name, '', 'Fan-out: this subagent names no model, so it inherits the session\'s. Name the '
                     'smallest one its check allows: "haiku" to search or read, "sonnet" for routine edits a check '
                     'verifies, "opus" or the session\'s model for judgement. Family names follow the newest release.')
    answered = last_reply_model(event.get('transcript_path'))   # only a model that answered moves the ladder
    if name == 'PostModelSwitch':
        model = parse(event.get('to_model'))
        remember(session, state, switched=model)
    else:
        model = parse(event.get('model')) or remember(session, state, take_switch=True)[1] or answered
    ladder = load_ladder(ladder_path)
    fam = ladder['families']
    if answered and rank(answered, fam):
        learn(answered, ladder, ladder_path)
    if not model or not rank(model, fam):
        return None
    top, floor, note = ladder['top'], ladder['floor'], ladder['note']
    if rank(model, fam) < rank(floor, fam):
        if name == 'PostModelSwitch':
            return reply(name, f'Model floor: switched to {model}, below {floor}{note}.', '') \
                if first_time(session, 'switch:' + model, state) else None
        if not first_time(session, 'floor:' + model, state):
            return None
        told = 'switch:' + model in load_state(state).get(session, {}).get('tags', [])   # the switch already told you
        return reply(name, '' if told else f'Model floor: this session runs {model}, below {floor}{note}. Switch in '
                                           f'the model picker (or /model) unless that is on purpose.',
                     f'Model floor: this session is answering on {model}, below the floor ({floor}). Say so in the '
                     f'first line of your reply, in one sentence with how to switch (the model picker or /model), then '
                     f'carry on with the request.')
    planning = (name == 'SessionStart' and event.get('source') in (None, 'startup', 'clear')) or \
        event.get('permission_mode') == 'plan'
    if planning and rank(model, fam) < rank(top, fam) and first_time(session, 'plan:' + model, state):
        return reply(name, f'Planning model: starting on {model}; the top is {top}. For big planning switch to it, '
                           f'unless its tokens are out.',
                     f'Planning model: this session started on {model}; the strongest model is {top}. If this is big '
                     f'planning, mention it in one short line (fine to stay if {top} is out of tokens).')
    return None


def report(days, root=CONFIG, ladder_path=LADDER):
    """Prints the ladder, then per local day: main sessions and replies below the floor, subagent replies per model."""
    ladder = load_ladder(ladder_path)
    fam, top, floor, note = ladder['families'], ladder['top'], ladder['floor'], ladder['note']
    start = datetime.date.today() - datetime.timedelta(days=days - 1)
    cutoff = datetime.datetime.combine(start, datetime.time()).timestamp()
    main, subs, unknown = {}, {}, set()
    for path in glob.glob(os.path.join(root, 'projects', '**', '*.jsonl'), recursive=True):
        if os.path.getmtime(path) < cutoff:
            continue
        is_sub = '/subagents/' in path
        per_day = {}
        with open(path, errors='ignore') as f:
            for line in f:
                if '"assistant"' not in line:
                    continue
                try:
                    e = json.loads(line)
                    when = datetime.datetime.fromisoformat(e['timestamp'].replace('Z', '+00:00')).astimezone().date()
                except (ValueError, KeyError, AttributeError):
                    continue
                model = parse((e.get('message') or {}).get('model')) if is_sub else reply_model(e)
                if not model or when < start:
                    continue
                if not rank(model, fam):
                    unknown.add(model)
                    continue
                day = when.isoformat()
                if is_sub:
                    subs.setdefault(day, {}).setdefault(model, 0)
                    subs[day][model] += 1
                    continue
                d = per_day.setdefault(day, {'replies': 0, 'below': 0})
                d['replies'] += 1
                d['below'] += rank(model, fam) < rank(floor, fam)
        for day, d in per_day.items():
            r = main.setdefault(day, {'sessions': 0, 'sessions_below': 0, 'replies': 0, 'below': 0})
            r['sessions'] += 1
            r['sessions_below'] += d['below'] > 0
            r['replies'] += d['replies']
            r['below'] += d['below']
    moved = f', moved up {ladder["moved"]}' if ladder.get('moved') else ''
    print(f'ladder: top (planning) {top}, floor {floor}{note}{moved}; every day is judged against today\'s floor')
    print(f'{"day":<11} {"sessions":>8} {"below":>6} {"replies":>8} {"below":>6}  subagent replies by model')
    for day in sorted(set(main) | set(subs)):
        r = main.get(day, {'sessions': 0, 'sessions_below': 0, 'replies': 0, 'below': 0})
        sub = ', '.join(f'{m} {n}' for m, n in sorted(subs.get(day, {}).items(), key=lambda kv: -kv[1]))
        print(f'{day:<11} {r["sessions"]:>8} {r["sessions_below"]:>6} {r["replies"]:>8} {r["below"]:>6}  {sub or "-"}')
    if unknown:
        print('families not on the ladder (add to "families" in .model-ladder.json): ' + ', '.join(sorted(unknown)))
    return 0


def selftest():
    import shutil
    t = tempfile.mkdtemp()
    state, ladder = os.path.join(t, 'state.json'), os.path.join(t, 'ladder.json')

    def transcript(name, *models, sub=False):
        p = os.path.join(t, 'projects', 'p', *(['s', 'subagents'] if sub else []), name + '.jsonl')
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w') as f:
            for m in models:
                f.write(json.dumps({'type': 'assistant', 'timestamp': datetime.datetime.now().astimezone().isoformat(),
                                    'isSidechain': sub, 'message': {'model': m, 'content': []}}) + '\n')
        return p

    def says(ev, want):
        out = check(ev, state, ladder)
        text = json.dumps(out) if out else ''
        return (want in text) if want else not out

    start = {'hook_event_name': 'SessionStart', 'source': 'startup'}
    main_i = transcript('i', 'claude-opus-5-5')
    switched = transcript('s', 'claude-opus-5-5')   # the last reply is still on the old model
    check({'hook_event_name': 'PostModelSwitch', 'session_id': 's', 'to_model': 'claude-haiku-5-5'}, state, ladder)
    transcript('i2', 'claude-haiku-5-5', sub=True)   # a subagent's own file, beside session i
    cases = [  # (label, event, a word the reply must carry, or '' for quiet)
        ('start low', {**start, 'session_id': 'a', 'model': 'claude-opus-4-8'}, 'Model floor'),
        ('same model, next prompt', {'session_id': 'a', 'transcript_path': transcript('a', 'claude-opus-4-8')}, ''),
        ('switched to another low model', {'session_id': 'a', 'transcript_path': transcript('a2', 'claude-sonnet-5-5')}, 'below opus-5.5'),
        ('on the floor, mid-session', {'session_id': 'b', 'transcript_path': transcript('b', 'claude-opus-5-5-20261001')}, ''),
        ('start on the floor: plan on the top', {**start, 'session_id': 'c', 'model': 'claude-opus-5-5'}, 'the top is fable-5.2'),
        ('start on the top', {**start, 'session_id': 'd', 'model': 'claude-fable-5-2'}, ''),
        ('plan mode below the top', {'session_id': 'e', 'permission_mode': 'plan', 'model': 'claude-opus-5-5'}, 'Planning model'),
        ('resumed, not a start', {**start, 'source': 'resume', 'session_id': 'f', 'model': 'claude-opus-5-5'}, ''),
        ('alias not judged', {'session_id': 'g', 'model': 'opus'}, ''),
        ('provider id', {'session_id': 'h', 'model': 'us.anthropic.claude-opus-4-8-v1:0'}, 'opus-4.8'),
        ('one model, two spellings: one line', {'session_id': 'h', 'model': 'claude-opus-4-8[1m]'}, ''),
        ('subagent replies ignored', {'session_id': 'i', 'transcript_path': main_i}, ''),
        ('family not on the ladder', {'session_id': 'j', 'model': 'claude-zeta-7'}, ''),
        ('switch below the floor', {'hook_event_name': 'PostModelSwitch', 'session_id': 'k', 'to_model': 'claude-sonnet-5-5'}, 'systemMessage'),
        ('fan-out, no model named', {'hook_event_name': 'PreToolUse', 'session_id': 'l', 'tool_input': {'prompt': 'x'}}, 'haiku'),
        ('fan-out again: quiet', {'hook_event_name': 'PreToolUse', 'session_id': 'l', 'tool_input': {}}, ''),
        ('fan-out, model named', {'hook_event_name': 'PreToolUse', 'session_id': 'm', 'tool_input': {'model': 'haiku'}}, ''),
        ('switch, then a prompt before any new reply', {'session_id': 's', 'transcript_path': switched}, 'answering on haiku-5.5'),
        ('a model named but never answered moves nothing', {**start, 'session_id': 't', 'model': 'claude-fable-9'}, ''),
        ('a new top arrives once it answers', {'session_id': 'n', 'transcript_path': transcript('n', 'claude-fable-6')}, ''),
        ('the old top is the floor now', {'session_id': 'o', 'model': 'claude-opus-5-5'}, 'below fable-5.2'),
        ('an older model moves nothing', {'session_id': 'o2', 'model': 'claude-fable-5-1'}, 'below fable-5.2'),
        ('a switch, then the next prompt tells the session',
         {'session_id': 'k', 'transcript_path': transcript('k', 'claude-sonnet-5-5')}, 'additionalContext'),
    ]
    bad = [label for label, ev, want in cases if not says(ev, want)]
    if check({'hook_event_name': 'PostModelSwitch', 'session_id': 'p', 'to_model': 'claude-haiku-5-5'}, state, ladder).get('hookSpecificOutput'):
        bad.append('a switch reply carries only systemMessage')
    with open(ladder, 'w') as f:
        json.dump({'top': 'fable-6', 'floor': 'opsu-5.5'}, f)
    if not says({'session_id': 'q', 'model': 'claude-opus-4-8'}, 'was not understood'):
        bad.append('a floor that does not parse is named')
    with open(ladder, 'w') as f:
        json.dump({'top': 'fable-6', 'floor': 'opus-5'}, f)
    if not says({'session_id': 'r', 'model': 'claude-opus-5-5'}, ''):
        bad.append('a pinned floor holds')
    out = check({'session_id': 's', 'transcript_path': switched}, state, ladder)
    if out:
        bad.append('a switch line is not repeated')
    for junk in ('[]', '"x"', '{"families": "opus"}'):
        with open(ladder, 'w') as f:
            f.write(junk)
        if not says({'session_id': 'u' + junk, 'model': 'claude-opus-4-8'}, 'below opus-5.5'):
            bad.append('a hand-broken ladder file falls back to the seed: ' + junk)
    with open(ladder, 'w') as f:
        json.dump({'top': 'fable-6', 'floor': 'fable-5.2'}, f)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        report(1, t, ladder)
    rows = [line.split() for line in buf.getvalue().splitlines() if line[:2] == '20']
    # a, a2, b, i, k, s are below fable-5.2 (fable-6's floor), n is on the top; i2 is a subagent
    if not rows or rows[0][1:5] != ['7', '6', '7', '6'] or 'haiku-5.5' not in buf.getvalue():
        bad.append('report rows: ' + buf.getvalue().replace('\n', ' | '))
    shutil.rmtree(t)
    print('ok' if not bad else 'FAIL: ' + '; '.join(bad))
    return 1 if bad else 0


def main(argv):
    if '--help' in argv or '-h' in argv:
        print(__doc__)
        return 0
    if '--test' in argv:
        return selftest()
    if '--report' in argv:
        try:
            days = int(argv[argv.index('--days') + 1]) if '--days' in argv else 7
        except (IndexError, ValueError):
            days = 0
        if days < 1:
            print('usage: model-guard.py --report [--days N], N at least 1')
            return 2
        return report(days)
    if sys.stdin.isatty():
        print(__doc__)
        return 0
    try:   # a hook never fails the event it runs on
        event = json.load(sys.stdin)
        out = check(event) if isinstance(event, dict) else None
    except Exception:
        return 0
    if out:
        print(json.dumps(out))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
