// Runs pr-review.js against stub agents: which finders run, the found.json it hands over, and the gate's verdict.
//   node pr-review.test.mjs      exits 1 with the failing assertion, 0 when every case holds
// Stubs as the Workflow runtime behaves: agent() returns null for a dead agent; parallel() maps a throw to null.
// The found.json cases end in the real `pr_review_checks.py verify` and `gate`, so the hand-over is judged by its reader.
import { mkdtempSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { tmpdir } from 'node:os'
import { fileURLToPath } from 'node:url'
import assert from 'node:assert/strict'

const src = readFileSync(new URL('./pr-review.js', import.meta.url), 'utf8')
const body = "'use strict';\n" + src.replace(/^export const meta =/m, 'const meta =')
const AsyncFunction = (async () => {}).constructor
const run = new AsyncFunction('agent', 'parallel', 'phase', 'log', 'args', body)
const parallel = thunks => Promise.all(thunks.map(t => t().catch(() => null)))
const SCRIPT = fileURLToPath(new URL('./pr_review_checks.py', import.meta.url))

const route = (...vs) => vs.map(v => ({ vantage: v, reason: `because ${v}` }))
const ARGS = { run: '/runs/o-r-7', repo: 'o/r', pr: 7, script: '/skills dir/pr_review_checks.py',
  routes: route('correctness', 'safety') }
const finding = (line, severity, command = '', expect = '') =>
  ({ file: 'a.py', line, severity, title: `t${line}`, why: 'w', fix: 'f', repro: { command, expect } })
const GATED = { verify_exit: 0, gate_exit: 0, output: 'gate: 0 blocking' }

// `gpt` is find:gpt's exit code; each Claude finder returns `finds[vantage]` (default: one nit); labels in `dead`
// answer null
async function review(args = ARGS, { gpt = 0, finds = {}, dead = [] } = {}) {
  const prompts = {}, opts = {}, logs = []
  const agent = async (prompt, o) => {
    prompts[o.label] = prompt
    opts[o.label] = o
    if (dead.includes(o.label)) return null
    if (o.label === 'find:gpt') return { exit_code: gpt, output: `gpt: exit ${gpt}` }
    if (o.label.startsWith('find:')) return { verdict: 'v', findings: finds[o.label.slice(5)] || [finding(2, 'nit')] }
    return GATED
  }
  return { out: await run(agent, parallel, () => {}, m => logs.push(m), args), prompts, opts, logs }
}

// the found.json the gate agent was told to write, as JSON
const handed = r => JSON.parse(r.prompts.gate.slice(r.prompts.gate.lastIndexOf('\n\n') + 2))

// the fixture's own fixed repros run on a machine without sandbox-exec (the Ubuntu CI runner) as if already inside
// the review's sandbox; the review itself refuses to run anything there (pr_review_checks_test.py, no_sandbox_cases)
const HAS_SANDBOX = spawnSync('sh', ['-c', 'command -v sandbox-exec']).status === 0
const FIXTURE_ENV = HAS_SANDBOX ? process.env : { ...process.env, PR_REVIEW_SANDBOXED: '1' }

// that found.json through the real verify and gate on a scratch RUN -> {gate exit, gate.json}
function gated(found, headFiles = {}) {
  const dir = mkdtempSync(`${tmpdir()}/pr-review-`)
  try {
    mkdirSync(`${dir}/head`)
    mkdirSync(`${dir}/evidence`)
    for (const [name, text] of Object.entries(headFiles)) writeFileSync(`${dir}/head/${name}`, text)
    writeFileSync(`${dir}/evidence/found.json`, JSON.stringify(found))
    const verify = spawnSync('python3', [SCRIPT, 'verify', dir], { env: FIXTURE_ENV })
    assert.equal(verify.status, 0, String(verify.stderr))
    const gate = spawnSync('python3', [SCRIPT, 'gate', dir])
    return { exit: gate.status, rows: JSON.parse(readFileSync(`${dir}/evidence/gate.json`, 'utf8')) }
  } finally {
    rmSync(dir, { recursive: true })
  }
}

const good = await review()
const correctnessOnly = await review({ ...ARGS, routes: route('correctness') })
const noGpt = await review(ARGS, { gpt: 3 })
const bothDead = await review(ARGS, { dead: ['find:gpt', 'find:correctness'] })
const safetyDead = await review(ARGS, { dead: ['find:safety'] })
const gateDead = await review(ARGS, { dead: ['gate'] })
const refused = await review({ ...ARGS, routes: undefined }).catch(e => e)
const posting = await review({ ...ARGS, post: true })
const evidence = await review(ARGS, {
  finds: { safety: [finding(4, 'important', 'cat bug.txt', 'BUG')],
    correctness: [finding(20, 'important', 'echo fine', 'BUG'), finding(5, 'nit')] } })

const cases = [
  ['args without routes are refused', () => assert.match(String(refused), /args needs \{run, repo, pr, script, routes\}/)],
  ['GPT runs pr_review_checks.py gpt from the script path given, on a cheap model', () => {
    assert.match(good.prompts['find:gpt'], /python3 "\/skills dir\/pr_review_checks\.py" gpt "\/runs\/o-r-7" --timeout \d+/)
    assert.deepEqual([good.opts['find:gpt'].model, good.opts['find:gpt'].effort], ['sonnet', 'low'])
  }],
  ['GPT at exit 0: the Claude correctness finder still runs beside it; GPT writes its own file (nothing copied)', () => {
    assert.ok('find:correctness' in good.prompts)
    assert.deepEqual(handed(good).findings.map(f => f.vantage), ['correctness', 'safety'])
    assert.equal(good.out.gpt, true)
  }],
  ['a correctness-only route spends three agents: GPT, the Claude finder and the gate', () =>
    assert.deepEqual(Object.keys(correctnessOnly.prompts).sort(), ['find:correctness', 'find:gpt', 'gate'])],
  ['GPT at exit 3: the Claude findings stand alone, and the log says why', () => {
    assert.deepEqual(handed(noGpt).findings.map(f => f.id), ['c1', 's1'])
    assert.ok(noGpt.logs.some(m => m.includes('the Codex CLI is missing or signed out')))
    assert.equal(noGpt.out.gpt, false)
  }],
  ['the Claude correctness finder walks failure paths and callers, stubs outside calls, and reads checks.json', () => {
    assert.match(good.prompts['find:correctness'], /exits 0 without doing its job/)
    assert.match(good.prompts['find:correctness'], /stub the outside call/)
    assert.match(good.prompts['find:correctness'], /\/runs\/o-r-7\/evidence\/checks\.json/)
  }],
  ['only two lenses are left: correctness and safety', () =>
    assert.match(src, /const LENS = \{\n  correctness:[\s\S]*\n  safety:[\s\S]*?\n\}\n/)],
  ['each finder gets its route reason, its skill and the contract file', () => {
    assert.match(good.prompts['find:safety'], /routed to you because: because safety/)
    assert.match(good.prompts['find:safety'], /Load the systems-practice skill/)
    assert.match(good.prompts['find:safety'], /\/runs\/o-r-7\/evidence\/contract\.md/)
  }],
  ['finders try a repro only through the sandboxed `try` step, never on a copy of their own', () => {
    for (const v of ['find:correctness', 'find:safety']) {
      assert.match(good.prompts[v], /python3 "\/skills dir\/pr_review_checks\.py" try "\/runs\/o-r-7" --repro /)
      assert.ok(!/cp -R/.test(good.prompts[v]), v)
    }
  }],
  ['a dead finder is a missing vantage, named in found.json', () => {
    assert.deepEqual(handed(safetyDead).missing, ['safety'])
    assert.deepEqual(handed(bothDead).missing, ['correctness'])
  }],
  ['the gate agent runs verify then gate, quoted, on a cheap model', () => {
    assert.match(good.prompts.gate, /python3 "\/skills dir\/pr_review_checks\.py" verify "\/runs\/o-r-7"/)
    assert.match(good.prompts.gate, /python3 "\/skills dir\/pr_review_checks\.py" gate "\/runs\/o-r-7"/)
    assert.deepEqual([good.opts.gate.model, good.opts.gate.effort], ['sonnet', 'low'])
  }],
  ['post: true adds pr_review.py post beside the script, after the gate; the default never posts', () => {
    assert.match(posting.prompts.gate, /4\. Only if step 3 exited 0 or 1, run: python3 "\/skills dir\/pr_review\.py" post "\/runs\/o-r-7"/)
    assert.ok(!/pr_review\.py"/.test(good.prompts.gate))
    assert.ok('post_exit' in posting.out && !('post_exit' in good.out))
  }],
  ['a finished gate returns no found; a dead one returns it whole', () => {
    assert.ok(!('found' in good.out))
    assert.deepEqual(gateDead.out.found, handed(gateDead))
  }],
  ['the handed found.json passes the real gate: reproduced blocks, not reproduced is a claim, nits listed', () => {
    const g = gated(handed(evidence), { 'bug.txt': 'BUG\n' })
    assert.equal(g.exit, 1)
    assert.deepEqual(g.rows.blocking.map(r => r.id), ['s1'])
    assert.deepEqual(g.rows.claims.map(r => [r.id, r.why, r.claim_why]), [['c1', 'w', 'ran; expect not in its output']])
    assert.deepEqual(g.rows.nits.map(r => r.id), ['c2'])
  }],
  ['the same findings on a head without the bug: 0 blocking, exit 0', () =>
    assert.equal(gated(handed(evidence)).exit, 0)],
]
for (const [name, test] of cases) {
  test()
  console.log(`ok  ${name}`)
}
console.log(`pr-review.js: ${cases.length} cases pass against stub agents`)
