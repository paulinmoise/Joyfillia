// JOYBOT: every git call of the 21 git doors, as main starts it on Windows with Low on (brief 277, slice 1). The host
// is the real no-console host, run by a recording Python that writes down, for each git, the level it was given, the
// folder git runs in, the folder the host itself stands in, and the environment. What is checked is what the app
// hands the host; git really runs, so each door goes on to its next call. That Low itself holds is W1 to W4
// (git-low-windows.test.ts). Real git, only in scratch folders.
import { execFileSync } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { afterAll, beforeAll, expect, it, vi } from 'vitest'

import { startEnv, TEST_PYTHON, WINDOWS } from './git-level-test-support'
import { sshStandIn } from './git-remote-test-support'
import { configureGitLevel } from './no-console-git'
import { PLACE_BLOCKED } from './place-words'

const electron = vi.hoisted(() => ({
  handlers: new Map<string, (...args: unknown[]) => unknown>()
}))

vi.mock('electron', () => ({
  ipcMain: {
    handle: (channel: string, handler: (...args: unknown[]) => unknown) => electron.handlers.set(channel, handler)
  }
}))

const scratch = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), 'joyfillia-git-level-doors-')))
const log = path.join(scratch, 'calls.jsonl')
const binFolder = path.join(scratch, 'bin')

fs.mkdirSync(binFolder)

// The recording Python: a Python of its own (a venv of the test Python) whose site folder runs a recorder before any
// script, so it starts on Windows as it does on Linux and the host's environment stays as the app made it. Python's
// venv starter on Windows adds __PYVENV_LAUNCHER__ for itself; that one is the recorder's, not the app's.
const venv = path.join(scratch, 'recording-python')

execFileSync(TEST_PYTHON, ['-m', 'venv', '--without-pip', venv], { env: startEnv(), windowsHide: true })

const recorder = WINDOWS ? path.join(venv, 'Scripts', 'python.exe') : path.join(venv, 'bin', 'python')

const sitePackages = execFileSync(recorder, ['-c', 'import sysconfig; print(sysconfig.get_paths()["purelib"])'], {
  encoding: 'utf8',
  env: startEnv(),
  windowsHide: true
}).trim()

fs.writeFileSync(
  path.join(sitePackages, '_joyfillia_recorder.py'),
  [
    'import json, os, sys',
    'env = {key: value for key, value in os.environ.items() if key != "__PYVENV_LAUNCHER__"}',
    `with open(${JSON.stringify(log)}, "a") as out:`,
    '    out.write(json.dumps({"argv": sys.orig_argv[1:], "host_cwd": os.getcwd(), "env": env}) + "\\n")',
    ''
  ].join('\n')
)
fs.writeFileSync(path.join(sitePackages, '_joyfillia_recorder.pth'), 'import _joyfillia_recorder\n')

// The launcher the host is told. Off Windows the add-on's own, as the repository holds it: the host loads it and runs
// git as before, there is no Low to drop to. On Windows a stand-in with the same start_low that runs git at the
// Owner's level, so the doors go on whether or not this machine can start a program at Low.
const LOW_PY = WINDOWS
  ? path.join(scratch, 'stand-in-low.py')
  : path.resolve(__dirname, '../../../joybot-engine/addon/joybot/low.py')

if (WINDOWS) {
  fs.writeFileSync(
    LOW_PY,
    [
      'import msvcrt, os, subprocess, _winapi',
      'def start_low(argv, cwd=None, handles=None, no_window=False):',
      '    if handles is None:',
      '        return subprocess.call(argv, cwd=cwd)',
      '    me = _winapi.GetCurrentProcess()',
      '    ends = [msvcrt.open_osfhandle(_winapi.DuplicateHandle(me, h, me, 0, False, _winapi.DUPLICATE_SAME_ACCESS), 0)',
      '            for h in handles[1:]]',
      '    try:',
      '        return subprocess.call(argv, cwd=cwd, stdin=subprocess.DEVNULL, stdout=ends[0], stderr=ends[1])',
      '    finally:',
      '        for end in ends:',
      '            os.close(end)',
      ''
    ].join('\n')
  )
}

// The remotes are reached over ssh, the only kind besides https the app pushes to and fetches from (brief 277, slice 3,
// decision 18; git-remote-test-support.ts).
const ssh = sshStandIn(scratch)

// A gh that is there and signed in to nothing, so the gh doors reach it.
const fakeGh = path.join(scratch, 'gh')

fs.writeFileSync(fakeGh, '#!/bin/sh\nexit 1\n', { mode: 0o755 })

const TOKENS = {
  GH_TOKEN: 'gh-secret',
  GITHUB_TOKEN: 'github-secret',
  HERMES_DESKTOP_REMOTE_TOKEN: 'remote-secret'
}

// The short environment of a child at Low (brief 277, answer 5 (iii)), the app's own git variables and the host's.
// Some are added after the app's list, by the programs themselves: LC_CTYPE by Python at its start when the locale is
// C (PEP 538); GIT_TEST_DISALLOW_ABBREVIATED_OPTIONS by simple-git, its own guard against shortened options; and on
// Windows Node's process library (libuv) copies the variables Windows programs need into every child's environment
// when they are missing: LOGONSERVER, TEMP, USERDOMAIN and USERNAME are those of its list the app's does not keep.
const SHORT = new Set(
  [
    ...(WINDOWS ? ['LOGONSERVER', 'TEMP', 'USERDOMAIN', 'USERNAME'] : []),
    'PATH',
    'PATHEXT',
    'SYSTEMROOT',
    'WINDIR',
    'SYSTEMDRIVE',
    'USERPROFILE',
    'HOME',
    'HOMEDRIVE',
    'HOMEPATH',
    'APPDATA',
    'LOCALAPPDATA',
    'GIT_TERMINAL_PROMPT',
    // Which settings files git reads, and that a sign-in helper may not ask (send-back 1 of slice 3).
    'GIT_CONFIG_NOSYSTEM',
    'GIT_CONFIG_GLOBAL',
    'GIT_CONFIG_SYSTEM',
    'GCM_INTERACTIVE',
    'GIT_NO_LAZY_FETCH',
    'GIT_DIR',
    'GIT_WORK_TREE',
    'LC_CTYPE',
    'GIT_TEST_DISALLOW_ABBREVIATED_OPTIONS'
  ].map(key => key.toUpperCase())
)

beforeAll(async () => {
  for (const [key, value] of Object.entries(TOKENS)) {
    vi.stubEnv(key, value)
  }

  for (const [key, value] of Object.entries(ssh.env)) {
    vi.stubEnv(key, value)
  }

  vi.stubEnv('HERMES_DESKTOP_PYTHON', recorder)
  configureGitLevel({ isWindows: true, lowOn: () => true, lowPy: LOW_PY })

  const { registerGitIpc } = await import('./git-ipc')

  registerGitIpc({
    resolveGitBinary: () => 'git',
    resolveGhBinary: () => fakeGh,
    refusePlace: async () => {},
    trashItem: async target => fs.renameSync(target, path.join(binFolder, `${(n += 1)}-${path.basename(target)}`))
  })
})

afterAll(() => {
  configureGitLevel({ isWindows: process.platform === 'win32', lowOn: () => true, lowPy: null })
  vi.unstubAllEnvs()
  fs.rmSync(scratch, { recursive: true, force: true })
})

const git = (cwd: string, ...args: string[]) =>
  execFileSync('git', ['-c', 'user.email=t@localhost', '-c', 'user.name=t', ...args], { cwd })
    .toString()
    .trim()

let n = 0

// A Workspace with a change, a file git does not know, a second branch, and a bare remote it has pushed to.
function workspace(): string {
  n += 1
  const dir = path.join(scratch, `W${n}`)
  const remote = path.join(scratch, `R${n}.git`)

  fs.mkdirSync(dir)
  git(scratch, 'init', '-q', '--bare', remote)
  git(dir, 'init', '-q', '-b', 'main')
  git(dir, 'config', 'user.email', 't@localhost')
  git(dir, 'config', 'user.name', 't')
  fs.writeFileSync(path.join(dir, 'work.txt'), 'first\n')
  git(dir, 'add', 'work.txt')
  git(dir, 'commit', '-q', '-m', 'work')
  git(dir, 'branch', 'other')
  git(dir, 'remote', 'add', 'origin', ssh.url(remote))
  git(dir, 'push', '-q', '-u', 'origin', 'main', 'other')
  fs.writeFileSync(path.join(dir, 'work.txt'), 'changed\n')
  fs.writeFileSync(path.join(dir, 'new.txt'), 'fresh\n')

  return dir
}

// Every channel, with the arguments the window sends; `w` is the Workspace.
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
  ['worktreeAdd', w => [w, { name: 'fetched', base: 'origin/other' }]],
  ['worktreeAdd', w => [w, { existingBranch: 'other' }]],
  ['worktreeRemove', w => [w, path.join(w, '.worktrees', 'side')]],
  ['scanRepos', w => [[w], {}]]
]

interface Call {
  door: string
  workspace: string
  sub: string
  level: string | undefined
  gitCwd: string | undefined
  hostCwd: string
  env: Record<string, string>
}

// The git command a host call runs: the first argument after the host script that is not one of git's options.
function subcommand(argv: string[]): string {
  for (let at = 1; at < argv.length; at += 1) {
    if (argv[at] === '-c' || argv[at] === '-C') {
      at += 1
    } else if (!argv[at].startsWith('-')) {
      return argv[at]
    }
  }

  return ''
}

const calls: Call[] = []

beforeAll(async () => {
  for (const [door, argsFor] of DOORS) {
    const dir = workspace()

    if (door === 'worktreeRemove') {
      git(dir, 'worktree', 'add', '-q', path.join(dir, '.worktrees', 'side'), '-b', 'side')
    }

    fs.rmSync(log, { force: true })
    await Promise.resolve(electron.handlers.get(`hermes:git:${door}`)!({}, ...argsFor(dir))).catch(() => null)

    const lines = fs.existsSync(log) ? fs.readFileSync(log, 'utf8').split('\n').filter(Boolean) : []

    for (const line of lines) {
      const { argv, host_cwd, env } = JSON.parse(line)

      calls.push({
        door,
        workspace: dir,
        sub: subcommand(argv),
        level: env.HERMES_GIT_LEVEL,
        gitCwd: env.HERMES_GIT_CWD,
        hostCwd: host_cwd,
        env
      })
    }
  }
}, 240_000)

it('the walk covers every one of the 21 channels', () => {
  const channels = [...electron.handlers.keys()].map(channel => channel.slice('hermes:git:'.length))

  expect(channels).toHaveLength(21)
  expect(new Set(DOORS.map(([door]) => door))).toEqual(new Set(channels))
})

it('every door starts git, except scanRepos, which starts none', () => {
  for (const [door] of DOORS) {
    const count = calls.filter(call => call.door === door).length

    if (door === 'scanRepos') {
      expect(count, door).toBe(0)
    } else {
      expect(count, door).toBeGreaterThan(0)
    }
  }
})

// The Owner's own credential helpers, read from his system and global settings only, standing in the app's empty
// folder with no repository named (review 283 F6): never a read of the folder at the Owner's level.
// Native real paths, case folded on Windows: the temp folder can come with a short name (RUNNER~1) one way only.
const native = (file: string) => {
  const real = fs.realpathSync.native(file)

  return process.platform === 'win32' ? real.toLowerCase() : real
}

const inWorkspace = (call: Call) => {
  const relative = call.gitCwd ? path.relative(native(call.workspace), native(call.gitCwd)) : '..'

  return relative === '' || (!relative.startsWith('..') && !path.isAbsolute(relative))
}

const ownersSettings = (call: Call) =>
  call.sub === 'config' &&
  !inWorkspace(call) &&
  !Object.keys(call.env).some(key => key === 'GIT_DIR' || key === 'GIT_WORK_TREE')

it('every git is at Low, except the push and the fetch of the named call sites and the Owner\'s own helpers', () => {
  const owner = calls.filter(call => call.level === 'owner' && !ownersSettings(call))

  for (const call of calls) {
    // `bundle`: the fetch's second step, in the app's own scratch repository, when the fetch brought something new.
    const ownerLevel = ['push', 'fetch', 'bundle'].includes(call.sub) || ownersSettings(call)

    expect(call.level, `${call.door}: git ${call.sub} in ${call.gitCwd}`).toBe(ownerLevel ? 'owner' : 'low')
  }

  // The Owner's helpers were read where a push or a fetch was asked for.
  expect(calls.some(call => ownersSettings(call) && call.level === 'owner')).toBe(true)

  // Both named git call sites were reached: commit with push, push, create PR; and a worktree from origin.
  expect(new Set(owner.map(call => call.sub).filter(sub => sub !== 'bundle'))).toEqual(new Set(['push', 'fetch']))
  expect(new Set(owner.filter(call => call.sub === 'push').map(call => call.door))).toEqual(
    new Set(['review:commit', 'review:push', 'review:createPr'])
  )
  expect(owner.filter(call => call.sub === 'fetch').map(call => call.door)).toContain('worktreeAdd')
})

it('the host never stands in the Workspace; git is told where to run', () => {
  for (const call of calls) {
    const relative = path.relative(call.workspace, call.hostCwd)

    expect(relative === '' || !relative.startsWith('..'), `${call.door}: host in ${call.hostCwd}`).toBe(false)
    expect(fs.readdirSync(call.hostCwd), call.hostCwd).toEqual([])
  }

  expect(calls.some(call => call.gitCwd === call.workspace)).toBe(true)
})

it('a git at Low gets the short environment: no token, no setting of the Owner session', () => {
  for (const call of calls.filter(one => one.level === 'low')) {
    const extra = Object.keys(call.env).filter(key => !SHORT.has(key.toUpperCase()) && !key.startsWith('HERMES_GIT_'))

    expect(extra, `${call.door}: git ${call.sub}`).toEqual([])

    for (const token of Object.keys(TOKENS)) {
      expect(call.env[token], `${call.door}: ${token}`).toBeUndefined()
    }
  }
})

it('with the launcher gone, the doors run no git: the writes give the refusal, the reads their empty answer', async () => {
  const dir = workspace()

  const door = (name: string, ...args: unknown[]) =>
    Promise.resolve(electron.handlers.get(`hermes:git:${name}`)!({}, ...args))

  const before = { log: git(dir, 'log', '--format=%H'), staged: git(dir, 'diff', '--cached', '--name-only') }

  configureGitLevel({ lowPy: path.join(scratch, 'renamed-away', 'low.py') })

  try {
    fs.rmSync(log, { force: true })
    await expect(door('review:stage', dir, null)).rejects.toThrow(PLACE_BLOCKED)
    await expect(door('review:commit', dir, 'from the window', false)).rejects.toThrow(PLACE_BLOCKED)
    await expect(door('branchSwitch', dir, 'other')).rejects.toThrow(PLACE_BLOCKED)
    expect(await door('repoStatus', dir)).toBeNull()
    expect(await door('review:diff', dir, 'work.txt', 'worktree', null, false)).toBe('')
  } finally {
    configureGitLevel({ lowPy: LOW_PY })
  }

  // The host was asked (the recording Python ran) and git itself never ran: nothing changed.
  expect(fs.existsSync(log)).toBe(true)
  expect({ log: git(dir, 'log', '--format=%H'), staged: git(dir, 'diff', '--cached', '--name-only') }).toEqual(before)
  expect(git(dir, 'branch', '--show-current')).toBe('main')
})
