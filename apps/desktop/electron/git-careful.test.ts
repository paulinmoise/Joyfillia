/**
 * JOYBOT: the app's own git calls start no program a folder's history names (review 032 of brief 031).
 *
 * Run with: pnpm exec vitest run --project electron electron/git-careful.test.ts
 */

// JOYBOT: these tests run the app's git at the Owner's level, as before brief 277 (git-tests-at-owner-level.ts).
import './git-tests-at-owner-level'

import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { afterEach, test, vi } from 'vitest'

import { CAREFUL_GIT_ENV, carefulGitArgs, carefulGitArgsIn, carefulGitConfig, filterPins } from './git-careful'
import { fileDiffVsHead, repoStatus, reviewDiff, reviewStage } from './git-review-ops'
import { ensureGitRepo, switchBranch } from './git-worktree-ops'
import { execGit, NO_CONSOLE_GIT_SCRIPT } from './no-console-git'

const tempDirs: string[] = []

afterEach(() => {
  vi.unstubAllEnvs()

  for (const dir of tempDirs.splice(0)) {
    fs.rmSync(dir, { force: true, recursive: true })
  }
})

function tempDir(prefix: string) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), prefix))

  tempDirs.push(dir)

  return dir
}

// The app's simple-git calls go through the no-console host on Windows; make sure one is found.
function useTheHost() {
  if (process.platform === 'win32') {
    const python = execFileSync('python3', ['-c', 'import sys; print(sys.executable)'], { encoding: 'utf8' }).trim()

    vi.stubEnv('HERMES_DESKTOP_PYTHON', python)
  }
}

const slashed = (file: string) => file.replace(/\\/g, '/')

test('every setting that can start a program is pinned', () => {
  const keys = carefulGitConfig().map(setting => setting.split('=')[0])

  assert.deepEqual(keys, [
    'core.fsmonitor',
    'core.hooksPath',
    'core.editor',
    'sequence.editor',
    'core.pager',
    'core.askPass',
    'core.sshCommand',
    'core.gitProxy',
    'core.alternateRefsCommand',
    'gpg.program',
    'gpg.openpgp.program',
    'gpg.ssh.program',
    'gpg.x509.program',
    // JOYBOT: three lines added with review 274 of brief 268 (the ssh key command; no git inside a submodule).
    'gpg.ssh.defaultKeyCommand',
    'diff.ignoreSubmodules',
    'status.submoduleSummary',
    'protocol.ext.allow',
    // JOYBOT: six added with brief 277, slice 3, from the add-on's list (no signing, no housekeeping, no fd transport,
    // no command into a submodule).
    'commit.gpgSign',
    'tag.gpgSign',
    'maintenance.auto',
    'gc.auto',
    'protocol.fd.allow',
    'submodule.recurse'
  ])
})

test('the hooks folder is an empty folder of the app', () => {
  const folder = carefulGitConfig()[1].slice('core.hooksPath='.length)

  assert.deepEqual(fs.readdirSync(folder), [])
})

test('the settings go in front of the arguments, each after -c', () => {
  const args = carefulGitArgs(['status', '--short'])

  assert.deepEqual(args.slice(-2), ['status', '--short'])
  assert.equal(args[0], '-c')
  assert.equal(args[1], 'core.fsmonitor=false')
  assert.equal(args.filter(part => part === '-c').length, carefulGitConfig().length)
})

test('the no-console host puts the settings it is given in front of git argv', () => {
  const dir = tempDir('joyfillia-careful-host-')
  const script = path.join(dir, 'host.py')

  fs.writeFileSync(script, NO_CONSOLE_GIT_SCRIPT)

  const out = execFileSync('python3', [script, 'status'], {
    encoding: 'utf8',
    env: {
      ...process.env,
      HERMES_GIT_ARGV0: JSON.stringify('git'),
      HERMES_GIT_DRY_RUN: '1',
      // This machine's own filters (git-lfs in the system config) stay out of the exact argv.
      GIT_CONFIG_NOSYSTEM: '1',
      GIT_CONFIG_GLOBAL: path.join(dir, 'no-global-config'),
      [CAREFUL_GIT_ENV]: JSON.stringify(['core.fsmonitor=false', 'core.pager=cat'])
    }
  })

  assert.deepEqual(JSON.parse(out).argv, ['git', '-c', 'core.fsmonitor=false', '-c', 'core.pager=cat', 'status'])
})

test.runIf(process.platform === 'win32')('a planted core.fsmonitor does not run under the app status', async () => {
  useTheHost()
  const dir = tempDir('joyfillia-careful-status-')
  const marker = path.join(dir, 'fsmonitor-ran.txt')

  await ensureGitRepo('git', dir)
  fs.writeFileSync(path.join(dir, 'work.txt'), 'changed\n')
  execFileSync('git', ['config', 'core.fsmonitor', `echo ran > '${slashed(marker)}'; exit 1`], { cwd: dir })

  // The plant works: plain git runs it.
  execFileSync('git', ['status', '--short'], { cwd: dir })
  assert.ok(fs.existsSync(marker), 'the planted fsmonitor should run under plain git')
  fs.rmSync(marker)

  const status = await repoStatus(dir, 'git')

  assert.ok(status, 'the app still reads the status')
  assert.equal(fs.existsSync(marker), false)
})

test.runIf(process.platform === 'win32')('a planted hook does not run under the app branch switch', async () => {
  const dir = tempDir('joyfillia-careful-hook-')
  const marker = path.join(dir, 'hook-ran.txt')

  await ensureGitRepo('git', dir)
  execFileSync('git', ['branch', 'feature'], { cwd: dir })
  fs.writeFileSync(path.join(dir, '.git', 'hooks', 'post-checkout'), `#!/bin/sh\necho ran > '${slashed(marker)}'\n`)

  // The plant works: plain git runs it.
  execFileSync('git', ['switch', '-q', 'feature'], { cwd: dir })
  assert.ok(fs.existsSync(marker), 'the planted hook should run under plain git')
  execFileSync('git', ['switch', '-q', '-'], { cwd: dir })
  fs.rmSync(marker, { force: true })

  await switchBranch(dir, 'feature', 'git')

  assert.equal(execFileSync('git', ['branch', '--show-current'], { cwd: dir }).toString().trim(), 'feature')
  assert.equal(fs.existsSync(marker), false)
})

test('no transport runs a command, and no external diff is set in the list', () => {
  const config = carefulGitConfig()

  assert.ok(config.includes('protocol.ext.allow=never'))
  // An empty diff.external breaks git diff on git 2.54; the diff commands pass --no-ext-diff instead.
  assert.equal(
    config.some(setting => setting.startsWith('diff.external')),
    false
  )
})

// A repository with one committed file the test then changes; plain git, with its own identity.
async function repoWithAChange(prefix: string) {
  const dir = tempDir(prefix)

  await ensureGitRepo('git', dir)
  fs.writeFileSync(path.join(dir, 'work.txt'), 'first\n')
  execFileSync('git', ['add', 'work.txt'], { cwd: dir })
  execFileSync('git', ['-c', 'user.email=t@localhost', '-c', 'user.name=t', 'commit', '-q', '-m', 'work'], { cwd: dir })
  fs.writeFileSync(path.join(dir, 'work.txt'), 'changed\n')

  return dir
}

test.runIf(process.platform === 'win32')('the app shows a real diff, and a planted diff.external does not run', async () => {
  useTheHost()
  const dir = await repoWithAChange('joyfillia-careful-diff-')
  const marker = path.join(dir, 'diff-ran.txt')

  execFileSync('git', ['config', 'diff.external', `echo ran > '${slashed(marker)}'; true`], { cwd: dir })

  // The plant works: plain git runs it.
  execFileSync('git', ['diff'], { cwd: dir })
  assert.ok(fs.existsSync(marker), 'the planted diff.external should run under plain git')
  fs.rmSync(marker)

  assert.match(await fileDiffVsHead(dir, 'work.txt', 'git'), /^\+changed$/m)
  assert.match(await reviewDiff(dir, 'work.txt', 'worktree', null, false, 'git'), /^\+changed$/m)
  assert.equal(fs.existsSync(marker), false)
})

test.runIf(process.platform === 'win32')('the app shows the diff of a new file without a planted diff.external', async () => {
  useTheHost()
  const dir = await repoWithAChange('joyfillia-careful-newfile-')
  const marker = path.join(dir, 'diff-ran.txt')

  execFileSync('git', ['checkout', '-q', '--', 'work.txt'], { cwd: dir })
  fs.writeFileSync(path.join(dir, 'new.txt'), 'fresh\n')
  execFileSync('git', ['config', 'diff.external', `echo ran > '${slashed(marker)}'; true`], { cwd: dir })

  assert.match(await fileDiffVsHead(dir, 'new.txt', 'git'), /^\+fresh$/m)
  assert.equal(fs.existsSync(marker), false)
})

// A filter the folder names in .gitattributes and its own config, writing a marker when git runs it.
function plantAFilter(dir: string, marker: string) {
  fs.writeFileSync(path.join(dir, '.gitattributes'), '*.txt filter=planted\n')
  execFileSync('git', ['config', 'filter.planted.clean', `echo ran > '${slashed(marker)}'; cat`], { cwd: dir })
  execFileSync('git', ['config', 'filter.planted.required', 'true'], { cwd: dir })
}

test.runIf(process.platform === 'win32')('a planted filter does not run under the app status', async () => {
  useTheHost()
  const dir = await repoWithAChange('joyfillia-careful-filter-')
  const marker = path.join(dir, 'filter-ran.txt')

  plantAFilter(dir, marker)
  // Same size as the committed text, so git must read the file through the filter to compare it.
  fs.writeFileSync(path.join(dir, 'work.txt'), 'FIRST\n')

  // The plant works: plain git runs it.
  execFileSync('git', ['status', '--short'], { cwd: dir })
  assert.ok(fs.existsSync(marker), 'the planted filter should run under plain git')
  fs.rmSync(marker)
  fs.writeFileSync(path.join(dir, 'work.txt'), 'fIRST\n')

  const status = await repoStatus(dir, 'git')

  assert.ok(status, 'the app still reads the status')
  assert.equal(fs.existsSync(marker), false)
})

test.runIf(process.platform === 'win32')('a planted filter does not run when the app stages a file', async () => {
  useTheHost()
  const dir = await repoWithAChange('joyfillia-careful-filter-stage-')
  const marker = path.join(dir, 'filter-ran.txt')

  plantAFilter(dir, marker)

  await reviewStage(dir, 'work.txt', 'git')

  assert.equal(execFileSync('git', ['diff', '--cached', '--name-only'], { cwd: dir }).toString().trim(), 'work.txt')
  assert.equal(fs.existsSync(marker), false)
})

test.runIf(process.platform === 'win32')('a planted filter does not run under the app branch switch', async () => {
  const dir = await repoWithAChange('joyfillia-careful-filter-switch-')
  const marker = path.join(dir, 'filter-ran.txt')
  const quiet = ['-c', 'user.email=t@localhost', '-c', 'user.name=t']

  execFileSync('git', ['switch', '-q', '-c', 'feature'], { cwd: dir })
  execFileSync('git', [...quiet, 'commit', '-q', '-am', 'feature'], { cwd: dir })
  execFileSync('git', ['switch', '-q', '-'], { cwd: dir })
  plantAFilter(dir, marker)
  execFileSync('git', ['config', 'filter.planted.smudge', `echo ran > '${slashed(marker)}'; cat`], { cwd: dir })

  // The plant works: plain git runs it when it writes the file of the other branch.
  execFileSync('git', ['switch', '-q', 'feature'], { cwd: dir })
  assert.ok(fs.existsSync(marker), 'the planted filter should run under plain git')
  execFileSync('git', ['switch', '-q', '-'], { cwd: dir })
  fs.rmSync(marker, { force: true })

  await switchBranch(dir, 'feature', 'git')

  assert.equal(execFileSync('git', ['branch', '--show-current'], { cwd: dir }).toString().trim(), 'feature')
  assert.equal(fs.existsSync(marker), false)
})
test('the no-console host empties every filter the folder names', () => {
  const dir = tempDir('joyfillia-careful-host-filter-')
  const script = path.join(tempDir('joyfillia-careful-host-script-'), 'host.py')

  fs.writeFileSync(script, NO_CONSOLE_GIT_SCRIPT)
  execFileSync('git', ['init', '-q'], { cwd: dir })
  execFileSync('git', ['config', 'filter.planted.clean', 'planted-clean'], { cwd: dir })
  execFileSync('git', ['config', 'filter.Two.Parts.process', 'planted-process'], { cwd: dir })

  const out = execFileSync('python3', [script, 'status'], {
    cwd: dir,
    encoding: 'utf8',
    env: {
      ...process.env,
      HERMES_GIT_ARGV0: JSON.stringify('git'),
      HERMES_GIT_DRY_RUN: '1',
      [CAREFUL_GIT_ENV]: JSON.stringify(['core.fsmonitor=false'])
    }
  })

  const argv: string[] = JSON.parse(out).argv
  const pinned = argv.filter((_, index) => argv[index - 1] === '-c')

  for (const name of ['planted', 'Two.Parts']) {
    for (const key of ['clean=', 'smudge=', 'process=', 'required=false']) {
      assert.ok(pinned.includes(`filter.${name}.${key}`), `filter.${name}.${key}`)
    }
  }

  assert.equal(argv.at(-1), 'status')
})

test.runIf(process.platform === 'win32')('a planted ext:: remote does not run under the app git', async () => {
  const dir = tempDir('joyfillia-careful-ext-')
  const marker = path.join(dir, 'ext-ran.txt')

  execFileSync('git', ['init', '-q'], { cwd: dir })
  execFileSync('git', ['config', 'protocol.ext.allow', 'always'], { cwd: dir })
  execFileSync('git', ['remote', 'add', 'planted', `ext::sh -c echo% ran% >% ${slashed(marker)}`], { cwd: dir })

  // The plant works: plain git runs it (the fetch itself then fails).
  try {
    execFileSync('git', ['fetch', '-q', 'planted'], { cwd: dir, stdio: 'ignore' })
  } catch {
    // Expected: the planted command is no git server.
  }

  assert.ok(fs.existsSync(marker), 'the planted ext:: remote should run under plain git')
  fs.rmSync(marker)

  await execGit('git', carefulGitArgs(['fetch', '-q', 'planted']), { cwd: dir, timeoutMs: 30_000, level: 'owner' })

  assert.equal(fs.existsSync(marker), false)
})

test('git is not run when the folder\'s filters cannot be read', async () => {
  const dir = tempDir('joyfillia-careful-badconfig-')

  execFileSync('git', ['init', '-q'], { cwd: dir })
  fs.appendFileSync(path.join(dir, '.git', 'config'), '\n[broken\n')

  await assert.rejects(carefulGitArgsIn('git', dir, ['status']), /could not be read/)
})

// Send back 3 (review 032, Re-check 2): git splits `-c name=value` at the first `=`, so a filter
// whose name holds `=` cannot be emptied. Such a folder is refused: git is not run.
const REFUSED = /cannot switch off/

test('a filter name that holds = or a line break is refused, a plain one is emptied', () => {
  assert.deepEqual(filterPins('filter.plain.clean\0'), [
    'filter.plain.clean=',
    'filter.plain.smudge=',
    'filter.plain.process=',
    'filter.plain.required=false'
  ])
  assert.throws(() => filterPins('filter.plain.clean\0filter.a=b.clean\0'), REFUSED)
  assert.throws(() => filterPins('filter.a\nb.smudge\0'), REFUSED)
})

// A filter named `a=b` in .gitattributes and the folder's config, writing a marker when git runs it.
function plantAnEqualsFilter(dir: string, marker: string) {
  fs.writeFileSync(path.join(dir, '.gitattributes'), '*.txt filter=a=b\n')
  execFileSync('git', ['config', 'filter.a=b.clean', `echo ran > '${slashed(marker)}'; cat`], { cwd: dir })
}

test.runIf(process.platform === 'win32')('a folder with a filter named a=b is refused by the app own git', async () => {
  const dir = await repoWithAChange('joyfillia-careful-equals-')
  const marker = path.join(dir, 'filter-ran.txt')

  plantAnEqualsFilter(dir, marker)
  fs.writeFileSync(path.join(dir, 'work.txt'), 'FIRST\n')

  // The plant works: plain git runs it, and pinning it by name does not stop it.
  execFileSync('git', ['-c', 'filter.a=b.clean=', 'diff'], { cwd: dir })
  assert.ok(fs.existsSync(marker), 'the planted filter should run under plain git')
  fs.rmSync(marker)
  fs.writeFileSync(path.join(dir, 'work.txt'), 'fIRST\n')

  await assert.rejects(carefulGitArgsIn('git', dir, ['diff']), REFUSED)
  // The branch switch reads a refused folder as no repository and switches nothing.
  assert.deepEqual(await switchBranch(dir, 'master', 'git'), { branch: null })
  assert.equal(fs.existsSync(marker), false)
})

test.runIf(process.platform === 'win32')('a filter named a=b does not run under the app diff through the host', async () => {
  useTheHost()
  const dir = await repoWithAChange('joyfillia-careful-equals-host-')
  const marker = path.join(dir, 'filter-ran.txt')

  plantAnEqualsFilter(dir, marker)
  fs.writeFileSync(path.join(dir, 'work.txt'), 'FIRST\n')

  assert.equal(await fileDiffVsHead(dir, 'work.txt', 'git'), '')
  assert.equal(await reviewDiff(dir, 'work.txt', 'worktree', null, false, 'git'), '')
  assert.equal(fs.existsSync(marker), false)
})

test('the no-console host refuses a folder with a filter named a=b and does not run git', () => {
  const dir = tempDir('joyfillia-careful-host-equals-')
  const script = path.join(tempDir('joyfillia-careful-host-script-'), 'host.py')

  fs.writeFileSync(script, NO_CONSOLE_GIT_SCRIPT)
  execFileSync('git', ['init', '-q'], { cwd: dir })
  execFileSync('git', ['config', 'filter.plain.clean', 'planted-clean'], { cwd: dir })
  execFileSync('git', ['config', 'filter.a=b.clean', 'planted-clean'], { cwd: dir })

  let failure: { status?: number; stdout?: string; stderr?: string } = {}

  try {
    execFileSync('python3', [script, 'status'], {
      cwd: dir,
      encoding: 'utf8',
      stdio: ['ignore', 'pipe', 'pipe'],
      env: {
        ...process.env,
        HERMES_GIT_ARGV0: JSON.stringify('git'),
        HERMES_GIT_DRY_RUN: '1',
        [CAREFUL_GIT_ENV]: JSON.stringify(['core.fsmonitor=false'])
      }
    })
  } catch (error) {
    failure = error as typeof failure
  }

  assert.equal(failure.status, 128)
  assert.equal(failure.stdout, '')
  assert.match(String(failure.stderr), REFUSED)
})

// A textconv a folder names for its .txt files, writing a marker when git runs it.
function plantATextconv(dir: string, marker: string) {
  fs.writeFileSync(path.join(dir, '.gitattributes'), '*.txt diff=planted\n')
  execFileSync('git', ['config', 'diff.planted.textconv', `echo ran > '${slashed(marker)}'; cat`], { cwd: dir })
}

test.runIf(process.platform === 'win32')('a planted textconv does not run under the app diff', async () => {
  useTheHost()
  const dir = await repoWithAChange('joyfillia-careful-textconv-')
  const marker = path.join(dir, 'textconv-ran.txt')

  plantATextconv(dir, marker)

  // The plant works: plain git runs it, even with --no-ext-diff.
  execFileSync('git', ['diff', '--no-ext-diff'], { cwd: dir })
  assert.ok(fs.existsSync(marker), 'the planted textconv should run under plain git')
  fs.rmSync(marker)

  assert.match(await fileDiffVsHead(dir, 'work.txt', 'git'), /^\+changed$/m)
  assert.match(await reviewDiff(dir, 'work.txt', 'worktree', null, false, 'git'), /^\+changed$/m)
  fs.writeFileSync(path.join(dir, 'new.txt'), 'fresh\n')
  assert.match(await fileDiffVsHead(dir, 'new.txt', 'git'), /^\+fresh$/m)
  assert.equal(fs.existsSync(marker), false)
})
