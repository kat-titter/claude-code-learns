#!/usr/bin/env python3
"""pr_review_bench.py: score each review of a past PR against its known bugs: blocking, listed, or missed.

  pr_review_bench.py [--runs DIR] [--bench FILE]     a table per run folder: one row per known bug, one column per review
  pr_review_bench.py --self-test                     the matcher on fixed rows (exit 1 on drift)

Reviews found in a run folder: each round's evidence*/gate.json, so a round kept as evidence.v1 scores beside the
newest. A review's row matches a bug when it names the bug's file and
one of its words (case-insensitive) in its title or why; line numbers are not used, since two finders point at the
definition and the call site of one bug. Each match prints its id so a wrong match shows. Cost, when a round left
cost.json ({agents, seconds, tokens}), prints under the table. The bugs live in pr_review_bench.json beside this file
(start from pr_review_bench.example.json; add a bug only after its repro ran).
Exit 0 always on a scored bench: it measures, it does not gate.
"""
import argparse
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "pr-review"
LANDED = ("blocking", "listed", "missed")


def matches(bug, row):
    if row.get("file") != bug["file"]:
        return False
    text = f"{row.get('title', '')} {row.get('why', '')}".lower()
    return any(w.lower() in text for w in bug["words"])


def landed(bug, blocking, listed):
    """A bug and a review's blocking and other rows -> (blocking | listed | missed, the matching ids)."""
    for kind, rows in (("blocking", blocking), ("listed", listed)):
        ids = [r["id"] for r in rows if matches(bug, r)]
        if ids:
            return kind, ids
    return "missed", []


def evidence_review(gate):
    """One pr-review round's gate.json -> (its folder name, blocking rows, claims and nits, cost.json or None)."""
    g = json.loads(gate.read_text())
    cost = gate.parent / "cost.json"
    return gate.parent.name, g["blocking"], g["claims"] + g["nits"], json.loads(cost.read_text()) if cost.exists() else None


def reviews(run):
    """A run folder -> [(name, blocking rows, other rows, cost or None)] for every review it holds."""
    return [evidence_review(g) for g in sorted(run.glob("evidence*/gate.json"))]


def score_run(run, bugs, totals):
    """One run folder's table, adding each review's landings to totals."""
    revs = reviews(run)
    print(f"## {run.name}\n")
    print("| bug | " + " | ".join(r[0] for r in revs) + " |")
    print("|---|" + "---|" * len(revs))
    for bug in bugs:
        cells = []
        for rname, block, listed, _ in revs:
            kind, ids = landed(bug, block, listed)
            totals.setdefault(rname, dict.fromkeys(LANDED, 0))[kind] += 1
            cells.append(kind + (f" ({', '.join(ids)})" if ids else ""))
        print(f"| {bug['id']} | " + " | ".join(cells) + " |")
    for rname, block, listed, cost in (r for r in revs if r[3]):
        print(f"\n{rname}: {cost.get('agents')} agents, {cost.get('seconds')} s, {cost.get('tokens'):,} tokens; "
              f"{len(block)} blocking, {len(listed)} listed")
    print()


def score(runs, bench):
    if not bench.exists():
        sys.exit(f"no bench at {bench}: copy {HERE / 'pr_review_bench.example.json'} there and list your own known bugs")
    bugs = json.loads(bench.read_text())["bugs"]
    totals = {}
    for name in dict.fromkeys(b["run"] for b in bugs):
        if (runs / name).is_dir():
            score_run(runs / name, [b for b in bugs if b["run"] == name], totals)
        else:
            print(f"## {name}: no run folder on this machine, skipped\n")
    print("## totals by review name\n")
    for rname, t in totals.items():
        print(f"- {rname}: " + ", ".join(f"{t[k]} {k}" for k in LANDED))
    return 0


def self_test():
    bug = {"file": "a.py", "words": ["stale", "exits 0"]}
    rows = [{"id": "x1", "file": "a.py", "title": "Chrome exits 0 and the old PNG is reported", "why": ""},
            {"id": "x2", "file": "b.py", "title": "stale cache", "why": ""}]
    cases = [
        ("a row in the bug's file with one of its words blocks", landed(bug, rows[:1], []) == ("blocking", ["x1"])),
        ("the same word in another file does not match", landed(bug, rows[1:], []) == ("missed", [])),
        ("a match among claims or nits is listed", landed(bug, [], rows) == ("listed", ["x1"])),
        ("the words match case-insensitively in why", matches(bug, {"file": "a.py", "title": "t", "why": "STALE"})),
    ]
    for name, ok in cases:
        print(("ok   " if ok else "FAIL ") + name)
    return 0 if all(ok for _, ok in cases) else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--runs", default=str(RUNS), help="the folder holding pr-review run folders")
    ap.add_argument("--bench", default=str(HERE / "pr_review_bench.json"), help="the known bugs")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    sys.exit(self_test() if a.self_test else score(Path(a.runs), Path(a.bench)))


if __name__ == "__main__":
    main()
