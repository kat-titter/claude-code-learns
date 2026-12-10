#!/usr/bin/env python3
"""Audit a repo's code against design rules carried over to code; exit 1 if any rule fails.

Each check is a page-design rule read as a code rule:
  focus   one focal point per view      -> one job per function, files a reader can hold
  once    each fact once                -> no block of code living in two places
  front   the page opens with its point -> a README naming files that exist (or .gitignore covers) and the entry points
  clutter erase chartjunk               -> no v2/_old/final files, no commented-out code
  space   negative space groups things  -> a top level short enough to read at a glance
  legend  every figure has a caption    -> every script opens with a line saying what it does
  light   embedded media stays small    -> no heavy binaries tracked in git
  branch  one reading path per view     -> no Python function past cyclomatic complexity 10
  defend  a mark that means nothing goes-> no bare or swallowed except, no empty catch
  pins    sources stay traceable        -> dependencies pinned to an exact version

Agent-written code drifts toward clones, branchy functions and defensive catches as it is extended, and
quality prompts barely slow that; a check that fails does (SlopCodeBench, arXiv 2603.24755; Beyond Passing
Tests, arXiv 2610.38977). --diff BASE judges only the lines changed since BASE, so it gates one change.

Usage: code_audit.py REPO [REPO ...] [--detail N] [--fn-lines 60] [--file-lines 500] [--dup-lines 8]
       code_audit.py REPO --diff origin/main      (gate a change; adds ruff findings when ruff is installed)
       code_audit.py --test                       (self-test)
Function length for JS is found by brace matching, so it is approximate; Python uses the AST.
"""
import argparse
import ast
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import defaultdict

CODE_EXT = {".py", ".js", ".mjs", ".sh", ".css"}
BINARY_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".pdf", ".mp3", ".wav", ".flac", ".mp4", ".mov",
              ".zip", ".npy", ".npz", ".pt", ".ckpt", ".safetensors", ".onnx", ".sdf"}
SKIP_PARTS = {"node_modules", "vendor", ".git", "archive", "history", "dist", "build"}
VERSION_NAME = re.compile(r"(^|[_\-.])(v\d+|old|new|final\d*|copy|backup|bak|tmp|test\d+)([_\-.]|$)", re.I)
COMMENTED_CODE = {
    "#": re.compile(r"^\s*#\s*(import |from \S+ import|def |class |print\(|return\b|if .*:$|for .*:$|\w+\s*=[^=]|\w+\(.*\)$)"),
    "//": re.compile(r"^\s*//\s*(const |let |var |function |return\b|if ?\(|for ?\(|\w+\s*=[^=]|[\w.]+\(.*\);?$)"),
}
PROSE_RUN = re.compile(r"\b[a-zA-Z]+(?: [a-zA-Z]+){3}\b")  # four bare words in a row: a sentence, not code
WRITES = re.compile(r"write_text\(|\.write\(|open\([^)]*['\"]w|>\s*\S+\.html")
BUILT_README = re.compile(r"built pages|generated|do not edit|written by", re.I)
GENERATED_HEAD = re.compile(r"generated|do not edit", re.I)
LOCAL_ONLY = re.compile(r"local only|not in git|out of git|gitignored|ignored by git", re.I)
SCRIPT_RE = re.compile(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", re.S | re.I)
STYLE_RE = re.compile(r"<style[^>]*>(.*?)</style>", re.S | re.I)
JS_FN_START = re.compile(r"(?:function\s+(\w+)\s*\(|(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s*)?(?:function\b|\([^)]*\)\s*=>|\w+\s*=>))")


def tracked_files(repo):
    out = subprocess.run(["git", "-C", repo, "ls-files"], capture_output=True, text=True, check=True).stdout
    return [f for f in out.splitlines() if f]


def skipped(path):
    return bool(SKIP_PARTS & set(path.split("/"))) or path.endswith(".min.js")


def read(repo, path, limit=-1):
    with open(os.path.join(repo, path), encoding="utf-8", errors="replace") as fh:
        return fh.read(limit)


def generated_pages(repo, files):
    """Map each generated HTML page to what makes it: a .src sibling, a script here that writes it, or the README."""
    pages = {f for f in files if f.endswith(".html")}
    made = {f: f.replace(".src.html", ".html") for f in pages if f.endswith(".src.html")}
    made = {out: f"{src} (source)" for src, out in made.items() if out in pages}
    made.update({f: "its own header" for f in files if os.path.splitext(f)[1] in CODE_EXT and not skipped(f)
                 and GENERATED_HEAD.search(read(repo, f, 300).split("\n", 2)[0])})
    sources = set()                         # pages a script here reads: never a built page, whatever the README's wording
    for script in (f for f in files if f.endswith((".py", ".sh")) and not skipped(f)):
        lines = read(repo, script).splitlines()
        writes = [i for i, l in enumerate(lines) if WRITES.search(l)]
        for page in pages - set(made) - {p for p in pages if p.endswith(".src.html")}:
            name = os.path.basename(page)
            named = [i for i, l in enumerate(lines) if name in l]
            # written within three lines of where it is named, or through a variable that holds its name
            names = {m.group(1) for i in named for m in [re.match(r"\s*(\w+)\s*=", lines[i])] if m}
            # a page beside the script, with a twin of the same name elsewhere, is what the script reads, not what it
            # writes (src/index.html built into site/index.html): the twin is the built page, this one is source
            twin = any(os.path.basename(q) == name and os.path.dirname(q) != os.path.dirname(page) for q in pages)
            if twin and os.path.dirname(page) == os.path.dirname(script):
                sources.add(page)
                continue
            if any(abs(w - i) <= 3 for w in writes for i in named) or \
                    any(re.search(rf"\b{v}\b", lines[w]) for w in writes for v in names):
                made[page] = script
    readme = next((f for f in files if f.lower() == "readme.md"), None)
    if readme:
        for line in read(repo, readme).splitlines():
            if BUILT_README.search(line):
                named = [p for p in pages if os.path.basename(p) in line] or (sorted(pages) if "built pages" in line else [])
                made.update({p: "README" for p in named if p not in made and p not in sources and not p.endswith(".src.html")})
    return made


def code_units(repo, files, generated=()):
    """Yield (path, kind, first_line, text) for each block of code: whole code files and inline HTML blocks."""
    for f in files:
        ext = os.path.splitext(f)[1].lower()
        if skipped(f) or f in generated or (ext not in CODE_EXT and ext != ".html"):
            continue
        try:
            text = open(os.path.join(repo, f), encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        if ext != ".html":
            yield f, ext, 1, text
            continue
        for rx, kind in ((SCRIPT_RE, ".js"), (STYLE_RE, ".css")):
            for m in rx.finditer(text):
                yield f, kind, text.count("\n", 0, m.start(1)) + 1, m.group(1)


def python_functions(text):
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []
    return [(n.name, n.lineno, n.end_lineno - n.lineno + 1)
            for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]


def js_functions(text):
    """Find named JS functions and their length by matching the braces after each start."""
    found = []
    for m in JS_FN_START.finditer(text):
        brace = text.find("{", m.end())
        if brace < 0 or text.count("\n", m.end(), brace) > 2:
            continue
        depth, i, quote = 0, brace, None
        while i < len(text):
            c = text[i]
            if quote:
                if c == "\\":
                    i += 1
                elif c == quote:
                    quote = None
            elif c in "'\"`":
                quote = c
            elif c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    break
            i += 1
        start = text.count("\n", 0, m.start()) + 1
        found.append((m.group(1) or m.group(2), start, text.count("\n", m.start(), i) + 1))
    return found


def check_focus(units, fn_max, file_max):
    hits = []
    for path, kind, off, text in units:
        n_lines = text.count("\n") + 1
        if kind in {".py", ".js", ".mjs"} and n_lines > file_max:
            hits.append((path, off, f"{n_lines} lines of {kind[1:]} in one {'block' if path.endswith('.html') else 'file'}"))
        fns = python_functions(text) if kind == ".py" else js_functions(text) if kind in {".js", ".mjs"} else []
        hits += [(path, off + line - 1, f"{name}() {length} lines", off + line + length - 2)
                 for name, line, length in fns if length > fn_max]
    return hits


def normalise(line, kind):
    s = line.strip()
    if not s or s.startswith(("#", "//", "/*", "*")) and kind != ".css":
        return None
    return re.sub(r"\s+", " ", s) if len(s) > 3 else None


def shared_windows(units, min_lines):
    """{hash: [(path, line)]} for every run of min_lines meaningful lines."""
    windows = defaultdict(list)
    for path, kind, off, text in units:
        lines = [(off + i, normalise(l, kind)) for i, l in enumerate(text.splitlines())]
        lines = [(n, s) for n, s in lines if s]
        for i in range(len(lines) - min_lines + 1):
            chunk = "\n".join(s for _, s in lines[i:i + min_lines])
            if len(chunk) >= 25 * min_lines:
                windows[hashlib.sha1(chunk.encode()).hexdigest()].append((path, lines[i][0]))
    return windows


def check_once(units, min_lines, both=False):
    """Find blocks of min_lines meaningful lines that appear in two or more places."""
    pairs = defaultdict(set)
    for locs in shared_windows(units, min_lines).values():
        if len(locs) > 1:
            first = locs[0]
            for other in locs[1:]:
                pairs[(first[0], other[0])].add((first[1], other[1]))
    hits = []
    for (a, b), starts in sorted(pairs.items(), key=lambda kv: -len(kv[1])):
        la, lb = min(starts)
        n = len(starts) + min_lines - 1
        hits.append((a, la, f"{n}+ lines shared with {b}:{lb}", la + n - 1))
        if both:
            hits.append((b, lb, f"{n}+ lines shared with {a}:{la}", lb + n - 1))
    return hits


def in_ignored_folder(repo, path, tracked, is_folder=False):
    """True if a .gitignore tracked in the repo ignores a folder that holds path: a README may name what a script writes
    into an ignored folder (`build`, `data/`, or `data/*` beside `!data/.gitkeep`), which need not exist yet. Three
    asks, each answered only by a non-negated rule from a tracked .gitignore: a folder above path, by any rule; path
    itself, by a folder-contents rule (ending in /* or /**); path as a folder, when the README wrote a trailing slash
    (is_folder). So a file rule (`*.png`, `**/*.png`, `/review/gone.png`) never excuses a stale file. Rules outside the
    commit (.git/info/exclude, a global excludes file) do not count; git reports one rule per path, so a local rule on
    a parent folder can still hide a tracked one on that machine. False when git cannot answer (exit 128)."""

    def rule(ask):
        r = subprocess.run(["git", "-C", repo, "check-ignore", "-v", "--", ask], capture_output=True, text=True)
        source, _line, pattern = (r.stdout.split("\t")[0].split(":", 2) + ["", ""])[:3]  # .gitignore:3:build/<TAB>...
        return pattern if r.returncode == 0 and source in tracked and not pattern.startswith("!") else None

    parents = [path.rsplit("/", k)[0] + "/" for k in range(1, path.count("/") + 1)]
    return (any(rule(folder) for folder in parents)
            or (rule(path) or "").endswith(("/*", "/**"))
            or (is_folder and rule(path + "/") is not None))


def check_front(repo, files):
    readme = next((f for f in files if f.lower() in {"readme.md", "readme"}), None)
    if not readme:
        return [(".", 1, "no README at the top level")]
    text = open(os.path.join(repo, readme), encoding="utf-8", errors="replace").read()
    hits, tracked = [], set(files)
    for f in files:
        while "/" in f:
            f = f.rsplit("/", 1)[0]
            tracked.add(f)
    for n, line in enumerate(text.splitlines(), 1):
        if LOCAL_ONLY.search(line):
            continue
        # a link, or a backticked path with a folder in it; a bare `CLAUDE.md` in prose may name a file elsewhere
        for ticked, linked in re.findall(r"`([\w.-]+/[\w./-]+)`|\]\((?!https?:|#|mailto:)([\w./%-]+)\)", line):
            ref = (ticked or linked).split("#")[0].replace("%20", " ").rstrip("/")
            ref = ref[2:] if ref.startswith("./") else ref
            # `results/e16` may name a family of files (e16-*.json), so a prefix match counts
            in_git = ref in tracked or any(f.startswith(ref) or f.endswith("/" + ref) for f in files)
            # a backticked path may name what a script writes into a folder git ignores; a link must resolve
            if ref and not in_git and not (ticked and in_ignored_folder(repo, ref, tracked, ticked.endswith("/"))):
                hits.append((readme, n, f"names {ref}, which is not in the repo"))
    top_code = [f for f in files if "/" not in f and os.path.splitext(f)[1] in CODE_EXT]
    hits += [(readme, 1, f"top-level {f} not mentioned") for f in top_code if f not in text]
    return hits


def check_clutter(units, files):
    hits = [(f, 1, "name carries a version, not a job") for f in files
            if not skipped(f) and VERSION_NAME.search(os.path.splitext(os.path.basename(f))[0])]
    for path, kind, off, text in units:
        rx = COMMENTED_CODE["#"] if kind in {".py", ".sh"} else COMMENTED_CODE["//"] if kind in {".js", ".mjs"} else None
        if rx:
            hits += [(path, off + i, "commented-out code: " + l.strip()[:60])
                     for i, l in enumerate(text.splitlines()) if rx.match(l) and is_code(l, kind)]
    return hits


def is_code(comment_line, kind):
    """A comment is dead code when its body parses (Python) and carries no run of plain words."""
    body = re.sub(r"^\s*(#|//)\s?", "", comment_line).rstrip()
    if comment_line.lstrip().startswith("#!") or PROSE_RUN.search(re.sub(r"\b(if|else|not|in|is|and|or|for|return)\b", "", body)):
        return False
    if kind == ".py":
        try:
            ast.parse(body.rstrip(":") + (":\n pass" if body.endswith(":") else ""))
        except SyntaxError:
            return False
    return True


def check_space(files, max_top):
    top = {f.split("/")[0] for f in files if not f.startswith(".")}
    return [(".", 1, f"{len(top)} entries at the top level (budget {max_top})")] if len(top) > max_top else []


def check_legend(repo, files):
    hits = []
    for f in files:
        ext = os.path.splitext(f)[1]
        if skipped(f) or ext not in {".py", ".sh", ".js", ".mjs"} or os.path.basename(f) == "__init__.py":
            continue
        head = open(os.path.join(repo, f), encoding="utf-8", errors="replace").read(800).lstrip()
        head = re.sub(r"^#!.*\n", "", head).lstrip()
        head = re.sub(r"^#.*coding[:=].*\n", "", head).lstrip()
        workflow_meta = re.match(r"export const meta = \{[^}]*description:", head, re.S)  # a Workflow script's caption
        if not head.startswith(('"""', "'''", "#", "//", "/*")) and not workflow_meta:
            hits.append((f, 1, "opens without a line saying what it does"))
    return hits


def check_light(repo, files, max_kb):
    hits, total = [], 0
    for f in files:
        if os.path.splitext(f)[1].lower() in BINARY_EXT:
            size = os.path.getsize(os.path.join(repo, f)) // 1024
            total += size
            if size > max_kb:
                hits.append((f, 1, f"{size / 1024:.1f} MB binary in git"))
    return hits, total


BRANCH_NODES = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.IfExp, ast.ExceptHandler, ast.Assert,
                ast.comprehension) + tuple(getattr(ast, n) for n in ("match_case",) if hasattr(ast, n))
NESTED = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)


def complexity(fn):
    """McCabe cyclomatic complexity of one function, not counting functions nested inside it."""
    cc, stack = 1, list(ast.iter_child_nodes(fn))
    while stack:
        n = stack.pop()
        if isinstance(n, NESTED):
            continue
        if isinstance(n, BRANCH_NODES):
            cc += 1 + (len(n.ifs) if isinstance(n, ast.comprehension) else 0)
        elif isinstance(n, ast.BoolOp):
            cc += len(n.values) - 1
        stack.extend(ast.iter_child_nodes(n))
    return cc


def check_branch(units, cc_max):
    hits = []
    for path, kind, off, text in units:
        if kind != ".py":
            continue
        try:
            tree = ast.parse(text)
        except SyntaxError:
            continue
        for n in ast.walk(tree):
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and complexity(n) > cc_max:
                hits.append((path, off + n.lineno - 1, f"{n.name}() complexity {complexity(n)}",
                             off + n.end_lineno - 1))
    return hits


EMPTY_CATCH = re.compile(r"catch\s*(\([^)]*\))?\s*\{\s*\}")


def swallowed(handler):
    """True when an except block only passes, continues or returns nothing: the error vanishes."""
    body = handler.body
    return all(isinstance(b, (ast.Pass, ast.Continue)) or (isinstance(b, ast.Return) and b.value is None)
               or (isinstance(b, ast.Expr) and isinstance(b.value, ast.Constant)) for b in body)


def python_defend(path, off, text):
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []
    hits = []
    for n in ast.walk(tree):
        if not isinstance(n, ast.ExceptHandler):
            continue
        if n.type is None:
            hits.append((path, off + n.lineno - 1, "bare except: catches KeyboardInterrupt and bugs alike"))
        elif isinstance(n.type, ast.Name) and n.type.id in {"Exception", "BaseException"} and swallowed(n):
            hits.append((path, off + n.lineno - 1, f"except {n.type.id} swallowed: the error vanishes"))
    return hits


def check_defend(units):
    hits = []
    for path, kind, off, text in units:
        if kind == ".py":
            hits += python_defend(path, off, text)
        elif kind in {".js", ".mjs"}:
            hits += [(path, off + text.count("\n", 0, m.start()), "empty catch: the error vanishes")
                     for m in EMPTY_CATCH.finditer(text)]
    return hits


REQ_LINE = re.compile(r"^\s*([A-Za-z0-9_.\-\[\]]+)\s*(.*)$")
NPM_LOOSE = re.compile(r'^\s*"([^"]+)"\s*:\s*"(\^|~|\*|>|latest|x)')


def loose_requirements(path, text):
    hits = []
    for i, line in enumerate(text.splitlines(), 1):
        s = line.split("#")[0].strip()
        m = REQ_LINE.match(s) if s and not s.startswith(("-", "git+", "http")) else None
        if m and "==" not in m.group(2):
            hits.append((path, i, f"{m.group(1)} not pinned to an exact version"))
    return hits


def check_pins(repo, files):
    hits = []
    for f in (f for f in files if not skipped(f)):
        base = os.path.basename(f)
        if re.match(r"requirements.*\.txt$", base):
            hits += loose_requirements(f, read(repo, f))
        elif base == "package.json":
            hits += [(f, i, f"{m.group(1)} takes a version range")
                     for i, line in enumerate(read(repo, f).splitlines(), 1) if (m := NPM_LOOSE.match(line))]
    return hits


def changed_lines(repo, base):
    """{path: set of line numbers} added or edited since base, working tree included."""
    out = subprocess.run(["git", "-C", repo, "diff", "-U0", "--no-color", base], capture_output=True, text=True,
                         check=True).stdout
    changed, path = defaultdict(set), None
    for line in out.splitlines():
        if line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else None
        elif line.startswith("@@") and path:
            m = re.search(r"\+(\d+)(?:,(\d+))?", line)
            start, count = int(m.group(1)), int(m.group(2) or 1)
            changed[path].update(range(start, start + count))
    untracked = subprocess.run(["git", "-C", repo, "ls-files", "--others", "--exclude-standard"],
                               capture_output=True, text=True, check=True).stdout.split()
    for f in untracked:
        changed[f].update(range(1, read(repo, f).count("\n") + 2))
    return changed


def touches(hit, changed, span=0):
    """A finding counts in diff mode when its lines overlap the change."""
    path, line, _msg, *end = hit
    lines = changed.get(path, ())
    last = end[0] if end else line + span
    return any(line <= n <= last for n in lines)


def ruff_command():
    """ruff on PATH, else the copy pip installed for this Python (pip --user puts it off PATH on macOS)."""
    if shutil.which("ruff"):
        return ["ruff"]
    probe = subprocess.run([sys.executable, "-m", "ruff", "--version"], capture_output=True, check=False)
    return [sys.executable, "-m", "ruff"] if probe.returncode == 0 else None


def ruff_findings(repo, paths):
    ruff = ruff_command()
    if not ruff or not paths:
        return None
    out = subprocess.run([*ruff, "check", "--output-format", "concise", "--quiet", *paths], cwd=repo, check=False,
                         capture_output=True, text=True).stdout
    hits = []
    for line in out.splitlines():
        m = re.match(r"(.+?):(\d+):\d+: (.*)", line)
        if m:
            hits.append((m.group(1), int(m.group(2)), m.group(3)))
    return hits


def audit(repo, args):
    files = tracked_files(repo)
    generated = generated_pages(repo, files)
    try:
        changed = changed_lines(repo, args.diff) if args.diff else None
    except subprocess.CalledProcessError as e:
        sys.exit(f"{repo}: git diff {args.diff} failed: {e.stderr.strip()}")
    if changed is not None:
        files = sorted(set(files) | set(changed))
    units = list(code_units(repo, files, generated))
    code_lines = sum(t.count("\n") + 1 for _, k, _, t in units if k != ".css")
    light, binary_kb = check_light(repo, files, args.binary_kb)
    res = {
        "focus": check_focus(units, args.fn_lines, args.file_lines),
        "once": check_once(units, args.dup_lines, both=changed is not None),
        "branch": check_branch(units, args.cc),
        "defend": check_defend(units),
        "pins": check_pins(repo, files),
        "clutter": check_clutter(units, files),
    }
    if changed is None:
        res.update(front=check_front(repo, files), space=check_space(files, args.top_level),
                   legend=check_legend(repo, files), light=light)
        return generated, res, code_lines, binary_kb
    return generated, diff_only(repo, res, changed), code_lines, binary_kb


def changed_python(repo, changed):
    return [f for f in changed if f.endswith(".py") and os.path.exists(os.path.join(repo, f))]


def diff_only(repo, res, changed):
    """Keep the findings on changed lines, and add ruff's when ruff is installed."""
    res = {r: [h for h in hits if touches(h, changed)] for r, hits in res.items()}
    lint = ruff_findings(repo, changed_python(repo, changed))
    if lint is None:
        print("lint skipped: ruff not installed (pip install ruff)", file=sys.stderr)
    res["lint"] = [h for h in lint or [] if touches(h, changed)]
    return res


def self_test():
    """Build a throwaway repo, make one change that breaks each code rule, and check each one fires once."""
    clean = "def add(a, b):\n    return a + b\n"
    branchy = "def pick(x):\n" + "".join(f"    if x == {i}:\n        return {i}\n" for i in range(11)) + "    return -1\n"
    defend = "def load(p):\n    try:\n        return open(p).read()\n    except Exception:\n        pass\n"
    block = "".join(f"    total_value_{i} = compute_something_long(item_{i}, weight_{i})\n" for i in range(9))
    with tempfile.TemporaryDirectory() as d:
        make_fixture(d, clean, branchy, defend, block)
        args = argparse.Namespace(diff="HEAD", fn_lines=60, file_lines=500, dup_lines=8, cc=10, binary_kb=1024)
        _, res, _, _ = audit(d, args)
    check_fixture(res, branchy)
    print("self-test ok: branch, defend, pins and once fire on the change; unchanged code is left alone")


def check_fixture(res, branchy):
    want = {"branch": "pick()", "defend": "swallowed", "pins": "requests", "once": "b.py"}
    for rule, word in want.items():
        assert any(word in h[2] or word == h[0] for h in res[rule]), (rule, res[rule])
    assert not res["focus"] and not res["clutter"], res
    assert all("first" not in h[2] for h in res["branch"]), "unchanged code must not be judged"
    assert complexity(ast.parse(branchy).body[0]) == 12


def make_fixture(d, clean, branchy, defend, block):
    """A base commit, then one uncommitted change that breaks branch, defend, pins and once."""
    run = lambda *a: subprocess.run(["git", "-C", d, *a], check=True, capture_output=True)
    run("init", "-q")
    open(os.path.join(d, "a.py"), "w").write(clean + "\n\ndef first():\n" + block)
    open(os.path.join(d, "requirements.txt"), "w").write("numpy==2.1.0\n")
    run("add", "."), run("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "base")
    open(os.path.join(d, "a.py"), "a").write("\n\n" + branchy + "\n\n" + defend)
    open(os.path.join(d, "b.py"), "w").write("def second():\n" + block)
    open(os.path.join(d, "requirements.txt"), "a").write("requests\n")


def main():
    if "--test" in sys.argv:
        return self_test()
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("repos", nargs="+")
    p.add_argument("--diff", metavar="BASE", help="judge only lines changed since BASE (a gate for one change)")
    p.add_argument("--fn-lines", type=int, default=60, help="longest function, in lines")
    p.add_argument("--file-lines", type=int, default=500, help="longest .py/.js file or inline script")
    p.add_argument("--dup-lines", type=int, default=8, help="shortest duplicated block reported")
    p.add_argument("--cc", type=int, default=10, help="highest cyclomatic complexity per Python function")
    p.add_argument("--top-level", type=int, default=15, help="most entries at the repo's top level")
    p.add_argument("--binary-kb", type=int, default=1024, help="largest binary file kept in git")
    p.add_argument("--detail", type=int, default=3, help="findings listed per rule per repo (0 = table only)")
    args = p.parse_args()

    results, failed = [], False
    for repo in args.repos:
        generated, res, code_lines, binary_kb = audit(repo, args)
        results.append((repo, generated, res, code_lines, binary_kb))
        failed |= any(res.values())
    report(results, args.detail)
    sys.exit(1 if failed else 0)


def report(results, detail):
    rules = list(results[0][2])
    print(f"{'repo':24} {'code ln':>8} {'bin MB':>7} {'gen':>4}  " + "  ".join(f"{r:>7}" for r in rules))
    for repo, generated, res, code_lines, binary_kb in results:
        cells = "  ".join(f"{('ok' if not res[r] else len(res[r])):>7}" for r in rules)
        print(f"{os.path.basename(repo.rstrip('/')):24} {code_lines:>8} {binary_kb / 1024:>7.1f} {len(generated):>4}  {cells}")
    for repo, generated, res, _, _ in results if detail else []:
        report_repo(repo, generated, [(r, h) for r in rules for h in res[r][:detail]])


def report_repo(repo, generated, shown):
    if shown or generated:
        print(f"\n{os.path.basename(repo.rstrip('/'))}")
    for page, source in sorted(generated.items()):
        print(f"  {'gen':7} {page}  made by {source}; judged at its source")
    for rule, (path, line, msg, *_) in shown:
        print(f"  {rule:7} {path}:{line}  {msg}")


if __name__ == "__main__":
    main()
