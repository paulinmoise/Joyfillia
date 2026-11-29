// JOYBOT: the one place that decides the level of every git the app starts from a door (brief 277, slice 1). On
// Windows with Low on, a git the app starts in a folder runs at Low; only push, fetch and gh keep the Owner's level;
// with no host the git is not run. The host stands in an empty folder of the app's, never the Workspace, and a child
// at Low gets a short environment. In this slice the host does not drop to Low yet: the level travels to it.
import { execFileSync } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { afterAll, afterEach, expect, test, vi } from 'vitest'

import {
  configureGitLevel,
  execGit,
  gitLevel,
  NO_CONSOLE_GIT_SCRIPT,
  OWNER_LEVEL_SITES,
  planNoConsoleGitSpawn
} from './no-console-git'
import { PLACE_BLOCKED } from './place-words'

const scratch = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), 'joyfillia-git-level-')))

afterEach(() => {
  configureGitLevel({ isWindows: process.platform === 'win32', lowOn: () => true })
  vi.unstubAllEnvs()
})

afterAll(() => fs.rmSync(scratch, { recursive: true, force: true }))

const SECRETS = {
  GH_TOKEN: 'gh-secret',
  GITHUB_TOKEN: 'github-secret',
  HERMES_DESKTOP_REMOTE_TOKEN: 'remote-secret',
  OPENROUTER_API_KEY: 'key-secret'
}

const hostPlan = (level: 'low' | 'owner') =>
  planNoConsoleGitSpawn({
    gitBin: 'C:\\Git\\cmd\\git.exe',
    args: ['status', '--porcelain'],
    isWindows: true,
    pythonBin: 'C:\\app\\python.exe',
    scriptPath: 'C:\\Users\\o\\AppData\\Local\\Temp\\host.py',
    env: {
      ...SECRETS,
      PATH: 'C:\\Windows',
      SystemRoot: 'C:\\Windows',
      USERPROFILE: 'C:\\Users\\o',
      GIT_CONFIG_COUNT: '1',
      GIT_CONFIG_KEY_0: 'core.hooksPath',
      GIT_CONFIG_VALUE_0: 'C:\\evil',
      GIT_SSH_COMMAND: 'ssh -i key',
      GIT_DIR: 'C:\\W\\.git',
      GIT_NO_LAZY_FETCH: '1'
    },
    level,
    cwd: 'C:\\W',
    hostCwd: 'C:\\Users\\o\\AppData\\Local\\Temp\\joyfillia-git-host-1'
  })

test('on Windows with Low on a git is Low, and only the three named call sites are the Owner level', () => {
  configureGitLevel({ isWindows: true, lowOn: () => true })

  expect(gitLevel()).toBe('low')
  expect([...OWNER_LEVEL_SITES].sort()).toEqual(['fetchTrackingRef', 'pushCarefully', 'runGh'])

  for (const site of OWNER_LEVEL_SITES) {
    expect(gitLevel(site)).toBe('owner')
  }

  expect(() => gitLevel('reviewCommit' as never)).toThrow()
})

test('off Windows, or with Low switched off, a git keeps the Owner level', () => {
  configureGitLevel({ isWindows: false, lowOn: () => true })
  expect(gitLevel()).toBe('owner')

  configureGitLevel({ isWindows: true, lowOn: () => false })
  expect(gitLevel()).toBe('owner')
})

test('a plan at Low carries its level, stands in the host folder and has the short environment', () => {
  const plan = hostPlan('low')

  expect(plan.level).toBe('low')
  expect(plan.cwd).toBe('C:\\Users\\o\\AppData\\Local\\Temp\\joyfillia-git-host-1')
  expect(plan.env.HERMES_GIT_LEVEL).toBe('low')
  expect(plan.env.HERMES_GIT_CWD).toBe('C:\\W')
  expect(plan.env.PATH).toBe('C:\\Windows')
  expect(plan.env.SystemRoot).toBe('C:\\Windows')
  expect(plan.env.GIT_DIR).toBe('C:\\W\\.git')
  expect(plan.env.GIT_NO_LAZY_FETCH).toBe('1')

  for (const key of [...Object.keys(SECRETS), 'GIT_CONFIG_COUNT', 'GIT_CONFIG_KEY_0', 'GIT_SSH_COMMAND']) {
    expect(plan.env[key], key).toBeUndefined()
  }
})

test('a plan at the Owner level (push, fetch) keeps the environment it is given, from the host folder too', () => {
  const plan = hostPlan('owner')

  expect(plan.level).toBe('owner')
  expect(plan.cwd).toBe('C:\\Users\\o\\AppData\\Local\\Temp\\joyfillia-git-host-1')
  expect(plan.env.HERMES_GIT_LEVEL).toBe('owner')
  expect(plan.env.HERMES_GIT_CWD).toBe('C:\\W')
  expect(plan.env.GIT_SSH_COMMAND).toBe('ssh -i key')
})

test('with no host a git at Low is not planned; at the Owner level it is plain git, as before', () => {
  const plan = (level: 'low' | 'owner') =>
    planNoConsoleGitSpawn({ gitBin: 'git.exe', args: ['status'], isWindows: true, pythonBin: null, level, cwd: 'C:\\W' })

  expect(() => plan('low')).toThrow(PLACE_BLOCKED)
  expect(plan('owner')).toMatchObject({ command: 'git.exe', args: ['status'], cwd: 'C:\\W', level: 'owner' })
})

test('with no host, no git is started at Low', async () => {
  const mark = path.join(scratch, 'started.txt')
  const fakeGit = path.join(scratch, 'fake-git.cjs')

  fs.writeFileSync(fakeGit, `require('node:fs').writeFileSync(${JSON.stringify(mark)}, 'ran')`)
  vi.stubEnv('HERMES_DESKTOP_PYTHON', path.join(scratch, 'no-python-here.exe'))
  vi.stubEnv('HERMES_DESKTOP_HERMES_ROOT', '')
  configureGitLevel({ isWindows: true, lowOn: () => true })

  await expect(execGit(process.execPath, [fakeGit], { cwd: scratch, level: 'low' })).rejects.toThrow(PLACE_BLOCKED)
  expect(fs.existsSync(mark)).toBe(false)

  // The same program at the Owner level does start: the refusal is the level's, not the fake's.
  await execGit(process.execPath, [fakeGit], { cwd: scratch, level: 'owner' })
  expect(fs.existsSync(mark)).toBe(true)
})

test('the host prints the level and the folder git runs in, from a folder of its own; no level means Low', () => {
  const script = path.join(scratch, 'host.py')
  const standsIn = fs.mkdtempSync(path.join(scratch, 'host-folder-'))

  fs.writeFileSync(script, NO_CONSOLE_GIT_SCRIPT)

  const dry = (extra: NodeJS.ProcessEnv) =>
    JSON.parse(
      execFileSync('python3', [script, 'status'], {
        cwd: standsIn,
        encoding: 'utf8',
        env: { PATH: process.env.PATH, HERMES_GIT_ARGV0: JSON.stringify('git'), HERMES_GIT_DRY_RUN: '1', ...extra }
      })
    )

  expect(dry({ HERMES_GIT_LEVEL: 'owner', HERMES_GIT_CWD: '/w' })).toMatchObject({
    argv: ['git', 'status'],
    level: 'owner',
    cwd: '/w',
    host_cwd: standsIn
  })
  expect(dry({ HERMES_GIT_CWD: '/w' })).toMatchObject({ level: 'low', cwd: '/w' })
})
