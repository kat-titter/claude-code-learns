#!/usr/bin/env python3
"""Audit a skill library: what each skill needs to trigger and to be used by anyone, and how the library has drifted.

Usage: audit-skills.py [SKILLS_DIR ...] [--personal NAME-style] [--index ~/.claude/coding-skills.md] [--inbox ~/.claude/lessons-inbox.md]
                       [--strict] [--only SKILL] [--lines] [--json]
Per skill, against the rubric in SKILL.md 6b: frontmatter that parses, with a name that matches the folder (lowercase
and hyphens, 64 characters at most, no "claude" or "anthropic"); a description under 1,024 characters and, with
when_to_use, under 1,536 (about 600 is the aim); a body under 500 lines with a `## Gotchas` list in its first 40 lines;
scripts it names that exist; lines phrased as prohibitions (rewrite as positive guidelines with an example); and
personal-taste markers outside the personal skill (move them to the personal skill).
Library: two descriptions that would fire on the same prompt, the same guideline in two skills, skills missing from the
index, inbox size and harness-noise lines.
Literalness (capture-lesson 2): per skill, the bullets, the share carrying a dated case, words per bullet, the share of
bullet words inside quotes, and how many principles the skill opens with. Cases written as their own rules show as long,
quote-heavy bullets and no principles. A big skill with no principles gets an advisory note in its own block, which the
weekly watch reads; --strict does not count it. Every principle cited as "(P3)" or "design-practice P3" must exist.
--json prints the same verdict as one JSON object (per-skill flags and advice, library sections, inbox) for programs.
Advisory: prints a report and exits 0; exits 1 only when there is nothing to audit. --strict also exits 1 when anything
is flagged, so a program can gate on it; --only SKILL reports that skill alone, with the collisions and repeats it is in
(the library is still read whole to find them).
"""
import argparse, glob, importlib.util, io, json, os, re, sys
from collections import Counter, defaultdict, namedtuple
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lessonlib import HARNESS, SKILLS, read_frontmatter, style_skill

# advice phrased as a prohibition: an imperative at the start of a bullet or sentence, or "must not" anywhere
PROHIBIT = re.compile(r"(?:^\s*(?:[-*]|\d+\.)?\s*|[.!?;:]\s+)(?:\*\*)?(?:don'?t|do not|never|avoid)\b|"
                      r"^\s*[-*]\s+(?:\*\*)?no\b|\bmust not\b|\bmustn'?t\b", re.I)
SCRIPT = re.compile(r"(?:\$\{CLAUDE_SKILL_DIR\}/|~/.claude/skills/([\w-]+)/|`)(scripts/[\w./-]+)")
NAME = re.compile(r'^[a-z0-9]+(?:-[a-z0-9]+)*$')
FRONT = re.compile(r'^---\n.*?\n---\n', re.S)
MONTH = r'(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*'
DATE = re.compile(rf'\b20\d\d-\d\d(?:-\d\d)?\b|\b\d{{1,2}} {MONTH} 20\d\d\b|\b{MONTH} \d{{1,2}},? 20\d\d\b')
QUOTE = re.compile(r'"[^"\n]*"|“[^”\n]*”')
TABLE_MIN_BULLETS = 15      # the literalness table lists skills with at least this many bullets
BIG_SKILL_LINES = 200       # a skill past this many lines (capture-lesson 6) ...
BIG_SKILL_BULLETS = 15      # ... and this many bullets should open with principles (capture-lesson 2)
# A citation (capture-lesson 2): "(P3)" is the skill's own; "design-practice P3" names another; numbers chained right
# after it ("design-practice P2 and P5", "P2, P5", "P1 to P7") share that name.
PREF = re.compile(r'(?:([\w-]+)\s+)?\b(P[1-9](?:(?:,\s*|\s+(?:and|or|to)\s+)P[1-9])*)\b')
Lit = namedtuple('Lit', 'lines bullets dated_share words_per_bullet quoted_share principles')
COMMON = set('when with that this from have your they them what where which while into each only also than then more '
             'over under about after before same other like just make made used using does done keep show their there '
             'should would could every first'.split())
# words every description uses ("use when someone asks ..."), left out when comparing two descriptions
TRIGGER_WORDS = COMMON | set('asks says someone says user users skill skills whenever anything something before after '
                             'work help need needs want wants request'.split())


def text_of(v):
    """A frontmatter value as text: block and plain strings as they are, nothing for a missing value."""
    return v if isinstance(v, str) else '' if v is None else str(v)


def is_index_entry(name, index):
    """The skill is named in the index as a whole token or in backticks, not inside another word."""
    return bool(re.search(rf'`{re.escape(name)}`|(?<![\w-]){re.escape(name)}(?![\w-])', index))


def bullets_of(prov):
    """The bullets of a body cut at Provenance, each joined with its indented continuation lines."""
    out, cur = [], None
    for l in prov.splitlines():
        if re.match(r'\s*[-*]\s+\S', l):
            if cur is not None: out.append(cur)
            cur = l.strip()[2:]
        elif cur is not None and l.strip() and l[:1] in ' \t':
            cur += ' ' + l.strip()
        elif cur is not None:
            out.append(cur); cur = None
    if cur is not None: out.append(cur)
    return out


def literalness(nlines, prov):
    """One skill's Lit row, from its body cut at Provenance (the Principles section comes before it)."""
    bs = bullets_of(prov)
    words = [len(b.split()) for b in bs]
    quoted = sum(len(q.split()) for b in bs for q in QUOTE.findall(b))
    m = re.search(r'^## Principles\b.*?(?=^## |\Z)', prov, re.M | re.S)
    princ = len(re.findall(r'^(?:\d+\.|[-*]) ', m.group(0), re.M)) if m else 0
    n = len(bs) or 1
    return Lit(nlines, len(bs), sum(bool(DATE.search(b)) for b in bs) / n, sum(words) / n, quoted / (sum(words) or 1), princ)


def literal_note(r):
    """The advisory note for a big skill that files its cases as rules, or None."""
    if r.lines > BIG_SKILL_LINES and r.bullets >= BIG_SKILL_BULLETS and not r.principles:
        return (f'no principles: {r.lines} lines, {r.words_per_bullet:.0f} words a bullet, {r.quoted_share:.0%} quoted; '
                'lead with 5-9 (capture-lesson 2)')


def print_literalness(lit, shown):
    """The literalness table: skills with TABLE_MIN_BULLETS or more bullets, wordiest first."""
    rows = sorted(((n, r) for n, r in lit.items() if r.bullets >= TABLE_MIN_BULLETS and shown(n)),
                  key=lambda nr: -nr[1].words_per_bullet)
    allb = sum(r.bullets for r in lit.values()) or 1
    print(f'\nliteralness: {allb} bullets in all, '
          f'{sum(r.bullets * r.dated_share for r in lit.values()) / allb:.0%} dated, '
          f'{sum(r.bullets * r.words_per_bullet for r in lit.values()) / allb:.0f} words a bullet '
          f'(skills with {TABLE_MIN_BULLETS}+ bullets, wordiest first; a skill past {BIG_SKILL_LINES} lines opens with 5-9 principles)')
    print(f'  {"skill":28} {"lines":>5} {"bullets":>7} {"dated":>6} {"words/b":>7} {"quoted":>6} {"principles":>10}')
    for n, r in rows:
        flag = '  <- no principles' if literal_note(r) else ''
        print(f'  {n:28} {r.lines:5} {r.bullets:7} {r.dated_share:6.0%} {r.words_per_bullet:7.0f} {r.quoted_share:6.0%} '
              f'{r.principles or "-":>10}{flag}')


def section(report, head, rows, hint, shown_items=None):
    """Print one library-wide section (head, hint, its first ten rows) and record every row for --json when it has
    any. Each row is (key, n, text): the key names the finding whatever its numbers, n is its size."""
    print(f'\n{head}' + (f' ({hint})' if rows else ''))
    for x in (shown_items or [t for _, _, t in rows])[:10]: print(f'  - {x}')
    if rows: report['library'].append({'head': head, 'items': [{'key': k, 'n': n, 'text': t} for k, n, t in rows]})
    return len(rows)


def bad_principle_refs(bodies, lit):
    """Each "(Pn)" past its own skill's principle count, and each "<skill> Pn" past that skill's: (citer, target, Pn)."""
    bad = []
    for name, prov in bodies.items():
        for word, run in PREF.findall(QUOTE.sub('', re.sub(r'`[^`\n]*`', '', prov))):   # a quoted example cites nothing
            target = word if word in lit else name          # a skill's name just before the run cites that skill
            bad += [(name, target, f'P{n}') for n in re.findall(r'P([1-9])', run) if int(n) > lit[target].principles]
    return sorted(set(bad))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('dirs', nargs='*', default=[SKILLS], help='skills folders to audit (default: %(default)s)')
    ap.add_argument('--personal', default=None, help='the personal style skill, e.g. jo-style (default: detected)')
    ap.add_argument('--index', default=os.path.join(os.path.dirname(SKILLS), 'coding-skills.md'),
                    help='a file that lists every skill (default: %(default)s)')
    ap.add_argument('--inbox', default=os.path.join(os.path.dirname(SKILLS), 'lessons-inbox.md'),
                    help='the lessons inbox (default: %(default)s)')
    ap.add_argument('--lines', action='store_true', help='print every flagged line')
    ap.add_argument('--strict', action='store_true', help='exit 1 when anything is flagged')
    ap.add_argument('--only', default='', metavar='SKILL', help='report this skill alone')
    ap.add_argument('--json', action='store_true', help='print the verdict as one JSON object instead of the report')
    a = ap.parse_args()
    report = {'skills': {}, 'library': [], 'inbox': '', 'flags': 0}
    if a.json: sys.stdout = io.StringIO()               # the text report is still built, then swapped for the JSON

    dirs = [os.path.expanduser(d) for d in a.dirs]
    for d in dirs:
        if not os.path.isdir(d):
            sys.exit(f'no skills folder at {d}')
    skills = sorted(p for d in dirs for p in glob.glob(os.path.join(d, '*', 'SKILL.md')))
    if not skills:
        sys.exit(f"no <skill>/SKILL.md found in {', '.join(dirs)}")
    if a.only and a.only not in {os.path.basename(os.path.dirname(p)) for p in skills}:
        sys.exit(f"no skill {a.only} in {', '.join(dirs)}")
    def shown(*names): return not a.only or a.only in names     # --only: flags that involve that skill

    personal = a.personal or style_skill(dirs[0])
    # siblings share the prefix (jo-style, jo-visual-house-style); a name without -style is its own prefix
    prefix = personal[:-len('style')] if personal.endswith('-style') else personal + '-'
    owner = prefix.strip('-').capitalize() if prefix != 'my-' else None
    PERSONAL = re.compile(r"\b(" + (re.escape(owner) + "|" if owner else "") +
                          r"her taste|her notes|his taste|their taste|the user's (taste|style|preference)s?|my (taste|style))\b")

    print(f'{len(skills)} skills; style skill {personal}')
    if not importlib.util.find_spec('yaml'):
        print('PyYAML is not installed, so frontmatter is read line by line: block-style values and parse errors are '
              'missed (pip install pyyaml)')
    index = open(a.index, encoding='utf-8', errors='replace').read() if os.path.exists(a.index) else ''
    if not index:
        print(f'no index at {a.index}: index check skipped')
    print()

    bodies, triggers, lit, flags = {}, {}, {}, 0
    for p in skills:
        d = os.path.dirname(p); name = os.path.basename(d)
        text = open(p, encoding='utf-8', errors='replace').read()
        m = FRONT.match(text)
        body = text[m.end():] if m else text
        try:
            fm, err = read_frontmatter(p)
        except ValueError as e:                     # a file that is not UTF-8
            fm, err = {}, f'unreadable as UTF-8 ({e.reason}): the skill loads with no description'
        notes = [err] if err else []
        if not err:
            for k in ('name', 'description', 'when_to_use'):
                if k not in fm: notes.append(f'frontmatter has no {k}')
        fname, desc, when = text_of(fm.get('name')), text_of(fm.get('description')), text_of(fm.get('when_to_use'))
        if fname and fname != name: notes.append(f'name "{fname}" does not match the folder {name}')
        if fname and (not NAME.match(fname) or len(fname) > 64):
            notes.append(f'name "{fname}" is not lowercase-hyphen, 64 characters at most')
        if re.search(r'claude|anthropic', fname, re.I): notes.append(f'name "{fname}" contains a reserved word (claude, anthropic)')
        if desc and len(desc) < 120: notes.append('description is short: lead with the use case and the phrases people use')
        if len(desc) > 1024: notes.append(f'description is {len(desc)} characters: the limit is 1,024')
        both = len(desc) + len(when)
        if both > 1536: notes.append(f'description + when_to_use is {both} characters: the shared limit is 1,536')
        elif both > 600: notes.append(f'description + when_to_use is {both} characters: aim for about 600')
        for other, s in sorted(set(SCRIPT.findall(body))):
            home = os.path.join(os.path.dirname(d), other) if other else d          # a script of another skill is checked there
            if not os.path.exists(os.path.join(home, s.split()[0].rstrip('`.,)'))): notes.append(f'names {s} but the file is missing')
        prov = body.split('## Provenance')[0]
        neg = [l.strip() for l in prov.splitlines() if PROHIBIT.search(re.sub(r'"[^"]*"|“[^”]*”|`[^`]*`', '', l))]  # quotes and code are provenance, not advice
        if neg: notes.append(f'{len(neg)} line(s) phrased as prohibitions, e.g. "{neg[0][:90]}"' + (''.join(f'\n      > {l[:160]}' for l in neg) if a.lines else ''))
        if name != personal and not name.startswith(prefix):   # the person's sibling skills are personal too
            pers = [l.strip() for l in prov.splitlines() if PERSONAL.search(l) and personal not in l and not l.startswith('Provenance')]   # pointers and provenance are fine
            if pers: notes.append(f'{len(pers)} line(s) of personal taste outside {personal}, e.g. "{pers[0][:90]}"' + (''.join(f'\n      > {l[:160]}' for l in pers) if a.lines else ''))
        if index and not is_index_entry(name, index): notes.append('missing from the index')
        lines = body.splitlines()
        if len(lines) > 500: notes.append(f'body is {len(lines)} lines: the limit is 500, split by task into references/')
        personal_layer = name == personal or name.startswith(prefix)    # a taste file, not a how-to: no Gotchas needed
        if not personal_layer and not any(re.match(r'##\s+Gotchas\b', l) for l in lines[:40]): notes.append('no "## Gotchas" in the first 40 lines of the body')
        lit[name] = literalness(len(lines), prov)
        advice = [x for x in [literal_note(lit[name])] if x]      # advisory: --strict does not count it
        if shown(name):
            print(f'{name}: ' + ('ok' if not notes + advice else ''))
            for n in notes + advice: print(f'  - {n}')
            flags += len(notes)
            if notes or advice: report['skills'][name] = {'flags': notes, 'advice': advice}
        bodies[name] = prov
        triggers[name] = {w for w in re.findall(r"[a-z]{4,}", (desc + ' ' + when).lower()) if w not in TRIGGER_WORDS}

    # literalness: long, quote-heavy, dated bullets and no principles mean cases were filed as rules (capture-lesson 2)
    print_literalness(lit, shown)
    refs = [(t, 1, t) for t in (f'{c}: {"" if g == c else g + " "}{p}'      # --only SKILL keeps refs made to it too
            for c, g, p in bad_principle_refs(bodies, lit) if shown(c, g))]
    flags += section(report, f'principle refs: {len(refs)} broken', refs, 'a rule cites a principle number that skill does not have')

    # collisions: two descriptions that share most of their words fire on the same prompts (merge, or give each its own use)
    names = sorted(triggers)
    collide = []
    for i, x in enumerate(names):
        for y in names[i + 1:]:
            A, B = triggers[x], triggers[y]
            if len(A) >= 5 and len(B) >= 5 and len(A & B) / len(A | B) > 0.5:
                collide.append((len(A & B) / len(A | B), x, y))
    collide = sorted((c for c in collide if shown(c[1], c[2])), key=lambda t: (-t[0], t[1], t[2]))
    flags += section(report, f'trigger collisions: {len(collide)}', [(f'{x} / {y}', round(jac * 100),
                     f'{x} / {y} ({jac:.0%} of description words shared)') for jac, x, y in collide],
                     'descriptions share most words: merge, or give each its own use')

    # repeats: the same guideline written in two skills (keep it in its owner, link from the other). Lines are compared
    # only when they share rare words (an inverted index), so the cost grows with the number of real candidates, not n^2.
    lines_ = []
    for name, prov in bodies.items():
        for l in prov.splitlines():
            ws = frozenset(w for w in re.findall(r"[a-z]{4,}", l.lower()) if w not in COMMON)
            if len(ws) >= 6:
                lines_.append((name, l.strip(), ws))
    df = Counter(w for _, _, ws in lines_ for w in ws)
    postings = defaultdict(list)
    for i, (_, _, ws) in enumerate(lines_):
        for w in ws:
            if df[w] <= 8: postings[w].append(i)
    shared = Counter()
    for ids in postings.values():
        for x in range(len(ids)):
            for y in range(x + 1, len(ids)):
                if lines_[ids[x]][0] != lines_[ids[y]][0]: shared[(ids[x], ids[y])] += 1
    repeats = []
    for (i, j), n in shared.items():
        if n >= 3:
            A, B = lines_[i][2], lines_[j][2]
            jac = len(A & B) / len(A | B)
            if jac >= 0.35 and shown(lines_[i][0], lines_[j][0]): repeats.append((jac, i, j))
    repeats.sort(key=lambda t: (-t[0], t[1], t[2]))
    rows = [(f'{lines_[i][0]} / {lines_[j][0]}: {lines_[i][1][:60]}', round(jac * 100),
             f'{lines_[i][0]} / {lines_[j][0]} ({jac:.0%} shared): "{lines_[i][1][:90]}"') for jac, i, j in repeats]
    flags += section(report, f'repeats across skills: {len(repeats)}', rows,
                     'same guideline in two places: keep one owner, link from the other',
                     [r[2] + f'\n      > {lines_[j][1][:150]}' for r, (_, _, j) in zip(rows, repeats)] if a.lines else None)
    if a.only:
        pass                                        # the inbox belongs to no one skill
    elif os.path.exists(a.inbox):
        inbox = open(a.inbox, encoding='utf-8', errors='replace').read().splitlines()
        noise = [l for l in inbox if HARNESS.search(l)]
        report['inbox'] = f'inbox: {len(inbox)} lines, {len(noise)} harness-noise lines to archive'
    else:
        report['inbox'] = f'inbox: none at {a.inbox}'
    print(f"\n{report['inbox']}")
    if a.json:
        sys.stdout = sys.__stdout__
        print(json.dumps(dict(report, flags=flags), indent=1))
    if a.strict and flags:
        sys.exit(f'\nstrict: {flags} flag(s)' + (f' for {a.only}' if a.only else ''))


if __name__ == '__main__':
    main()
