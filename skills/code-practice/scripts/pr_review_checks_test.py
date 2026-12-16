#!/usr/bin/env python3
"""pr_review_checks_test.py: pins pr_review_checks.py's router, gate, repro runner and GPT exits on fixed cases. Exit 1 on drift.

Router: PR 83's changed lines route to correctness only; PR 38's tests/privacy.py, a hook path, an added subprocess
call and a secret-shaped line route to safety; 160 added lines in a new file stay correctness only; a changed
signature and a CLI flag ride in correctness's reason as a hint (no finder of their own); a dependency file or a
lockfile routes to safety; every reason names its trigger. Checks: a syntax error on the head only blocks, a
test failing on head and base does not, a new file's failing test blocks, a passing --test flag is run and passes. Gate: important + reproduced blocks; not reproduced, exit 127
or no repro is a claim, a safety one flagged for the person; a record for another repro under a reused id is not
run; nits from two vantages 2 lines apart are one row; a torn found.json exits 1; no correctness read (Claude dead, no
gpt.json) is incomplete, never success; a blocker off the diff gets no inline comment. Checks: a new failing test
beside a source the base has blocks. Safety: a printed key or token is scrubbed; a sandboxed command cannot read the
home folder; without sandbox-exec nothing runs and the review is incomplete, even with nothing selected to run; the sandbox is
deny-default (LaunchServices and Apple events answer nothing, python3, node, git and bash run); a JWT is scrubbed.
Gate: a claim keeps the finder's why (in gate.json; inline comments leave it out); once posted it refuses; a verify crash or a finding without a record is
incomplete. Selector: every argv form of a self-test flag the repo uses is found; a --test behind a subcommand never shadows a
real --self-test, and two flags both run. Round 3: a JWT after Bearer%20 is scrubbed, a sandbox that never started
(exit 71) is no run, the host, login and full names are scrubbed (percent-encoded too), and git and getpwuid
work in the sandbox. Round 4: an option on a subcommand's parser is no self-test; a form-encoded header is scrubbed. Verify (on a temp RUN): `echo BUG` reproduces, a repro's writes never reach RUN/head, a repro past
its timeout did not run, a repro already inside the sandbox skips the nested one, --only-blocking reruns only the blockers, and a fix verified in another folder never passes the head. GPT (a fake `codex`, pr_review_gpt_test.py's): a
good answer keeps its repros, one without exits 5, no login 3, a private repo 6.
"""
import contextlib
import getpass
import io
import json
import os
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).parent
AT = "@"  # a made-up address built in parts, so the repo's own email scan does not flag this file
SCRIPT = HERE / "pr_review_checks.py"
sys.path.insert(0, str(HERE))
import pr_review_checks as ev  # beside this file, as pr_review_gpt_test.py loads its script

# PR 83 (claude-code-learns, public, merged): its diff.patch with the context lines dropped; the router reads only
# headers and changed lines, so this routes as the whole file does
PR83 = r'''
diff --git a/skills/capture-lesson/scripts/inbox-triage.py b/skills/capture-lesson/scripts/inbox-triage.py
--- a/skills/capture-lesson/scripts/inbox-triage.py
+++ b/skills/capture-lesson/scripts/inbox-triage.py
+A mark also covers that line's near-repeats still marked review, so a folded repeat does not come back.
+def key_of(words):
+    """Near-repeats share a key: the first 40 characters, letters and digits only."""
+    return re.sub(r'[^a-z0-9]+', ' ', words.lower()).strip()[:40]
+
+
-        key = re.sub(r'[^a-z0-9]+', ' ', m.group(2).lower()).strip()[:40]
+        key = key_of(m.group(2))
-    """The lines with the one whose id is ident given a new status, and whether it was found."""
+    """The lines with the one whose id is ident given a new status, its near-repeats still marked review with it,
+    and whether the id was found."""
-    out, found = [], False
+    target = next((LINE.match(l) for l in lines if LINE.match(l) and line_id(l) == ident), None)
+    if not target:
+        return lines, False
+    key, out = key_of(target.group(2)), []
-        if m and line_id(line) == ident and not found:
-            line, found = f'- {m.group(1)} · candidate · "{m.group(2)}" → {status}', True
+        if m and (line_id(line) == ident or (m.group(3).strip() == 'review' and key_of(m.group(2)) == key)):
+            line = f'- {m.group(1)} · candidate · "{m.group(2)}" → {status}'
-    return out, found
+    return out, True
-    assert found and marked[2].endswith('→ stays: one task') and marked[1] == lines[1] and marked[4] == lines[4], marked
-    assert not mark(lines, 'nope', 'x')[1] and not pending(marked[:1] + marked[2:], 15) == rows
-    print('self-test ok: repeats fold, newest first, one line marked, other lines untouched')
+    assert found and marked[2].endswith('→ stays: one task') and marked[1].endswith('→ stays: one task'), marked
+    assert marked[3] == lines[3] and marked[4] == lines[4] and not pending(marked, 15), marked
+    assert not mark(lines, 'nope', 'x')[1]
+    print('self-test ok: repeats fold, newest first, a mark covers its repeats, other lines untouched')
'''


def patch(path, *lines, new=False):
    head = f"diff --git a/{path} b/{path}\n" + ("new file mode 100644\n" if new else "")
    return head + f"--- a/{path}\n+++ b/{path}\n@@ -1,1 +1,1 @@\n" + "\n".join(lines) + "\n"


def routed(text, files=()):
    return {r["vantage"]: r["reason"] for r in ev.route_vantages(text, list(files))}


def routes_to(text, vantage, trigger, files=()):
    """The patch routes to vantage, and its reason names the trigger."""
    r = routed(text, files)
    return vantage in r and trigger in r[vantage]


def router_cases():
    pr38 = ["AGENTS.md", "skills/github-practice/SKILL.md", "tests/privacy.py"]
    cases = [
        ("PR 83's changed lines: correctness only", list(routed(PR83)) == ["correctness"]),
        ("PR 38's tests/privacy.py: safety, naming the path",
         routes_to(patch("tests/privacy.py", "+    return x"), "safety", "tests/privacy.py", pr38)),
        ("a hook path: safety", routes_to(patch("scripts/pr-review-hook.py", "+x = 1"), "safety", "pr-review-hook.py")),
        ("an added subprocess.run: safety", routes_to(patch("a.py", "+subprocess.run(['ls'])"), "safety",
                                                      "subprocess.run(['ls'])")),
        ("a secret-shaped line: safety", routes_to(patch("a.py", '+token = "abc123def456"'), "safety",
                                                   'token = "abc123def456"')),
        ("160 added lines in a new code file: correctness only (no simplicity finder)", list(routed(
            patch("b.py", *["+x = 1"] * 160, new=True))) == ["correctness"]),
        ("a dependency file: safety", routes_to(patch("requirements.txt", "+requests==2.0"), "safety",
                                                "a dependency file")),
        ("a lockfile-only update: safety, naming the file", all(routes_to(patch(
            f, '-  "version": "1.0.0",', '+  "version": "1.1.0",'), "safety", f"{f}: a dependency file")
            for f in ("package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock", "uv.lock", "Pipfile.lock"))),
        ("a URL in an HTML meta tag and a new PNG: correctness only", list(routed(
            patch("index.html", '+<meta property="og:image" content="https://x.io/card.png">')
            + patch("share/icon.png", "+Binary", new=True))) == ["correctness"]),
        ("a secret-shaped line in a .json: safety", routes_to(patch("c.json", '+"token": "abc123def456"'), "safety",
                                                             "c.json: a secret-shaped string")),
        ("a changed signature: a callers hint in correctness, no finder of its own",
         routes_to(patch("a.py", "-def f(a):", "+def f(a, b):"), "correctness", "check the callers of a.py")
         and list(routed(patch("a.py", "-def f(a):", "+def f(a, b):"))) == ["correctness"]),
        ("an argparse flag: a callers hint in correctness", routes_to(patch("a.py", '+    ap.add_argument("--x")'),
                                                                     "correctness", 'add_argument("--x")')),
        ("a plain edit: correctness only", list(routed(patch("a.py", "-x = 1", "+x = 2"))) == ["correctness"]),
    ]
    return cases


def finding(id_, vantage="correctness", severity="important", command="echo BUG", expect="BUG", file="a.py", line=3):
    return {"id": id_, "vantage": vantage, "file": file, "line": line, "severity": severity, "title": f"t {id_}",
            "why": "w", "fix": "f", "repro": {"command": command, "expect": expect}}


def record(id_, exit_code=0, ran=True, reproduced=True, command="echo BUG", expect="BUG"):
    return {"id": id_, "command": command, "expect": expect, "exit_code": exit_code, "output_tail": "BUG", "ran": ran,
            "reproduced": reproduced}


@contextlib.contextmanager
def fixed_commands_unconfined():
    """On a machine with no sandbox-exec (the CI runner), this file's own fixed commands run as plain bash so the
    runner and gate stay tested there; the review itself never runs PR code that way (no_sandbox_cases pins it)."""
    if ev.confined():
        yield
        return
    saved = ev.confined, ev.sandbox
    ev.confined, ev.sandbox = (lambda: True), (lambda cmd, folder: ["bash", "-c", cmd])
    try:
        yield
    finally:
        ev.confined, ev.sandbox = saved


@contextlib.contextmanager
def no_sandbox():
    """This process as a machine without sandbox-exec, outside any review sandbox."""
    saved, inside = ev.shutil.which, os.environ.pop(ev.INSIDE, None)
    ev.shutil.which = lambda name: None
    try:
        yield
    finally:
        ev.shutil.which = saved
        if inside is not None:
            os.environ[ev.INSIDE] = inside


def ids(rows):
    return [r["id"] for r in rows]


def gate_cases():
    findings = [finding("c1"), finding("c2"), finding("s1", "safety"), finding("i1", "interface", command=""),
                finding("c9", command="echo OK", expect="BUG"),
                finding("g1", "simplicity", "nit", line=10), finding("i2", "interface", "nit", line=12),
                finding("g2", "simplicity", "nit", line=40), finding("g3", "simplicity", "nit", line=41)]
    results = {"c1": record("c1"), "c2": record("c2", reproduced=False),
               "s1": record("s1", 127, ran=False, reproduced=False), "c9": record("c9")}  # c9's record ran echo BUG
    rows = ev.gate_rows(findings, results, ["a.py:1 focus"], ["interface"])
    claim = {r["id"]: r for r in rows["claims"]}
    nits = {r["id"]: r["also"] for r in rows["nits"]}
    md = ev.render(rows, True)
    return [
        ("important + reproduced blocks", ids(rows["blocking"]) == ["c1"]),
        ("important + not reproduced is a claim", claim["c2"].get("claim_why") == "ran; expect not in its output"
         and not claim["c2"]["for_person"]),
        ("a claim keeps the finder's own why beside the gate's reason", claim["c2"]["why"] == "w"
         and "| t c2 | ran; expect not in its output |" in md),
        ("a safety repro that exits 127 is a claim for the person",
         claim["s1"].get("claim_why") == "could not run: exit 127" and claim["s1"]["for_person"]),
        ("important with no repro is a claim", claim["i1"].get("claim_why") == "no repro"
         and not claim["i1"]["for_person"]),
        ("a record for another repro under the same id is not this finding's run",
         claim["c9"].get("claim_why") == "not run"),
        ("two nits from two vantages 2 lines apart are one row", nits.get("g1") == ["interface"] and "i2" not in nits),
        ("one vantage's own nits never merge", nits.get("g2") == [] and nits.get("g3") == []),
        ("the audit is listed as it stands", rows["audit"] == ["a.py:1 focus"]),
        ("a missing vantage has its fixed reason", rows["missing"] == [{"vantage": "interface",
                                                                         "why": ev.MISSING_DEFAULT}]),
        ("the report shows the blocker's command, exit and output",
         "**c1** t c1: exit 0\n\n````bash\necho BUG\n````\n\n````text\nBUG\n````" in md),
    ]


def make_run(tmp, findings, head_files=None):
    run = Path(tmp, "run")
    (run / "head").mkdir(parents=True)
    (run / "evidence").mkdir()
    for name, text in (head_files or {}).items():
        (run / "head" / name).write_text(text)
    (run / "diff.patch").write_text("")
    (run / "audit_new.txt").write_text("")
    write_found(run, findings)
    return run


def write_found(run, findings, **overrides):
    data = {"findings": findings, "count": len(findings), "line_sum": sum(f["line"] for f in findings),
            "missing": [], **overrides}
    (run / "evidence" / "found.json").write_text(json.dumps(data))


def verified(run, **kw):
    """verify() in this process -> ({id: record}, what it printed)."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        ev.verify(run, **kw)
    results = json.loads((run / "evidence" / "verify.json").read_text())["results"]
    return {r["id"]: r for r in results}, out.getvalue()


def cli(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True, check=False)


def verify_cases():
    with tempfile.TemporaryDirectory() as tmp:
        run = make_run(tmp, [finding("c1"), finding("c2", command="echo hi > touched.txt; echo $HOME",
                                                   expect="NEVER"),
                             finding("c3", command="echo start; sleep 30"), finding("c4", command="no_such_cmd_q")])
        start = time.time()
        got, _ = verified(run, timeout_s=3)
        quick = time.time() - start < 20  # the group was killed at 3 s, not left to finish its 30 s sleep
        cases = [
            ("`echo BUG` with expect BUG reproduces", got["c1"]["reproduced"] and got["c1"]["ran"]),
            ("a repro's writes never reach RUN/head", not (run / "head" / "touched.txt").exists()
             and got["c2"]["ran"]),
            ("HOME is the scratch copy, not this machine's", str(Path.home()) not in got["c2"]["output_tail"]
             and got["c2"]["output_tail"].strip().endswith("/head")),
            ("a repro past its timeout did not run", got["c3"]["ran"] is False and got["c3"]["exit_code"] is None
             and quick),
            ("exit 127 did not run", got["c4"]["exit_code"] == 127 and got["c4"]["ran"] is False),
            ("gate on this RUN exits 1 and blocks c1 only", cli("gate", run).returncode == 1 and ids(json.loads(
                (run / "evidence" / "gate.json").read_text())["blocking"]) == ["c1"]),
        ]
        if shutil.which("sandbox-exec") and not os.environ.get(ev.INSIDE):  # inside a check, the test's RUN sits
            escape = run / "head" / "escaped.txt"                             # in the outer sandbox's own folder
            write_found(run, [finding("c5", command=f"echo x > '{escape}'; echo wrote", expect="wrote")])
            got, _ = verified(run)
            cases.append(("sandboxed: a write by absolute path into RUN is refused", not escape.exists()))
        if shutil.which("sandbox-exec"):
            nested = ev.on_copy(f"python3 -c 'import pr_review_checks as e; print(e.sandbox(\"true\", \"/x\")[0])'",
                                HERE, [], 30)
            cases.append(("inside the sandbox, a repro's own repros skip the nested sandbox-exec (it exits 71)",
                          nested[0] == 0 and nested[1].strip() == "bash"))
    return cases + only_blocking_cases()


def only_blocking_cases():
    """Round 2: the blocker reruns on a fixed head and stops reproducing; the claim keeps its round-1 record."""
    with tempfile.TemporaryDirectory() as tmp:
        bug = finding("c1", command="cat state.txt", expect="BUG")
        claim = finding("c2", command="echo round; date +%N", expect="never")
        run = make_run(tmp, [bug, claim], {"state.txt": "BUG\n"})
        (run / "pr.json").write_text(json.dumps({"headRefOid": "badcafe", "repo": "o/r", "number": 1, "files": []}))
        first, _ = verified(run)
        cli("gate", run)
        fixed = Path(tmp, "fixed")
        fixed.mkdir()
        (fixed / "state.txt").write_text("ok\n")
        second, said = verified(run, head=fixed, only_blocking=True)
        gated = cli("gate", run).returncode
        cleared = not json.loads((run / "evidence" / "gate.json").read_text())["blocking"]
        verified(run, only_blocking=True)  # back on the reviewed head: no blockers left to rerun
        back = cli("gate", run).returncode
        return [("--only-blocking reruns only the blockers", "verify: 1 repro(s)" in said
                 and second["c2"] == first["c2"] and first["c1"]["reproduced"] and not second["c1"]["reproduced"]),
                ("a fix verified in another folder clears the blocker but never passes the reviewed head",
                 gated == 1 and cleared and back == 1 and not passes(run)
                 and str(fixed.resolve()) in " ".join(verdict(run)["incomplete"]))]


def verdict(run):
    return json.loads((run / "verdict.json").read_text())


def passes(run):
    return ev.load(HERE / "pr_review.py").final_status(verdict(run))[0] == "success"


def correctness_read_cases():
    """No success unless a correctness read finished: the Claude finder (found.json, correctness not missing) or GPT."""
    with tempfile.TemporaryDirectory() as tmp:
        run = make_run(tmp, [])
        (run / "pr.json").write_text(json.dumps({"headRefOid": "abc1234", "repo": "o/r", "number": 1, "files": []}))
        write_found(run, [], missing=["correctness"])
        verified(run)
        dead = cli("gate", run).returncode, passes(run)
        (run / "evidence" / "gpt.json").write_text(json.dumps({"findings": [], "count": 0, "line_sum": 0}))
        gpt_read = cli("gate", run).returncode, passes(run)
        (run / "evidence" / "gpt.json").unlink()
        (run / "evidence" / "found.json").unlink()
        absent = cli("gate", run).returncode, passes(run)
        return [("both correctness readers dead: gate exits 1 and the status is not success", dead == (1, False)),
                ("GPT's read alone is a finished correctness read", gpt_read == (0, True)),
                ("no found.json and no gpt.json: not a pass", absent == (1, False))]


def no_sandbox_cases():
    """Without sandbox-exec, outside a review sandbox: nothing runs, every check and repro is recorded as not run, and
    the review is incomplete."""
    with tempfile.TemporaryDirectory() as tmp, no_sandbox():
        marker = Path(tmp, "ran.txt")
        run = make_run(tmp, [finding("c1", command=f"touch '{marker}'; echo BUG")], {"a.py": "x = 1\n"})
        (run / "pr.json").write_text(json.dumps({"headRefOid": "abc1234", "repo": "o/r", "number": 1,
                                                 "files": ["a.py"]}))
        try:
            ev.sandbox("true", Path(tmp))
            refused = False
        except SystemExit as e:
            refused = str(e) == ev.NO_SANDBOX
        with contextlib.redirect_stdout(io.StringIO()):
            checks = ev.run_checks(run)
        got, _ = verified(run)
        code = cli("gate", run).returncode
        return [("no sandbox-exec: sandbox() refuses rather than return plain bash", refused),
                ("no sandbox-exec: checks are recorded as not run", [ev.check_kind(r) for r in checks] == ["unrun"]),
                ("no sandbox-exec: a repro is not run", got["c1"]["refused"] and not marker.exists()),
                ("no sandbox-exec: the gate exits 1 and the verdict is incomplete, not a pass",
                 code == 1 and verdict(run)["incomplete"] and not passes(run))]


def secret_cases():
    """A key or token in a check's or repro's output never reaches review.md, comments.json or the evidence."""
    pem = "OPENSSH " + "PRIVATE KEY-----"  # in two parts, so the repo's own secret scan does not flag this file
    key = f"-----BEGIN {pem}\nAAAAleaked\n-----END {pem}"
    token = "ghp_" + "a1" * 18
    jwt = "ey" + "JhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjMifQ." + "A" * 43  # in parts, as pem above
    spaced = "ew" + "ogICJhbGciOiAiSFMyNTYiCn0.eyJzdWIiOiAiZGVtbyJ9." + "B" * 43  # header '{\n  "alg"...'
    empty = "ey" + "JhbGciOiJIUzI1NiJ9.e30." + "C" * 43  # claims {} encode as e30
    hook = "https://hooks.slack" + ".com/services/T000/B000/" + "x" * 24
    with tempfile.TemporaryDirectory() as tmp:
        run = make_run(tmp, [finding("c1", command=f"printf '%s\\n' '{token}' 'session={jwt}' '{hook}' BUG",
                                     line=1)],
                       {"x_test.py": f"print({key!r}); print('CHECK_MARKER'); raise SystemExit(1)\n"})
        (run / "diff.patch").write_text(patch("a.py", "+x = 1"))
        (run / "pr.json").write_text(json.dumps({"headRefOid": "abc1234", "repo": "o/r", "number": 1,
                                                 "files": ["x_test.py"]}))
        with contextlib.redirect_stdout(io.StringIO()):
            ev.run_checks(run)
            ev.verify(run)
        cli("gate", run)
        posted = (run / "review.md").read_text() + (run / "comments.json").read_text()
        tails = json.loads((run / "evidence" / "checks.json").read_text()) + json.loads(
            (run / "evidence" / "verify.json").read_text())["results"]
        kept = posted + "".join(r["output_tail"] for r in tails)  # the repro's own command stays as written, locally
        return [("a printed private key and a GitHub token are redacted from what is posted and from kept output",
                 "AAAAleaked" not in kept and token not in kept and "[redacted: key or token shape]" in posted),
                ("a JWT and a Slack webhook URL are redacted too", jwt not in kept and hook not in kept
                 and "session=[redacted" in kept),
                ("a JWT whose header JSON starts with whitespace is redacted, in an inline comment too",
                 spaced not in ev.scrub(ev.comment({"blocking": False, "claim_why": "no repro", "vantage": "safety",
                                                    "title": "t", "why": "session=" + spaced, "fix": "f"}))),
                ("a signed JWT with empty claims (e30) is redacted", empty not in ev.scrub("session=" + empty)),
                ("a failing check's output (the PR's own code) stays local: not in review.md",
                 "CHECK_MARKER" not in posted and "Output kept local" in posted
                 and "CHECK_MARKER" in (run / "evidence" / "checks.json").read_text())]


def sandbox_read_case():
    """Under sandbox-exec a check or repro cannot read the user's files (a key in the home folder)."""
    if not shutil.which("sandbox-exec") or os.environ.get(ev.INSIDE):
        return []
    secret_dir = Path(tempfile.mkdtemp(dir=Path.home(), prefix=".pr-review-test-"))
    try:
        (secret_dir / "id_test").write_text("SECRET_IN_HOME\n")
        _, out = ev.on_copy(f"cat '{secret_dir / 'id_test'}'; python3 -c 'print(6*7)'", HERE, [], 30)
        _, prefs = ev.on_copy("defaults read -g AppleLocale && echo PREFS_SERVED", HERE, [], 30)
        return [("sandboxed: a file in the home folder cannot be read, and python3 still runs",
                 "SECRET_IN_HOME" not in out and "42" in out),
                ("sandboxed: preferences are not served through cfprefsd either", "PREFS_SERVED" not in prefs)]
    finally:
        shutil.rmtree(secret_dir)


def contract_case():
    """route writes the repro contract where pr-review.js tells its finders to read it."""
    with tempfile.TemporaryDirectory() as tmp:
        run = make_run(tmp, [])
        (run / "pr.json").write_text(json.dumps({"files": [], "repo": "o/r", "number": 1}))
        p = cli("route", run)
        path = run / "evidence" / ev.CONTRACT_FILE
        js = (HERE / "pr-review.js").read_text()
        return [("route writes evidence/contract.md, the file pr-review.js names", p.returncode == 0
                 and path.read_text() == ev.REPRO_CONTRACT + "\n" and f"/evidence/{ev.CONTRACT_FILE}" in js)]


def torn_case():
    """A torn found.json exits 2 (not the 1 that means blockers) and leaves no earlier verdict for post to publish."""
    with tempfile.TemporaryDirectory() as tmp:
        run = make_run(tmp, [])
        (run / "pr.json").write_text(json.dumps({"headRefOid": "abc1234", "repo": "o/r", "number": 1, "files": []}))
        verified(run)
        first = cli("gate", run).returncode
        write_found(run, [finding("c1")], count=2)
        p = cli("gate", run)
        return [("a torn found.json exits 2", p.returncode == 2 and "torn" in p.stderr),
                ("a torn retry after a passing gate leaves no verdict, review or comments to post", first == 0
                 and not any((run / name).exists() for name in ev.HANDOFF))]


def gpt_run(answer, pr=None, **env):
    """`pr_review_checks.py gpt` on a fresh RUN with pr_review_gpt_test.py's fake codex -> (exit, gpt.json or None)."""
    fake_src = ev.load(HERE / "pr_review_gpt_test.py").FAKE
    with tempfile.TemporaryDirectory() as tmp:
        run, bin_ = make_run(tmp, []), Path(tmp, "bin")
        bin_.mkdir()
        (run / "pr.json").write_text(json.dumps(pr or {"isPrivate": False}))
        fake = bin_ / "codex"
        fake.write_text(fake_src)
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        full = dict(os.environ, PATH=f"{bin_}{os.pathsep}{os.environ['PATH']}", CLAUDE_CONFIG_DIR=str(Path(tmp, "c")),
                    FAKE_ANSWER=json.dumps(answer), **env)
        p = subprocess.run([sys.executable, str(SCRIPT), "gpt", str(run)], capture_output=True, text=True, env=full,
                           check=False)
        out = run / "evidence" / "gpt.json"
        return p.returncode, json.loads(out.read_text()) if out.exists() else None


def gpt_cases():
    good = {k: v for k, v in finding("z").items() if k not in ("id", "vantage")}
    bare = {k: v for k, v in good.items() if k != "repro"}
    code, out = gpt_run({"verdict": "v", "findings": [good] * 7})
    return [
        ("GPT: a good answer keeps 5 findings with their repros, ids x1…", code == 0 and out["count"] == 5
         and out["findings"][0]["id"] == "x1" and out["findings"][0]["repro"] == good["repro"]
         and out["findings"][0]["vantage"] == "correctness"),
        ("GPT: a finding without a repro exits 5", gpt_run({"verdict": "v", "findings": [bare]}) == (5, None)),
        ("GPT: no login exits 3", gpt_run({"verdict": "v", "findings": []}, FAKE_LOGIN="Not logged in") == (3, None)),
        ("GPT: a private repo exits 6", gpt_run({"verdict": "v", "findings": []}, {"isPrivate": True}) == (6, None)),
        ("GPT's prompt asks for at most 5, with the repro contract", "at most 5," in ev.EVIDENCE_PROMPT
         and ev.EVIDENCE_PROMPT.endswith(ev.REPRO_CONTRACT)),
    ]


def new_test_case(row):
    return ("a new failing test beside a source the base has blocks (base presence by the test's own path)",
            ev.check_kind(row) == "blocking" and not row["base_present"])


def cap_and_flag_cases():
    """Tests past MAX_TESTS are rows marked not run and make the review incomplete; a --test flag read from sys.argv
    is found like an argparse one."""
    head_files = {"a.py": "x = 1\n", "a_test.py": "pass\n", "h.py": 'import sys\nif sys.argv[1:] == ["--test"]:\n    pass\n'}
    with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
        run = make_run(tmp, [], head_files)
        (run / "pr.json").write_text(json.dumps({"files": ["a.py", "h.py"], "repo": "o/r", "number": 1}))
        saved, ev.MAX_TESTS = ev.MAX_TESTS, 1
        try:
            rows = ev.run_checks(run)
        finally:
            ev.MAX_TESTS = saved
        code = cli("gate", run).returncode
        why = json.loads((run / "evidence" / "gate.json").read_text())["incomplete"]
    unrun = [r["command"] for r in rows if ev.check_kind(r) == "unrun"]
    comment = 'x = 1  # a hook reads sys.argv[1:] == ["--test"]\n'
    return [("a --test flag read from sys.argv is a check", "python3 'h.py' --test" in [r["command"] for r in rows]),
            ("a comment naming a --test flag is not one", ev.self_test_flags(comment) == []
             and ev.self_test_flags((HERE / "pr_review_checks.py").read_text()) == []),
            ("tests past the cap are rows marked not run, never silently dropped", unrun == ["python3 'h.py' --test"]),
            ("a dropped test makes the review incomplete", code == 1 and any("test(s) not run: past the" in w for w in why))]


def try_cases():
    """`try` runs a finder's repro the way verify does and says whether it reproduced."""
    with tempfile.TemporaryDirectory() as tmp:
        run = make_run(tmp, [], {"state.txt": "BUG\n"})
        good, bad = Path(tmp, "good.json"), Path(tmp, "bad.json")
        good.write_text(json.dumps({"command": "cat state.txt", "expect": "BUG"}))
        bad.write_text(json.dumps({"command": "cat state.txt", "expect": "FIXED"}))
        yes, no = cli("try", run, "--repro", good), cli("try", run, "--repro", bad)
        return [("try: a repro that shows the bug exits 0 and says so", yes.returncode == 0
                 and "reproduced True" in yes.stdout),
                ("try: one that does not exits 1", no.returncode == 1 and "reproduced False" in no.stdout)]


def check_cases():
    """route's cheap checks on a temp RUN with head/ and base/, then the gate over them."""
    head_files = {"a.py": "def f(:\n", "b.py": "x = 1\n", "b_test.py": "raise SystemExit('b broken')\n",
                  "c.py": "import argparse\nap = argparse.ArgumentParser()\nap.add_argument('--test', action='store_true')\n",
                  "d.py": "y = 2\n", "d_test.py": "assert False, 'd broken'\n",
                  "e.py": "z = 3\n", "e_test.py": "assert False, 'e broken'\n"}
    base_files = {"a.py": "def f():\n    pass\n", "b.py": "x = 1\n", "b_test.py": "raise SystemExit('b broken')\n",
                  "c.py": head_files["c.py"], "e.py": "z = 2\n"}
    with tempfile.TemporaryDirectory() as tmp:
        run = make_run(tmp, [], head_files)
        (run / "base").mkdir()
        for name, text in base_files.items():
            (run / "base" / name).write_text(text)
        (run / "pr.json").write_text(json.dumps({"files": ["a.py", "b.py", "c.py", "d.py", "e.py", "e_test.py"],
                                                 "repo": "o/r", "number": 1}))
        with contextlib.redirect_stdout(io.StringIO()):
            rows = {r["command"]: r for r in ev.run_checks(run)}
        kind = {c: ev.check_kind(r) for c, r in rows.items()}
        gate = cli("gate", run)
        g = json.loads((run / "evidence" / "gate.json").read_text())
        md = (run / "review.md").read_text()
        return [
            ("checks: syntax first, then each file's own test and --test flag", list(rows) == [
                "python3 -m py_compile 'a.py'", "python3 -m py_compile 'b.py'", "python3 -m py_compile 'c.py'",
                "python3 -m py_compile 'd.py'", "python3 -m py_compile 'e.py'", "python3 -m py_compile 'e_test.py'",
                "python3 'b_test.py'", "python3 'c.py' --test", "python3 'd_test.py'", "python3 'e_test.py'"]),
            ("a syntax error on the head only blocks", kind["python3 -m py_compile 'a.py'"] == "blocking"),
            ("a test failing on head and base does not block", kind["python3 'b_test.py'"] == "both"),
            ("a passing --test flag passes", kind["python3 'c.py' --test"] == "pass"),
            ("a new file's failing test blocks (no base to compare)", kind["python3 'd_test.py'"] == "blocking"
             and not rows["python3 'd_test.py'"]["base_present"]),
            new_test_case(rows["python3 'e_test.py'"]),
            ("the gate blocks on failing checks and lists all of them", gate.returncode == 1
             and sorted(r["vantage"] for r in g["blocking"]) == ["checks"] * 3 and len(g["checks"]) == 10
             and "## Checks (run before any agent)" in md and "fails on both, not blocking" in md),
        ]


def diff_cases(run, comments):
    """Inline comments sit only on the diff's new side; the rest are marked in review.md."""
    return [("a blocker off the diff's new side stays in review.md, marked, and gets no inline comment",
             "`b.py:40` (outside the diff)" in (run / "review.md").read_text()
             and all(c["path"] == "a.py" for c in comments)),
            ("new_side_lines: '+' and context lines from the hunk start, never removed lines",
             ev.new_side_lines((run / "diff.patch").read_text()) == {("a.py", n) for n in range(3, 11)})]


def handoff_case():
    """gate on a RUN with pr.json writes the files pr_review.py post and ready read, and pr_review reads its counts."""
    with tempfile.TemporaryDirectory() as tmp:
        run = make_run(tmp, [finding("c1", line=4), finding("c2", command="echo ok", line=9),
                             finding("c3", "correctness", "nit", line=20), finding("c4", file="b.py", line=40)])
        (run / "diff.patch").write_text("diff --git a/a.py b/a.py\n--- a/a.py\n+++ b/a.py\n@@ -3,3 +3,8 @@\n"
                                        + " x\n+y\n" * 4 + "-gone\n")
        (run / "pr.json").write_text(json.dumps({"headRefOid": "abc1234", "repo": "o/r", "number": 1, "files": []}))
        with contextlib.redirect_stdout(io.StringIO()):
            ev.verify(run)
        cli("gate", run)
        t = json.loads((run / "verdict.json").read_text())
        comments = json.loads((run / "comments.json").read_text())
        pr_review = ev.load(HERE / "pr_review.py")
        return [("gate hands pr_review.py a verdict: head, rows with blocking flags, counts", t["head_sha"] == "abc1234"
                 and [(r["id"], r["blocking"]) for r in t["rows"]] == [("c1", True), ("c4", True), ("c2", False),
                                                                      ("c3", False)]
                 and (t["blocking"], t["claims"], t["nits"]) == (2, 1, 1)),
                ("review.md is the report; inline comments for the blocker and the claim, not the nit",
                 (run / "review.md").read_text().startswith("**pr-review: 2 blocking**")
                 and [c["line"] for c in comments] == [4, 9] and "echo BUG" in comments[0]["body"]),
                *diff_cases(run, comments),
                ("pr_review.final_status reads it: failure, 2 blocking · 1 claims · 1 nits",
                 pr_review.final_status(t) == ("failure", "2 blocking · 1 claims · 1 nits")),
                ("prep's next step is pr_review_checks.py route", "pr_review_checks.py' route" in
                 pr_review.next_steps(run, "o/r", 1) or "pr_review_checks.py route" in pr_review.next_steps(run, "o/r", 1))]


def posted_case():
    """Once posted, gate refuses: the verdict, review and comments post and ready read stay the ones GitHub shows."""
    with tempfile.TemporaryDirectory() as tmp:
        run = make_run(tmp, [])
        (run / "pr.json").write_text(json.dumps({"headRefOid": "abc", "repo": "o/r", "number": 7, "files": []}))
        (run / "posted.json").write_text(json.dumps({"url": "https://x/review/1", "id": 1, "head_sha": "abc"}))
        kept = {"verdict.json": json.dumps({"head_sha": "abc", "rows": [], "blocking": 1, "claims": 0, "nits": 0,
                                            "incomplete": []}), "review.md": "posted\n", "comments.json": "[]"}
        for name, text in kept.items():
            (run / name).write_text(text)
        verified(run)
        p = cli("gate", run)
        return [("gate after post exits 2 and names the posted review", p.returncode == 2
                 and "https://x/review/1" in p.stderr),
                ("gate after post leaves the posted verdict, review and comments as they were",
                 all((run / n).read_text() == t for n, t in kept.items()))]


def verify_crash_cases():
    """A verify that crashes, or leaves a runnable finding without a record, makes the review incomplete: the gate
    never reads a missing result as nothing reproduced."""
    def flaky(cmd, *args):
        if cmd == "echo BUG":
            return 0, "BUG"
        raise OSError("copy failed")
    with tempfile.TemporaryDirectory() as tmp:
        run = make_run(tmp, [finding("c1"), finding("c2", command="echo ok")])
        (run / "pr.json").write_text(json.dumps({"headRefOid": "abc1234", "repo": "o/r", "number": 1, "files": []}))
        saved, ev.on_copy = ev.on_copy, flaky
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                ev.verify(run)
            crashed = False
        except OSError:
            crashed = True
        finally:
            ev.on_copy = saved
        crash = cli("gate", run).returncode, passes(run), " ".join(verdict(run)["incomplete"])
        verified(run)  # a whole run, then one finding added after it: its repro has no record
        write_found(run, [finding("c2", command="echo ok"), finding("c3", command="echo later")])
        late = cli("gate", run).returncode, passes(run), " ".join(verdict(run)["incomplete"])
    return [("a verify crash leaves no verify.json, and the gate calls the review incomplete, not a pass",
             crashed and crash[:2] == (1, False) and "verify.json" in crash[2]),
            ("a runnable finding with no verify record makes the review incomplete",
             late[:2] == (1, False) and "1 repro(s)" in late[2])]


def legacy_verify_case():
    """A verify.json that does not say it ran sandboxed (one written before the key existed) is not a sandboxed run."""
    rows = ev.gate_rows([], {}, [], [])
    legacy = {"head": "head", "results": []}
    return [("a verify.json with no confined key makes the review incomplete",
             any("no sandbox" in w for w in ev.incomplete(Path("."), rows, [], True, legacy)))]


def legacy_only_blocking_case():
    """--only-blocking keeps the earlier records, so it cannot vouch for a sandbox the earlier run never recorded."""
    with tempfile.TemporaryDirectory() as tmp:
        run = make_run(tmp, [finding("c1", command="echo ok")])
        (run / "pr.json").write_text(json.dumps({"headRefOid": "abc1234", "repo": "o/r", "number": 1, "files": []}))
        (run / "evidence" / "verify.json").write_text(json.dumps({"head": str((run / "head").resolve()), "results": [
            dict(record("c1", command="echo ok", reproduced=False), tree=str((run / "head").resolve()))]}))
        (run / "evidence" / "gate.json").write_text(json.dumps({"blocking": []}))
        verified(run, only_blocking=True)
        code = cli("gate", run).returncode
        return [("--only-blocking over a verify.json with no confined key stays incomplete", code == 1
                 and any("no sandbox" in w for w in verdict(run)["incomplete"]))]


def lock_case():
    """A gate while a post holds the run folder (or the reverse) exits 2 and rewrites nothing."""
    with tempfile.TemporaryDirectory() as tmp:
        run = make_run(tmp, [])
        (run / "pr.json").write_text(json.dumps({"headRefOid": "abc1234", "repo": "o/r", "number": 1, "files": []}))
        verified(run)
        with ev.holding(run, "post"):
            p = cli("gate", run)
        wrote = (run / "verdict.json").exists()
        after = cli("gate", run).returncode
        return [("a gate while a post holds the run exits 2 and writes no verdict", p.returncode == 2
                 and "holds" in p.stderr and not wrote),
                ("the lock ends with its holder: the next gate runs", after == 0)]


def no_sandbox_nothing_to_run_case():
    """No sandbox makes the review incomplete even when the diff selects no check and the finders found nothing."""
    with tempfile.TemporaryDirectory() as tmp, no_sandbox():
        run = make_run(tmp, [], {"checks.yml": "on: push\n"})
        (run / "pr.json").write_text(json.dumps({"headRefOid": "abc1234", "repo": "o/r", "number": 1,
                                                 "files": [".github/workflows/checks.yml"]}))
        with contextlib.redirect_stdout(io.StringIO()):
            rows = ev.run_checks(run)
        verified(run)
        code = cli("gate", run).returncode
        return [("no sandbox, no check selected, no finding: incomplete, never a pass",
                 rows == [] and code == 1 and not passes(run) and bool(verdict(run)["incomplete"]))]


SELF_TEST_FORMS = {  # each form a script in this repo reads its flag with -> the flag the selector must find
    "if sys.argv[1:2] == ['--test']:\n    pass": "--test", "if '--test' in sys.argv[1:]:\n    pass": "--test",
    "if '--test' in argv:\n    pass": "--test", 'if "--self-test" in sys.argv:\n    pass': "--self-test",
    'if sys.argv[1] == "--test":\n    pass': "--test", "ap.add_argument('--self-test', action='store_true')": "--self-test",
}
# a docstring that names an old flag in argv's words, above the flag the code reads (round 1's x3)
# a --test option read behind a subcommand, above the real self-test (round 3's x2)
SUBCOMMAND = ('import sys\nif "--test" in sys.argv[2:]:\n    pass\nif sys.argv[1:] == ["--self-test"]:\n'
              '    raise SystemExit(1)\n')
# options on a subcommand's parser, named and chained, beside the real top-level self-test (round 4's c1, x4)
SUBPARSER = ("import argparse\nap = argparse.ArgumentParser()\nap.add_argument('--self-test', action='store_true')\n"
             "sub = ap.add_subparsers()\nrun = sub.add_parser('run')\nrun.add_argument('--test', action='store_true')\n"
             "sub.add_parser('build').add_argument('--selftest', action='store_true')\n")
TWO_FLAGS = "import sys\nap.add_argument('--test', action='store_true')\nif sys.argv[1] == '--self-test':\n    pass\n"
SHADOWED = '"""We no longer check "--test" in sys.argv."""\nimport sys\nif sys.argv[1:] == ["--self-test"]:\n    pass\n'


def helper_cases():
    outer = "run = p.add_subparsers().add_parser('run')\n"
    helper = "def configure():\n    run.add_argument('--test', action='store_true')\n"
    settings = ("argparse.OPTIONAL", "OPTIONAL", "argparse.ZERO_OR_MORE", "ZERO_OR_MORE")
    with patched_machine("demo_user", "demo-host.local", "Demo Person"):
        run = Path("demo_user/PrivateClient/.claude/pr-review/one")
        result = dict(command="test", output_tail=ev.tail("cache_demo_user_123.log"))
        body = ev.for_post(run, ev.comment(dict(finding("x1"), blocking=True, result=result,
                                              fix=str(run / "head/cli.py"))))
        masked = ev.for_post(run, ev.tail(str(run / "base/cli.py")))
    return [("filename and run redacted", "demo_user" not in body and "RUN/head/cli.py" in body
             and "PrivateClient" not in body and masked == "RUN/base/cli.py"),
            ("helper uses outer parser", not ev.self_test_flags(outer + helper)),
            ("helper parameter shadows outer parser", ev.self_test_flags(
                outer + helper.replace("configure()", "configure(run)")) == ["--test"]),
            ("optional argparse constants", all(ev.self_test_flags(
                f"p.add_argument('--self-test', nargs={setting})") == ["--self-test"] for setting in settings))]


def selector_cases():
    group = ("run = sub.add_parser('run')\nopts = run.add_argument_group('more')\n"
             "opts.add_mutually_exclusive_group().add_argument('--test', action='store_true')\n")
    deep = "x = " + "+".join(["1"] * 600) + "\nif '--test' in sys.argv: pass"
    compile(deep, "cli.py", "exec")
    forms = ("argparse.BooleanOptionalAction", "BooleanOptionalAction")
    from types import SimpleNamespace
    from unittest.mock import patch
    other = SimpleNamespace(pw_uid=502, pw_name="example_login", pw_gecos="Example Person")
    with patch.object(ev.pwd, "getpwall", return_value=[other]), patched_machine("demo_user", "demo-host.local", "Demo Person"):
        redacted = ev.scrub("example_login Example%20Person Example+Person")
        result = dict(command="pytest", output_tail=ev.tail("FAILED /tmp/pytest-of-demo_user/test"))
        body = ev.scrub(ev.comment(dict(finding("x1"), blocking=True, result=result)))
    return [("pytest path redacted in comments", "demo_user" not in body),
            ("other accounts are redacted", redacted == " ".join(["[this machine]"] * 3)),
            ("annotated subparser attribute", not ev.self_test_flags(
                "self.run: Parser = sub.add_parser('run')\nself.run.add_argument('--test', action='store_true')")),
            ("deep expressions do not hide checks", ev.self_test_flags(deep) == ["--test"]),
            ("subcommand group options are excluded", not ev.self_test_flags(group)),
            ("BooleanOptionalAction flags are runnable", all(ev.self_test_flags(
                f"p.add_argument('--self-test', action={action})") == ["--self-test"] for action in forms))]


def regression_cases():
    from urllib.parse import quote, quote_plus
    shared = ("def helper(sub):\n    p = sub.add_parser('run')\n"
              "p = argparse.ArgumentParser()\np.add_argument('--self-test', action='store_true')\n")
    options = "p.add_argument('--test', type=str)\n"
    imported = "from sys import argv\nif '--test' in argv[2:]: pass\nif argv[1:] == ['--self-test']: pass"
    with patched_machine("alias_user", "testhost", "Demo Person"):
        clean = ev.scrub(" ".join(["alias_user", "actual_login", quote("Demo Person"), quote_plus("Demo Person")]))
    diagnostic = "sandbox-exec: sandbox_apply: Operation not permitted\n"
    nested = ev.command_result(71, ev.STARTED + diagnostic)
    failed = ev.command_result(65, "sandbox-exec: invalid profile")
    rows = ev.check_rows([("a.py", "check")], [(0, ""), failed], [True])
    return [("helper parser stays local", ev.self_test_flags(shared) == ["--self-test"]),
            ("parser reassignment", ev.self_test_flags("p = sub.add_parser('x')\n" + shared) == ["--self-test"]),
            ("value-taking test option", ev.self_test_flags(shared + options) == ["--self-test"]),
            ("imported argv slice", ev.self_test_flags(imported) == ["--self-test"]),
            ("login and encoded names", clean.split("[this machine]") == ["", " ", " ", " ", ""]),
            ("nested diagnostic is command output", nested == (71, diagnostic)
             and not isinstance(nested[1], ev.LaunchFailure)),
            ("base launch failed with exit 65", rows[0].get("refused"))]


def round3_cases():
    """Round 3's four blockers on PR 85, and the inline comment that carried a hostname."""
    with tempfile.TemporaryDirectory() as tmp:
        sub = picked(tmp, "cli.py", SUBCOMMAND.encode())
        two = picked(tmp, "two.py", TWO_FLAGS.encode())
        subparser = picked(tmp, "sp.py", SUBPARSER.encode())
    return [("a --test read behind a subcommand never shadows a real --self-test", sub == ["python3 'cli.py' --self-test"]),
            ("a script that reads two self-test flags gets both run", two == ["python3 'two.py' --test",
                                                                             "python3 'two.py' --self-test"]),
            ("an option on a subcommand's parser, named or chained, is never run alone as a self-test",
             subparser == ["python3 'sp.py' --self-test"]),
            *encoded_secret_cases(), *launch_failed_cases(), *machine_name_cases(), *identity_case()]


def encoded_secret_cases():
    from urllib.parse import quote
    jwt = "ey" + "JhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjMifQ." + "A" * 43  # in parts, as secret_cases does
    from urllib.parse import urlencode
    token, opaque = "ghp_" + "b2" * 18, "opaque" + "Z" * 30
    return [("a JWT right after Bearer%20 (a URL-encoded header) is redacted",
             jwt not in ev.scrub(quote("Authorization: Bearer " + jwt))),
            ("a GitHub token after %20 and an opaque token in an encoded Authorization header are redacted",
             token not in ev.scrub("?h=Bearer%20" + token) and opaque not in ev.scrub(
                 "Authorization%3A%20Bearer%20" + opaque)),
            ("an Authorization header form-encoded (+) or with an encoded tab (%09) is redacted",
             opaque not in ev.scrub(urlencode({"h": "Authorization: Bearer " + opaque}))
             and opaque not in ev.scrub(quote("Authorization:\tBearer " + opaque)))]


def launch_failed_cases():
    """sandbox-exec failing to start (exit 71, before bash runs) is no run: verify and the checks both say refused."""
    def refuse(*args):
        return ev.command_result(71, "sandbox-exec: sandbox_apply: Operation not permitted\n")
    with tempfile.TemporaryDirectory() as tmp:
        run = make_run(tmp, [finding("c1")], {"a.py": "x = 1\n"})
        (run / "pr.json").write_text(json.dumps({"headRefOid": "abc1234", "repo": "o/r", "number": 1,
                                                 "files": ["a.py"]}))
        saved, ev.on_copy = ev.on_copy, refuse
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                rows = ev.run_checks(run)
                ev.verify(run)
        finally:
            ev.on_copy = saved
        code, why = cli("gate", run).returncode, " ".join(verdict(run)["incomplete"])
        verified = json.loads((run / "evidence" / "verify.json").read_text())
        record, passed = verified["results"][0], passes(run)
    return [("a repro whose sandbox never started did not run, and the review is incomplete, never a pass",
             not verified["confined"] and not record["ran"] and record.get("refused") and code == 1 and not passed and "no sandbox" in why),
            ("a check whose sandbox never started is refused, not a failing check",
             rows and all(r.get("refused") and ev.check_kind(r) == "unrun" for r in rows))]


def machine_name_cases():
    """This Mac's host, login and full names never leave in a repro's output, and the finder's free-prose why stays local."""
    from urllib.parse import quote
    host, login = socket.gethostname(), getpass.getuser()
    said = ev.scrub(f"fatal: unable to auto-detect email address (got '{login}@{host}')\nuser {login}\n")
    body = ev.comment({"blocking": False, "claim_why": "no repro", "vantage": "correctness", "title": "t",
                       "why": "WHY_PROSE", "fix": "f"})
    with patched_machine("demo_user", "demo-host.local", "Demo Person,Room 1"):
        encoded = ev.scrub(quote(f"user=demo_user{AT}demo-host.local"))
        author = ev.scrub(f"Author: Demo Person <demo_user{AT}demo-host.local>")
    return [("a repro's output keeps neither this machine's hostname nor its login name",
             host.split(".")[0].lower() not in said.lower() and login not in said and "[this machine]" in said),
            ("percent-encoded, the login and host are still redacted", "demo" not in encoded),
            ("the account's full name (git's fallback author) is redacted", "Demo Person" not in author
             and "Room 1" not in author),
            ("an inline comment carries the title and fix, not the finder's why", "WHY_PROSE" not in body
             and "Fix: f" in body)]


@contextlib.contextmanager
def patched_machine(login, host, gecos):
    """machine_names() rebuilt for a made-up login, host and passwd full name, restored after."""
    import pwd
    saved = ev.getpass.getuser, ev.socket.gethostname, ev.pwd.getpwuid, ev.MACHINE_NAMES
    entry = pwd.getpwuid(os.getuid())
    ev.getpass.getuser, ev.socket.gethostname = (lambda: login), (lambda: host)
    ev.pwd.getpwuid = lambda uid: pwd.struct_passwd(("actual_login", *entry[1:4], gecos, *entry[5:]))
    ev.MACHINE_NAMES = ev.machine_names()
    try:
        yield
    finally:
        ev.getpass.getuser, ev.socket.gethostname, ev.pwd.getpwuid, ev.MACHINE_NAMES = saved


def identity_case():
    """The deny-default sandbox still answers the directory service: getpwuid works and git finds an identity."""
    if not shutil.which("sandbox-exec") or os.environ.get(ev.INSIDE):
        return []
    _, out = ev.on_copy("git init -q t && git -C t commit -q --allow-empty -m m && echo COMMITTED; "
                        "python3 -c 'import getpass; print(\"user=\" + getpass.getuser())'", HERE, [], 30)
    return [("sandboxed: a git commit with no configured identity and getpass.getuser() both work",
             "COMMITTED" in out and f"user={getpass.getuser()}" in out)]


def picked(tmp, name, data):
    """One file's bytes at the head -> the commands own_tests picks for it (None if it raised)."""
    Path(tmp, name).write_bytes(data)
    try:
        return [c for _, c in ev.own_tests(name, Path(tmp))]
    except ValueError:
        return None


def self_test_form_cases():
    flag_src = b"import sys\nif '--test' in sys.argv:\n    pass\n"
    with tempfile.TemporaryDirectory() as tmp:
        shadowed = picked(tmp, "demo.py", SHADOWED.encode())
        bom = picked(tmp, "bom.py", b"\xef\xbb\xbf" + flag_src)
        nul = picked(tmp, "nul.py", b"x = 1\0\n")
    return [("every flag form the repo's self-tests use is found", all(
                ev.self_test_flags(src) == [flag] for src, flag in SELF_TEST_FORMS.items())),
            ("a flag string that never meets argv, or one in a comment, is not a self-test",
             ev.self_test_flags('usage = "--test"\n# if "--test" in argv\n') == []),
            ("a docstring naming an old flag never shadows the flag the code reads: own_tests runs --self-test",
             shadowed == ["python3 'demo.py' --self-test"]),
            ("a file that opens with a UTF-8 byte-order mark keeps its self-test", bom == ["python3 'bom.py' --test"]),
            ("a NUL byte in a changed .py neither crashes the selector nor picks a test", nul == []),
            ("add_argument called through a bare name is still a self-test flag", ev.self_test_flags(
                "add_argument = ap.add_argument\nadd_argument('--self-test', action='store_true')\n") == ["--self-test"])]


def sandbox_wall_case():
    """The sandbox is deny-default: LaunchServices and Apple events (which open apps outside it) answer nothing,
    while python3, node, git and bash still run. The probe is shown able to fail by running it outside first."""
    if not shutil.which("sandbox-exec") or os.environ.get(ev.INSIDE) or not shutil.which("lsappinfo"):
        return []
    probe = "lsappinfo info -only bundleid Finder"
    outside = subprocess.run(probe.split(), capture_output=True, text=True, check=False).stdout
    node = "node -e 'console.log(\"node\" + 6*7)'" if shutil.which("node") else "echo node42"
    _, out = ev.on_copy(f"{probe}; osascript -e 'tell application \"Finder\" to get version' && echo AE_SENT; "
                        f"python3 -c 'print(\"py\" + str(6*7))'; {node}; git --version; bash -c 'echo bash42'; "
                        "python3 -c 'from concurrent.futures import ProcessPoolExecutor as P; "
                        "print(\"pool\", *P(2).map(abs, [-42]))'",
                        HERE, [], 30)
    return [("sandboxed: LaunchServices and Apple events answer nothing (outside, the same probe does)",
             "com.apple.finder" in outside and "com.apple.finder" not in out and "AE_SENT" not in out),
            ("sandboxed: python3, node, git, bash and a process pool (POSIX semaphores) still run",
             all(w in out for w in ("py42", "node42", "git version", "bash42", "pool 42")))]


def main():
    with fixed_commands_unconfined():
        results = (router_cases() + gate_cases() + verify_cases() + torn_case() + contract_case() + gpt_cases()
                   + check_cases() + handoff_case() + correctness_read_cases() + secret_cases() + sandbox_read_case()
                   + cap_and_flag_cases() + posted_case() + verify_crash_cases() + self_test_form_cases()
                   + sandbox_wall_case() + legacy_verify_case() + lock_case()
                   + legacy_only_blocking_case() + round3_cases() + regression_cases() + selector_cases() + helper_cases())
    results += try_cases() if ev.confined() else []  # try runs in a subprocess, which a test cannot unconfine
    results += no_sandbox_cases() + no_sandbox_nothing_to_run_case()
    for name, ok in results:
        print(("ok   " if ok else "FAIL ") + name)
    print(f"pr_review_checks.py: {sum(ok for _, ok in results)} of {len(results)} cases hold")
    sys.exit(0 if all(ok for _, ok in results) else 1)


if __name__ == "__main__":
    main()
