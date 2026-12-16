# Review rules

One rule set for every reviewer of a pull request here: the `pr-review` check (code-practice, "PR review") and any
hosted reviewer that reads this file, such as Claude Code Review. A finding is a claim until something runs.

## What blocks a merge

1. **A check that fails on the head and passes on the base.** Syntax, each changed file's own tests and its
   `--test` or `--self-test` flag, run on scratch copies of both sides before any reader starts. A check that fails
   on both sides is older than this change and is listed, not blocking.
2. **An important finding whose repro reproduces.** The repro is one shell command run from the root of a fresh copy
   of the head, with its inputs inline, and an `expect` string that appears in its output only when the bug is there.
   It runs in a deny-default sandbox: it reads only the system, its folder and the toolchains on PATH, writes only its
   folder, and reaches no network and no system service but the user lookup (so no app is opened outside it, and preferences, clipboard
   and keychain answer nothing), HOME set to the copy;
   key and token shapes and this machine's host and login names are scrubbed from any output posted, and a check's output (the PR's own code) is never
   posted. Where no sandbox exists, nothing runs: each check and repro is listed as not run. Readers try their
   repros only through `pr_review_checks.py try`, the same sandbox.

Nothing else blocks. No vote, no count of reviewers, no model's confidence. A review that could not finish (no
correctness read completed, verify left no record for a repro it should have run, repros run on another folder than
the reviewed head, tests past the cap, or no sandbox on the machine, even with nothing selected to run) is incomplete:
it never passes, whatever it found. Once a review is posted its verdict stands: the gate refuses to run again on that
folder, and a new round reviews the pushed head.

## What never blocks

- Style, naming, layout and taste. They may be listed once as nits; a formatter or `code_audit.py` owns them.
- An important finding with no repro, a repro that could not run, or one whose output lacks its `expect`. It is
  listed as a claim. A safety claim nobody could run goes to a person.
- Problems the change did not touch or make worse.

## How many

- At most **5 findings per reader**, most important first. Zero is a fine answer.
- One round per head. A finding the author has fixed is checked by rerunning its repro, not by another full review.

## Who reads

- Correctness, always, twice and apart: GPT through the Codex CLI, and a Claude reader that walks failure paths
  (what if this call fails, times out, or exits 0 without doing its job?) and the callers a change can break.
- Safety, only when the diff touches hooks, CI, install, publish, privacy, secrets, dependencies, or a subprocess or
  network call.
- No other roles: specialist personas add little over one correctness reader, and agreement among readers is not
  evidence.

## Where it is written

The review posts once, as a comment review (inline only on lines the diff shows; others say "outside the diff"): blockers with their repro and its output, claims, nits, the checks and
new audit lines. Inline comments go on blockers and claims only. Reviewers never approve or request changes; the
`pr-review` commit status on the head is the gate.
