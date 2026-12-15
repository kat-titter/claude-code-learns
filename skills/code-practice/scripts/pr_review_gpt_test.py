#!/usr/bin/env python3
"""pr_review_gpt_test.py: pins GPT's read (`pr_review_checks.py gpt`, through pr_review_gpt.py) on a fake `codex`
first on PATH. Exit 1 on any drift.

Cases: a good answer is written with the diff's paths and its count and line_sum; more than five findings keep five;
an answer that is not the schema exits 5 and writes nothing; a failing CLI exits 2; no login exits 3; a repo that
pr.json calls private, or a folder with no pr.json, exits 6 before the CLI is called, unless the config folder holds
the owner's <config>/pr-review/gpt-private-ok file, and then it is sent.
"""
import json
import os
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
SCRIPT = HERE / "pr_review_checks.py"
FAKE = """#!/usr/bin/env python3
import os, sys
a = sys.argv[1:]
if a[:2] == ["login", "status"]:
    print(os.environ.get("FAKE_LOGIN", "Logged in using ChatGPT")); sys.exit(0)
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "called"), "w").close()
if "-o" in a and os.environ.get("FAKE_ANSWER") is not None:
    open(a[a.index("-o") + 1], "w").write(os.environ["FAKE_ANSWER"])
sys.exit(int(os.environ.get("FAKE_EXIT", "0")))
"""


def finding(line=3, file="a.py"):
    return {"file": file, "line": line, "severity": "important", "title": "t", "why": "w", "fix": "f",
            "repro": {"command": "echo BUG", "expect": "BUG"}}


PUBLIC = {"isPrivate": False}


def run_case(answer, pr=PUBLIC, private_ok=False, **env):
    """Run the gpt step on a fresh run folder with the fake CLI -> (exit code, evidence/gpt.json or None, whether the
    CLI was asked to review). `pr` is the folder's pr.json; None leaves it out. The config folder is a fresh one,
    never this machine's, and holds the owner's gpt-private-ok file only when `private_ok`."""
    with tempfile.TemporaryDirectory() as tmp:
        run, bin_, config = Path(tmp, "run"), Path(tmp, "bin"), Path(tmp, "config", "pr-review")
        run.mkdir(), bin_.mkdir(), config.mkdir(parents=True)
        if private_ok:
            (config / "gpt-private-ok").touch()
        env["CLAUDE_CONFIG_DIR"] = str(config.parent)
        (run / "diff.patch").write_text("")
        if pr is not None:
            (run / "pr.json").write_text(json.dumps(pr))
        fake = bin_ / "codex"
        fake.write_text(FAKE)
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        full = dict(os.environ, PATH=f"{bin_}{os.pathsep}{os.environ['PATH']}", **env)
        if answer is not None:
            full["FAKE_ANSWER"] = answer if isinstance(answer, str) else json.dumps(answer)
        p = subprocess.run([sys.executable, str(SCRIPT), "gpt", str(run)], capture_output=True, text=True, env=full,
                           check=False)
        out = run / "evidence" / "gpt.json"
        return p.returncode, json.loads(out.read_text()) if out.exists() else None, (bin_ / "called").exists()


def two(out):
    return out and out["count"] == 2 and out["line_sum"] == 12 and out["findings"][0]["file"] == "a.py"


# (name, the fake CLI's answer, extra environment, wanted exit, check on gpt.json; None = nothing written)
CASES = [
    ("good answer: two findings, line_sum 12, the diff's path", {"verdict": "v", "findings": [finding(3, "head/a.py"),
                                                                                             finding(9)]}, {}, 0, two),
    ("eight findings keep five", {"verdict": "v", "findings": [finding(i + 1) for i in range(8)]}, {}, 0,
     lambda out: out and out["count"] == 5),
    ("zero findings is a pass", {"verdict": "v", "findings": []}, {}, 0, lambda out: out and out["count"] == 0),
    ("an answer that is not JSON", "not json", {}, 5, None),
    ("line 0", {"verdict": "v", "findings": [dict(finding(), line=0)]}, {}, 5, None),
    ("missing keys", {"verdict": "v", "findings": [{"file": "a.py"}]}, {}, 5, None),
    ("the CLI fails", None, {"FAKE_EXIT": "1"}, 2, None),
    ("no login", None, {"FAKE_LOGIN": "Not logged in"}, 3, None),
]


def passes(answer, env, want, check):
    code, out, _ = run_case(answer, **env)
    return code == want and (out is None if check is None else bool(check(out)))


def unsent(pr):
    """A good answer is waiting, yet the script exits 6, writes nothing and never calls the CLI for a review."""
    return run_case({"verdict": "v", "findings": [finding()]}, pr=pr) == (6, None, False)


def main():
    results = [(f"{name}: exit {want}", passes(answer, env, want, check)) for name, answer, env, want, check in CASES]
    results.append(("a private repo: exit 6, no code sent", unsent({"isPrivate": True})))
    results.append(("no pr.json: exit 6, no code sent", unsent(None)))
    results.append(("pr.json without isPrivate: exit 6, no code sent", unsent({"number": 7})))
    code, out, called = run_case({"verdict": "v", "findings": [finding()]}, pr={"isPrivate": True}, private_ok=True)
    results.append(("a private repo the owner allowed: exit 0, sent", (code, bool(out), called) == (0, True, True)))
    for name, ok in results:
        print(("ok   " if ok else "FAIL ") + name)
    sys.exit(0 if all(ok for _, ok in results) else 1)


if __name__ == "__main__":
    main()
