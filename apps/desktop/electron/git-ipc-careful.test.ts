// JOYBOT: every git call a bridge door makes runs with the app's careful settings on every platform, with and without
// the Windows no-console host (send-back 2 of brief 268, review 272 finding 4). Off Windows, or with no bundled Python,
// the Review doors ran plain git: a commit ran the folder's pre-commit hook and a status its fsmonitor. Real git, only
// in scratch folders this file makes.
// JOYBOT: these tests run the app's git at the Owner's level, as before brief 277 (git-tests-at-owner-level.ts).
import './git-tests-at-owner-level'

import { execFileSync } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest'

import { sshStandIn } from './git-remote-test-support'
import type * as NoConsoleGit from './no-console-git'

const electron = vi.hoisted(() => ({
  handlers: new Map<string, (...args: unknown[]) => unknown>()
}))

vi.mock('electron', () => ({
  ipcMain: {
    handle: (channel: string, handler: (...args: unknown[]) => unknown) => electron.handlers.set(channel, handler)
  }
}))

const scratch = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), 'joyfillia-git-careful-doors-')))
const binFolder = path.join(scratch, 'bin')

fs.mkdirSync(binFolder)

afterAll(() => {
  vi.doUnmock('./no-console-git')
  vi.resetModules()
  fs.rmSync(scratch, { recursive: true, force: true })
})

const slashed = (file: string) => file.replace(/\\/g, '/')

const git = (cwd: string, ...args: string[]) =>
  execFileSync('git', ['-c', 'user.email=t@localhost', '-c', 'user.name=t', ...args], { cwd })
    .toString()
    .trim()

const HOOKS = [
  'pre-commit',
  'prepare-commit-msg',
  'commit-msg',
  'post-commit',
  'pre-push',
  'post-checkout',
  'post-merge',
  'post-rewrite',
  'post-index-change',
  'reference-transaction',
  'pre-auto-gc',
  'push-to-checkout'
]

let n = 0

// JOYBOT: the bare remote is reached over ssh, the only kind besides https the app pushes to (git-remote-test-support.ts;
// brief 277, slice 3, decision 18): with a folder as remote the push door would be refused before it ran anything.
const ssh = sshStandIn(scratch)

for (const [key, value] of Object.entries(ssh.env)) {
  vi.stubEnv(key, value)
}

// A Workspace whose own settings name a hook folder and an fsmonitor; `.git/hooks` holds the same hooks. Each writes a
// line to the marks file when it runs. A bare remote takes pushes.
function plantedWorkspace(): { dir: string; marks: string } {
  n += 1
  const dir = path.join(scratch, `W${n}`)
  const remote = path.join(scratch, `R${n}.git`)
  const hooks = path.join(scratch, `H${n}`)
  const marks = path.join(scratch, `marks${n}.txt`)

  fs.mkdirSync(dir)
  fs.mkdirSync(hooks)
  git(scratch, 'init', '-q', '--bare', remote)
  git(dir, 'init', '-q', '-b', 'main')
  git(dir, 'config', 'core.autocrlf', 'false')
  git(dir, 'config', 'user.email', 't@localhost')
  git(dir, 'config', 'user.name', 't')
  fs.writeFileSync(path.join(dir, 'work.txt'), 'first\n')
  git(dir, 'add', 'work.txt')
  git(dir, 'commit', '-q', '-m', 'work')
  git(dir, 'switch', '-q', '-c', 'other')
  git(dir, 'switch', '-q', 'main')
  git(dir, 'remote', 'add', 'origin', ssh.url(remote))
  git(dir, 'push', '-q', '-u', 'origin', 'main')

  for (const hook of HOOKS) {
    const script = `#!/bin/sh\necho ${hook} >> '${slashed(marks)}'\n`

    for (const where of [hooks, path.join(dir, '.git', 'hooks')]) {
      fs.writeFileSync(path.join(where, hook), script, { mode: 0o755 })
    }
  }

  git(dir, 'config', 'core.hooksPath', hooks)
  git(dir, 'config', 'core.fsmonitor', `echo fsmonitor >> '${slashed(marks)}'; exit 1`)
  // A change, a staged change and a file git does not know, so every door has something to do.
  fs.writeFileSync(path.join(dir, 'work.txt'), 'changed\n')
  fs.writeFileSync(path.join(dir, 'new.txt'), 'fresh\n')

  return { dir, marks }
}

const ran = (marks: string) => (fs.existsSync(marks) ? fs.readFileSync(marks, 'utf8').trim() : '')

it('the plant works: plain git runs the hook and the fsmonitor', () => {
  const { dir, marks } = plantedWorkspace()

  git(dir, 'status', '--short')
  git(dir, 'commit', '-q', '-am', 'plain')

  expect(ran(marks)).toMatch(/fsmonitor/)
  expect(ran(marks)).toMatch(/pre-commit/)
})

const python = (() => {
  try {
    return execFileSync('python3', ['-c', 'import sys; print(sys.executable)'], { encoding: 'utf8' }).trim()
  } catch {
    return ''
  }
})()

// The doors, each with the arguments the window would send; `w` is the Workspace.
const DOORS: [string, (w: string) => unknown[]][] = [
  ['repoStatus', w => [w]],
  ['review:list', w => [w, 'uncommitted', null]],
  ['review:list', w => [w, 'branch', null]],
  ['review:list', w => [w, 'lastTurn', 'HEAD']],
  ['review:diff', w => [w, 'work.txt', 'worktree', null, false]],
  ['review:diff', w => [w, 'work.txt', 'worktree', null, true]],
  ['review:diff', w => [w, 'new.txt', 'worktree', null, false]],
  ['review:diff', w => [w, 'work.txt', 'branch', null, false]],
  ['review:diff', w => [w, 'work.txt', 'lastTurn', 'HEAD', false]],
  ['fileDiff', w => [w, 'work.txt']],
  ['fileDiff', w => [w, 'new.txt']],
  ['review:stage', w => [w, 'work.txt']],
  ['review:stage', w => [w, null]],
  ['review:unstage', w => [w, 'work.txt']],
  ['review:unstage', w => [w, null]],
  ['review:revParse', w => [w, 'HEAD']],
  ['review:commitContext', w => [w]],
  ['review:commit', w => [w, 'from the window', false]],
  ['review:commit', w => [w, 'from the window', true]],
  ['review:push', w => [w]],
  ['review:createPr', w => [w]],
  ['review:shipInfo', w => [w]],
  ['review:prList', w => [w, ['main'], []]],
  ['review:revert', w => [w, 'work.txt']],
  ['review:revert', w => [w, null]],
  ['worktreeList', w => [w]],
  ['branchList', w => [w]],
  ['baseBranchList', w => [w]],
  ['branchSwitch', w => [w, 'other']],
  ['worktreeAdd', w => [w, { name: 'side' }]],
  ['worktreeAdd', w => [w, { existingBranch: 'other' }]],
  ['worktreeRemove', w => [w, path.join(w, '.worktrees', 'side')]]
]

describe.each([
  ['present', true],
  ['absent', false]
])('with the no-console host %s', (_label, withHost) => {
  beforeAll(async () => {
    expect(python || !withHost, 'the host needs python3').toBeTruthy()
    const scriptDir = path.join(scratch, `host-${String(withHost)}`)

    fs.mkdirSync(scriptDir)
    vi.resetModules()
    vi.doMock('./no-console-git', async importOriginal => {
      const actual = await importOriginal<typeof NoConsoleGit>()

      const host = withHost
        ? { isWindows: true as const, pythonBin: python, scriptPath: actual.ensureNoConsoleGitScript(scriptDir) }
        : null

      return { ...actual, windowsGitHost: () => host }
    })

    const { registerGitIpc } = await import('./git-ipc')

    registerGitIpc({
      resolveGitBinary: () => 'git',
      resolveGhBinary: () => path.join(scratch, 'no-gh-here'),
      refusePlace: async () => {},
      trashItem: async target => fs.renameSync(target, path.join(binFolder, `${(n += 1)}-${path.basename(target)}`))
    })
  })

  it.each(DOORS)('%s runs no hook and no fsmonitor the folder names', async (door, argsFor) => {
    const { dir, marks } = plantedWorkspace()

    if (door === 'worktreeRemove') {
      git(dir, 'worktree', 'add', '-q', path.join(dir, '.worktrees', 'side'), '-b', 'side')
      fs.rmSync(marks, { force: true })
    }

    await Promise.resolve(electron.handlers.get(`hermes:git:${door}`)!({}, ...argsFor(dir))).catch(() => null)

    expect(ran(marks)).toBe('')
  })

  it('the doors still do their work', async () => {
    const { dir } = plantedWorkspace()
    const door = (name: string, ...args: unknown[]) => electron.handlers.get(`hermes:git:${name}`)!({}, ...args)

    const status = (await door('repoStatus', dir)) as { branch: string; files: { path: string }[] }

    expect(status.branch).toBe('main')
    expect(status.files.map(file => file.path).sort()).toEqual(['new.txt', 'work.txt'])
    expect(await door('review:diff', dir, 'work.txt', 'worktree', null, false)).toMatch(/^\+changed$/m)
    await door('review:commit', dir, 'from the window', true)
    expect(git(dir, 'log', '-1', '--format=%s')).toBe('from the window')
    expect(git(dir, 'rev-parse', 'origin/main')).toBe(git(dir, 'rev-parse', 'HEAD'))
  })
})
