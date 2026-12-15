#!/usr/bin/env python3
"""pr_review.py: the GitHub side of a pull-request review: prep, post, the `pr-review` status, and the merge gate.

The judgement comes from pr_review_checks.py and the pr-review workflow (pr-review.js), whose gate writes
verdict.json, review.md and comments.json into the run folder; everything else with one right answer lives here:
the PR's facts, the audit delta, the one GitHub review, the commit status branch protections require, the merge gate.

  prep  ACCOUNT/REPO N --repo-dir DIR   snapshot head and base, save the diff and the audit delta; prints the run
                                      folder and the next steps: pr_review_checks.py route, then ready
  post  RUN [--again]                 one COMMENT review: the body, plus inline comments on blockers and claims
  ready RUN                           merge gate; exit 0 only when nothing blocks, and print the merge command

The verdict is also the `pr-review` commit status on the head: pending from prep, success at 0 blocking after post,
failure otherwise. Make it a required check and GitHub's merge button waits. Where the base branch cannot require it
(no protection, or a private repo on the free plan), prep turns the PR into a draft and post marks it ready again
only at 0 blocking on the head it reviewed, so the draft flag holds the merge. Run folders live in
<config>/pr-review/. pr-review-hook.py, beside this file, tells a session to start a review when a PR gets a new head;
pr_review_test.py pins the rules above on fixed cases, through a fake `gh` (exit 1 if they drift).
"""
import argparse
import importlib.util
import json
import os
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

STATUS = "pr-review"  # the commit status context; branch protection requires it by this name
RUNS = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "pr-review"
AUDIT = Path(__file__).with_name("code_audit.py")
PASSING = {"SUCCESS", "NEUTRAL", "SKIPPED"}
EMAIL = re.compile(r"[\w.%+-]+@([\w-]+\.)+[a-z]{2,}", re.I)  # the patterns claude-code-learns' tests/privacy.py uses
HOME_PATH = re.compile(r"/(Users|home)/[A-Za-z][A-Za-z0-9._-]")


def sh(*cmd, cwd=None, stdin=None):
    """Run a command and return stdout; raise with stderr in the message when it fails."""
    p = subprocess.run(cmd, cwd=cwd, input=stdin, capture_output=True, text=True)
    if p.returncode:
        raise SystemExit(f"{' '.join(map(str, cmd))} failed ({p.returncode}): {p.stderr.strip()[:500]}")
    return p.stdout


def gh_json(*cmd):
    return json.loads(sh("gh", *cmd))


def load(run, name):
    return json.loads((Path(run) / name).read_text())


def save(run, name, data):
    path = Path(run) / name
    path.write_text(data if isinstance(data, str) else json.dumps(data, indent=1, ensure_ascii=False))
    return path


# ---------- prep: the facts the reviewers read ----------

def prep(repo, pr, repo_dir):
    """Mark the head pending, make the PR a draft where pr-review cannot be required, snapshot the head and its merge
    base, save the diff and the audit findings new in the head."""
    info = gh_json("pr", "view", str(pr), "--repo", repo, "--json",
                   "number,title,body,url,headRefOid,baseRefName,files,author,isDraft")
    sha = info["headRefOid"]
    run = RUNS / f"{repo.replace('/', '-')}-{pr}-{sha[:7]}"
    if (run / "posted.json").exists():  # this head was reviewed: restore its verdict rather than review it twice
        posted = load(run, "posted.json")
        publish_verdict(load(run, "pr.json"), load(run, "verdict.json"), posted["url"])
        print(f"already reviewed at {sha[:7]}: {posted['url']}; skip the workflow and run ready", file=sys.stderr)
        print(f"{run}\nnext: {ready_command(run)}")
        return
    set_status(repo, sha, "pending", "pr-review is reading this head", info["url"])
    hold_by_draft(repo, pr, info)
    sh("git", "-C", repo_dir, "fetch", "-q", "origin", f"pull/{pr}/head", info["baseRefName"])
    base_sha = sh("git", "-C", repo_dir, "merge-base", sha, f"origin/{info['baseRefName']}").strip()
    run.mkdir(parents=True, exist_ok=True)
    snapshot(repo_dir, sha, run / "head")
    snapshot(repo_dir, base_sha, run / "base")
    new, built = audit_delta(run / "base", run / "head")
    save(run, "generated.txt", "".join(f"{page}  made by {src}\n" for page, src in sorted(built.items())))
    save(run, "diff.patch", drop_files(sh("gh", "pr", "diff", str(pr), "--repo", repo), built))
    save(run, "audit_new.txt", "\n".join(new) + "\n" if new else "")
    info.update(repo=repo, repo_dir=str(Path(repo_dir).resolve()), base_sha=base_sha, run=str(run),
                files=[f["path"] for f in info["files"]], author=info["author"]["login"],
                isPrivate=gh_json("repo", "view", repo, "--json", "isPrivate")["isPrivate"])  # pr_review_gpt.py reads it
    save(run, "pr.json", info)
    print(f"{run}\n{next_steps(run, repo, pr)}")


def draft_mark(repo, pr):
    """The record that prep made this PR a draft and post owes it `gh pr ready`: one file per PR, not per head, so a
    rerun of prep, a crash after the draft and the next round's prep all still know the draft is prep's."""
    return RUNS / f"{repo.replace('/', '-')}-{pr}.drafted"


def hold_by_draft(repo, pr, info):
    """Where the base branch cannot require pr-review, nothing else stops a merge: make the PR a draft while it is
    reviewed. The mark is written before the draft. An author's own draft is left alone, so post never readies it."""
    mark = draft_mark(repo, pr)
    if not mark.exists():
        if info["isDraft"]:
            print(f"left #{pr} as the author's draft: post will not ready it", file=sys.stderr)
            return
        required, why = check_required(repo, info["baseRefName"])
        if required:
            return
        print(f"drafting #{pr} while it is reviewed: {why}", file=sys.stderr)
    RUNS.mkdir(parents=True, exist_ok=True)
    mark.write_text(f"{info['headRefOid']}\n")
    sh("gh", "pr", "ready", str(pr), "--repo", repo, "--undo")  # a no-op on a draft prep made before


def check_required(repo, branch):
    """(required, why not): whether the branch requires the pr-review check, through its protection or an active
    ruleset (where only a ruleset requires a check, the protection endpoint answers 404). Only an answer naming it
    counts; a 404 (no protection), a 403 (a private repo on the free plan) or any other failure gives the stricter
    gate, a draft that post lifts at 0 blocking."""
    protection, failed = api_or_error(f"repos/{repo}/branches/{branch}/protection/required_status_checks", {})
    if STATUS in protection.get("contexts", []) + [c.get("context") for c in protection.get("checks", [])]:
        return True, ""
    rules, rules_failed = api_or_error(f"repos/{repo}/rules/branches/{branch}", [])
    if STATUS in [c["context"] for rule in rules if rule["type"] == "required_status_checks"
                  for c in rule["parameters"]["required_status_checks"]]:
        return True, ""
    if failed and rules_failed:
        return False, f"{branch} cannot require {STATUS} here ({failed})"
    return False, f"{branch} does not require {STATUS}"


def api_or_error(endpoint, empty):
    """(gh api's answer, "") or, when the call fails (a 404, a 403), (empty, gh's error line)."""
    p = subprocess.run(["gh", "api", endpoint], capture_output=True, text=True)
    if p.returncode:
        return empty, (p.stderr.strip() or f"gh exit {p.returncode}")[:200]
    return json.loads(p.stdout), ""


def ready_command(run):
    return f"python3 {shlex.quote(str(Path(__file__).resolve()))} ready {shlex.quote(str(run))}"


def next_steps(run, repo, pr):
    """The calls after prep, ready to paste: pr_review_checks.py route (cheap checks, then it prints the Workflow call
    for pr-review.js, which gates and posts through this file), then ready. pr_review_checks.py sits beside this
    file, so wherever the skill is installed the files run together."""
    route = f"python3 {shlex.quote(str(Path(__file__).resolve().with_name('pr_review_checks.py')))} route {shlex.quote(str(run))}"
    return f"next: {route}   (then make the Workflow call it prints)\nthen: {ready_command(run)}"


def snapshot(repo_dir, sha, dest):
    """A throwaway clone at one commit; --shared borrows the objects, so it is fast and registers nothing."""
    if dest.exists():
        return
    sh("git", "clone", "-q", "--shared", "--no-checkout", str(repo_dir), str(dest))
    sh("git", "-C", str(dest), "checkout", "-q", "--detach", sha)


def audit_findings(repo):
    """code_audit.py on one tree: its built pages (page -> the script that makes it) and its findings, keyed so a
    line shift alone does not make a finding new."""
    spec = importlib.util.spec_from_file_location("code_audit", AUDIT)
    audit = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(audit)
    opts = SimpleNamespace(fn_lines=60, file_lines=500, dup_lines=8, top_level=15, binary_kb=1024, cc=10, diff=None)
    built, res, _, _ = audit.audit(str(repo), opts)
    return built, {(rule, path, re.sub(r"\d+", "#", msg)): f"{rule:8}{path}:{line}  {msg}"
                   for rule, hits in res.items() for path, line, msg, *_ in hits}


def audit_delta(base, head):
    """The findings new in head, and head's built pages."""
    (_, before), (built, after) = audit_findings(base), audit_findings(head)
    return sorted(text for key, text in after.items() if key not in before), built


def drop_files(patch, paths):
    """The diff without the sections for these files. Reviewers judge a built page at the script that builds it,
    and a built page's diff can be most of a PR's tokens (5k lines on one run)."""
    sections = re.split(r"(?m)^(?=diff --git )", patch)
    return "".join(s for s in sections if (m := re.match(r"diff --git a/\S+ b/(\S+)", s)) is None
                   or m.group(1) not in paths)


# ---------- post: one review on GitHub ----------

def private_hits(run, repo, text):
    """Emails and home paths in a review, on any repo; on claude-code-learns, also the private words its
    tests/privacy.py lists, loaded from the PR's base (merged code: the PR head's copy never runs here)."""
    rules = [("email", EMAIL), ("home path", HOME_PATH)]
    if repo.endswith("/claude-code-learns"):
        checker = Path(run) / "base" / "tests" / "privacy.py"
        spec = importlib.util.spec_from_file_location("privacy", checker)
        privacy = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(privacy)
            words = privacy.private_words()
        except (OSError, AttributeError) as e:
            raise SystemExit(f"cannot run {checker} ({e}): the review was not checked for private words, not posted")
        if words:  # whole words in any case, as privacy.py matches them
            rules.append(("private word", re.compile(r"(?<![a-z0-9])(" + "|".join(map(re.escape, sorted(words)))
                                                     + r")(?![a-z0-9])", re.I)))
    account = repo.split("/")[0]  # the PR page names its own repo and account in its header
    text = re.sub(rf"{re.escape(repo)}|github\.com/{re.escape(account)}/|{re.escape(account)}\.github\.io", "ACCOUNT",
                  text, flags=re.I)
    return sorted({kind for kind, rx in rules if rx.search(text)})


def short_paths(run, text):
    """Reviewers read files under the run folder and echo its absolute path; the review names it RUN instead."""
    return text.replace(str(run), "RUN").replace(str(Path.home()), "~")


def post(run, again=False):
    spec = importlib.util.spec_from_file_location("pr_review_checks", Path(__file__).with_name("pr_review_checks.py"))
    checks = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(checks)
    with checks.holding(run, "post"):  # a gate run while the review is in flight would save a verdict it never posted
        post_held(run, again)


def post_held(run, again):
    pr, t = load(run, "pr.json"), load(run, "verdict.json")
    if (Path(run) / "posted.json").exists() and not again:
        raise SystemExit(f"already posted: {load(run, 'posted.json')['url']} (pass --again to post another)")
    body = short_paths(run, (Path(run) / "review.md").read_text())
    comments = [dict(c, body=short_paths(run, c["body"])) for c in load(run, "comments.json")]
    hits = private_hits(run, pr["repo"], body + "\n" + "\n".join(c["body"] for c in comments))
    if hits:
        raise SystemExit(f"the review holds {', '.join(hits)}: not posted")
    payload = {"commit_id": t["head_sha"], "event": "COMMENT", "body": body, "comments": comments}
    endpoint = f"repos/{pr['repo']}/pulls/{pr['number']}/reviews"
    p = subprocess.run(["gh", "api", endpoint, "--input", "-"], input=json.dumps(payload), capture_output=True, text=True)
    if p.returncode and comments:
        print(f"inline comments refused ({p.stdout.strip()[:300]}); posting them in the body instead", file=sys.stderr)
        payload.update(comments=[], body=body + "\n### Inline (GitHub refused the line positions)\n\n" +
                       "\n\n".join(f"`{c['path']}:{c['line']}` {c['body']}" for c in comments))
        p = subprocess.run(["gh", "api", endpoint, "--input", "-"], input=json.dumps(payload), capture_output=True, text=True)
    if p.returncode:
        raise SystemExit(f"post failed: {p.stdout.strip()[:500]} {p.stderr.strip()[:300]}")
    review = json.loads(p.stdout)
    save(run, "posted.json", {"url": review["html_url"], "id": review["id"], "head_sha": t["head_sha"]})
    publish_verdict(pr, t, review["html_url"])
    print(f"{review['html_url']}\nnext: {ready_command(run)}")


def final_status(t):
    """The pr-review state and description a verdict earns: success at 0 blocking on a complete review, error when
    the review could not finish (no correctness read, repros on another folder, no sandbox), failure otherwise."""
    counts = f"{t['blocking']} blocking · {t['claims']} claims · {t['nits']} nits"
    if t.get("incomplete"):
        return "error", "incomplete · " + counts
    return ("failure" if t["blocking"] else "success"), counts


def publish_verdict(pr, t, url):
    """The verdict on GitHub: the pr-review status on the head and, on a PR prep drafted, the draft flag it earns.
    Ready only at 0 blocking on the head the review read; a draft otherwise, since a push during the review is a head
    nobody reviewed (a no-op on a draft, and a fix if someone readied it mid-review). A PR closed or merged during the
    review has no flag to set: its mark goes."""
    set_status(pr["repo"], t["head_sha"], *final_status(t), url)
    mark, n, repo = draft_mark(pr["repo"], pr["number"]), str(pr["number"]), pr["repo"]
    if not mark.exists():
        return
    live = gh_json("pr", "view", n, "--repo", repo, "--json", "headRefOid,state")
    head = live["headRefOid"]
    if live["state"] != "OPEN":
        mark.unlink()
        print(f"left #{n} alone: it was {live['state'].lower()} during the review; dropped its draft mark",
              file=sys.stderr)
        return
    if t["blocking"] or t.get("incomplete") or head != t["head_sha"]:
        sh("gh", "pr", "ready", n, "--repo", repo, "--undo")
        why = (f"{t['blocking']} blocking" if t["blocking"] else "the review is incomplete" if t.get("incomplete")
               else f"the head moved to {head[:7]} during the review")
        print(f"kept #{n} a draft: {why}; after the fixes, `gh pr ready {n}` starts the next review", file=sys.stderr)
    else:
        sh("gh", "pr", "ready", n, "--repo", repo)
        mark.unlink()
        print(f"marked #{n} ready: 0 blocking at {head[:7]}", file=sys.stderr)


def set_status(repo, sha, state, description, url):
    """The pr-review commit status on one sha: what a required check on the default branch waits for."""
    sh("gh", "api", f"repos/{repo}/statuses/{sha}", "-f", f"state={state}", "-f", f"context={STATUS}",
       "-f", f"description={description[:140]}", "-f", f"target_url={url}")


# ---------- ready: the merge gate ----------

def pr_state(repo, number):
    """The PR as GitHub sees it now; mergeable is computed lazily, so ask again while it reads UNKNOWN."""
    fields = "number,state,isDraft,baseRefName,headRefOid,mergeable,statusCheckRollup,files,url"
    for _ in range(4):
        state = gh_json("pr", "view", str(number), "--repo", repo, "--json", fields)
        if state["mergeable"] != "UNKNOWN":
            break
        time.sleep(3)
    return state


def ci_state(check):
    """One statusCheckRollup row -> "passing", "failing" or "running". gh mixes two shapes: a CheckRun has a status,
    and a conclusion once that status is COMPLETED; a StatusContext (a commit status) has a state alone."""
    if check.get("__typename") == "StatusContext":
        state = check.get("state")
        if state in ("PENDING", "EXPECTED"):
            return "running"
        return "passing" if state in PASSING else "failing"
    if check.get("status") != "COMPLETED":
        return "running"
    return "passing" if check.get("conclusion") in PASSING else "failing"


def check_blocks(t, now, default):
    blocks, warns = [], []
    if now["state"] != "OPEN":
        blocks.append(f"PR is {now['state']}")
    if now["isDraft"]:  # prep drafts a PR where pr-review cannot be required; post readies it at 0 blocking
        blocks.append(f"still a draft: fix the blockers, then `gh pr ready {now['number']}` starts the next review"
                      if any(r["blocking"] for r in t["rows"]) else
                      f"still a draft: `gh pr ready {now['number']}`, then run ready again")
    if now["baseRefName"] != default:
        blocks.append(f"based on {now['baseRefName']}, not {default}: retarget it first")
    if now["mergeable"] != "MERGEABLE":
        blocks.append(f"mergeable is {now['mergeable']}: bring {default} into the branch and resolve")
    if now["headRefOid"] != t["head_sha"]:
        blocks.append(f"review covers {t['head_sha'][:7]}, head is now {now['headRefOid'][:7]}: review again")
    blocks += [f"blocking finding: {r['title']} ({r['file']}:{r['line']})" for r in t["rows"] if r["blocking"]]
    # pr-review is this script's own status, and its verdict is already in the blocking findings above
    checks = [(c.get("name") or c.get("context"), ci_state(c)) for c in now["statusCheckRollup"] or []
              if c.get("context") != STATUS]
    blocks += [f"CI failing: {n}" for n, s in checks if s == "failing"]
    blocks += [f"CI still running: {n}" for n, s in checks if s == "running"]
    if not checks:
        warns.append("no CI checks on this PR: nothing but the review and the audit has run")
    return blocks, warns


def collisions(pr, now):
    """Warnings, not blocks: other open PRs editing the same files, and uncommitted edits to them in worktrees."""
    mine, warns = {f["path"] for f in now["files"]}, []
    others = gh_json("pr", "list", "--repo", pr["repo"], "--state", "open", "--json", "number,title,files")
    for o in others:
        shared = mine & {f["path"] for f in o["files"]}
        if o["number"] != pr["number"] and shared:
            first, second = sorted((o["number"], pr["number"]))
            warns.append(f"#{o['number']} also edits {', '.join(sorted(shared))}: merge #{first} first, "
                         f"then bring main into #{second}")
    porcelain = sh("git", "-C", pr["repo_dir"], "worktree", "list", "--porcelain")
    for tree in re.findall(r"^worktree (.+)$", porcelain, re.M):
        if not Path(tree).exists():
            continue
        dirty = {line[3:] for line in sh("git", "-C", tree, "status", "--porcelain").splitlines()}
        if dirty & mine:
            warns.append(f"uncommitted edits to {', '.join(sorted(dirty & mine))} in {tree}: a session may be working there")
    return warns


def ready(run):
    pr, t = load(run, "pr.json"), load(run, "verdict.json")
    now = pr_state(pr["repo"], pr["number"])
    default = gh_json("repo", "view", pr["repo"], "--json", "defaultBranchRef")["defaultBranchRef"]["name"]
    blocks, warns = check_blocks(t, now, default)
    blocks += [f"review incomplete: {why}" for why in t.get("incomplete", [])]  # never a pass, whatever it found
    if not (Path(run) / "posted.json").exists():  # a verdict nobody can read on GitHub is not a review
        blocks.insert(0, f"the review was never posted: run pr_review.py post {run}")
    warns += collisions(pr, now)
    save(run, "ready.json", {"blocks": blocks, "warns": warns, "head_sha": now["headRefOid"]})
    for b in blocks:
        print(f"BLOCK  {b}")
    for w in warns:
        print(f"WARN   {w}")
    if blocks:
        print(f"NOT READY: {len(blocks)} blocking")
        sys.exit(1)
    print(f"READY: gh pr merge {pr['number']} --repo {pr['repo']} --squash --match-head-commit {now['headRefOid']}")


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("prep")
    a.add_argument("repo")
    a.add_argument("pr", type=int)
    a.add_argument("--repo-dir", required=True, help="a local clone of the repo")
    for name in ("post", "ready"):
        sub.add_parser(name).add_argument("run")
    sub.choices["post"].add_argument("--again", action="store_true")
    args = p.parse_args()
    if args.cmd == "prep":
        prep(args.repo, args.pr, args.repo_dir)
    elif args.cmd == "post":
        post(args.run, args.again)
    else:
        ready(args.run)


if __name__ == "__main__":
    main()
