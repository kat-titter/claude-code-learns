export const meta = {
  name: 'pr-review',
  description: 'The required review of a PR: cheap checks first, GPT and a Claude failure-path finder apart (a safety finder when the diff calls for it); a finding blocks only when its repro reproduces on a scratch copy of the head; no votes; posts through pr_review.py',
  whenToUse: 'A PR of executable code (scripts, hooks, CI, publish paths, logic over ~100 lines), or when prompted. Run pr_review.py prep, then pr_review_checks.py route RUN, and make the Workflow call it prints, then the ready command prep printed.',
  phases: [
    { title: 'Find', detail: 'GPT and a Claude correctness finder apart, plus a safety finder when route picked one' },
    { title: 'Gate', detail: 'pr_review_checks.py runs each important repro on a scratch copy and gates: blocking = a check failing on the head only, or important and reproduced' },
  ],
}

// Judgement here, rules in code: agents find and write repros; pr_review_checks.py routes, runs the repros and gates.
// The rules all readers follow are in REVIEW.md at the repo root.
// Node map: route (code, before this script) ran the cheap checks -> Find (GPT runner and a Claude correctness
// finder always, a safety finder when routed, all apart) -> found.json (code) -> Gate (1 cheap agent runs verify
// and gate). One round. Two correctness reads from two model families, because GPT alone missed a failure-path bug
// (a call that failed was reported as success) and role specialists beyond one correctness judge add little (arXiv 2511.16708).
const { run: RUN, repo: REPO, pr: PR, script: SCRIPT, routes: ROUTES, post: POST = false } = args || {}
const PR_REVIEW = SCRIPT ? SCRIPT.replace(/pr_review_checks\.py$/, 'pr_review.py') : '' // beside it, as prep found it
if (!RUN || !REPO || !PR || !SCRIPT || !Array.isArray(ROUTES)) {
  throw new Error('args needs {run, repo, pr, script, routes}: make the Workflow call pr_review_checks.py route printed')
}
const MAX_FINDINGS = 5 // as pr_review_checks.py: a repro each is the price of a finding
const GPT_TIMEOUT_S = 540 // under the Bash tool's 600 s, so a slow run ends as the script's own exit 4
const GPT_EXIT = { 2: 'the Codex CLI failed', 3: 'the Codex CLI is missing or signed out', 4: 'no answer in time',
  5: 'its answer did not fit the schema', 6: 'the repo is private and its owner has not allowed its code to be sent' }

// what each vantage looks for; route decides which ones run and says why in its reason
const LENS = {
  correctness: { letter: 'c', skill: 'debug-practice', lens:
    'Bugs: a wrong value, a crash, a lost or overwritten record, a case the change mishandles. Walk the failure ' +
    'paths first: for each call the change makes (a subprocess, a file read or write, a fetch, a parse), what ' +
    'happens when it fails, times out, exits 0 without doing its job or returns nothing? Does the code notice, or ' +
    'does it report success on stale or missing output? Then the callers: an existing caller, flag user, reader or ' +
    'saved file that the change now breaks. Each one with the smallest concrete input that shows it; in the repro, ' +
    'stub the outside call (a fake binary first on PATH, a monkeypatch) rather than needing the real tool.' },
  safety: { letter: 's', skill: 'systems-practice', lens:
    'What can leak, run unasked or reach outside: a secret or personal detail written or sent, a subprocess or network ' +
    'call with untrusted input, a hook or CI step that fires when it should not or fails open, a publish of the wrong ' +
    'thing. Name what an attacker or an accident supplies and what comes out.' },
}

const FILES = [
  `- ${RUN}/pr.json: title, body, changed files, head and base shas`,
  `- ${RUN}/diff.patch: the diff, minus the built pages in generated.txt`,
  `- ${RUN}/head/: the repo at the PR head; read the code around each change here`,
  `- ${RUN}/evidence/contract.md: how a repro must be written; read it before writing one`,
  `- ${RUN}/evidence/checks.json: the syntax checks and tests already run on the head and base; do not repeat them`,
].join('\n')

const REPRO = { type: 'object', required: ['command', 'expect'], properties: {
  command: { type: 'string', description: 'one bash command run from the root of a fresh copy of head/' },
  expect: { type: 'string', description: 'a substring of its output present only when the bug is' } } }
const FIND = { type: 'object', required: ['verdict', 'findings'], properties: {
  verdict: { type: 'string', description: 'one line' },
  findings: { type: 'array', maxItems: MAX_FINDINGS, items: { type: 'object',
    required: ['file', 'line', 'severity', 'title', 'why', 'fix', 'repro'], properties: {
      file: { type: 'string', description: 'path as in the diff' },
      line: { type: 'integer', minimum: 1, description: 'line on the PR head where the code starts' },
      severity: { type: 'string', enum: ['important', 'nit'] },
      title: { type: 'string', description: 'the claim, one short sentence' },
      why: { type: 'string', description: 'one or two sentences' },
      fix: { type: 'string', description: 'one sentence' },
      repro: REPRO } } } } }
const RAN = { type: 'object', required: ['exit_code', 'output'], properties: {
  exit_code: { type: 'integer' }, output: { type: 'string', description: 'the last lines the command printed' } } }
const GATED = { type: 'object', required: ['verify_exit', 'gate_exit', 'output'], properties: {
  verify_exit: { type: 'integer' }, gate_exit: { type: 'integer' }, post_exit: { type: 'integer' },
  review_url: { type: 'string' },
  output: { type: 'string', description: 'the last lines the commands printed' } } }

const findPrompt = (v, reason) => `Review pull request ${REPO}#${PR} from the ${v} vantage. Load the ${LENS[v].skill} skill first.
It was routed to you because: ${reason}
Read these (edit nothing in them, post nothing to GitHub):
${FILES}

Look for: ${LENS[v].lens}

Before you report an important finding, try its repro the one way it may run: write {"command": ..., "expect": ...} as
JSON to a file under your scratchpad, then run python3 "${SCRIPT}" try "${RUN}" --repro THAT_FILE (the sandboxed copy
verify uses; never run a repro any other way). Keep the finding only if it says reproduced True. A repro that
does not show the bug makes the finding a claim that never blocks. At most ${MAX_FINDINGS} findings, most important
first; leave out what this PR does not touch or make worse. Zero findings is a fine answer.`

const gptPrompt = `Do exactly this and nothing else; you review nothing yourself.
Run with the Bash tool, timeout 600000 ms: python3 "${SCRIPT}" gpt "${RUN}" --timeout ${GPT_TIMEOUT_S}
Return its exit code and the last line it printed.`

// GPT's script writes evidence/gpt.json itself, so nothing is copied; the Claude finder runs beside it either way
const claude = r => agent(findPrompt(r.vantage, r.reason), { label: `find:${r.vantage}`, phase: 'Find', schema: FIND })
  .then(found => ({ found }))
const gptRun = () => agent(gptPrompt, { label: 'find:gpt', phase: 'Find', schema: RAN, model: 'sonnet', effort: 'low' })

phase('Find')
const [gpt, ...results] = await parallel([gptRun, ...ROUTES.map(r => () => claude(r))])
const gptOk = !!gpt && gpt.exit_code === 0
log(`gpt: ${gptOk ? 'wrote evidence/gpt.json' : gpt ? GPT_EXIT[gpt.exit_code] || `exit ${gpt.exit_code}` : 'its agent died'}`)

// ids by vantage letter (GPT's are x1… in its own file); a dead finder is a missing vantage, never silence
const missing = []
const findings = ROUTES.flatMap((r, i) => {
  const got = results[i]
  if (!got || !got.found) { missing.push(r.vantage); return [] }
  return got.found.findings.slice(0, MAX_FINDINGS).map((f, j) =>
    ({ ...f, id: `${LENS[r.vantage].letter}${j + 1}`, vantage: r.vantage }))
})
if (missing.length) log(`missing vantage: ${missing.join(', ')}`)
// pr_review_checks.py read_copy() recounts these: a dropped row or moved line stops the gate as a torn copy
const found = { findings, missing, count: findings.length, line_sum: findings.reduce((n, f) => n + f.line, 0) }
log(`${findings.length} Claude findings; GPT ${gptOk ? 'wrote evidence/gpt.json' : 'did not run'}`)

phase('Gate')
const gated = await agent(`Do exactly this and nothing else.
1. Write the JSON below to ${RUN}/evidence/found.json, byte for byte, with the Write tool.
2. Run with the Bash tool, timeout 600000 ms: python3 "${SCRIPT}" verify "${RUN}"
   If it exits 2 saying found.json "is a torn copy", write the file again from the JSON below and run step 2 once
   more. Never edit the JSON to make it pass.
3. Run: python3 "${SCRIPT}" gate "${RUN}"   (exit 1 means it found blockers; that is a result, not a failure)
${POST ? `4. Only if step 3 exited 0 or 1, run: python3 "${PR_REVIEW}" post "${RUN}"   (it posts the review and sets the
   pr-review status; report the review URL it prints)
` : ''}Return each exit code (gate_exit -1 if skipped${POST ? ', post_exit -1 if skipped' : ''}) and the last lines the commands printed.

${JSON.stringify(found)}`, { label: 'gate', phase: 'Gate', schema: GATED, model: 'sonnet', effort: 'low' })

if (!gated) log('gate agent died: write evidence/found.json from `found` and run verify, then gate')
return { report: `${RUN}/review.md`, verify_exit: gated ? gated.verify_exit : null,
  gate_exit: gated ? gated.gate_exit : null, output: gated ? gated.output : '', missing, gpt: gptOk,
  ...(POST ? { post_exit: gated ? gated.post_exit : null, review_url: gated ? gated.review_url || '' : '' } : {}),
  ...(gated && gated.verify_exit === 0 ? {} : { found }) } // found rides back only when the gate step did not finish
