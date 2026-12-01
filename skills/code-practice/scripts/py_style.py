"""Check Python against this house style, not PEP 8.

Flags only what the house rules say: lines over 120, a missing module docstring,
a bare or swallowing except, open() outside a with, an unused import, the names
l/I/O, and functions or classes off snake_case / CapWords. It leaves the density
alone on purpose - semicolons, one-line ifs and grouped imports all pass - which
is the whole reason not to use stock pycodestyle. Stdlib only; honours # noqa.

    python3 py_style.py FILE_OR_DIR [...] [--max-line N]

Prints each finding as path:line: code message, and exits 1 if there are any.
"""
import argparse
import ast
import re
import sys
from collections import namedtuple
from pathlib import Path

Finding = namedtuple("Finding", "line code msg")
SNAKE = re.compile(r"[a-z_][a-z0-9_]*\Z")
CAPS = re.compile(r"_?[A-Z][A-Za-z0-9]*\Z")
DUNDER = re.compile(r"__[a-z0-9_]+__\Z")
AMBIGUOUS = {"l", "I", "O"}


def iter_py(paths):
    """Yield every .py file under the given files or directories, sorted."""
    for raw in paths:
        p = Path(raw)
        if p.is_dir():
            yield from sorted(p.rglob("*.py"))
        elif p.suffix == ".py":
            yield p


def line_findings(src, max_line):
    """One finding per source line longer than max_line characters."""
    out = []
    for i, ln in enumerate(src.splitlines(), 1):
        if len(ln) > max_line:
            out.append(Finding(i, "line", f"line is {len(ln)} > {max_line} chars"))
    return out


def names_used(tree):
    """Every name read somewhere in the tree, plus the strings in __all__."""
    used = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            used.add(node.id)
        elif isinstance(node, (ast.Global, ast.Nonlocal)):
            used.update(node.names)
        elif isinstance(node, ast.Assign) and isinstance(node.value, (ast.List, ast.Tuple)):
            if any(isinstance(t, ast.Name) and t.id == "__all__" for t in node.targets):
                used.update(e.value for e in node.value.elts
                            if isinstance(e, ast.Constant) and isinstance(e.value, str))
    return used


def import_bindings(tree):
    """Each imported name as (lineno, bound_name, label), skipping * and __future__."""
    binds = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                binds.append((node.lineno, a.asname or a.name.split(".")[0], a.name))
        elif isinstance(node, ast.ImportFrom) and node.module != "__future__":
            for a in node.names:
                if a.name != "*":
                    binds.append((node.lineno, a.asname or a.name, a.name))
    return binds


def open_findings(tree):
    """Flag builtin open() calls that are not the context of a with-statement."""
    guarded = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.With, ast.AsyncWith)):
            guarded.update(id(item.context_expr) for item in node.items)
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "open":
            if id(node) not in guarded:
                out.append(Finding(node.lineno, "open-with", "open() outside a with-statement leaks the handle"))
    return out


def except_findings(tree):
    """Flag bare except and except bodies that only pass or continue."""
    out = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.ExceptHandler):
            continue
        if node.type is None:
            out.append(Finding(node.lineno, "bare-except", "bare except catches everything, including Ctrl-C"))
        if len(node.body) == 1 and isinstance(node.body[0], (ast.Pass, ast.Continue)):
            out.append(Finding(node.lineno, "swallow", "except body only pass/continue swallows the error"))
    return out


def name_findings(tree):
    """Flag non-snake_case functions, non-CapWords classes, and l/I/O names."""
    out = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if not SNAKE.match(node.name) and not DUNDER.match(node.name):
                out.append(Finding(node.lineno, "func-name", f"function {node.name!r} is not snake_case"))
            args = [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]
            out += [Finding(a.lineno, "ambiguous", f"argument {a.arg!r} reads as 1 or 0")
                    for a in args if a.arg in AMBIGUOUS]
        elif isinstance(node, ast.ClassDef) and not CAPS.match(node.name):
            out.append(Finding(node.lineno, "class-name", f"class {node.name!r} is not CapWords"))
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store) and node.id in AMBIGUOUS:
            out.append(Finding(node.lineno, "ambiguous", f"name {node.id!r} reads as 1 or 0"))
    return out


def check_source(path, src, max_line=120):
    """All findings for one source string; a syntax error is the only finding."""
    out = line_findings(src, max_line)
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        return [Finding(e.lineno or 1, "parse", f"syntax error: {e.msg}")]
    if not ast.get_docstring(tree):
        out.append(Finding(1, "docstring", "file opens with no module docstring"))
    out += except_findings(tree)
    out += open_findings(tree)
    out += name_findings(tree)
    if Path(path).name != "__init__.py":
        used = names_used(tree)
        out += [Finding(lineno, "unused-import", f"{label!r} imported but never used")
                for lineno, name, label in import_bindings(tree) if name not in used]
    return out


def noqa_lines(src):
    """Line numbers carrying a # noqa comment, whose findings are suppressed."""
    return {i for i, ln in enumerate(src.splitlines(), 1) if re.search(r"#\s*noqa\b", ln)}


def main(argv):
    ap = argparse.ArgumentParser(description="Check Python against the house style.")
    ap.add_argument("paths", nargs="+", help="files or directories to check")
    ap.add_argument("--max-line", type=int, default=120, help="line-length ceiling (default 120)")
    ns = ap.parse_args(argv)
    total = 0
    for path in iter_py(ns.paths):
        try:
            src = path.read_text(encoding="utf-8")
        except OSError as e:
            print(f"{path}: cannot read: {e}")
            total += 1
            continue
        skip = noqa_lines(src)
        found = [f for f in check_source(path, src, ns.max_line) if f.line not in skip]
        for f in sorted(found, key=lambda f: (f.line, f.code)):
            print(f"{path}:{f.line}: {f.code}  {f.msg}")
        total += len(found)
    print(f"{total} finding(s)" if total else "clean")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
