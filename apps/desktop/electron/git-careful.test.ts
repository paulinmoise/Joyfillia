/**
 * JOYBOT: the app's own git calls start no program a folder's history names (review 032 of brief 031).
 *
 * Run with: pnpm exec vitest run --project electron electron/git-careful.test.ts
 */

import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { afterEach, test, vi } from 'vitest'

import { CAREFUL_GIT_ENV, carefulGitArgs, carefulGitConfig } from './git-careful'
import { repoStatus } from './git-review-ops'
import { ensureGitRepo, switchBranch } from './git-worktree-ops'
import { NO_CONSOLE_GIT_SCRIPT } from './no-console-git'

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
    'diff.external',
    'core.askPass',
    'core.sshCommand',
    'core.gitProxy',
    'core.alternateRefsCommand',
    'gpg.program',
    'gpg.openpgp.program',
    'gpg.ssh.program',
    'gpg.x509.program'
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
