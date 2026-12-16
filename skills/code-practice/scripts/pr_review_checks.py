#!/usr/bin/env python3
"""pr_review_checks.py: the review itself, gated on evidence: cheap checks, routing, GPT's read, repros, the gate.

On a run folder RUN that `pr_review.py prep` made (pr.json, diff.patch, head/, base/, audit_new.txt, generated.txt).
Its own files go to RUN/evidence/; `gate` also writes verdict.json, review.md and comments.json, which
`pr_review.py post` and `ready` read, so the `pr-review` status, the private-word check and the merge gate stay one
path. The rules every reader follows are in REVIEW.md at the repo root.

  route  RUN                         run the cheap checks first (syntax, the changed files' own tests and self-tests,
                                     on scratch copies of head/ and base/) -> evidence/checks.json; pick the readers
                                     from what the diff touches -> evidence/route.json; print the exact Workflow
                                     call for pr-review.js beside this file
  gpt    RUN [--timeout S]           GPT's correctness read through pr_review_gpt.py -> evidence/gpt.json
                                     (exit 0, 2 CLI failed, 3 no CLI or login, 4 timed out, 5 answer off the schema,
                                     6 private repo nobody allowed)
  verify RUN [--head DIR] [--only-blocking]
                                     run each important finding's repro on a scratch copy of head/ (or of DIR after
                                     a fix) -> evidence/verify.json; --only-blocking reruns only gate.json's blockers.
                                     Repros run on DIR make the verdict incomplete: a local check, not one on the head
  gate   RUN                         found + gpt + verify + audit -> evidence/gate.json and review.md; exit 0 at 0
                                     blocking on a complete review, 1 otherwise, 2 on a torn input or once posted
                                     (nothing new to post)
  try    RUN --repro FILE            one finder's repro, {command, expect}, on a sandboxed copy of head/ as verify
                                     runs it; exit 0 when it reproduces. Finders test their repros only this way

Rules: blocking = important AND reproduced, or a cheap check that fails on the head and not on the base. An
important finding whose repro was not run, could not run, did not show the bug or is missing is a claim, listed and
never blocking; a safety claim that could not be run goes to the person. Nits are listed once (rows in one file
within NEAR lines from different readers merge). Maintainability is never an agent: audit_new.txt is listed as it
stands. A review is incomplete, and never passes, when no correctness read finished, when verify left no record (it
crashed, or a finding came after it), when its repros ran on a folder other than the reviewed head, or when this
machine has no sandbox, whether or not anything was selected to run. A verify record counts only for the finding
whose command and expect it ran. Inline comments sit only on the diff's new-side lines. Once posted.json exists, gate
refuses: the verdict GitHub shows is the one post, ready and prep read. Nothing is decided by vote or by an agent's
opinion. One round.

Readers: correctness always runs twice, apart: GPT (its own read) and a Claude finder that walks failure paths and
callers. Safety runs only when the diff touches what can leak or run. No role finders beyond that: role-prompted
specialists added almost nothing over one correctness judge (arXiv 2511.16708), so an interface change is a hint in
the Claude finder's brief and simplicity is left to the audit. GPT alone for correctness once missed a call that
fails and is reported as success; the Claude finder's failure-path brief is there for that.

Repros: REPRO_CONTRACT below is what every finder is told. Each runs with bash from a fresh tempfile copy of head/
(never inside RUN, the head or the real repo), REPRO_TIMEOUT_S, HOME = the copy, under a deny-default macOS
sandbox-exec profile: it may read the system (SYSTEM_READ), its folder and the PATH's toolchains, write only its
folder, and reach no network and no service (LaunchServices and Apple events open apps outside the sandbox;
preferences and the keychain hand out the user's data); key and token shapes are scrubbed from every output tail. Without sandbox-exec nothing runs: checks and repros are recorded as not run. pr_review_checks_test.py pins all of this on fixed cases (exit 1 on drift).
"""
import argparse
import ast
import contextlib
import fcntl
import getpass
import importlib.util
import json
import os
import pwd
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


GPT = load(HERE / "pr_review_gpt.py")  # one home for may_send, signed_in, ask and the finding keys

MAX_FINDINGS = GPT.MAX_FINDINGS  # per reader, as REVIEW.md says: a repro each is the price of a finding
NEAR = 3  # lines: as pr_review.py, two rows this close in one file are one problem
REPRO_TIMEOUT_S = 120  # one repro; a bug shown on inline input takes seconds
REPRO_WORKERS = 8  # 15 repros at most (3 finders x 5) in two rounds of 120 s stay under the Bash tool's 600 s
CHECK_TIMEOUT_S = 120  # one cheap check; a test file that takes longer is not cheap and is reported as timed out
MAX_TESTS = 16  # test commands: two rounds of 8 per tree, head and base in parallel, keep route under the Bash tool's
# 600 s; syntax checks take a fraction of a second each and are never cut. A test past the cap is a row marked not run
OUTPUT_TAIL_CHARS = 800  # what the report shows of a repro's output; `expect` is matched on all of it
GPT_TIMEOUT_S = 540  # under the Bash tool's 600 s, so a slow run ends as exit 4
GPT_LETTER = "x"  # GPT's ids: x1, x2 (the Claude finders use their vantage's letter)
EVID = "evidence"
CONTRACT_FILE = "contract.md"  # RUN/evidence/contract.md: REPRO_CONTRACT, read by pr-review.js finders

TEXT = GPT.TEXT
REPRO = {"type": "object", "additionalProperties": False, "required": ["command", "expect"],
         "properties": {"command": TEXT, "expect": TEXT}}
ITEM = dict(GPT.ITEM, repro=REPRO)
EVIDENCE_SCHEMA = {**GPT.SCHEMA, "properties": {"verdict": TEXT, "findings": {"type": "array", "items": {
    "type": "object", "additionalProperties": False, "required": list(ITEM), "properties": ITEM}}}}
FINDING_KEYS = set(ITEM) | {"vantage"}  # GPT's keys plus repro and vantage
ROW_KEYS = FINDING_KEYS | {"id"}

REPRO_CONTRACT = """Every finding carries a repro, and only a repro that runs and shows the bug can block the merge.
- repro.command is one shell command, run with bash from the root of a fresh copy of head/. Put its inputs inline \
(a heredoc or python3 -c) and use only paths relative to head/. HOME is that copy, so no login is reachable, and the \
network may be off.
- repro.expect is a substring that appears in the command's stdout+stderr only when the bug is present (the wrong \
value, the assertion message), never text it prints either way.
- An important finding with no repro, or one that does not show the bug, is listed as a claim and never blocks. \
A nit may leave both fields empty."""

EVIDENCE_PROMPT = GPT.PROMPT + "\n\n" + REPRO_CONTRACT

# ---- route: what the diff touches -> which vantage points read it, each with the line that picked it ----

SAFETY_PATHS = [
    (re.compile(r"(^|/)\.github/workflows/"), "CI"),
    (re.compile(r"hook", re.IGNORECASE), "a hook"),
    (re.compile(r"(^|/)[^/]*install[^/]*$", re.IGNORECASE), "an install script"),
    (re.compile(r"(^|/)settings[^/]*\.json$", re.IGNORECASE), "settings"),
    (re.compile(r"(^|/)[^/]*(publish|deploy)[^/]*$", re.IGNORECASE), "a publish or deploy script"),
    (re.compile(r"privacy|scrub|secret", re.IGNORECASE), "a privacy, scrub or secret check"),
    (re.compile(r"(^|/)(requirements[^/]*\.txt|package(-lock)?\.json|npm-shrinkwrap\.json|yarn\.lock|pnpm-lock\.yaml"
                r"|bun\.lockb?|pyproject\.toml|poetry\.lock|uv\.lock|Pipfile(\.lock)?|setup\.(py|cfg)|Gemfile(\.lock)?"
                r"|Cargo\.(toml|lock)|go\.(mod|sum))$"), "a dependency file"),  # lockfiles too: they pin what installs
]
# read only in code files: a URL or the word "spawn" in markup or prose runs nothing (a meta tag's og:image URL
# routed overdose-watch#9 to safety until 2026-12-14)
CODE_FILE = re.compile(r"\.(py|js|mjs|cjs|ts|sh|bash|zsh|rb|go|rs)$")
SAFETY_CODE_LINES = [
    (re.compile(r"requests\.|urllib|fetch\(|\bcurl\b|socket"), "a network call"),
    (re.compile(r"subprocess|os\.system|child_process|execFile|\bspawn"), "a subprocess call"),
]
SECRET_LINE = (re.compile(r"""(api_?key|token|secret|password)["']?\s*[:=]\s*["'][^"']{3,}["']|ghp_\w{8,}|\bsk-[\w-]{8,}""", re.IGNORECASE),
               "a secret-shaped string")  # in any file: a key in a .json or .env leaks as well as one in code
SIGNATURE = re.compile(r"^\s*(async\s+)?(def|function|export|class)\b")
SCHEMA_LINE = re.compile(r"\$schema|additionalProperties|\bproperties[\"']?\s*:\s*\{")


def diff_lines(patch):
    """The patch -> (paths of new files, [(path, '+' or '-', text)] for every added or removed line)."""
    path, new, changed = None, [], []
    for line in patch.splitlines():
        if line.startswith("diff --git "):
            path = line.split(" b/", 1)[-1]
        elif line.startswith("new file mode"):
            new.append(path)
        elif line.startswith(("+++ ", "--- ")):
            path = line[6:] if line.startswith("+++ b/") else path
        elif line[:1] in ("+", "-") and path:
            changed.append((path, line[0], line[1:]))
    return new, changed


HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")


def new_side_lines(patch):
    """The patch -> {(path, line)} for every line on the new side of a hunk ('+' or context): the only lines GitHub
    takes an inline RIGHT-side comment on; one comment off them and it refuses the review's whole set."""
    path, n, out = None, 0, set()
    for line in patch.splitlines():
        hunk = HUNK.match(line)
        if line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else None  # +++ /dev/null: a deleted file has no new side
        elif hunk:
            n = int(hunk.group(1))
        elif path and line[:1] in ("+", " "):
            out.add((path, n))
            n += 1
    return out


def first(found):
    return next((reason for reason in found if reason), None)


def quote(text):
    return f"`{text.strip()[:80]}`"


def line_hits(lines, patterns):
    """[(path, text)] and [(regex, what)] -> a reason for each line a pattern matches."""
    return [f"{p}: {what} in {quote(t)}" for p, t in lines for rx, what in patterns if rx.search(t)]


def safety_reason(paths, added):
    code = [(p, t) for p, t in added if CODE_FILE.search(p)]
    return first([f"{p}: {what}" for p in paths for rx, what in SAFETY_PATHS if rx.search(p)]
                 + line_hits(code, SAFETY_CODE_LINES) + line_hits(added, [SECRET_LINE]))


def interface_reason(changed, readers):
    return first([f"{p}: a signature removed or changed in {quote(t)}" for p, s, t in changed
                  if s == "-" and SIGNATURE.match(t)]
                 + [f"{p}: a CLI flag in {quote(t)}" for p, s, t in changed if "add_argument" in t]
                 + [f"{p}: a JSON schema line {quote(t)}" for p, s, t in changed if SCHEMA_LINE.search(t)]
                 + [f"{p}: a JSON file that {r} reads" for p, r in sorted(readers.items())])


def route_vantages(patch, files, readers=None):
    """The diff and pr.json's files -> [{vantage, reason}]; readers maps a changed .json path to a file that names it.

    Correctness always runs (GPT and a Claude finder, apart); an interface change rides in its reason as a hint for
    the Claude finder, not as a finder of its own. Safety runs when the diff touches what can leak or run."""
    _, changed = diff_lines(patch)
    paths = sorted(set(files) | {p for p, _, _ in changed})
    added = [(p, t) for p, s, t in changed if s == "+"]
    reason = "always: GPT and a Claude finder read apart; Claude walks failure paths and callers"
    callers = interface_reason(changed, readers or {})
    out = [{"vantage": "correctness", "reason": reason + (f"; check the callers of {callers}" if callers else "")}]
    safety = safety_reason(paths, added)
    if safety:
        out.append({"vantage": "safety", "reason": safety})
    return out


# ---- checks: what a program can say before any agent reads, run on scratch copies of head/ and base/ ----

SELF_TEST_FLAGS = ("--self-test", "--selftest", "--test")


def self_test_flags(source):
    """A script's source (bytes, so a byte-order mark or coding line reads as Python reads it) -> each distinct
    self-test flag its code reads, in order. Read from the AST, so a flag named in a comment or a docstring never
    counts: argparse's add_argument("--test"), or a comparison with argv in any form this repo uses
    (sys.argv[1:2] == ['--test'], sys.argv[1] == "--test", '--test' in sys.argv[1:], "--self-test" in argv). Every
    one, since a script can read two (an option behind a subcommand and a real self-test): the first is not the one."""
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError):  # malformed or beyond the parser depth limit
        return []  # the syntax check reports it
    flags = {}
    pending = [(tree, set())]
    while pending:
        node, subparsers = pending.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            subparsers = nested_bindings(node, subparsers)
        if isinstance(node, (ast.Assign, ast.AnnAssign, ast.NamedExpr)) and node.value is not None:
            bind_parser(node, subparsers)
        if isinstance(node, (ast.Call, ast.Compare)):
            flag = flag_in(node, subparsers)
            if flag:
                flags[flag] = None
        pending.extend((child, subparsers) for child in reversed(list(ast.iter_child_nodes(node))))
    return list(flags)


def nested_bindings(node, outer):
    """A helper can configure an enclosing parser unless a parameter shadows it."""
    args = getattr(node, "args", None)
    if args is None:
        return outer.copy()
    params = [*args.posonlyargs, *args.args, *args.kwonlyargs, args.vararg, args.kwarg]
    local = {arg.arg for arg in params if arg}
    return {name for name in outer if name.split(".")[0] not in local}


def bind_parser(node, subparsers):
    targets = node.targets if isinstance(node, ast.Assign) else [node.target]
    behind = on_subcommand(node.value, subparsers)
    for target in targets:
        name = parser_name(target)
        if name:
            if behind:
                subparsers.add(name)
            else:
                subparsers.discard(name)


def option_value(node):
    """Accept literal argparse settings and references to argparse constants."""
    if isinstance(node, ast.Constant):
        return node.value
    return getattr(node, "attr", getattr(node, "id", None))


def standalone_option(node):
    """Only select argparse options that accept zero values."""
    opts = {kw.arg: option_value(kw.value) for kw in node.keywords}
    return (opts.get("action") in ("store_true", "store_false", "store_const", "append_const", "count",
                                   "BooleanOptionalAction")
            or opts.get("nargs") in ("?", "*", 0, "OPTIONAL", "ZERO_OR_MORE"))


def parser_name(node):
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        return ".".join([node.id, *reversed(parts)])
    return None


def on_subcommand(node, names):
    """Follow parser aliases and groups back to the parser that owns their options."""
    while isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
        if node.func.attr == "add_parser":
            return True
        if node.func.attr not in ("add_argument_group", "add_mutually_exclusive_group"):
            return False
        node = node.func.value
    return parser_name(node) in names


def flag_in(node, subparsers=frozenset()):
    """One AST node -> the self-test flag it reads, or None. An add_argument on a subcommand's parser (a name bound
    to add_parser(...), or add_parser(...).add_argument) is an option behind that subcommand: never run alone."""
    called = getattr(node, "func", None)
    if isinstance(node, ast.Call) and "add_argument" in (getattr(called, "attr", ""), getattr(called, "id", "")) \
            and node.args:
        receiver = getattr(called, "value", None)
        behind = on_subcommand(receiver, subparsers)
        return None if behind or not standalone_option(node) else constant_flag(node.args[0])
    if not isinstance(node, ast.Compare):
        return None
    sides = [node.left, *node.comparators]
    if any(map(reads_argv, sides)) and not any(map(past_first_arg, sides)):
        return next(filter(None, map(constant_flag, sides)), None)
    return None


def constant_flag(node):
    """A string constant that is a self-test flag, alone or as a one-item list or tuple -> the flag, else None."""
    if isinstance(node, (ast.List, ast.Tuple)) and len(node.elts) == 1:
        node = node.elts[0]
    return node.value if isinstance(node, ast.Constant) and node.value in SELF_TEST_FLAGS else None


def reads_argv(node):
    return any(getattr(n, "id", None) == "argv" or getattr(n, "attr", None) == "argv" for n in ast.walk(node))


def past_first_arg(node):
    """Whether node reads sys.argv from position 2 on (sys.argv[2], sys.argv[2:]): `script FLAG` never fills it, so a
    flag compared there is an option behind a subcommand, not a self-test."""
    for n in ast.walk(node):
        if isinstance(n, ast.Subscript) and getattr(n.value, "attr", getattr(n.value, "id", None)) == "argv":
            start = n.slice.lower if isinstance(n.slice, ast.Slice) else n.slice
            if isinstance(start, ast.Constant) and isinstance(start.value, int) and start.value >= 2:
                return True
    return False


def check_commands(paths, head):
    """Changed paths and the head folder -> [(file, command)]: syntax for each changed code file, then the tests a
    changed file names as its own (itself if it is a test, <stem>_test.py, test_<stem>.py, <stem>.test.mjs beside
    it) and its --self-test or --test flag. file is the one the command runs, so the base comparison asks about the
    test's own path, never the source that found it. Every syntax check, then at most MAX_TESTS tests; the tests
    past the cap come back as the second list, so the review can say they did not run."""
    syntax, tests = [], []
    for p in paths:
        if not (head / p).is_file():
            continue  # deleted at the head
        if p.endswith(".py"):
            syntax.append((p, f"python3 -m py_compile {sh(p)}"))
        elif p.endswith((".js", ".mjs", ".cjs")):
            syntax.append((p, f"node --check {sh(p)}"))
        elif p.endswith((".sh", ".bash")):
            syntax.append((p, f"bash -n {sh(p)}"))
        tests += own_tests(p, head)
    seen, out = set(), []
    for file, cmd in syntax + tests:
        if cmd not in seen:
            seen.add(cmd)
            out.append((file, cmd))
    keep = len(syntax) + MAX_TESTS  # syntax commands are unique per path, so they lead out unchanged
    return out[:keep], out[keep:]


def sh(path):
    return "'" + path.replace("'", "'\\''") + "'"


def runner(test):
    return f"node {sh(test)}" if test.endswith((".mjs", ".js")) else f"python3 {sh(test)}"


def own_tests(p, head):
    """One changed file -> [(the file each command runs, the command)] that test it, from the head's files."""
    path = Path(p)
    if re.search(r"(_test\.py|\.test\.mjs|\.test\.js)$|(^|/)test_[^/]*\.py$", p):
        return [(p, runner(p))]
    stem, folder = path.name.split(".")[0], path.parent
    names = [str(folder / n) for n in (f"{stem}_test.py", f"test_{stem}.py", f"{stem}.test.mjs", f"{stem}.test.js")]
    found = [(t, runner(t)) for t in names if (head / t).is_file()]
    if p.endswith(".py"):
        found += [(p, f"python3 {sh(p)} {flag}") for flag in self_test_flags((head / p).read_bytes())]
    return found


def changed_paths(run):
    pr = json.loads((run / "pr.json").read_text())
    return sorted(set(pr.get("files", [])) | {p for p, _, _ in diff_lines((run / "diff.patch").read_text())[1]})


def run_checks(run, forbidden=None, timeout_s=CHECK_TIMEOUT_S):
    """Each check on a fresh copy of head/, and of base/ when the file is there -> evidence/checks.json rows."""
    run = Path(run).resolve()
    head, base = run / "head", run / "base"
    cmds, over = check_commands(changed_paths(run), head)
    forbidden = forbidden if forbidden is not None else off_limits(run, head)
    has_base = [base.is_dir() and (base / f).is_file() for f, _ in cmds]
    if confined():
        jobs = [(head, c) for _, c in cmds] + [(base, c) for (_, c), b in zip(cmds, has_base) if b]
        with ThreadPoolExecutor(REPRO_WORKERS) as pool:
            ran = list(pool.map(lambda j: on_copy(j[1], j[0], forbidden, timeout_s), jobs))
        rows = check_rows(cmds, ran, has_base)
    else:
        rows = refused_rows(cmds, has_base)
    rows += [{"id": f"k{len(rows) + i + 1}", "file": f, "command": c, "exit_code": None, "base_exit": None,
              "base_present": False, "output_tail": "", "dropped": True} for i, (f, c) in enumerate(over)]
    (run / EVID).mkdir(exist_ok=True)
    (run / EVID / "checks.json").write_text(json.dumps(rows, indent=1))
    for r in rows:
        print(f"check {r['id']}: {r['command']}: {check_said(r)}")
    return rows


def check_said(r):
    if r.get("refused"):
        return NO_SANDBOX
    if r.get("dropped"):
        return OVER_CAP
    return f"head exit {r['exit_code']}, base {r['base_exit'] if r['base_present'] else 'absent'}"


def refused_rows(cmds, has_base):
    """No sandbox: PR code never runs unconfined, so each check is a row marked not run; the gate calls it incomplete."""
    return [{"id": f"k{i + 1}", "file": f, "command": c, "exit_code": None, "base_exit": None, "base_present": b,
             "output_tail": "", "refused": True} for i, ((f, c), b) in enumerate(zip(cmds, has_base))]


def check_rows(cmds, ran, has_base):
    """[(file, cmd)], the head runs followed by the base runs, and which had a base -> checks.json rows. A run whose
    sandbox never started is refused: its exit code is sandbox-exec's, not the check's."""
    base_runs = iter(ran[len(cmds):])
    rows = []
    for i, ((file, cmd), (code, out), b) in enumerate(zip(cmds, ran, has_base)):
        base_code, base_out = next(base_runs) if b else (None, "")
        row = {"id": f"k{i + 1}", "file": file, "command": cmd, "exit_code": code, "base_exit": base_code,
               "base_present": b, "output_tail": tail(out)}
        rows.append(dict(row, refused=True) if isinstance(out, LaunchFailure) or isinstance(base_out, LaunchFailure) else row)
    return rows


def check_kind(r):
    """A check row -> 'unrun' (refused: no sandbox), 'blocking' (fails on the head, passes on the base or the base
    has no such file), 'both' (fails on both: older than this PR, or the sandbox), 'pass'."""
    if r.get("refused") or r.get("dropped"):
        return "unrun"
    if r["exit_code"] == 0:
        return "pass"
    return "both" if r["base_present"] and r["base_exit"] != 0 else "blocking"


def json_readers(head, files):
    """{changed .json path: a file at the head that names it}, found by git grep on the snapshot."""
    readers = {}
    for path in (p for p in files if p.endswith(".json")):
        p = subprocess.run(["git", "-C", str(head), "grep", "-l", "-F", Path(path).name], capture_output=True,
                           text=True, check=False)
        if p.returncode > 1:
            raise SystemExit(f"git grep in {head} failed: {p.stderr.strip()[:300]}")
        others = [f for f in p.stdout.split() if f != path]
        if others:
            readers[path] = others[0]
    return readers


def route(run):
    pr = json.loads((run / "pr.json").read_text())
    files = pr.get("files", [])
    start = time.time()
    checks = run_checks(run)
    failing = [r["id"] for r in checks if check_kind(r) == "blocking"]
    print(f"checks: {len(checks)} run in {round(time.time() - start)} s, {len(failing)} fail on the head only"
          + (f" ({', '.join(failing)}): these block whatever the finders say" if failing else ""))
    routes = route_vantages((run / "diff.patch").read_text(), files, json_readers(run / "head", files))
    (run / EVID / "route.json").write_text(json.dumps(routes, indent=1))
    (run / EVID / CONTRACT_FILE).write_text(REPRO_CONTRACT + "\n")  # one home: the JS finders read the words GPT gets
    for r in routes:
        print(f"{r['vantage']}: {r['reason']}")
    audit = audit_lines(run)
    print(f"maintainability: no agent; audit_new.txt lists {len(audit)} line(s) as they stand")
    args = {"run": str(run), "repo": pr.get("repo"), "pr": pr.get("number"), "script": str(Path(__file__).resolve()),
            "routes": routes, "post": True}  # post: false for a trial that must not touch GitHub
    print(f"next: Workflow({{scriptPath: {json.dumps(str(HERE / 'pr-review.js'))}, args: {json.dumps(args)}}})")
    return 0


# ---- gpt: the correctness finder, pr_review_gpt.py's call with this file's schema and prompt ----

def repro_of(f, i):
    """Pop one finding's repro and check its shape -> the repro; TypeError or ValueError says what does not fit."""
    if not isinstance(f, dict):
        raise TypeError(f"finding {i} is not an object: {f!r}")
    r = f.pop("repro", None)
    if not isinstance(r, dict) or set(r) != {"command", "expect"} or not all(isinstance(v, str) for v in r.values()):
        raise ValueError(f"finding {i}: repro {r!r}")
    return r


def clean(text, run):
    """The model's answer -> (verdict, findings with repro, vantage and id); pr_review_gpt.clean checks the rest."""
    data = json.loads(text)
    repros = [repro_of(f, i) for i, f in enumerate(data["findings"])]  # shape errors raise; find_gpt exits 5
    verdict, kept = GPT.clean(json.dumps(data), run)
    return verdict, [dict(f, repro=r, vantage="correctness", id=f"{GPT_LETTER}{i + 1}")
                     for i, (f, r) in enumerate(zip(kept[:MAX_FINDINGS], repros))]


def find_gpt(run, timeout):
    out = run / EVID / "gpt.json"
    out.parent.mkdir(exist_ok=True)
    if out.exists():
        out.unlink()  # a file from an earlier round must never stand in for this one
    if not (run / "diff.patch").exists():
        sys.exit(f"{run} has no diff.patch: run pr_review.py prep first")
    if not GPT.may_send(run):
        print(f"gpt: skipped, the repo is private or pr.json does not say: no code was sent (allow: touch "
              f"{GPT.PRIVATE_OK})")
        return 6
    if not GPT.signed_in():
        print("gpt: skipped, the Codex CLI is missing or not signed in (`codex login`)")
        return 3
    start = time.time()
    code, text, err = GPT.ask(run, None, GPT.EFFORT, timeout, schema=EVIDENCE_SCHEMA, prompt=EVIDENCE_PROMPT)
    if code:
        print(f"gpt: failed ({'timed out' if code == 4 else 'the CLI exited non-zero'}): {err.strip()[-300:]}")
        return code
    try:
        verdict, findings = clean(text, run)
    except (ValueError, KeyError, TypeError) as e:
        print(f"gpt: the answer did not fit the schema: {e}")
        return 5
    data = {"verdict": verdict, "findings": findings, "count": len(findings),
            "line_sum": sum(f["line"] for f in findings), "seconds": round(time.time() - start)}
    out.write_text(json.dumps(data, indent=1))
    print(f"gpt: {data['count']} findings, line_sum {data['line_sum']}, {data['seconds']} s")
    return 0


# ---- reading what the finders left: a torn copy stops everything ----

def read_copy(path):
    """A findings file -> its dict, or None when absent; exits 1 when it is a torn copy."""
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError as e:
        torn(f"{path.name} is a torn copy (not JSON: {e}): write it again")
    rows = data.get("findings", [])
    whole = (len(rows) == data.get("count") and sum(r.get("line", 0) for r in rows) == data.get("line_sum")
             and all(ROW_KEYS <= set(r) for r in rows))
    if not whole:
        torn(f"{path.name} is a torn copy: its count, line_sum or keys do not match its findings: write it again")
    return data


def torn(message):
    """Exit 2: the input is broken, which is not a review result (exit 1 means blockers were found)."""
    print(message, file=sys.stderr)
    sys.exit(2)


def load_findings(run):
    """(every finding, Claude's and GPT's, the vantages found.json lists as missing, whether gpt.json exists). No
    found.json means no Claude finder finished: correctness is missing."""
    found = read_copy(run / EVID / "found.json") or {"findings": [], "missing": ["correctness"]}
    gpt = read_copy(run / EVID / "gpt.json")
    return found["findings"] + (gpt["findings"] if gpt else []), found.get("missing", []), gpt is not None


def audit_lines(run):
    path = run / "audit_new.txt"
    return [line for line in path.read_text().splitlines() if line.strip()] if path.exists() else []


# ---- verify: each important repro on its own scratch copy ----

def inside(path, root):
    return root is not None and (path == root or root in path.parents)


INSIDE = "PR_REVIEW_SANDBOXED"  # set in every check and repro's environment; macOS refuses a nested sandbox-exec
NO_SANDBOX = ("not run: no working sandbox-exec here (missing, or it could not start its sandbox), and PR code never "
              "runs unconfined")
OVER_CAP = f"not run: past the {MAX_TESTS} tests one route runs"
# what a check or repro may read besides its own folder and the PATH's toolchains: the system and its developer
# tools, never /Users, /Volumes or another process's temp folder, so a key or token cannot reach its output
SYSTEM_READ = ("/usr", "/bin", "/sbin", "/System", "/Library/Developer", "/Library/Frameworks", "/private/etc", "/opt",
               "/dev", "/private/var/db/timezone")
# shapes a key or token takes; any output that leaves the machine is scrubbed of them (a second wall behind the deny-default sandbox)
SECRET_SHAPES = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)"
    r"|(?:\b|(?<=%[0-9A-Fa-f]{2}))(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}|sk-[A-Za-z0-9_-]{16,}|AKIA[0-9A-Z]{16}|AIza[\w-]{35}"
    r"|xox[abposr]-[\w-]{10,}|e[wy][\w-]{8,}\.[\w-]{2,}\.[\w-]{8,})|https://hooks\.slack\.com/services/[\w/]{20,}"
    r"|(?i:authorization(?::|%3A)(?:\s|\+|%(?:20|09))*(?:bearer|token)(?:\s|\+|%(?:20|09))+)\S+", re.DOTALL)  # JWT ('{' then '"' or whitespace encodes as ey or ew; claims {} as e30)



def machine_names():
    """This Mac's host name, login and the account's full name (passwd's gecos), which a repro's output can print
    (git's fallback identity, whoami, `git log`) -> one regex, the host with any domain after it. A name may follow a
    percent-encoded byte (user%3Dname), as a token may."""
    from urllib.parse import quote, quote_plus
    names = {socket.gethostname().split(".")[0]}
    with contextlib.suppress(KeyError, OSError):
        names.add(getpass.getuser())
    with contextlib.suppress(KeyError, OSError):
        account = pwd.getpwuid(os.getuid())
        names.add(account.pw_name)
        names.update(part.strip() for part in account.pw_gecos.split(","))
    # Directory lookups for git also expose other local accounts to a repro.
    with contextlib.suppress(KeyError, OSError):
        for entry in pwd.getpwall():
            if entry.pw_uid >= 500:
                names.add(entry.pw_name)
                names.update(part.strip() for part in entry.pw_gecos.split(","))
    forms = {form for name in names if name for form in (name, quote(name, safe=""), quote_plus(name))}
    if not forms:
        return re.compile(r"(?!)")
    pattern = "|".join(map(re.escape, sorted(forms, key=len, reverse=True)))
    return re.compile(r"(?:(?<![^\W_])|(?<=%[0-9A-Fa-f]{2}))(?:" + pattern
                      + r")(?:\.[\w-]+)*(?![^\W_])", re.IGNORECASE)


MACHINE_NAMES = machine_names()


def scrub(text):
    """Text that may leave the machine -> keys, tokens and this machine's host and login names redacted."""
    return MACHINE_NAMES.sub("[this machine]", SECRET_SHAPES.sub("[redacted: key or token shape]", text))


def tail(out):
    """A command's output -> the scrubbed tail the report shows (scrubbed whole first, so a cut never splits a key)."""
    return scrub(out)[-OUTPUT_TAIL_CHARS:]


class LaunchFailure(str):
    """Diagnostic output received before the wrapper shell started."""


STARTED = "pr-review-started\n"


def command_result(code, out):
    if out.startswith(STARTED):
        return code, out[len(STARTED):]
    return code, LaunchFailure(out)


def confined():
    """Whether a check or repro can run here: inside this review's sandbox already, or with sandbox-exec to start one."""
    return bool(os.environ.get(INSIDE)) or bool(shutil.which("sandbox-exec"))


def sbpl(path):
    return '"' + str(path).replace("\\", "\\\\").replace('"', '\\"') + '"'


def toolchains():
    """PATH folders outside SYSTEM_READ (node under ~/.nvm, ~/.local/bin) -> each one and its lib and libexec
    siblings, so a check still finds its interpreter; never the home folder or a folder that holds it."""
    home, out = Path(os.path.realpath(Path.home())), []
    for entry in filter(None, os.environ.get("PATH", "").split(os.pathsep)):
        real = Path(os.path.realpath(entry))
        if inside(home, real) or any(inside(real, Path(r)) for r in SYSTEM_READ):
            continue  # "." in PATH can resolve to home; a system folder is read already
        out.append(real)
        if real.name == "bin" and real.parent != home:
            out += [real.parent / "lib", real.parent / "libexec"]
    return out


def sandbox(cmd, folder):
    """bash -c cmd under a deny-default macOS sandbox-exec profile: reads of SYSTEM_READ, folder and the PATH's
    toolchains, writes only inside folder, no network and no service lookup but the directory service. A command already inside this review's sandbox (a test of this file, run as a
    cheap check) runs as plain bash, since sandbox-exec exits 71 when nested and the outer sandbox still holds: its
    folder contains this one. Without sandbox-exec it refuses: PR code and repros never run unconfined."""
    if os.environ.get(INSIDE):
        return ["bash", "-c", cmd]
    if not shutil.which("sandbox-exec"):
        raise SystemExit(NO_SANDBOX)
    readable = " ".join(f"(subpath {sbpl(p)})" for p in [*SYSTEM_READ, folder, *toolchains()])
    # deny default: the one mach-lookup allowed is the directory service's libinfo (getpwuid, so git finds an
    # identity and getpass works), so LaunchServices, Apple events, cfprefsd, the pasteboard and the keychain answer
    # nothing (an `open x.command` would otherwise run outside); measured: python3, node, git, bash and a process pool
    # run. POSIX semaphores are allowed for multiprocessing; shared memory is not (its names are global)
    profile = ("(version 1)(deny default)(allow process-fork)(allow process-exec)(allow signal (target same-sandbox))"
               "(allow ipc-posix-sem)"
               '(allow mach-lookup (global-name "com.apple.system.opendirectoryd.libinfo"))'
               "(allow sysctl-read)(allow file-read-metadata)(allow file-ioctl (regex #\"^/dev/\"))"
               f'(allow file-read* (literal "/") {readable} (regex #"^/private/var/folders/[^/]+/[^/]+/T/xcrun_db"))'
               f'(allow file-write* (subpath {sbpl(folder)}) (literal "/dev/null") (regex #"^/dev/(tty|fd/)"))')
    return ["sandbox-exec", "-p", profile, "bash", "-c", cmd]


def run_repro(cmd, folder, copy, timeout_s):
    """Run one repro with cwd = copy -> (exit code, or None on a timeout, the combined output)."""
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "LANG": os.environ.get("LANG", "en_US.UTF-8"),
           "HOME": str(copy), "TMPDIR": str(folder / "tmp"), INSIDE: "1"}
    # Run the user's command in a fresh shell so even syntax errors follow the marker.
    wrapper = 'printf "%s" "$1"; exec bash -c "$2"'
    args = sandbox(wrapper, folder) + ["pr-review", STARTED, cmd]
    p = subprocess.Popen(args, cwd=copy, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, start_new_session=True)
    try:
        out, _ = p.communicate(timeout=timeout_s)
        code = p.returncode
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)  # the whole group: a child left holding the pipe would hang communicate
        out, _ = p.communicate()
        code = None
    return command_result(code, out.decode("utf-8", "replace"))


def on_copy(cmd, tree, forbidden, timeout_s):
    """One command on a fresh copy of tree, sandboxed -> (exit code or None on a timeout, output)."""
    folder = Path(tempfile.mkdtemp(prefix="pr-review-")).resolve()
    try:
        if any(inside(folder, root) for root in forbidden):
            raise SystemExit(f"the scratch folder {folder} is inside {forbidden}: set TMPDIR elsewhere")
        copy = folder / "head"
        shutil.copytree(tree, copy, symlinks=True)
        (folder / "tmp").mkdir()
        return run_repro(cmd, folder, copy, timeout_s)
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def reproduce(f, head, forbidden, timeout_s):
    """One finding's repro on a fresh copy of head -> its verify record, bound to the command and expect it ran."""
    command, expect = f["repro"]["command"], f["repro"]["expect"]
    record = {"id": f["id"], "command": command, "expect": expect, "tree": str(head)}
    if not confined():
        return dict(record, exit_code=None, output_tail="", ran=False, reproduced=False, refused=True)
    code, out = on_copy(command, head, forbidden, timeout_s)
    if isinstance(out, LaunchFailure):
        return dict(record, exit_code=code, output_tail=tail(out), ran=False, reproduced=False, refused=True)
    ran = code is not None and code not in (126, 127)  # 126/127: bash could not find or start the command
    return dict(record, exit_code=code, output_tail=tail(out), ran=ran,
                reproduced=ran and bool(expect) and expect in out)


def try_repro(run, repro_file):
    """A finder's one repro ({command, expect} in a JSON file) on a fresh sandboxed copy of RUN/head, as verify runs it."""
    repro = json.loads(Path(repro_file).read_text())
    r = reproduce({"id": "try", "repro": repro}, run / "head", off_limits(run, run / "head"), REPRO_TIMEOUT_S)
    print(r["output_tail"])
    print(f"try: exit {r['exit_code']}, ran {r['ran']}, reproduced {r['reproduced']}"
          + (f" ({NO_SANDBOX})" if r.get("refused") else ""))
    return 0 if r["reproduced"] else 1


def runnable(findings):
    """The findings verify runs: important, with a repro command."""
    return [f for f in findings if f["severity"] == "important" and f["repro"]["command"].strip()]


def blockers_only(run, todo):
    """Round 2 after a fix -> (gate.json's blockers among todo, round 1's records to keep for the rest, whether
    round 1 recorded a sandbox: the kept records speak for it, so the new file cannot claim more)."""
    blocking = {r["id"] for r in json.loads((run / EVID / "gate.json").read_text())["blocking"]}
    before = json.loads((run / EVID / "verify.json").read_text())
    prior = {r["id"]: r for r in before["results"]}
    return [f for f in todo if f["id"] in blocking], prior, before.get("confined") is True


def off_limits(run, head):
    """Folders a scratch copy must never sit inside: RUN, the head it copies and the real repo prep recorded."""
    pr = json.loads((run / "pr.json").read_text()) if (run / "pr.json").exists() else {}
    return [run, head] + ([Path(pr["repo_dir"]).resolve()] if pr.get("repo_dir") else [])


def verify(run, head=None, only_blocking=False, timeout_s=REPRO_TIMEOUT_S):
    run = Path(run).resolve()
    head = Path(head).resolve() if head else run / "head"
    todo, prior, prior_confined = runnable(load_findings(run)[0]), {}, True
    if only_blocking:
        todo, prior, prior_confined = blockers_only(run, todo)
    else:
        (run / EVID / "verify.json").unlink(missing_ok=True)  # a crash below must not leave the last round standing
    forbidden = off_limits(run, head)
    with ThreadPoolExecutor(REPRO_WORKERS) as pool:
        done = list(pool.map(lambda f: reproduce(f, head, forbidden, timeout_s), todo))
    results = {**prior, **{r["id"]: r for r in done}}
    started = not any(r.get("refused") for r in done)
    (run / EVID / "verify.json").write_text(json.dumps({"head": str(head),
                                                        "confined": confined() and prior_confined and started,
                                                        "results": list(results.values())}, indent=1))
    for r in done:
        print(f"{r['id']}: exit {r['exit_code']}, ran {r['ran']}, reproduced {r['reproduced']}")
    print(f"verify: {len(done)} repro(s) run on {head}, {sum(r['reproduced'] for r in done)} reproduced")
    return 0


# ---- gate: pure rules over what was found and what ran ----

CLAIM_WHY = {"none": "no repro", "unrun": "not run", "timeout": "could not run: timed out",
             "missing": "could not run: exit {code}", "absent": "ran; expect not in its output",
             "blank": "ran; its repro has no expect string", "refused": NO_SANDBOX}
FOR_PERSON = {"none", "unrun", "timeout", "missing", "refused"}  # a safety claim nobody could run goes to the person
MISSING_WHY = {"correctness": "the Claude correctness finder died (GPT's read, if any, is in evidence/gpt.json)"}
MISSING_DEFAULT = "its finder died"


def judge(f, r):
    """An important finding and its verify record -> (kind, a CLAIM_WHY key or "")."""
    if not f["repro"]["command"].strip():
        return "claims", "none"
    if r is None:
        return "claims", "unrun"
    if r.get("refused"):
        return "claims", "refused"
    if not r["ran"]:
        return "claims", "timeout" if r["exit_code"] is None else "missing"
    if r["reproduced"]:
        return "blocking", ""
    return "claims", "absent" if f["repro"]["expect"] else "blank"


def merge_nits(nits):
    """Nits in one file within NEAR lines, from different vantages, become one row naming the others."""
    rows = []
    for n in sorted(nits, key=lambda n: (n["file"], n["line"], n["id"])):
        twin = next((r for r in rows if r["file"] == n["file"] and abs(r["line"] - n["line"]) <= NEAR
                     and n["vantage"] != r["vantage"] and n["vantage"] not in r["also"]), None)
        if twin:
            twin["also"].append(n["vantage"])
        else:
            rows.append(dict(n, also=[]))
    return rows


def check_row(r):
    """A failing check -> a blocking row in a finding's shape, its run as the result."""
    return {"id": r["id"], "vantage": "checks", "file": r["file"], "line": 1, "severity": "important",
            "title": f"`{r['command']}` fails on the head" + ("" if r["base_present"] else " (no such file on the base)"),
            "why": "a cheap check", "fix": "make it pass", "repro": {"command": r["command"], "expect": ""},
            "result": {"command": r["command"], "exit_code": r["exit_code"], "output_tail": r["output_tail"]}}


def claim_row(f, r, why):
    """An important finding that did not reproduce -> its row with the reason and whether it goes to the person."""
    return dict(f, result=r, claim_why=CLAIM_WHY[why].format(code=r["exit_code"] if r else None),
                for_person=f["vantage"] == "safety" and why in FOR_PERSON)  # the finder's own why stays as written


def missing_rows(missing):
    return [{"vantage": v, "why": MISSING_WHY.get(v, MISSING_DEFAULT)} for v in missing]


def record_for(f, results):
    """A finding's verify record, only if it ran this finding's command and expect: an id reused by another finding
    (a regenerated found.json) points at a different repro's record, so this one did not run."""
    r = results.get(f["id"])
    same = r is not None and (r["command"], r.get("expect")) == (f["repro"]["command"], f["repro"]["expect"])
    return r if same else None


def gate_rows(findings, results, audit, missing, checks=()):
    """Findings, verify records by id, audit lines, missing vantages and check rows -> the gate's rows by kind."""
    kinds = [dict(r, kind=check_kind(r)) for r in checks]
    out = {"blocking": [check_row(r) for r in kinds if r["kind"] == "blocking"], "claims": [], "nits": [],
           "audit": list(audit), "checks": kinds, "missing": missing_rows(missing)}
    for f in findings:
        if f["severity"] != "important":
            continue
        r = record_for(f, results)
        kind, why = judge(f, r)
        out[kind].append(claim_row(f, r, why) if kind == "claims" else dict(f, result=r))
    out["nits"] = merge_nits([f for f in findings if f["severity"] != "important"])
    return out


def cell(text):
    return str(text).replace("|", "\\|").replace("\n", " ")


def where(f):
    return f"`{f['file']}:{f['line']}`" + (" (outside the diff)" if f.get("in_diff") is False else "")


def render_checks(checks):
    def head(r):
        return check_said(r) if r["kind"] == "unrun" else f"exit {r['exit_code']}"

    def base(r):
        said = f"exit {r['base_exit']}" if r["base_present"] and r["kind"] != "unrun" else (
            "present" if r["base_present"] else "absent")
        return said + ("; fails on both, not blocking" if r["kind"] == "both" else "")
    return (["", "## Checks (run before any agent)", "", "| id | command | head | base |", "|---|---|---|---|"]
            + [f"| {r['id']} | `{cell(r['command'])}` | {head(r)} | {base(r)} |" for r in checks])


def shown_output(f):
    """A blocker's output for the report. A check runs the PR's own code, so its output stays in evidence/checks.json
    on this machine: a fork's test could print what it found there."""
    if f["vantage"] == "checks":
        return ["Output kept local (evidence/checks.json): a check runs the PR's own code."]
    return ["````text", f["result"]["output_tail"].rstrip(), "````"]


def render_incomplete(why):
    return [f"**Incomplete, so never a pass**: {w}" for w in why] + ([""] if why else [])


def render(rows, gpt_present):
    n = {k: len(rows.get(k, [])) for k in ("blocking", "claims", "nits", "audit", "missing", "checks")}
    out = [(f"**pr-review: {n['blocking']} blocking**: {n['claims']} claims, {n['nits']} nits, "
            f"{n['checks']} checks, {n['audit']} audit lines, {n['missing']} missing vantages. Blocking = a check "
            "that fails on the head only, or important and reproduced on a scratch copy of the head; nothing here "
            "was decided by vote."), ""] + render_incomplete(rows.get("incomplete", []))
    if not gpt_present:
        out += ["GPT left no evidence/gpt.json, so only the Claude finder read for correctness.", ""]
    out += ["## Blocking", "", "| id | vantage | where | finding |", "|---|---|---|---|"]
    out += [f"| {f['id']} | {f['vantage']} | {where(f)} | {cell(f['title'])} |" for f in rows["blocking"]]
    for f in rows["blocking"]:
        r = f["result"]
        out += ["", f"**{f['id']}** {cell(f['title'])}: exit {r['exit_code']}", "", "````bash", r["command"], "````",
                ""] + shown_output(f)
    out += ["", "## Claims (important, not reproduced)", "", "| id | vantage | where | finding | why |",
            "|---|---|---|---|---|"]
    out += [f"| {f['id']} | {f['vantage']} | {where(f)} | {cell(f['title'])} | {f['claim_why']}"
            f"{'; **for the person**' if f['for_person'] else ''} |" for f in rows["claims"]]
    out += ["", "## Nits", "", "| id | vantage | where | finding | also raised by |", "|---|---|---|---|---|"]
    out += [f"| {f['id']} | {f['vantage']} | {where(f)} | {cell(f['title'])} | {', '.join(f['also'])} |"
            for f in rows["nits"]]
    out += render_checks(rows.get("checks", []))
    out += ["", "## Audit (audit_new.txt, as it stands)", ""] + [f"- {cell(a)}" for a in rows["audit"]]
    out += ["", "## Missing vantages", ""] + [f"- {m['vantage']}: {m['why']}" for m in rows["missing"]]
    return "\n".join(out) + "\n"


def for_post(run, text):
    """Shorten paths before replacing their login component. Tails may already be scrubbed."""
    for path, label in ((str(run), "RUN"), (str(Path.home()), "~")):
        text = text.replace(path, label)
        masked = scrub(path)
        if "/" in masked:
            text = text.replace(masked, label)
    return scrub(text)


def handoff(run, rows):
    """pr_review.py's post, ready and status read verdict.json, review.md and comments.json: write them from the
    gate, so the pr-review status, the private-word check and the merge gate stay one path."""
    pr = json.loads((run / "pr.json").read_text())
    flat = ([dict(r, blocking=True, kind="blocking") for r in rows["blocking"]]
            + [dict(r, blocking=False, kind="claim") for r in rows["claims"]]
            + [dict(r, blocking=False, kind="nit") for r in rows["nits"]])
    verdict = {"head_sha": pr.get("headRefOid", ""), "rows": flat, "incomplete": rows.get("incomplete", []),
               "blocking": len(rows["blocking"]), "claims": len(rows["claims"]), "nits": len(rows["nits"])}
    comments = [{"path": r["file"], "line": r["line"], "side": "RIGHT", "body": for_post(run, comment(r))} for r in flat
                if r["kind"] != "nit" and r.get("in_diff")]  # only new-side diff lines: GitHub refuses any other
    (run / "verdict.json").write_text(json.dumps(verdict, indent=1))
    (run / "comments.json").write_text(json.dumps(comments, indent=1))


def comment(r):
    """One inline comment: what blocks or is claimed, the fix, and for a blocker the repro that showed it. The finder's
    why stays in evidence/gate.json: its free prose is where a local project name or path slips in, and the privacy
    gate then refuses the whole post."""
    head = "🔴 **Blocks merge: reproduced**" if r["blocking"] else f"🟡 **Claim, not blocking**: {r['claim_why']}"
    out = f"{head} · {r['vantage']}\n\n**{r['title']}**\n\nFix: {r['fix']}"
    if r["blocking"] and r.get("result"):
        out += f"\n\n```bash\n{r['result']['command']}\n```\n\n```text\n{r['result']['output_tail'].strip()[-400:]}\n```"
    return out


def incomplete(run, rows, missing, gpt_present, verified):
    """Why this review cannot pass, whatever it found: no correctness read finished, verify left no record for a
    repro it should have run, repros ran on a folder other than the reviewed head (a local check after a fix, not a
    verdict on the head), no sandbox, or tests past the cap."""
    why = []
    if "correctness" in missing and not gpt_present:
        why.append("no correctness read finished (the Claude finder died and GPT left no evidence/gpt.json)")
    why += verify_gaps(run, rows, verified)
    refused = refused_count(rows)
    if refused or (verified is not None and verified.get("confined") is not True):  # even with nothing to run; a
        # verify.json from before the key existed does not say it was sandboxed
        why.append(f"no sandbox: {refused} check(s) and repro(s) {NO_SANDBOX}")
    dropped = sum(bool(r.get("dropped")) for r in rows["checks"])
    if dropped:
        why.append(f"{dropped} test(s) {OVER_CAP}: split the PR or run them by hand")
    return why


def verify_gaps(run, rows, verified):
    """verify.json missing (verify crashed or never ran), a runnable claim with no record for its command, or records
    from another folder -> the reasons; a missing result is never read as nothing reproduced."""
    if verified is None:
        return ["verify left no evidence/verify.json (it crashed or never ran), so no repro result is known"]
    why = []
    unrun = sum(r["result"] is None and bool(r["repro"]["command"].strip()) for r in rows["claims"])
    if unrun:
        why.append(f"{unrun} repro(s) have no verify record for their command: verify did not finish, or found.json "
                   "changed after it ran")
    off = off_head(run, {r["id"]: r for r in verified["results"]})
    if off:  # a record kept from a run on another folder speaks for that folder, never for the reviewed head
        why.append(f"repros ran on {', '.join(off)}, not on the reviewed head: review the pushed fix instead")
    return why


def off_head(run, results):
    """The folders verify records ran on other than the reviewed head (a record with no folder counts as one)."""
    head = (run / "head").resolve()
    return sorted({r.get("tree") or "an unknown folder" for r in results.values()
                   if not r.get("tree") or Path(r["tree"]).resolve() != head})


def refused_count(rows):
    checks = sum(bool(r.get("refused")) for r in rows["checks"])
    return checks + sum(bool((r.get("result") or {}).get("refused")) for r in rows["claims"])


def mark_in_diff(rows, patch):
    """Each finding row gets in_diff: whether its line is on the new side of the diff, where an inline comment can sit."""
    lines = new_side_lines(patch)
    for r in rows["blocking"] + rows["claims"]:
        if r["vantage"] != "checks":
            r["in_diff"] = (r["file"], r["line"]) in lines


HANDOFF = ("verdict.json", "review.md", "comments.json")  # what pr_review.py post reads


@contextlib.contextmanager
def holding(run, who):
    """One gate or post at a time on RUN (pr_review.py post takes it too): a second exits 2 rather than read or
    rewrite the verdict while the other is mid-way."""
    with open(Path(run) / ".handoff.lock", "a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print(f"{who}: another gate or post holds {run}; run it again when that one ends", file=sys.stderr)
            sys.exit(2)
        yield


def read_json(path, default):
    return json.loads(path.read_text()) if path.exists() else default


def gate(run):
    with holding(run, "gate"):
        return gate_held(run)


def gate_held(run):
    posted = read_json(run / "posted.json", None)
    if posted:  # post, ready and prep read the handoff: it must stay the verdict GitHub shows
        print(f"already posted: {posted.get('url')}; gate leaves that verdict as it is. "
              "A new round is a new prep on the pushed head", file=sys.stderr)
        return 2
    for name in HANDOFF:  # a gate that stops below must leave no earlier verdict for post to publish
        (run / name).unlink(missing_ok=True)
    findings, missing, gpt_present = load_findings(run)
    verified = read_json(run / EVID / "verify.json", None)  # None: verify crashed or never ran
    results = {r["id"]: r for r in (verified or {}).get("results", [])}
    rows = gate_rows(findings, results, audit_lines(run), missing, read_json(run / EVID / "checks.json", []))
    rows["incomplete"] = incomplete(run, rows, missing, gpt_present, verified)
    mark_in_diff(rows, (run / "diff.patch").read_text() if (run / "diff.patch").exists() else "")
    (run / EVID / "gate.json").write_text(json.dumps(rows, indent=1))
    body = for_post(run, render(rows, gpt_present))
    (run / "review.md").write_text(body)
    if (run / "pr.json").exists():
        handoff(run, rows)
    print(f"gate: {len(rows['blocking'])} blocking, {len(rows['claims'])} claims, {len(rows['nits'])} nits"
          + (f", incomplete: {'; '.join(rows['incomplete'])}" if rows["incomplete"] else "") + f" -> {run / 'review.md'}")
    return 1 if rows["blocking"] or rows["incomplete"] else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("route", "gpt", "verify", "gate", "try"):
        p = sub.add_parser(name)
        p.add_argument("run", help="a run folder made by pr_review.py prep")
    sub.choices["try"].add_argument("--repro", required=True, help='a JSON file: {"command": ..., "expect": ...}')
    sub.choices["gpt"].add_argument("--timeout", type=int, default=GPT_TIMEOUT_S, help="seconds")
    sub.choices["verify"].add_argument("--head", help="a folder to run the repros on instead of RUN/head")
    sub.choices["verify"].add_argument("--only-blocking", action="store_true", help="rerun gate.json's blockers")
    a = ap.parse_args()
    run = Path(a.run).resolve()
    if a.cmd == "route":
        sys.exit(route(run))
    if a.cmd == "gpt":
        sys.exit(find_gpt(run, a.timeout))
    if a.cmd == "verify":
        sys.exit(verify(run, a.head, a.only_blocking))
    if a.cmd == "try":
        sys.exit(try_repro(run, a.repro))
    sys.exit(gate(run))


if __name__ == "__main__":
    main()
