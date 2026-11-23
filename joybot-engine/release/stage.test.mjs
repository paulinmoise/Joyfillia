// The staging step's own test (stage 7, phase 7b). Run from the repository root:
//   node --test joybot-engine/release/stage.test.mjs
// The engine's bundle step is replaced by a stand-in that writes what it would: a manifest and a repo folder
// that already carries an accidental joybot-engine/. Everything else is real: git, the files, the checks.
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { test } from 'node:test'
import { fileURLToPath } from 'node:url'

import { addJoybotEngine, runEngineBundleStep, stage } from './stage.mjs'

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..')

function git(cwd, args, input) {
  return execFileSync('git', args, { cwd, input, encoding: 'utf8' }).trim()
}

function write(root, relative, text) {
  const file = path.join(root, relative)
  fs.mkdirSync(path.dirname(file), { recursive: true })
  fs.writeFileSync(file, text)
}

function tree(root) {
  if (!fs.existsSync(root)) return []
  return fs.readdirSync(root, { recursive: true, withFileTypes: true })
    .filter(entry => entry.isFile())
    .map(entry => path.relative(root, path.join(entry.parentPath, entry.name)).split(path.sep).join('/'))
    .sort()
}

/** A throwaway repository shaped like this one, committed once, then edited without a commit. */
function makeRepo({ files = {} } = {}) {
  const repo = fs.mkdtempSync(path.join(os.tmpdir(), 'joyfillia-stage-'))
  git(repo, ['init', '-q'])
  git(repo, ['config', 'user.email', 'stage@test.invalid'])
  git(repo, ['config', 'user.name', 'stage test'])
  git(repo, ['config', 'core.autocrlf', 'false'])
  const committed = {
    'joybot-engine/install.py': 'print("committed")\n',
    'joybot-engine/addon/joybot/__init__.py': '',
    'joybot-engine/addon/joybot/VERSION': '75\n',
    'joybot-engine/library/plain/Item.md': '# Plain\n',
    'joybot-engine/tests/test_x.py': 'def test_x(): pass\n',
    'joybot-engine/online/standin/serve.py': 'pass\n',
    'joybot-engine/release/identity.cjs': 'module.exports = {}\n',
    ...files
  }
  for (const [relative, text] of Object.entries(committed)) {
    if (text !== null) write(repo, relative, text)
  }
  git(repo, ['add', '-A'])
  git(repo, ['commit', '-q', '-m', 'one'])
  write(repo, 'joybot-engine/install.py', 'print("not committed")\n')
  return repo
}

/** What the engine's step leaves: a manifest naming the repo folder, and the snapshot's own joybot-engine/. */
function fakeEngine(calls, { repoDir = 'hermes-agent', manifest = true } = {}) {
  return ({ repoRoot, out, ref }) => {
    calls.push({ repoRoot, out, ref })
    fs.mkdirSync(out, { recursive: true })
    if (manifest) fs.writeFileSync(path.join(out, 'manifest.json'), JSON.stringify({ schema: 1, runtime: { repoDir } }))
    write(out, 'hermes-agent/joybot-engine/tests/test_x.py', 'def test_x(): pass\n')
    write(out, 'hermes-agent/joybot-engine/addon/joybot/stale.py', 'OLD = True\n')
    write(out, 'hermes-agent/joybot-engine/addon/joybot/__pycache__/attach.cpython-311.pyc', 'baked')
    write(out, 'hermes-agent/hermes_constants.py', 'engine\n')
  }
}

function outFolder() {
  return path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'joyfillia-payload-')), 'agent-payload')
}

test('the add-on replaces the snapshot\'s joybot-engine/ with exactly what install.py needs, from the commit', () => {
  const repo = makeRepo()
  const out = outFolder()

  stage({ repoRoot: repo, out, ref: 'HEAD', runEngine: fakeEngine([]) })

  assert.deepEqual(tree(path.join(out, 'hermes-agent', 'joybot-engine')), [
    'addon/joybot/VERSION',
    'addon/joybot/__init__.py',
    'install.py',
    'library/plain/Item.md'
  ])
  assert.equal(fs.readFileSync(path.join(out, 'hermes-agent/joybot-engine/install.py'), 'utf8'), 'print("committed")\n')
  assert.equal(fs.readFileSync(path.join(out, 'hermes-agent/hermes_constants.py'), 'utf8'), 'engine\n')
})

test('the engine\'s step runs first, on the same commit and folder', () => {
  const repo = makeRepo()
  const out = outFolder()
  const calls = []

  const result = stage({ repoRoot: repo, out, ref: 'HEAD', runEngine: fakeEngine(calls) })

  const commit = git(repo, ['rev-parse', 'HEAD'])
  assert.deepEqual(calls, [{ repoRoot: path.resolve(repo), out: path.resolve(out), ref: commit }])
  assert.equal(result.commit, commit)
})

test('the engine\'s step is the payload script of the app, unedited', () => {
  const ran = []
  const exec = (file, args, options) => ran.push({ file, args, cwd: options.cwd })

  runEngineBundleStep({ repoRoot: REPO_ROOT, out: '/x/agent-payload', ref: 'abc123' }, exec)

  assert.deepEqual(ran, [{
    file: process.execPath,
    args: [
      path.join(REPO_ROOT, 'scripts', 'build', 'python.mjs'),
      path.join(REPO_ROOT, 'scripts', 'bundles', 'stage.py'),
      '--out', '/x/agent-payload', '--ref', 'abc123'
    ],
    cwd: REPO_ROOT
  }])
  const scripts = JSON.parse(fs.readFileSync(path.join(REPO_ROOT, 'apps/desktop/package.json'), 'utf8')).scripts
  assert.equal(scripts.payload, 'node ../../scripts/build/python.mjs ../../scripts/bundles/stage.py --out build/agent-payload')
})

test('when the engine\'s step fails, nothing is added', () => {
  const repo = makeRepo()
  const out = outFolder()
  const failing = () => { throw new Error('bundle step failed') }

  assert.throws(() => stage({ repoRoot: repo, out, ref: 'HEAD', runEngine: failing }), /bundle step failed/)
  assert.equal(fs.existsSync(out), false)
})

test('a payload without a manifest is refused', () => {
  const repo = makeRepo()
  const out = outFolder()

  assert.throws(() => stage({ repoRoot: repo, out, ref: 'HEAD', runEngine: fakeEngine([], { manifest: false }) }),
    /manifest/)
  assert.ok(fs.existsSync(path.join(out, 'hermes-agent/joybot-engine/addon/joybot/stale.py')), 'nothing removed')
})

for (const repoDir of ['../elsewhere', '', '.', path.resolve(os.tmpdir(), 'elsewhere'), 'hermes-agent/../..']) {
  test(`a manifest whose repo folder is ${JSON.stringify(repoDir)} is refused`, () => {
    const repo = makeRepo()
    const out = outFolder()

    assert.throws(() => stage({ repoRoot: repo, out, ref: 'HEAD', runEngine: fakeEngine([], { repoDir }) }),
      /repo folder/)
    assert.equal(fs.existsSync(path.join(path.dirname(out), 'elsewhere')), false)
  })
}

test('a link in the committed add-on is refused', () => {
  const repo = makeRepo()
  const target = git(repo, ['hash-object', '-w', '--stdin'], '../../../../outside')
  git(repo, ['update-index', '--add', '--cacheinfo', `120000,${target},joybot-engine/addon/joybot/link`])
  git(repo, ['commit', '-q', '-m', 'a link'])
  const out = outFolder()

  assert.throws(() => stage({ repoRoot: repo, out, ref: 'HEAD', runEngine: fakeEngine([]) }), /not a plain file/)
})

test('a commit without the add-on\'s version or install.py is refused', () => {
  for (const missing of ['joybot-engine/addon/joybot/VERSION', 'joybot-engine/install.py']) {
    const repo = makeRepo({ files: { [missing]: null } })
    git(repo, ['rm', '-q', '--cached', '--ignore-unmatch', missing])
    const out = outFolder()

    assert.throws(() => stage({ repoRoot: repo, out, ref: 'HEAD', runEngine: fakeEngine([]) }), /missing/)
  }
})

test('this repository\'s own commit stages', () => {
  const out = outFolder()

  const result = addJoybotEngine({
    repoRoot: REPO_ROOT,
    out: (fakeEngine([])({ repoRoot: REPO_ROOT, out, ref: 'HEAD' }), out),
    commit: git(REPO_ROOT, ['rev-parse', 'HEAD'])
  })

  const staged = tree(path.join(out, 'hermes-agent', 'joybot-engine'))
  assert.ok(staged.includes('install.py') && staged.includes('addon/joybot/VERSION'))
  assert.ok(staged.some(file => file.startsWith('library/')))
  assert.ok(staged.every(file => /^(install\.py$|addon\/joybot\/|library\/)/.test(file)))
  assert.equal(result.files, staged.length)
  const version = git(REPO_ROOT, ['show', 'HEAD:joybot-engine/addon/joybot/VERSION'])
  assert.equal(fs.readFileSync(path.join(out, 'hermes-agent/joybot-engine/addon/joybot/VERSION'), 'utf8').trim(), version)
})
