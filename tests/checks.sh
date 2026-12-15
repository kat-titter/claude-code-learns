#!/bin/sh
# The program checks every pull request runs (.github/workflows/checks.yml runs each as its own job).
#   sh tests/checks.sh                  run them all, print ok or FAIL per check, exit 1 if any failed
#   sh tests/checks.sh audit install    run some: python audit install watch check-repair mermaid privacy
# Each check is a command that exits non-zero when something broke; nothing here asks a model. The mermaid check
# fetches @mermaid-js/mermaid-cli and a headless Chrome through npx the first time (about 200 MB).
ALL="python audit install watch check-repair mermaid privacy formatting"
S=skills/capture-lesson/scripts
MMDC=@mermaid-js/mermaid-cli@11.17.1
say() { printf '%s\n' "$*"; }
# seed_skill DIR NAME DESCRIPTION BODY: one skill folder with frontmatter the rubric reads, for the seeded checks
seed_skill() { mkdir -p "$1/$2"; printf -- '---\nname: %s\ndescription: %s\nwhen_to_use: never\n---\n%s\n' "$2" "$3" "$4" > "$1/$2/SKILL.md"; }
# seed_big_skill DIR: a skill named big, past BIG_SKILL_LINES, that opens with no principles (the audit's advice case)
seed_big_skill() {
  n=$(sed -n 's/^BIG_SKILL_LINES = \([0-9]*\).*/\1/p' "$S/audit-skills.py")
  seed_skill "$1" big "A long seeded skill with no principles at its top, which the audit advises on and must never flag" \
    "$(printf '## Gotchas\n'; i=0; while [ $i -lt $((n + 10)) ]; do printf -- '- **rule %s** with case %s.\n' $i $i; i=$((i+1)); done)"
}
SELF=$(cd "$(dirname "$0")" && pwd)/checks.sh   # before the cd, so a relative $0 still finds it
cd "$(dirname "$0")/.." || exit 1

# count settings.json hook entries that run one of our scripts
our_hooks() { python3 -c 'import json,sys; h=json.load(open(sys.argv[1])).get("hooks",{}); print(sum("/scripts/" in json.dumps(e) for v in h.values() for e in v))' "$1"; }

one() {
  case "$1" in
  python)   # every script parses (Python compiles, shell passes bash -n); code_audit.py flags a seeded repo on
            # four rules and passes a clean one; and the router's skill pick fires only where no skill has loaded:
            # tool definitions and a quoted mention do not count as a load; pr-review's status and draft rules, its
            # merge gate (through a fake gh), its checks, router, repro sandbox and gate, GPT's exits (on a fake
            # codex), the bench matcher and its hook's command parser and head rule pass their self-tests, and so do the model ladder and the prompt nudge, whose piped JSON gets the advice note on a
            # lowercase advice prompt and nothing on harness text; the drift reporter passes its own fixture (it needs no
            # installed library)
    python3 -m py_compile skills/*/scripts/*.py
    python3 skills/code-practice/scripts/pr_review_test.py >/dev/null
    python3 skills/code-practice/scripts/pr_review_checks_test.py >/dev/null
    python3 skills/code-practice/scripts/pr_review_gpt_test.py >/dev/null
    python3 skills/code-practice/scripts/pr_review_bench.py --self-test >/dev/null
    python3 skills/code-practice/scripts/pr-review-hook.py --test >/dev/null
    python3 skills/prompt-practice/scripts/model-guard.py --test >/dev/null
    python3 skills/prompt-practice/scripts/prompt-nudge.py --test >/dev/null
    N=skills/prompt-practice/scripts/prompt-nudge.py
    o=$(printf '%s' '{"prompt": "should i repot the fern now"}' | python3 "$N")
    case "$o" in *Terse*) say "prompt-nudge still guesses terse: $o"; return 1 ;; *'Advice question'*) ;; *) say "prompt-nudge lost its advice note: $o"; return 1 ;; esac
    o=$(printf '%s' '{"prompt": "<system-reminder> should i merge this"}' | python3 "$N")
    [ -z "$o" ] || { say "prompt-nudge nudged harness text: $o"; return 1; }
    python3 skills/code-practice/scripts/py_style_test.py >/dev/null
    python3 skills/code-practice/scripts/slop_check_test.py >/dev/null
    python3 skills/code-practice/scripts/code_audit.py --test >/dev/null
    python3 skills/github-practice/scripts/secret-scan.py --test >/dev/null
    python3 skills/code-practice/scripts/slop_check.py skills tests assets >/dev/null
    for f in skills/*/scripts/*.sh; do bash -n "$f"; done
    python3 tests/drift.py --test
    A=skills/code-practice/scripts/code_audit.py
    r=$(mktemp -d); git init -q "$r"
    printf '# seeded\nSee [the guide](docs/missing.md).\n' > "$r/README.md"
    { echo 'def long():'; i=0; while [ $i -lt 61 ]; do echo "    x$i = $i"; i=$((i+1)); done; echo '# y = long()'; } > "$r/run_v2.py"
    git -C "$r" add -A
    o=$(python3 "$A" "$r" --detail 9) && { say "code_audit passed a seeded repo"; return 1; }
    for rule in focus front clutter legend; do
      case "$o" in *"  $rule "*) ;; *) say "code_audit missed $rule:"; say "$o"; return 1 ;; esac
    done
    r=$(mktemp -d); git init -q "$r"
    printf '# clean\nRun `ok.py`.\n' > "$r/README.md"; printf '"""Say hello."""\nprint("hello")\n' > "$r/ok.py"
    git -C "$r" add -A
    python3 "$A" "$r" >/dev/null || { say "code_audit flagged a clean repo:"; python3 "$A" "$r"; return 1; }
    # a backticked path in a folder the repo's own .gitignore ignores passes (build/, cache/, a plain `out`, data/*
    # beside a kept .gitkeep), as does a line marked gitignored; a link into an ignored folder, a path only
    # .git/info/exclude covers, paths only file rules cover (*.png, **/*.jpg, /review/gone.gif) and a path under a
    # negated folder (!logs/) are each named as missing
    printf 'build/\ncache/\nout\ndata/*\n!data/.gitkeep\n*.png\n**/*.jpg\n/review/gone.gif\nlogs/\n!logs/\n' > "$r/.gitignore"
    printf 'secret/\n' >> "$r/.git/info/exclude"; mkdir -p "$r/data" && touch "$r/data/.gitkeep"
    clean='# clean\nRun `ok.py`; it writes `build/out.html` and `out/page.html`, fills `results/cache/` and `data/raw.csv`.\nShots, gitignored: `shots/a.png`.\n'
    printf "$clean" > "$r/README.md"; git -C "$r" add -A
    python3 "$A" "$r" >/dev/null || { say "code_audit flagged a path .gitignore covers:"; python3 "$A" "$r"; return 1; }
    for ref in build/y.html secret/z.txt review/gone.png review/x.jpg review/gone.gif logs/today.txt; do
      case "$ref" in build/*) line="[x]($ref)" ;; *) line="\`$ref\`" ;; esac
      { printf "$clean"; printf '%s\n' "$line"; } > "$r/README.md"; git -C "$r" add -A
      case "$(python3 "$A" "$r" --detail 9)" in *"names $ref,"*) ;; *) say "code_audit did not name $ref as missing"; return 1 ;; esac
    done
    t=$(mktemp -d)
    printf '%s\n' '{"tools":[{"name":"Skill","description":"Invoke a skill"}]}' > "$t/defs.jsonl"
    printf '%s\n' '{"type":"user","message":{"content":[{"type":"text","text":"a regex: \"Base directory for this skill\""}]}}' > "$t/quoted.jsonl"
    printf '%s\n' '{"type":"assistant","message":{"content":[{"type":"tool_use","id":"t1","name":"Skill","input":{"skill":"x"}}]}}' > "$t/called.jsonl"
    printf '%s\n' '{"type":"user","message":{"content":[{"type":"text","text":"Base directory for this skill: /x"}]}}' > "$t/typed.jsonl"
    got=
    for c in defs quoted called typed; do
      for q in 'make the readme better and check it all still holds up' continue; do
        o=$(printf '{"prompt": "%s", "transcript_path": "%s"}' "$q" "$t/$c.jsonl" | python3 "$S/skill-router.py")
        case "$o" in *'Skill pick'*) got="$got $c:${q%% *}" ;; esac
      done
    done
    # a typed prompt behind the app's <system-reminder> block still gets its pick (the block is stripped first)
    o=$(printf '{"prompt": "<system-reminder>Linked sessions now</system-reminder>\\nmake the readme better and check it all still holds up", "transcript_path": "%s"}' "$t/defs.jsonl" | python3 "$S/skill-router.py")
    case "$o" in *'Skill pick'*) ;; *) say "skill pick stayed silent behind a system-reminder block"; return 1 ;; esac
    # feedback with no skill edit after it waits (1); an edit to a skill file after it clears the count (0)
    printf '%s\n' '{"type":"user","message":{"content":"no, from now on keep legends outside the plot"}}' > "$t/open.jsonl"
    cp "$t/open.jsonl" "$t/shut.jsonl"
    printf '%s\n' '{"type":"assistant","message":{"content":[{"type":"tool_use","name":"Edit","input":{"file_path":"/x/skills/a/SKILL.md"}}]}}' >> "$t/shut.jsonl"
    [ "$(python3 "$S/feedback-nudge.py" --open "$t/open.jsonl") $(python3 "$S/feedback-nudge.py" --open "$t/shut.jsonl")" = "1 0" ] \
      || { say "feedback-nudge --open miscounted waiting feedback"; return 1; }
    python3 "$S/inbox-triage.py" --test >/dev/null
    [ "$got" = " defs:make quoted:make" ] || { say "skill pick fired for:$got (want: defs:make quoted:make)"; return 1; } ;;
  audit)    # the skill library passes its own audit with no flag at all; a big seeded skill with no principles
            # gets advice, and the refactor gate, which reads --json, never counts it as a flag
    python3 "$S/audit-skills.py" --strict skills
    # a gotcha grown past 60 words draws advice; a short trigger-and-fix line draws none
    python3 -c 'import importlib.util as u, sys
s = u.spec_from_file_location("a", sys.argv[1] + "/audit-skills.py"); a = u.module_from_spec(s); s.loader.exec_module(a)
grown = ["## Gotchas", "- " + "word " * 61, "- A miss as it looks: the fix (§1).", "## 1. Next"]
assert "1 of 2 gotchas" in a.gotcha_note(grown), a.gotcha_note(grown)
assert a.gotcha_note(grown[:1] + grown[2:]) is None' "$S"
    r=$(mktemp -d); seed_big_skill "$r"
    python3 -c 'import importlib.util as u, json, subprocess, sys
s = u.spec_from_file_location("g", sys.argv[1] + "/refactor-gate.py"); g = u.module_from_spec(s); s.loader.exec_module(g)
v = json.loads(subprocess.run([sys.executable, sys.argv[1] + "/audit-skills.py", sys.argv[2], "--json"],
                              capture_output=True, text=True).stdout)
advice = v["skills"].get("big", {}).get("advice", [])
bad = [k for k in g.audit(sys.argv[2], "big", "none-style")[0] if "no principles" in k]
sys.exit("the audit gave the big seed no advice" if not any(a.startswith("no principles") for a in advice) else
         f"the refactor gate counted advice as a flag: {bad}" if bad else 0)' "$S" "$r"
    # a booster and a verification ritual are flagged; the same words quoted, or in lower case, are not
    r=$(mktemp -d)
    seed_skill "$r" hob "A seeded skill holding structure current models need less, which the audit must flag" \
      "$(printf '## Gotchas\n- IMPORTANT: read the spec.\n- Double-check your work before replying.\n- An important detail, "MUST" quoted.\n')"
    o=$(python3 "$S/audit-skills.py" "$r")
    case "$o" in *'2 line(s) of structure current models need less'*) ;; *) say "the audit missed the boosters and rituals"; return 1 ;; esac
    # a dated chat quote is flagged even when it wraps; a UI label after a date is not
    r=$(mktemp -d)
    seed_skill "$r" cq "A seeded skill holding one dated chat quote, which the audit must flag as a chat quote" \
      "$(printf '## Gotchas\n- A case (a deck, 2026-10-26: "make it\n  pop").\n- A label (2026-10-25). **Per what**: "about 3 s".\n')"
    o=$(python3 "$S/audit-skills.py" "$r")
    case "$o" in *'1 dated chat quote(s)'*) ;; *) say "the audit missed the dated chat quote, or flagged the label"; return 1 ;; esac ;;
  install)  # the installer parses, a dry run writes nothing, a real run installs, re-runs and undoes in a temp HOME
    sh -n install.sh
    h=$(mktemp -d)
    env -u CLAUDE_CONFIG_DIR HOME="$h" ./install.sh --name ci --dry-run
    [ -z "$(ls -A "$h")" ] || { say "the dry run wrote files:"; ls -A "$h"; return 1; }
    env -u CLAUDE_CONFIG_DIR HOME="$h" ./install.sh --name ci >/dev/null
    n=$(our_hooks "$h/.claude/settings.json"); [ "$n" = 11 ] || { say "install added $n hooks, want 11"; return 1; }
    grep -q capture-lesson "$h/.claude/CLAUDE.md" || { say "install wrote no routing to CLAUDE.md"; return 1; }
    o=$(env -u CLAUDE_CONFIG_DIR HOME="$h" ./install.sh --name ci)   # in $(), so a failing re-run stops the check
    case "$o" in *'hooks: nothing to add'*) ;; *) say "a re-run added hooks again"; return 1 ;; esac
    env -u CLAUDE_CONFIG_DIR HOME="$h" ./install.sh --uninstall >/dev/null
    n=$(our_hooks "$h/.claude/settings.json"); [ "$n" = 0 ] || { say "uninstall left $n hooks"; return 1; }
    for s in capture-lesson prompt-practice; do [ ! -e "$h/.claude/skills/$s" ] || { say "uninstall left $s"; return 1; }; done
    [ ! -e "$h/.claude/CLAUDE.md" ] || { say "uninstall left the CLAUDE.md install wrote"; return 1; }
    h=$(mktemp -d); mkdir "$h/.claude"; printf '# mine\n- a rule of my own\n' > "$h/.claude/CLAUDE.md"   # a CLAUDE.md you already had
    env -u CLAUDE_CONFIG_DIR HOME="$h" ./install.sh --name ci >/dev/null
    env -u CLAUDE_CONFIG_DIR HOME="$h" ./install.sh --uninstall >/dev/null
    [ "$(cat "$h/.claude/CLAUDE.md")" = "$(printf '# mine\n- a rule of my own')" ] || { say "uninstall did not give back your CLAUDE.md:"; cat "$h/.claude/CLAUDE.md"; return 1; } ;;
  watch)    # the routine scripts run: skills-watch writes its report offline, loose-ends passes its self-test and
            # scans read only, practice-watch ranks sources by quality, harness-trials judges fixed trials,
            # skills-browser draws the library as one page
    h=$(mktemp -d)
    env -u CLAUDE_CONFIG_DIR HOME="$h" python3 "$S/skills-watch.py" --skills skills --out "$h/out" --upstream
    [ -s "$h/out/$(date +%Y-%m-%d).md" ] || { say "skills-watch wrote no report"; return 1; }
    # a big skill with no principles reaches the report's Health through the audit's own block
    seed_big_skill "$h/seed"
    env -u CLAUDE_CONFIG_DIR HOME="$h" python3 "$S/skills-watch.py" --skills "$h/seed" --out "$h/seedout" --upstream
    w="$h/seedout/$(date +%Y-%m-%d).md"
    grep -q 'big\*\*: .*no principles' "$w" || { say "the weekly report lost the audit's no-principles note"; return 1; }
    env -u CLAUDE_CONFIG_DIR HOME="$h" python3 "$S/loose-ends.py" --test
    o=$(env -u CLAUDE_CONFIG_DIR HOME="$h" python3 "$S/loose-ends.py" --no-gh --no-state --roots "$h")
    case "$o" in '# Loose ends'*) ;; *) say "loose-ends printed no report"; return 1 ;; esac
    python3 "$S/skills-browser.py" --repo skills --out "$h/browser.html"
    grep -q '"path": "capture-lesson/SKILL.md"' "$h/browser.html" || { say "skills-browser drew no capture-lesson"; return 1; }
    env -u CLAUDE_CONFIG_DIR HOME="$h" python3 "$S/practice-watch.py" --help >/dev/null
    python3 "$S/practice-watch.py" --self-test     # a lab's long-form post outranks a paper, a hot take, then hype
    python3 "$S/harness-trials.py" --self-test     # helping, hurting and too early on fixed sessions
    python3 "$S/touch-router.py" --test            # edits and commands route by touch; reads and repeats stay quiet
    python3 skills/token-budget/scripts/project-ledger.py --test   # idle gaps capped; ongoing vs paused
    python3 "$S/report-email.py" --test             # PR citations link out; the figure ranks and scales
    env -u CLAUDE_CONFIG_DIR HOME="$h" python3 "$S/harness-trials.py" --skills "$h/none" >/dev/null
    env -u CLAUDE_CONFIG_DIR HOME="$h" python3 "$S/feed-trends.py" --help >/dev/null
    python3 skills/html-docs/scripts/pdf-print-check.py --help >/dev/null ;;   # readable without PyMuPDF installed
  check-repair)   # the Workflow template and the pr-review workflow, run against stub agents
    node --version
    node tests/check-repair.test.mjs
    node skills/code-practice/scripts/pr-review.test.mjs ;;
  mermaid)  # every Mermaid block in README.md and AGENTS.md renders; a block that fails to parse fails here
    out=$(mktemp -d)
    for f in README.md AGENTS.md; do
      want=$(grep -c '^```mermaid' "$f" || true)   # grep -c exits 1 on a count of 0
      [ "$want" -gt 0 ] || { say "$f: no Mermaid blocks"; continue; }
      npx -y "$MMDC" -p tests/puppeteer.json -q -i "$f" -o "$out/$f"
      got=$(ls "$out" | grep -c "^${f%.md}-[0-9]*\.svg$" || true)
      [ "$got" = "$want" ] || { say "$f: $want Mermaid blocks, $got rendered"; return 1; }
      say "$f: $got Mermaid block(s) rendered"
    done ;;
  privacy)  # no email, home path or private word in a tracked file, and the prose mode a PR body is checked with
    python3 tests/privacy.py --test
    b=$(mktemp); printf 'a home path /%s/someone/x leaks here\n' Users > "$b"
    python3 tests/privacy.py --text "$b" >/dev/null && { say "privacy --text passed a leaking body"; rm -f "$b"; return 1; }
    rm -f "$b"
    python3 tests/privacy.py
    python3 skills/github-practice/scripts/secret-scan.py . >/dev/null ;;
  formatting)  # nothing public wraps where wrapping breaks a column layout
    python3 tests/formatting.py --test
    python3 tests/formatting.py ;;
  *) say "unknown check: $1 (checks: $ALL)"; return 2 ;;
  esac
}

# each check runs in its own process so set -e holds inside it (an `if` or `||` around a function turns it off)
if [ "${1:-}" = --one ]; then
  set -e
  [ -z "${CI:-}" ] || set -x   # in CI, trace each command, so a check that stops silently names its last command
  one "$2"; exit
fi
[ $# -gt 0 ] || set -- $ALL
failed=
for c; do
  if sh "$SELF" --one "$c"; then say "ok    $c"; else say "FAIL  $c"; failed="$failed $c"; fi
done
[ -z "$failed" ] || { say "failed:$failed"; exit 1; }
