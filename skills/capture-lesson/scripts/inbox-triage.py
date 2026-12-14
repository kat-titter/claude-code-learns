#!/usr/bin/env python3
"""inbox-triage.py: the lessons inbox as a work list for the nightly pass (nightly-inbox.md).

  inbox-triage.py [--limit 15]        lines still marked "review": newest first, near-repeats folded, each with an id
  inbox-triage.py --mark ID STATUS    set that line's status (ex. "proposed: lessons-2026-01-05", "stays: one task",
                                      "covered: figure-design 3")
  inbox-triage.py --test
A mark also covers that line's near-repeats still marked review, so a folded repeat does not come back.

Reads and writes only the inbox (<config>/lessons-inbox.md, or --inbox PATH). A line it handles reads
`- DATE · candidate · "words" → STATUS`; every other line is left as it is.
"""
import argparse, hashlib, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lessonlib import CONFIG

LINE = re.compile(r'^- (\d{4}-\d\d-\d\d) · candidate · "(.*)" → (.*)$')


def line_id(line):
    return hashlib.sha1(line.encode('utf-8')).hexdigest()[:8]


def key_of(words):
    """Near-repeats share a key: the first 40 characters, letters and digits only."""
    return re.sub(r'[^a-z0-9]+', ' ', words.lower()).strip()[:40]


def pending(lines, limit):
    """[(id, date, words, repeats)] for lines marked review: newest first, near-repeats folded into the newest."""
    seen, out = {}, []
    for line in reversed(lines):
        m = LINE.match(line)
        if not m or m.group(3).strip() != 'review':
            continue
        key = key_of(m.group(2))
        if key in seen:
            out[seen[key]][3] += 1
            continue
        seen[key] = len(out)
        out.append([line_id(line), m.group(1), m.group(2), 1])
    return [tuple(row) for row in out[:limit]]


def mark(lines, ident, status):
    """The lines with the one whose id is ident given a new status, its near-repeats still marked review with it,
    and whether the id was found."""
    status = re.sub(r'\s+', ' ', status).strip()
    target = next((LINE.match(l) for l in lines if LINE.match(l) and line_id(l) == ident), None)
    if not target:
        return lines, False
    key, out = key_of(target.group(2)), []
    for line in lines:
        m = LINE.match(line)
        if m and (line_id(line) == ident or (m.group(3).strip() == 'review' and key_of(m.group(2)) == key)):
            line = f'- {m.group(1)} · candidate · "{m.group(2)}" → {status}'
        out.append(line)
    return out, True


def self_test():
    lines = ['# Lessons inbox', '- 2026-01-01 · candidate · "too much text on this slide" → review',
             '- 2026-01-02 · candidate · "Too much text on this slide!" → review',
             '- 2026-01-02 · candidate · "legend below the plot" → folded', '- an older free-form line']
    rows = pending(lines, 15)
    assert len(rows) == 1 and rows[0][1] == '2026-01-02' and rows[0][3] == 2, rows
    marked, found = mark(lines, rows[0][0], 'stays:  one task')
    assert found and marked[2].endswith('→ stays: one task') and marked[1].endswith('→ stays: one task'), marked
    assert marked[3] == lines[3] and marked[4] == lines[4] and not pending(marked, 15), marked
    assert not mark(lines, 'nope', 'x')[1]
    print('self-test ok: repeats fold, newest first, a mark covers its repeats, other lines untouched')


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--limit', type=int, default=15)
    p.add_argument('--inbox', default=os.path.join(CONFIG, 'lessons-inbox.md'))
    p.add_argument('--mark', nargs=2, metavar=('ID', 'STATUS'))
    p.add_argument('--test', action='store_true')
    a = p.parse_args()
    if a.test:
        return self_test()
    if not os.path.exists(a.inbox):
        sys.exit(f'no inbox at {a.inbox}')
    lines = open(a.inbox, encoding='utf-8').read().split('\n')
    if a.mark:
        lines, found = mark(lines, *a.mark)
        if not found:
            sys.exit(f'no inbox line with id {a.mark[0]}')
        with open(a.inbox, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))
        return
    for ident, date, words, repeats in pending(lines, a.limit):
        print(f'{ident}  {date}  {words}' + (f'  (x{repeats})' if repeats > 1 else ''))


if __name__ == '__main__':
    main()
