---
name: code-practice
description: Keeps code clean and repos organized - one home per helper, one path per setting, behaviour-preserving refactors and a layout a newcomer reads at a glance. Use when writing, reviewing or refactoring code, adding a script, or when someone says "clean code", "avoid redundant code", "organize the repo", "dedupe" or "too many scripts".
when_to_use: Before adding a file or function; when a function is copied into a second file; after an A/B comparison picks a winner; when a folder fills with v2, v3 and _old.
---

# Code practice

A reader should find each thing once, in the place its name suggests, follow each function in one read, and see at a
glance what runs today. Whether to build the thing at all, and how much structure it has earned, is a separate
question (a simplicity skill such as grug-brain, if you keep one).

## Gotchas

- The same helper pasted into a second script drifts apart silently: give it one home and import it (One home per helper).
- A refactor that reads as equivalent can still change output: run old and new on the same inputs and diff (Refactors that keep behaviour).
- An A/B winner left beside the loser as v2, v3, _old: delete or archive the loser once the comparison is decided (The live program).
- Agent-written code decays as the agent extends it: more redundant lines and more branchy functions with each
  change, and a "write clean code" prompt does not stop it. Gate each change with `code_audit.py --diff` (Agent-written code).

## Design rules, read as code

A repo is a page someone reads, so the rules of good page design carry over. Each row has a check in
`scripts/code_audit.py` that can fail, except the last two, which the eye or a formatter keeps.

| page rule | code rule | check |
|---|---|---|
| One focal point per view | One job per function; the top reads as the recipe | `focus`: function ≤ 60 lines, file ≤ 500 |
| Say each fact once | One home per helper; one source for a shared page head | `once`: no 8-line block in two places |
| The point opens the page | The README says what the repo is, names its entry points, and every path it names exists | `front` |
| Erase chartjunk | No v2/_old/final files, no commented-out code; git keeps them | `clutter` |
| Negative space groups things | Folders by job; a top level that reads at a glance | `space`: ≤ 15 entries |
| Every figure has a caption | Every script opens with one line saying what it does | `legend` |
| Embedded media stays small | Binaries over 1 MB stay out of git (a release asset or local); a Pages site keeps web copies | `light` |
| One reading path per view | A function a reader can trace: few branches, flat | `branch`: Python complexity ≤ 10 |
| A mark that means nothing goes | No catch that hides an error | `defend`: no bare `except:`, no swallowed `except Exception`, no empty JS `catch {}` |
| Sources stay traceable | Dependencies pinned to an exact version | `pins`: `==` in requirements, no `^`/`~` ranges in package.json |
| One meaning per colour | One name per concept in every file (`width_px` everywhere, never `w` here, `width` there) | by eye |
| One left edge, one rhythm | One formatter and one naming style per language | formatter |

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/code_audit.py REPO [REPO ...] [--detail N]
```

It prints one row per repo, then each finding as file:line, and exits 1 on any. It reads only files git tracks.
Calibrated on ten public repos (2026-11-19): README links to file families (`results/e16`) and folders marked "local
only" pass, prose comments pass, and generated pages are judged at their builders. JS function length is found by
brace matching, so it is approximate; Python uses the AST. Since 2026-11-22 a backticked path inside a folder that a
tracked .gitignore ignores also passes (what a script writes into `build/` or `data/`); a link must still resolve.

- **Judge a generated page at its source.** A self-contained page built from one shared head carries copies by design;
  the head has one home in the builder (a docs folder built by `docs/build.py`). The audit traces each page to its
  builder (a `.src` sibling, a script that writes it, a README line, a "do not edit" header) and lists it.

`code_audit.py REPO --diff BASE` gates one change: only findings on lines changed since BASE count (working tree and
new files included), so an old repo's debt does not block a clean edit. It adds ruff's findings when ruff is installed
(on PATH, or as `python3 -m ruff`) and says so when it skipped them. `--test` runs its self-test on a throwaway repo.

## Agent-written code

What the 2026 studies report, and what each implies here:

- **It decays as it is extended.** Agents that keep extending their own solution pass checkpoints while the code grows
  more redundant and its complexity concentrates in a few functions (SlopCodeBench, arXiv 2603.24755). So the gate
  runs per change, on the changed lines: `branch` and `once` are those two signals.
- **A check that fails moves it; a quality instruction does not.** A static-analyzer feedback loop is the technique
  that cut analyzer findings in a controlled re-evaluation, where a plain quality instruction did not (Beyond Passing
  Tests, arXiv 2610.38977). So: run `code_audit.py --diff`, hand its findings back one at a time, and keep the test
  suite as the correctness gate.
- **The usual slop**: defensive checks and catches, single-use wrappers, deep nesting, if/else ladders, comments that
  restate the line, features nobody asked for (Clean code has a rule for each).
- **Security**: 38.9% of 4,022 agent pull requests carried at least one security smell, mostly supply-chain ones, and
  the critical ones were hard-coded credentials (Trust but Verify?, arXiv 2607.12428): `pins`, and github-practice's
  secret scan before a commit.

## Clean code

- **Names say the job**: a function is a verb for what it does (`render_frame`, `fit_grid`), a value the thing it holds
  with its unit (`gap_px`, `duration_s`); a name that needs a comment gets renamed.
- **Small functions, one level of detail each**: the top reads as the recipe (load, fit, render, check), each step a
  call; a function past one screen or mixing levels splits.
- **A pure core, effects at the edges**: math and decisions take values and return values; files, GPUs, networks and
  clocks sit in thin wrappers around them, so the core tests on plain inputs.
- **Numbers come from data or a rule, not by hand.** A number in code is fit from data (a validation run, a measured
  file), computed from the inputs, or a named setting whose comment cites its source; a count set by hand for one run
  means a rule is missing ("render the next take until K pass", not "render 4"). (A render pipeline, 2026-10-28: a
  batch size was set to 4 by hand on three jobs to get two outputs past the checks.)
- **One path per decision, and the explicit call wins.** Each setting is decided in one function; mode defaults fill
  only what the caller left unset, and a test proves an explicit value survives every mode. (The same pipeline,
  2026-10-14: an explicit start offset was overridden by one mode's default, the second time an explicit call lost to
  a mode default.)
- **One entry point owns its settings.** A step called directly behaves as it does inside the pipeline, because the
  settings live in the function, not in the caller's environment. (The same pipeline, 2026-10-14: a step run by calling
  its script directly skipped two checks the full pipeline sets, and wrote to the wrong folder.)
- **Fail loudly**: a missing input, a crashed step or an impossible value raises with the value in the message;
  an old output is never a silent fallback.
- **Comments say why**, the code says what; dead code, commented-out blocks and unused flags go (git keeps them).

## Python, in this house

The style is not PEP 8, and an agent that "fixes" working code to PEP 8 defaults makes it worse. An audit of 97 `.py`
files (22k lines) across three repos on 2026-12-01 set what follows; every number is from that run.

- **Lines run to 120, not 79.** p95 is 117; only 3% of lines pass 120, while 38% pass 79. 79 is PEP 8's wall and
  nobody lives behind it here; 120 is the soft ceiling. Leave a working line as it stands up to 120, and point any
  formatter at 120.
- **Density is on purpose.** Semicolon-joined statements (`lo, hi = 0, n`), a one-line `if x: return`, a grouped
  `import ast, io, sys` — each reads as one thought and stays. pycodestyle's E701/E702/E401/E226 fire on all four;
  that is the linter wrong about this code, not the code wrong about itself.
- **Formatting is by hand.** black would reflow all 97 files; this code is set line by line. A formatter earns a place
  only tuned to 120 and told to leave the compact lines, which in practice means going without one.
- **Every file opens with a one-line module docstring** (97/97 do): the same rule as "every script opens with one line
  saying what it does", kept inside the file.
- **snake_case for functions and values, CapWords for classes** (already clean). A short maths name (`R`, `X`) goes by
  its equation, not its job; `l`, `I` and `O` read as 1 and 0, so they stay out of names.
- **stdlib first.** A script that runs on the standard library ships on it (this repo's loop and a résumé repo are
  pure stdlib); numpy, matplotlib, rdkit and their kind come in only where the work is numeric or chemical.
- **Imports sit at the top, grouped by origin** (stdlib, third-party, local). A heavy dependency — numpy, rdkit,
  matplotlib — drops inside the function that needs it only when the module has a faster path that skips it (a hook, a
  `--help`, an early exit); by default it stays at the top, where the dependency shows. The installed hooks keep to
  stdlib, so they start in tens of milliseconds, and `py_style` keeps the unused ones out.

The smells worth catching whatever the density, each one counted in that audit:

- **Open a file inside `with`**, so the handle closes itself; a bare `open()` left to the garbage collector is the
  smell (125 of them).
- **Catch the specific exception and fail loud**, as "Fail loudly" says above; a bare `except:` or an
  `except ...: pass` that swallows the error is what to hunt (38 bare or passing excepts).
- **Every import and name earns its keep.** git holds the history, so the file shows only what runs; the audit found
  21 imports and variables sitting unused.
- **Timezone-aware datetimes**, not a naive `datetime.now()` or `date.today()`, wherever a value is stored or compared.
- **New code uses f-strings.** The file is mid-migration — 677 `%`-formats beside 712 f-strings — so convert a `%`
  line to an f-string while you are already editing it, and leave the rest for its own turn.

Type hints are optional and nearly absent (1% of functions): add a signature where a shared helper's inputs are not
obvious. `scripts/py_style.py` checks the measurable half of the above — line ≤ 120, a module docstring, a specific
and loud except, `open` under `with`, live imports, clear names — and leaves the density alone, which is the point.
It is stdlib only, honours `# noqa`, exits 1 on findings, and makes the table's "one formatter and one naming style per
language" row a check a program can fail:

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/py_style.py FILE_OR_DIR [--max-line N]
```

Run it by hand on a file or a tree; it is kept out of CI, because the codebase it describes still trips it (713 long
lines, 131 bare opens on the 97-file audit) — a backlog to work down, not a build to break. `py_style_test.py` pins
each rule.

## Plain code, no scaffolding

What reads as embarrassing in coauthored code is rarely a logic bug — tests and review take those — it is slop: the
fingerprint of code written fast and left unread, which a reader clocks in two seconds. A pass to clear it comes before
anyone else sees the diff.

- **A comment earns its line or goes.** It says why, never what the code already says (`i += 1  # increment i` is
  noise); a docstring states the job rather than retyping the signature.
- **One abstraction per real need.** A function, class or layer exists because a second call site wants it or a boundary
  is real, not because a pattern felt tidy; a factory for one caller is scaffolding (grug-brain holds the line).
- **Names carry the thing they hold**, so `result`, `data`, `temp`, `foo` and `x2` give way to what they are.
- **The code that ships is the code that runs.** A `breakpoint()`, a `pdb` import, a stray `debugger;`, a commented-out
  block or a `TODO` with no issue behind it comes out first; git keeps whatever you cut.

`scripts/slop_check.py` gates the part a program can judge — debug leftovers across Python, JS and shell, and with
`--todo` a TODO that names no issue — while `print()` and the output glyphs stay. The rest is a reviewer lens, a
fourth question beside review-by-three's schools: would a careful engineer have written this line, or an autocomplete?
`slop_check_test.py` pins each rule.

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/slop_check.py FILE_OR_DIR [--todo]
```

## Refactors that keep behaviour

- **Pin the behaviour first**: a golden output, a hash of the rendered file or a test on fixed random inputs, run
  before the change and after it; equal means done.
- **Refactor apart from features**: one refactor per commit, no behaviour change mixed in, so a diff reads as a move
  and a revert stays clean.
- **Move in small steps that each run**: extract, rename, inline, one at a time, with the pinned check after each;
  a big rewrite grows beside the old path and replaces it once the outputs match.
- **As fast as before, and reviewed**: time the script on both sides of a refactor and run a code review on the diff
  before the PR goes up; equal bytes, equal time and a clean review mean done. (An essay builder's 700-line `build()`
  split into steps, 2026-11-19: 0.17 s before, 0.16 s after.)
- **Published results keep their exact behaviour**: scripts behind a shipped render or paper change only to import an
  identical helper.

## Review and tests scale with risk

How much checking a change gets depends on what a silent mistake would cost, not on habit. A reviewer on every step
cost ~89% more for no accuracy gain on Anthropic's own benchmark; one check on finished work against clear criteria
does the job ("Unhobbling agent harnesses", 2026-12-08).

| the change | tests | review | a person |
|---|---|---|---|
| wording, docs, skill text, data, a revert | CI | none beyond CI | no |
| a skill's description or when_to_use | CI, `refactor-gate.py` | none beyond the gate | no |
| an isolated script | CI, plus a test that fails without the change | one fresh read: a session that did not write it | no |
| a shared script, logic over ~100 lines, privacy or security | CI, tests for each new branch | `pr-review` | no |
| hooks, install, workflows, anything that publishes | CI, tests, the rendered result looked at | `pr-review`, or one fresh read for a one-line change | merges by hand |

**Before any pull request, the author runs the three lenses alone**, one line each, so most findings never reach a
reviewer: grug (is there a simpler version that does the same job; say no to the abstraction), Ousterhout (does a
decision leak into the callers; is the interface smaller than what it hides), maintainability (will the next reader
find it, is every new branch tested, does the name say what it does). A fresh read applies the same three questions.

## PR review (the required check)

Each pull request of executable code gets one review before merge, gated on evidence that ran, never on a vote. The
rules every reader follows live in `REVIEW.md` at the repo root, which hosted reviewers such as Claude Code Review
also read. Three scripts split the work: `scripts/pr_review.py` is the GitHub side (prep, post, the `pr-review` commit
status, the merge gate), `scripts/pr_review_checks.py` is the review (cheap checks, routing, GPT's read, repros, the
gate), and `scripts/pr-review.js` is the Workflow that runs the readers apart.

- **When it runs, when it does not**: a run costs about 250-350k tokens, so it is for code that executes and can fail
  silently: scripts, hooks, workflows, CI, install and publish paths, privacy and security checks, and logic changes
  over about 100 lines. Wording, docs, skill text, data, renames the tests cover and reverts merge on green CI with
  `gh pr merge N --squash --admin`; the required `pr-review` check stays for the rest.
- **Run it**: `pr_review.py prep ACCOUNT/REPO N --repo-dir CLONE`, then do what it prints: `pr_review_checks.py route
  RUN` (the cheap checks, then the exact `Workflow` call for the `pr-review.js` beside it, with `post: true`), then
  `pr_review.py ready RUN`. Run folders live in `<config>/pr-review/`. If the head was already reviewed, prep prints
  only the ready command.
- **Cheap checks first**: syntax, and each changed file's own tests and `--test`/`--self-test` flag, on scratch copies
  of the head and the base. A check failing on the head only blocks, whatever the readers say.
- **Two correctness reads from two model families, apart**: GPT through the Codex CLI (`pr_review_gpt.py`, high
  reasoning effort) and a Claude reader briefed on failure paths ("what if this call fails, or exits 0 without doing
  its job?") and on callers, stubbing outside tools in its repros. A safety reader joins only when the diff touches
  hooks, CI, install, publish, privacy, dependencies or a subprocess, network or secret line. No other roles:
  specialists added almost nothing over one correctness judge (arXiv 2511.16708); simplicity is left to the audit.
- **A finding blocks only when its repro reproduces.** Each reader gives at most 5 findings, each with a repro (one
  shell command and an `expect` string); `verify` runs every important one on its own sandboxed copy of the head (a
  deny-default profile: no network, no system service but the user lookup, no writes outside its folder, no reads of the user's files; key and token shapes scrubbed from output;
  without a sandbox nothing runs). Reproduced is blocking; anything else is a listed claim; nits once. One
  round. `pr_review_checks_test.py`, `pr_review_gpt_test.py` and `pr-review.test.mjs` pin these rules.
- **GPT sees the code, so a private repo is its owner's call**: prep records `isPrivate` in `pr.json`, and GPT reads
  only a public repo's code unless the machine's owner has created `<config>/pr-review/gpt-private-ok`, a file outside
  the skill so one owner's yes never ships to anyone else. Without the CLI or a login, GPT is skipped and the Claude
  reader stands alone; the review says so.
- **One review on the PR, event COMMENT**: blockers with each repro and its output, claims, nits, checks and new audit
  lines; inline comments on blockers and claims only, and only on lines the diff shows (GitHub refuses the whole set
  otherwise; the rest say "outside the diff" in the report). Reviewers never approve or block. On this repo the post refuses
  if a private word appears.
- **The gate lives on GitHub**: prep sets the `pr-review` commit status to pending on the head; post sets success at 0
  blocking on a complete review, error when it could not finish (no correctness read, repros on another folder, no
  sandbox), failure otherwise, linked to the review. Require `pr-review` on the default branch (strict off, admins
  not enforced) and the merge button waits for a review of the current head, while an admin merge can still override
  on purpose:
  `gh api -X PUT repos/O/R/branches/main/protection --input -` with `{"required_status_checks":{"strict":false,
  "contexts":["pr-review"]},"enforce_admins":false,"required_pull_request_reviews":null,"restrictions":null}`.
  Where the branch cannot require it (no protection, or a private repo on the free plan), prep makes the PR a draft
  and post readies it only at 0 blocking on the reviewed head. The lesson behind it: a PR was merged from the web page
  while its second review ran, and that review found 5 blockers; a gate only protects a merge that waits for it.
- **It starts itself**: `scripts/pr-review-hook.py` is a PostToolUse hook on Bash. After `gh pr create`, `gh pr ready`
  or a push, when the PR is open, not a draft, in a repo the gh user owns, and its head has no `pr-review` status yet,
  it adds one line telling the session to review it. It reads GitHub's records, never local git or the push output.
  On every other command it prints nothing (about 45 ms). Keep a PR in draft while pushing fixes; `gh pr ready`
  starts the review. The installer does not add it, because each review costs real tokens:

  ```json
  "PostToolUse": [{ "matcher": "Bash", "hooks": [{ "type": "command", "timeout": 15,
    "command": "python3 \"$HOME/.claude/skills/code-practice/scripts/pr-review-hook.py\"" }] }]
  ```
- **Ready is a gate a program can fail**: open, not a draft, based on the default branch, no conflicts, the review
  covers the current head, 0 blocking, CI not failing or running. Other open PRs on the same files and uncommitted
  edits in worktrees print as warnings with a merge order. Then, after a yes,
  `gh pr merge N --squash --match-head-commit SHA`.
- **Measure a change to the review on known bugs**: `pr_review_bench.py` scores every round in a run folder as
  blocking, listed or missed against the bugs in `pr_review_bench.json` (start from `pr_review_bench.example.json`;
  add a bug only after its repro ran). On four known bugs (2026-12-14), a three-school vote blocked 3 and listed 1 at
  1.47M tokens over two PRs; this review blocked 3 and listed 1 at 0.60M. Four bugs is a small bench: add each bug a
  review misses.
- **Why this shape**: hosted review bots never approve, post inline plus a summary, and verify before posting;
  deterministic checks gate first; the noisiest tools catch the most and get read the least, so findings are capped.
  A vote is itself a trap: it once set aside a real, reproducible id collision 0 of 3, so the gate became evidence
  that ran.

## One home per helper

- **The second copy is the signal.** When a function is needed in a second script, move it to a shared module and import
  it in both. (An image-generation repo, 2026-10: slerp, a Catmull-Rom spline and VAE encode/decode were each defined
  in six scripts; one small module serves them all.)
- **Look before adding a file.** Search for the function or script that already does the job (`grep -n "def name"`) and
  extend it; a new module is for a new job, not a second version of an old one. (Same repo: a new upscaler file nearly
  duplicated the loader inside the final render script.)
- **Share pure functions first.** Math and format helpers move safely; prove the move with the old and new versions on
  the same random inputs (`torch.allclose`, identical bytes).
- **A few documents that point at each other.** A project's writing lives in a small fixed set (about three), each with
  one job and each linking the others; new material goes into the one that owns it, and a retired doc's content is
  folded in, its file removed, its old link forwarded or left to 404. The README is only the repo's front page. (An art
  project, 2026-10-26: a project doc, a build guide and a white paper; the pitch kit became a section of the white
  paper. "max 3 docs, docs reference each other, avoid creating new docs".)

## The live program carries only the live path

- **Comparisons, strips and benchmarks live outside the program they judge**, in a small tool or a scratch folder.
  Once the verdict is in, delete the losing path; git keeps it. (A live generative-art server briefly kept its old
  latent walk and a comparison mode inside the server script.)
- **Flags are for people running it**, not for one past experiment.

## A layout that reads at a glance

- **Superseded experiments retire to an `archive/` folder** inside the area they came from, with a one-line note of
  what replaced them, so the top level shows only what runs today.
- **Names say the job** (`upscale.py`, `latent.py`), not the iteration (`v3`, `new`, `final2`) or the method of the
  day; a version belongs in git. A review named for how many reviewers voted went stale when the method changed; it
  became `pr-review`, what a newcomer sees it do (2026-12-14).
- **The README's file table matches the tree**: every file it names exists, and every top-level file has a row.
- **Generated output, caches and models stay outside git** in ignored folders.
- **A Pages site's pictures: masters out, web copies in.** The page can serve only what the repo holds, so commit a
  WebP copy under 1 MB, as wide as its largest showing needs (twice its measured box on a 1440 px screen, or its
  printed box at 300 dpi) and never wider than the master. Keep the full-size master in a gitignored local folder,
  with a small script that remakes the copies, so the rule has one home. Measure the boxes in the browser: a 10 MB
  portrait was showing at 130 x 156 px. Git LFS is no way round it, since Pages does not serve LFS files. (An art
  project's Pages site, 2026-11-19: 43 MB of masters became 1.4 MB of copies.)

## Provenance

2026-11-19, ex. lessons from visual design carried into code organisation: easy to read, logical flow, minimal
redundancy, one thing at a time; the design-rules table and `code_audit.py`, and the Pages pictures rule. 2026-10-25,
on an art project's code folder: an organised repo with no redundant code. 2026-10-26: clean code, refactors and
organisation; renamed from code-organization the same day; cases from the lessons inbox. 2026-11-21: a review by three
schools voting 2 of 3; 2026-11-22: its required commit status, the hook and built pages left out. 2026-12-14: the vote
retired for `pr-review`, gated on checks and reproduced repros, with `REVIEW.md` as the one rule set. 2026-12-01: PEP and Python practice; the Python section, from an audit of 97 `.py` files (22k
lines): 120 not 79, the density and the hand-formatting kept, black and stock pycodestyle off, and the real smells
named as what to catch. 2026-12-01, ex. preventing embarrassing code: the Plain code section and `slop_check.py`, debug
leftovers a gate, the rest a review lens. 2026-12-01: where imports go; the imports rule in the Python section: top and
grouped by default, a heavy dep deferred only off a hot path, the installed hooks kept stdlib-fast.
