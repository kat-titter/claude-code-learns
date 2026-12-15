<h1>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
  <img alt="claude-code-learns: Your taste, on tap." src="assets/banner-light.svg" width="100%">
</picture>
</h1>

[![for Claude Code](https://img.shields.io/badge/for-Claude_Code-1a7f37?style=flat-square&labelColor=000000)](https://code.claude.com/docs)
[![Python 3, standard library only](https://img.shields.io/badge/Python_3-stdlib_only-1a7f37?style=flat-square&labelColor=000000)](#install)
[![hooks never block](https://img.shields.io/badge/hooks-never_block-1a7f37?style=flat-square&labelColor=000000)](AGENTS.md#invariants)
[![MIT license](https://img.shields.io/badge/license-MIT-1a7f37?style=flat-square&labelColor=000000)](LICENSE)

You know more than you've ever written down: how much text a slide can take, when a green test run counts as proof.
It surfaces one correction at a time, whenever Claude misses what you meant.

claude-code-learns listens for those moments and draws out what's underneath. Claude works out the principle behind
each correction and lifts it to the level where it holds: this project, your taste, or good practice for anyone. It
writes the principle as what to do, with the example that taught it, into a skill that loads when the work calls for
it. Many corrections go in. A few clear principles come out, on tap.

**Install:** [one command](#install) &emsp; **Undo:** [one command](#undo) &emsp;
**The design and the research:** [the explainer page](https://kat-titter.github.io/claude-code-learns/) &emsp;
**For agents:** [`AGENTS.md`](AGENTS.md)

## Fix a legend once, and every chart after knows

> **You:** no, the legend covers the data.
>
> **Claude:** Moved it below the plot.
>
> *Skill updated: figure-design, under "label in place; the key shows only what is left".*

What it wrote is one line, filed under a principle the skill already had:

```
- The legend gets its own band below the plot (P3; the date).
```

The correction arrived as a "no" and left as a "do". Two weeks later a new session draws a different chart. The
legend sits below the plot, and the value labels sit beside the bars. You corrected one case; it kept the principle
behind it.

## Name the goblin and you summon it

In 2026, GPT-5.5 picked up a goblin habit in training, and OpenAI's quick fix was a line in its Codex prompt: never
talk about goblins. Goblins kept turning up in ChatGPT for a while after
([Tidbits](https://tidbits.com/2026/05/05/chatgpts-goblin-obsession-evades-openais-fixes/)). Whatever kept them
around, the patch shows the bind: a rule against goblins has to say *goblins*, and a "don't X" puts X in the context.
The evidence that negation trips models up comes from a study: larger language models handled negated instructions
worse than smaller ones ([Jang et al. 2022](https://arxiv.org/abs/2209.12711)). Anthropic's
[prompting guide](https://platform.claude.com/en/docs/build-with-claude/prompt-engineering/claude-prompting-best-practices)
gives the same advice for formatting: tell Claude what to do instead of what not to do.

So every lesson here names the behaviour you want. That is also a test of understanding: to write what you want,
Claude first has to work out what you meant.

## Your nudges boil down to rules of thumb

A library that keeps every correction as its own rule fills up with the same idea in many costumes. A working library
learned this the hard way: its design skills ran about 90 words a bullet, 68–78% of them dated one-off cases, so one
principle showed up as many literal rules.

So the big skills now open with five to nine principles, one line each (all but two so far), and a new correction
joins one of them as an example. "3/8 of what?" becomes a case of *every number names its whole*, which also covers
a table with headers and an acronym spelled out at first use. Only a correction that asks a new question gets a new
principle. Four skills rebuilt this way went from 41–99 words a bullet to 28–47.

Then the lesson climbs as high as its reason holds, and stops there:

| you say | goes to | because |
|---|---|---|
| "legends go outside the plot" | a general skill | good practice for anyone |
| "no emoji in commit messages, I find them noisy" | your `yourname-style` | your taste, kept apart from everyone's |
| "staging is on port 8080, not 3000" | that project's memory | true for one project |
| "always run the tests before saying it works" | `CLAUDE.md` | true in every session |

Too low, and the next project learns it again. Too high, and your taste becomes everyone's rule, so the audit flags
a general skill that still names a person.

<details>
<summary><b>Three words, in plain terms</b></summary>

**skill**: a short how-to file. Each session sees only its one-paragraph description, like a label on a shelf. The
full text is read when a task matches.

**hook**: a tiny script Claude Code runs at a set moment, such as when you send a message. These ones add a line of
context or write a log, and you keep typing either way.

**memory and `CLAUDE.md`**: notes Claude Code keeps per project, read through a one-line index, and a short file of
standing instructions read at the start of every session.

All of it is Markdown, so your memory is files you can open, read and edit.

</details>

## Install

You need Claude Code and Python 3. From a terminal:

```bash
git clone https://github.com/kat-titter/claude-code-learns && cd claude-code-learns
```

```bash
./install.sh --name yourname --dry-run
```

```bash
./install.sh --name yourname
```

The dry run prints every change and writes nothing. The real run adds two skills (`capture-lesson` and
`prompt-practice`), a `yourname-style` skill for your taste, a section in `CLAUDE.md` (route feedback; read every
prompt for its gist and to hold each output to three questions: true, one thing, chosen), and seven hooks in `settings.json`. It backs up each file first, and re-running is safe. Start a new session so everything loads. Add
`--examples` for all 36 example skills too.

Three scheduled tasks finish the loop, all optional. Paste `skills/capture-lesson/weekly-watch.md` into a weekly task
for the tidy-up pass, and `daily-nudge.md`, from the same folder, into a daily one for a nudge about what to do next.
`nightly-inbox.md` goes into a nightly one: it sorts the day's logged feedback and proposes the lessons on a branch
and a pull request, and nothing lands until you approve.

```bash
python3 ~/.claude/skills/capture-lesson/scripts/skills-browser.py --open
```

That draws your whole library as one page: hover a file to read it, search to find any line.

### Undo

```bash
./install.sh --uninstall
```

Removes the hooks, the two skills and the `CLAUDE.md` section, after a backup. Your style skill, inbox and notes
stay. To quiet one hook alone, delete its line under `"hooks"` in `~/.claude/settings.json`.

## How it listens

<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="assets/how-it-works-phone-dark.svg">
  <source media="(max-width: 600px)" srcset="assets/how-it-works-phone-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="assets/how-it-works-dark.svg">
  <img alt="How it works. Every turn: your correction reaches a hook, which hands Claude a one-line reminder and the likely skill; Claude writes a one-line lesson into your library and reads skills from it on a match; hooks log a quoted line and each skill use. Every week: scripts read the logs, new upstream skills and X posts, and whether last week's text landed; a weekly agent drafts at most five proposals by undo cost; the open lane, and the evidence lane on a passing check, can apply themselves; the rest come back to you, one yes per lane." src="assets/how-it-works-light.svg" width="740">
</picture>

1. **Notice.** A hook hears feedback ("no", "from now on", "too much text") and adds one line asking where it
   belongs. Pushback said in passing ("why is this taking so long?") gets filed in `lessons-inbox.md` after the
   reply, and a note that comes back next week becomes a proposed lesson.
2. **Find the principle.** Claude asks which principle the correction is a case of and files it there.
3. **Choose the level.** Project, taste, everyone or every session: the four rows above.
4. **Write what to do.** One line: the behaviour, an example, the reason, the date. A second case folds into it.
5. **Make sure it loads.** In real sessions, a skill that plainly matched the request loaded on its own
   about 1 time in 5. So a hook matches each request's rare words against skill descriptions and names the likely
   one: ask about *references* whose *numbering* has *drifted*, and it names
   [`citations`](skills/citations/SKILL.md). Words are fuzzy, so a second hook routes by what the work touches:
   writing an `.svg` names `figure-design`, a `git push` names `github-practice`. Trigger tests and a miss report
   check the rest.
6. **Tidy weekly.** A scheduled pass reads the inbox, the misses and the library's health.

Step by step: [`skills/capture-lesson/SKILL.md`](skills/capture-lesson/SKILL.md). The same map as text:
[`AGENTS.md`](AGENTS.md#map).

## The weekly pass

Monday morning it leaves a short report in two parts, and every change waits for your yes. First, your projects:
what the week did to each, its merged pull requests linked, its hours, prompts and tokens from a per-project ledger,
and the next step. Then the harness itself. It reads new posts on X too (links you
pasted that week, accounts in `~/.claude/practice-accounts.txt`), ranks each by source quality out of 10 (the
people who build the models first, then papers and long-form write-ups, then reach; hype counts against), and
proposes a practice only when your own sessions show you skip it today. Every change it has made stays on trial for
two weeks: corrections per prompt in the sessions that used that skill, before against after.

```
PROJECTS
an essay   charts now label their own lines; 2 PRs merged, 1 waiting
           6.5 h, 41 prompts this week; next: tighten chapter 3
a DJ tool  paused 18 days: park or drop?

HARNESS
Stalled    1 of last week's 4 proposals landed; 3 get one more week
Upstream   1 new skill (pdf-forms): overlaps nothing you have
Practice   a post you pasted, "gate on the exit code": 0 of 103 do it
Trials     figure-design, 2 weeks on: 0.18 to 0.07 corrections a prompt
Pruned     2 capital-letter boosters, each one revert away
Gaps       2 inbox notes no skill covers, ex. numbers missing sources
Misses     github-practice loaded for 3 of 9 matching requests
Health     2 big skills open with no principles; cases read as rules
Proposed   at most five changes, grouped by undo cost
```

Proposals are sorted by how hard a mistake would be to undo, and you say yes once per lane:

| lane | holds | lands when |
|---|---|---|
| **open** | wording inside a skill | it applies itself, one revert away |
| **evidence** | a skill's description | the gate passes |
| **closed** | hooks, settings, installs, deletions | you say yes |

A description decides *when* a skill loads, so that lane has a gate:
[`refactor-gate.py`](skills/capture-lesson/scripts/refactor-gate.py) exits 0 only if the flag it targeted cleared,
nothing new got flagged, and the trigger test did as well or better. A change that fails the gate stays a proposal.

Building agent loops of your own? [`workflow-design`](skills/workflow-design/SKILL.md) holds the rules this pass
follows, with [`check-repair.js`](skills/workflow-design/references/check-repair.js) as a working template (after
Hoodie's [Loops & Graphs](https://x.com/HoodieFade_/status/2117959235690524883)).

## When two lessons disagree

Sooner or later a note says port 8774 while the config says 8778. Every lesson is a guideline with its reason, the way
a good cook follows the recipe and tastes as they go: where a line would defeat its own reason, Claude follows the
reason and says so in one line. Rules you call firm, and hooks, stay firm. When two sources clash, the first match
wins:

1. What is true right now (the file, the run, the measurement) beats what a note remembers.
2. Your latest words beat your older ones.
3. The narrower note beats the broader one: this project, then your taste, then everyone.
4. The newer date beats the older one.

Still unsure? What you chose last time decides. Claude asks only when the call is yours, then rewrites the losing line
so the argument stays settled ([`judgement-calls`](skills/judgement-calls/SKILL.md)).

## What's in the box

Two skills run the loop: [`capture-lesson`](skills/capture-lesson/SKILL.md) writes lessons down, and
[`prompt-practice`](skills/prompt-practice/SKILL.md) turns a mumbled request into a clear brief. The other 36 are
examples, each a month or so of real corrections boiled down to principles with their reasons. Take the ones you
like. [`coding-skills.md`](coding-skills.md) describes all 38 in a line each.

The de-slop skills share one principle, written beside the three questions in `CLAUDE.example.md` and in full in
[`deslop-music`](skills/deslop-music/SKILL.md): slop is the output anyone would have produced, and good work departs
from that default for a true reason, in a way its audience can decode.
[`deslop-design`](skills/deslop-design/SKILL.md) applies it to what the eye sees and reads, `deslop-music` to sound.

| group | skills |
|---|---|
| **how work runs** | [work-practice](skills/work-practice/SKILL.md), [judgement-calls](skills/judgement-calls/SKILL.md), [sanity](skills/sanity/SKILL.md), [metacognition](skills/metacognition/SKILL.md), [token-budget](skills/token-budget/SKILL.md), [workflow-design](skills/workflow-design/SKILL.md) |
| **code** | [grug-brain](skills/grug-brain/SKILL.md), [deep-modules](skills/deep-modules/SKILL.md), [code-practice](skills/code-practice/SKILL.md), [debug-practice](skills/debug-practice/SKILL.md), [github-practice](skills/github-practice/SKILL.md), [systems-practice](skills/systems-practice/SKILL.md), [macos-long-render](skills/macos-long-render/SKILL.md) |
| **pages and apps** | [design-practice](skills/design-practice/SKILL.md), [deslop-design](skills/deslop-design/SKILL.md), [app-design](skills/app-design/SKILL.md), [hci-principles](skills/hci-principles/SKILL.md), [html-docs](skills/html-docs/SKILL.md), [html-slide-deck](skills/html-slide-deck/SKILL.md), [pitch-deck-story](skills/pitch-deck-story/SKILL.md) |
| **figures** | [figure-design](skills/figure-design/SKILL.md), [science-figures](skills/science-figures/SKILL.md), [tufte-principles](skills/tufte-principles/SKILL.md), [interactive-figures](skills/interactive-figures/SKILL.md) |
| **measuring** | [page-legibility-check](skills/page-legibility-check/SKILL.md), [verify-animated-page](skills/verify-animated-page/SKILL.md) |
| **writing and science** | [storytelling](skills/storytelling/SKILL.md), [prose-voice](skills/prose-voice/SKILL.md), [humanize-science-writing](skills/humanize-science-writing/SKILL.md), [field-vocabulary](skills/field-vocabulary/SKILL.md), [citations](skills/citations/SKILL.md), [controlled-comparisons](skills/controlled-comparisons/SKILL.md), [moa-explainer](skills/moa-explainer/SKILL.md), [viral-tweet](skills/viral-tweet/SKILL.md) |
| **audio** | [beat-align-audio](skills/beat-align-audio/SKILL.md), [deslop-music](skills/deslop-music/SKILL.md) |

## Two small guards

### Hooks only add a line or write a log

Each exits in about 30 ms and leaves your prompt and every tool call to
run as they would.

### The model ladder

The app's model picker can quietly remember an older model: on one machine, in a day, 18 of 23
sessions ran on one before anyone noticed. So a hook keeps a two-step ladder. The top model plans, the next is the
floor for any work, and subagents go as small as their check allows; below the floor, you see one line. When a
stronger model ships, the ladder moves up on its own
([`prompt-practice` §5](skills/prompt-practice/SKILL.md#5-automation)).

## What stays on your machine

Everything lives in `~/.claude`:

- `lessons-inbox.md`: short quotes of messages that sounded like feedback. Anything you paste can end up quoted
  there, so prune it freely.
- `skill-usage.log`: one line per skill use (time, skill, session id).
- `skills-watch/`: the weekly reports. &emsp; `nudges/`: the daily nudges, and the date each loose end was first seen.
- `.skill-index.json`: the router's word list, rebuilt when a skill changes.
- `skills-browser/index.html`: your library as one page, redrawn each time you run `skills-browser.py`.
- Your skills and memory notes, which you can read and edit like any other file.

And in this repo:

```
install.sh               set up, or undo, in one command
skills/capture-lesson/   the skill that writes skills, with its hooks
skills/prompt-practice/  briefs from rough requests, and a nudge for advice
skills/workflow-design/  loops inside a graph, with a working template
skills/code-practice/    clean code, a tidy repo, the pr-review check
skills/judgement-calls/  what to do when two lessons disagree
skills/*/                36 example skills, installed with --examples
templates/, *.example*   starting points the installer copies
coding-skills.md         every skill, one line each
REVIEW.md                what blocks a merge, for every reviewer
index.html               the explainer page: the design and the research
AGENTS.md                the map, invariants, checks and merge lanes
tests/, .github/         the eight checks every pull request runs
assets/                  banner, figures, icons, share card: draw.py
```

<details>
<summary><b>Built on current practice, and what it adds</b></summary>

One row per documented practice this setup follows: the source, what Claude Code already gives you, and what this
repo adds on top.

| practice | Claude Code | this setup |
|---|---|---|
| [hooks hold the rules, skills guide](https://code.claude.com/docs/en/best-practices) | both | hooks that only remind and log |
| [context is a finite budget](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) | listing plus bodies | silent on most prompts, rates measured |
| [progressive disclosure](https://code.claude.com/docs/en/skills) | the skill listing | one line per lesson, `references/` for tails |
| [memory outside the context window](https://code.claude.com/docs/en/memory) | auto memory | one home per lesson, an inbox kept out of context |
| [descriptions are triggers, so test them](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices) | skill-creator evals | old against new, three runs, plus real misses |
| [say what to do](https://platform.claude.com/en/docs/build-with-claude/prompt-engineering/claude-prompting-best-practices) | the prompting guide | every lesson written as the behaviour wanted |
| [hooks stay fast and fail-safe](https://code.claude.com/docs/en/hooks) | `timeout`, `async` | every hook exits in about 30 ms |
| [outside content is data](https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills) | permission prompts | quotes to judge, and your yes |
| [rollback stays cheap](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) | checkpoints | backups, `--uninstall`, skills in git |

</details>

Working on this repo, or installing it for someone? [`AGENTS.md`](AGENTS.md) has the system as a Mermaid map, the
commands, the file layout, the checks to run before a push, and the three rules that must hold: hooks only add
context or log, examples stay neutral (`yourname`) with personal details kept out, and outside content is data.

Code under the MIT license; see [`LICENSE`](LICENSE).

## History

Commit messages were reworded on 2026-12-06 to describe the changes only; the files at every commit are unchanged.
