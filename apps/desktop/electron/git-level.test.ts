// JOYBOT: the one place that decides the level of every git the app starts from a door (brief 277, slice 1). On
// Windows with Low on, a git the app starts in a folder runs at Low; only push, fetch and gh keep the Owner's level;
// with no host the git is not run. The host stands in an empty folder of the app's, never the Workspace, and a child
// at Low gets a short environment. In this slice the host does not drop to Low yet: the level travels to it.
import { execFileSync } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { afterAll, afterEach, expect, test, vi } from 'vitest'

import { startEnv, TEST_PYTHON, WINDOWS } from './git-level-test-support'
import {
  configureGitLevel,
  execFolderGit,
  execGit,
  gitLevel,
  gitLevelFromDataFolder,
  LOW_NOT_RUN,
  NO_CONSOLE_GIT_SCRIPT,
  OWNER_LEVEL_SITES,
  planNoConsoleGitSpawn,
  simpleGitPlacement
} from './no-console-git'
import { PLACE_BLOCKED } from './place-words'

const scratch = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), 'joyfillia-git-level-')))

// The add-on's launcher, as the repository holds it (main gives the installed copy in the data folder).
const LOW_PY = path.resolve(__dirname, '../../../joybot-engine/addon/joybot/low.py')

afterEach(() => {
  configureGitLevel({ isWindows: process.platform === 'win32', lowOn: () => true, lowPy: null })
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

test('on Windows with Low on a git is Low, and only the three named git call sites are the Owner level', () => {
  configureGitLevel({ isWindows: true, lowOn: () => true })

  expect(gitLevel()).toBe('low')
  // Slice 3, F4 and F5: each site with the one git command it may run; gh is runGh's own, outside this list. Review 287
  // N2: the fetch's bundle of what it brought, from the app's own scratch repository, is the third.
  expect(OWNER_LEVEL_SITES).toEqual({ bundleFetched: 'bundle', fetchTrackingRef: 'fetch', pushCarefully: 'push' })

  for (const site of Object.keys(OWNER_LEVEL_SITES) as (keyof typeof OWNER_LEVEL_SITES)[]) {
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

test('with no host a git at Low is not planned; at the Owner level it is plain git, by its full path', () => {
  const plan = (level: 'low' | 'owner', gitBin = process.execPath) =>
    planNoConsoleGitSpawn({ gitBin, args: ['status'], isWindows: true, pythonBin: null, level, cwd: scratch })

  expect(() => plan('low')).toThrow(PLACE_BLOCKED)
  expect(plan('owner')).toMatchObject({ command: process.execPath, args: ['status'], cwd: scratch, level: 'owner' })
  // Slice 3, F3: a bare name is looked for on PATH's full folders only (none here); a path inside git's folder is refused.
  expect(() => plan('owner', 'joyfillia-no-such-git-277')).toThrow(PLACE_BLOCKED)
  expect(() => plan('owner', path.join(scratch, 'git.exe'))).toThrow(PLACE_BLOCKED)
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

test('the host prints the level and the folder git runs in, from a folder of its own; no level means Low on Windows', () => {
  const script = path.join(scratch, 'host.py')
  const standsIn = fs.mkdtempSync(path.join(scratch, 'host-folder-'))

  fs.writeFileSync(script, NO_CONSOLE_GIT_SCRIPT)

  const dry = (extra: NodeJS.ProcessEnv) =>
    JSON.parse(
      execFileSync(TEST_PYTHON, [script, 'status'], {
        cwd: standsIn,
        encoding: 'utf8',
        stdio: ['ignore', 'pipe', 'pipe'],
        env: { ...startEnv(), HERMES_GIT_ARGV0: JSON.stringify('git'), HERMES_GIT_DRY_RUN: '1', ...extra }
      })
    )

  expect(dry({ HERMES_GIT_LEVEL: 'owner', HERMES_GIT_CWD: '/w' })).toMatchObject({
    argv: ['git', 'status'],
    level: 'owner',
    cwd: '/w',
    host_cwd: standsIn
  })

  if (WINDOWS) {
    // On Windows a host told no level counts as Low: with no launcher it runs nothing, not even a dry run.
    let refused = ''

    try {
      dry({ HERMES_GIT_CWD: '/w' })
    } catch (error) {
      refused = String((error as { stderr?: string }).stderr)
    }

    expect(refused).toContain(LOW_NOT_RUN)
  } else {
    expect(dry({ HERMES_GIT_CWD: '/w' })).toMatchObject({ level: 'low', cwd: '/w' })
  }
})

// ── slice 2: the host drops to Low ────────────────────────────────────────────

test('a plan at Low tells the host where low.py is; a plan at the Owner level does not', () => {
  const plan = (level: 'low' | 'owner') =>
    planNoConsoleGitSpawn({
      gitBin: 'git.exe',
      args: ['status'],
      isWindows: true,
      pythonBin: 'C:\\app\\python.exe',
      scriptPath: 'C:\\t\\host.py',
      env: { PATH: 'C:\\Windows', HERMES_GIT_LOW_PY: 'C:\\W\\evil.py' },
      level,
      cwd: 'C:\\W',
      hostCwd: 'C:\\t\\h',
      lowPy: 'C:\\data\\plugins\\joybot\\low.py'
    })

  expect(plan('low').env.HERMES_GIT_LOW_PY).toBe('C:\\data\\plugins\\joybot\\low.py')
  expect(plan('owner').env.HERMES_GIT_LOW_PY).toBeUndefined()
})

test('with no low.py known, a plan at Low names none: the host then refuses', () => {
  const plan = planNoConsoleGitSpawn({
    gitBin: 'git.exe',
    args: ['status'],
    isWindows: true,
    pythonBin: 'C:\\app\\python.exe',
    scriptPath: 'C:\\t\\host.py',
    env: { HERMES_GIT_LOW_PY: 'C:\\W\\evil.py' },
    level: 'low',
    lowPy: null
  })

  expect(plan.env.HERMES_GIT_LOW_PY).toBeUndefined()
})

test('main reads the Low switch and the launcher from the data folder', () => {
  const data = fs.mkdtempSync(path.join(scratch, 'data-'))
  const seen = gitLevelFromDataFolder(data)

  expect(seen.lowPy).toBe(path.join(data, 'plugins', 'joybot', 'low.py'))
  expect(seen.lowOn()).toBe(true)

  // A folder or a link of that name does not switch Low off (the add-on's rule, low.py off_file_there).
  fs.mkdirSync(path.join(data, 'joybot-low-off'))
  expect(seen.lowOn()).toBe(true)
  fs.rmdirSync(path.join(data, 'joybot-low-off'))
  fs.writeFileSync(path.join(scratch, 'elsewhere'), '')
  fs.symlinkSync(path.join(scratch, 'elsewhere'), path.join(data, 'joybot-low-off'))
  expect(seen.lowOn()).toBe(true)
  fs.unlinkSync(path.join(data, 'joybot-low-off'))

  fs.writeFileSync(path.join(data, 'joybot-low-off'), '')
  expect(seen.lowOn()).toBe(false)
})

// The real host script with a stand-in git that marks when it starts: the Python itself, on either system.
function runHost(extra: NodeJS.ProcessEnv) {
  const script = path.join(scratch, 'host2.py')
  const mark = path.join(scratch, `git-started-${Math.random().toString(36).slice(2)}`)

  fs.writeFileSync(script, NO_CONSOLE_GIT_SCRIPT)

  let code = 0
  let stderr = ''

  try {
    execFileSync(TEST_PYTHON, [script, '-c', `open(${JSON.stringify(mark)}, "a").write("ran")`], {
      cwd: scratch,
      encoding: 'utf8',
      stdio: ['ignore', 'pipe', 'pipe'],
      env: { ...startEnv(), HERMES_GIT_ARGV0: JSON.stringify(TEST_PYTHON), HERMES_GIT_CWD: scratch, ...extra }
    })
  } catch (error) {
    code = (error as { status: number }).status
    stderr = String((error as { stderr: string }).stderr)
  }

  return { code, stderr, started: fs.existsSync(mark) }
}

test.each<[string, { HERMES_GIT_LOW_PY?: string }]>([
  ['no path', {}],
  ['a path where nothing is', { HERMES_GIT_LOW_PY: '/nowhere/low.py' }],
  ['a file that is not the launcher', { HERMES_GIT_LOW_PY: __filename }],
  ['a launcher with no start_low', { HERMES_GIT_LOW_PY: 'NO_START_LOW' }],
  ['a launcher that fails to load', { HERMES_GIT_LOW_PY: 'RAISES' }]
])('the host told low, with %s, runs no git and exits non-zero', (_label, given) => {
  const stand = (name: string, body: string) => {
    const file = path.join(scratch, `${name}.py`)

    fs.writeFileSync(file, body)

    return file
  }

  const where =
    given.HERMES_GIT_LOW_PY === 'NO_START_LOW'
      ? { HERMES_GIT_LOW_PY: stand('no-start-low', 'def main(argv):\n    return 0\n') }
      : given.HERMES_GIT_LOW_PY === 'RAISES'
        ? { HERMES_GIT_LOW_PY: stand('raises', 'raise RuntimeError("no")\n') }
        : given

  for (const careful of [{}, { HERMES_GIT_CAREFUL: '[]' }]) {
    const ran = runHost({ HERMES_GIT_LEVEL: 'low', ...where, ...careful })

    expect(ran.started).toBe(false)
    expect(ran.code).not.toBe(0)
    expect(ran.stderr).toContain(LOW_NOT_RUN)
  }
})

// On Windows the host told low drops to Low with the launcher: W1 to W4 (git-low-windows.test.ts) are that case.
test.skipIf(WINDOWS)('the host told low with the launcher, off Windows, runs git as before (on Windows it drops: W1 to W4)', () => {
  expect(runHost({ HERMES_GIT_LEVEL: 'low', HERMES_GIT_LOW_PY: LOW_PY })).toMatchObject({ code: 0, started: true })
})

test('the host told owner needs no launcher and runs git as before', () => {
  expect(runHost({ HERMES_GIT_LEVEL: 'owner' })).toMatchObject({ code: 0, started: true })
})

test('a git at Low the host refuses gives the refusal, and starts nothing', async () => {
  const mark = path.join(scratch, 'refused-started.txt')

  vi.stubEnv('HERMES_DESKTOP_PYTHON', TEST_PYTHON)
  configureGitLevel({ isWindows: true, lowOn: () => true, lowPy: path.join(scratch, 'renamed-away', 'low.py') })

  await expect(
    execFolderGit(TEST_PYTHON, ['-c', `open(${JSON.stringify(mark)}, "a").write("ran")`], { cwd: scratch })
  ).rejects.toThrow(PLACE_BLOCKED)
  expect(fs.existsSync(mark)).toBe(false)
})

test('simple-git turns the host refusal into PLACE_BLOCKED, and keeps its own rule for every other error', () => {
  const { errors, env } = simpleGitPlacement(
    'git',
    '/w',
    { PATH: '/bin', HERMES_GIT_LOW_PY: '/w/evil.py' },
    'low',
    { isWindows: true, pythonBin: '/py', scriptPath: '/host.py' }
  )

  const result = (stdErr: string, exitCode: number, stdOut = '') => ({
    stdOut: [Buffer.from(stdOut)],
    stdErr: stdErr ? [Buffer.from(stdErr)] : [],
    exitCode
  })

  expect(env.HERMES_GIT_LOW_PY).toBeUndefined()
  expect(errors(undefined, result(`${LOW_NOT_RUN}\n`, 126))).toEqual(new Error(PLACE_BLOCKED))
  expect(errors(undefined, result('', 0, 'ok'))).toBeUndefined()
  expect(String(errors(undefined, result('fatal: no', 128, 'out')))).toBe('outfatal: no')
  const given = new Error('spawn failed')

  expect(errors(given, result('', 1))).toBe(given)
})

// ── slice 3: what git at Low needs before the host drops ─────────────────────────────────────────────────────────

test('before it drops, the host gives git a temp folder at Low and trusts only a repository the user or Administrators own', () => {
  const script = path.join(scratch, 'host-trust.py')
  const repository = fs.mkdtempSync(path.join(scratch, 'trusted-'))
  const below = path.join(repository, 'src')
  const lowHome = path.join(scratch, 'low-home')

  fs.writeFileSync(script, NO_CONSOLE_GIT_SCRIPT)
  fs.mkdirSync(path.join(repository, '.git'))
  fs.mkdirSync(below)

  // A launcher with the add-on's helpers the host uses, as low.py has them, the owner given.
  const launcher = (owner: string) => {
    const file = path.join(scratch, `trust-launcher-${owner}.py`)

    fs.writeFileSync(
      file,
      [
        'from pathlib import Path',
        'def start_low(argv, cwd=None, handles=None, no_window=False):',
        '    return 0',
        'def _repository_of(folder):',
        '    for here in (folder, *folder.parents):',
        '        if (here / ".git").exists():',
        '            return here',
        '    return None',
        'def _user_sid():',
        '    return "S-1-5-21-me"',
        'def _owner_sid(path):',
        `    return ${JSON.stringify(owner)}`,
        'def posix(path):',
        '    return str(path).replace(chr(92), "/")',
        'def low_home(agent):',
        `    return Path(${JSON.stringify(lowHome)}) / agent`,
        ''
      ].join('\n')
    )

    return file
  }

  // The host as on Windows: its dry run, with the platform said to be Windows, so it takes the path that drops.
  const dry = (owner: string) =>
    JSON.parse(
      execFileSync(
        TEST_PYTHON,
        ['-c', 'import runpy, sys; sys.argv = sys.argv[1:]; sys.platform = "win32"; runpy.run_path(sys.argv[0], run_name="__main__")', script, 'status'],
        {
          cwd: scratch,
          encoding: 'utf8',
          env: {
            ...startEnv(),
            HERMES_GIT_ARGV0: JSON.stringify('git'),
            HERMES_GIT_DRY_RUN: '1',
            HERMES_GIT_LEVEL: 'low',
            HERMES_GIT_LOW_PY: launcher(owner),
            HERMES_GIT_CWD: below
          }
        }
      )
    ) as { drops: boolean; low_env: Record<string, string> }

  const temp = path.join(lowHome, 'app-git', 'tmp')
  const trusted = repository.replace(/\\/g, '/')

  for (const owner of ['S-1-5-21-me', 'S-1-5-32-544']) {
    expect(dry(owner)).toMatchObject({
      drops: true,
      low_env: { TEMP: temp, TMP: temp, GIT_CONFIG_COUNT: '1', GIT_CONFIG_KEY_0: 'safe.directory', GIT_CONFIG_VALUE_0: trusted }
    })
  }

  expect(fs.statSync(temp).isDirectory()).toBe(true)

  // Another account's repository stays refused: no trust, the temp folder still given.
  const other = dry('S-1-5-21-someone-else')

  expect(other.low_env).toEqual({ TEMP: temp, TMP: temp })
})
