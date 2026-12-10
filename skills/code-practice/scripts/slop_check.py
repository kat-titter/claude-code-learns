"""Catch debug leftovers before they ship: a breakpoint, a pdb import, a stray `debugger;`.

These are the slop tells a program can judge without guessing, and this repo has none.
print() and console.log stay allowed - the scripts here use them as real output - and
emoji are fine, since the output marks results with check and cross glyphs on purpose.
The slop that needs judgement (a comment restating the code, a factory for one call site,
narration) is a review lens in code-practice, not a gate here. With --todo it also flags a
TODO/FIXME/XXX/HACK in code that names no issue. Honours a trailing # noqa or // noqa.

    python3 slop_check.py PATH [...] [--todo]
Exits 1 on any finding.
"""
import argparse
import re
import sys
from pathlib import Path

PY = {".py"}
JS = {".js", ".ts", ".mjs", ".cjs", ".jsx", ".tsx"}
CODE = PY | JS | {".sh"}
NOQA = re.compile(r"#\s*noqa\b|//\s*noqa\b")
MARK = re.compile(r"\b(TODO|FIXME|XXX|HACK)\b")
REF = re.compile(r"#\d+|https?://|[A-Z][A-Z0-9]+-\d+")
RULES_PY = [
    (re.compile(r"\bbreakpoint\s*\("), "breakpoint"),
    (re.compile(r"\bi?pdb\.set_trace\s*\("), "pdb-set-trace"),
    (re.compile(r"^\s*import\s+i?pdb\b"), "pdb-import"),
]
RULES_JS = [
    (re.compile(r"(?:^|;|\s)debugger\s*;?\s*$"), "debugger"),
]


def rules_for(suffix):
    """Debug-leftover rules that apply to a file suffix."""
    if suffix in PY:
        return RULES_PY
    if suffix in JS:
        return RULES_JS
    return []


def check_text(path, text, todo=False):
    """Return (lineno, code) for each leftover in a source string."""
    suffix = Path(path).suffix
    rules = rules_for(suffix)
    out = []
    for i, line in enumerate(text.splitlines(), 1):
        if NOQA.search(line):
            continue
        for pat, code in rules:
            if pat.search(line):
                out.append((i, code))
        if todo and suffix in CODE:
            mark = MARK.search(line)
            if mark and not REF.search(line):
                out.append((i, f"bare-{mark.group(1).lower()}"))
    return out


def iter_code(paths):
    """Yield every source file under the given files or directories."""
    for raw in paths:
        p = Path(raw)
        if p.is_dir():
            yield from sorted(q for q in p.rglob("*") if q.suffix in CODE)
        elif p.suffix in CODE:
            yield p


def main(argv):
    ap = argparse.ArgumentParser(description="Catch debug leftovers in code.")
    ap.add_argument("paths", nargs="+", help="files or directories to check")
    ap.add_argument("--todo", action="store_true", help="also flag a TODO with no issue")
    ns = ap.parse_args(argv)
    total = 0
    for path in iter_code(ns.paths):
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):  # noqa: skip unreadable or binary files
            continue
        found = check_text(path, text, ns.todo)
        for line, code in found:
            print(f"{path}:{line}: {code}")
        total += len(found)
    print(f"{total} finding(s)" if total else "clean")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
