// JOYBOT: the app's git really runs at Low on Windows (brief 277, slice 2). Windows only: elsewhere there is no Low
// to drop to, and the host runs git as before. The host is the real no-console host, the launcher the add-on's own
// `low.py` from this repository, the git doors the registered handlers. Scratch folders only.
//
// W1: a git the doors start is at Low (Windows' `whoami` stands in for git: no alias may be used).
// W2: a program the doors start cannot write into the Owner's home (Windows' `cmd` stands in for git, as `whoami` in
//     W1); and review 274's hook plant, with no careful list, writes nothing there either. Neither needs a Python at
//     Low: on a hosted machine the test Python sits where a program at Low cannot start it.
// W3: stage and commit work through the handlers in a folder labelled Low, as a Workspace's is.
// W4: with the launcher renamed away, no git starts.
import { execFileSync } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest'

import { configureGitLevel, execFolderGit } from './no-console-git'
import { PLACE_BLOCKED } from './place-words'

const WINDOWS = process.platform === 'win32'
const LOW_SID = 'S-1-16-4096'
const LOW_PY = path.resolve(__dirname, '../../../joybot-engine/addon/joybot/low.py')

const electron = vi.hoisted(() => ({
  handlers: new Map<string, (...args: unknown[]) => unknown>()
}))

vi.mock('electron', () => ({
  ipcMain: {
    handle: (channel: string, handler: (...args: unknown[]) => unknown) => electron.handlers.set(channel, handler)
  }
}))

describe.skipIf(!WINDOWS)('on Windows, the doors git runs at Low (skipped elsewhere: no Low to drop to)', () => {
  const scratch = WINDOWS ? fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), 'joyfillia-git-low-'))) : ''
  let python = ''

  const run = (file: string, args: string[], cwd = scratch) =>
    execFileSync(file, args, { cwd, encoding: 'utf8', windowsHide: true }).trim()

  const git = (cwd: string, ...args: string[]) => run('git', ['-c', 'user.email=t@localhost', '-c', 'user.name=t', ...args], cwd)

  let n = 0

  // A Workspace as the app makes one: a repository with a commit and a change, labelled Low as `label_low` labels it
  // (low.py), owned by the user. In an elevated session the folder would be owned by Administrators, and git at Low
  // calls that dubious ownership (measure 2): `safe.directory` is slice 3's, so the test hands the folder to the user.
  function workspace(): string {
    n += 1
    const dir = path.join(scratch, `W${n}`)

    fs.mkdirSync(dir)
    git(dir, 'init', '-q', '-b', 'main')
    git(dir, 'config', 'user.email', 't@localhost')
    git(dir, 'config', 'user.name', 't')
    git(dir, 'config', 'core.autocrlf', 'false')
    fs.writeFileSync(path.join(dir, 'work.txt'), 'first\n')
    git(dir, 'add', 'work.txt')
    git(dir, 'commit', '-q', '-m', 'work')
    git(dir, 'branch', 'other')
    fs.writeFileSync(path.join(dir, 'work.txt'), 'changed\n')
    fs.writeFileSync(path.join(dir, 'new.txt'), 'fresh\n')
    run('icacls', [dir, '/setintegritylevel', '(OI)(CI)low'])

    for (const top of [dir, path.join(dir, '.git')]) {
      run('takeown', ['/f', top])
    }

    return dir
  }

  const door = (name: string, ...args: unknown[]) => Promise.resolve(electron.handlers.get(`hermes:git:${name}`)!({}, ...args))

  beforeAll(async () => {
    python = (() => {
      for (const candidate of [process.env.__HERMES_TEST_PYTHON, 'python3', 'python']) {
        try {
          return candidate ? run(candidate, ['-c', 'import sys; print(sys.executable)']) : ''
        } catch {
          continue
        }
      }

      return ''
    })()
    expect(python, 'the host needs a Python').toBeTruthy()
    vi.stubEnv('HERMES_DESKTOP_PYTHON', python)
    configureGitLevel({ isWindows: true, lowOn: () => true, lowPy: LOW_PY })

    const { registerGitIpc } = await import('./git-ipc')

    registerGitIpc({
      resolveGitBinary: () => 'git',
      resolveGhBinary: () => path.join(scratch, 'no-gh-here'),
      refusePlace: async () => {},
      trashItem: async target => fs.renameSync(target, path.join(scratch, `bin-${(n += 1)}-${path.basename(target)}`))
    })
  })

  afterAll(() => {
    configureGitLevel({ isWindows: WINDOWS, lowOn: () => true, lowPy: null })
    vi.unstubAllEnvs()

    if (scratch) {
      fs.rmSync(scratch, { recursive: true, force: true })
    }
  })

  it('W1: a git the doors start is at Low', async () => {
    const dir = workspace()
    const whoami = path.join(process.env.SystemRoot || 'C:\\Windows', 'System32', 'whoami.exe')
    const found = await execFolderGit(whoami, ['/groups'], { cwd: dir, timeoutMs: 30_000 })

    expect(found.code).toBe(0)
    expect(found.stdout).toContain(LOW_SID)
  })

  it('W2: a program the doors start cannot write into the Owner home', async () => {
    const dir = workspace()
    const target = path.join(process.env.USERPROFILE || os.homedir(), `joyfillia-w2-277-${process.pid}.txt`)
    const cmd = path.join(process.env.SystemRoot || 'C:\\Windows', 'System32', 'cmd.exe')

    // Makes an empty file and says what happened: `copy` its own words, then WROTE or REFUSED.
    const tries = (file: string) =>
      execFolderGit(cmd, ['/d', '/c', 'copy', '/y', 'nul', file, '&&', 'echo', 'WROTE', '||', 'echo', 'REFUSED'], {
        cwd: dir,
        timeoutMs: 30_000
      })

    // The same program writes where Low may write: what stops it below is its level, nothing else.
    const control = await tries(path.join(dir, 'beside.txt'))

    expect(control.stdout, control.stdout + control.stderr).toContain('WROTE')
    expect(fs.existsSync(path.join(dir, 'beside.txt'))).toBe(true)

    let found = { stdout: '', stderr: '' }

    try {
      found = await tries(target)
    } finally {
      expect(fs.existsSync(target), 'a file was written into the Owner home').toBe(false)
      fs.rmSync(target, { force: true })
    }

    expect(found.stdout, found.stdout + found.stderr).toContain('REFUSED')
    expect(found.stdout).not.toContain('WROTE')
  })

  it('W2: the hook plant of review 274, with no careful list, writes nothing into the Owner home', async () => {
    const dir = workspace()
    const target = path.join(process.env.USERPROFILE || os.homedir(), `joyfillia-plant-277-${process.pid}.txt`)
    const ran = path.join(dir, 'plant-ran.txt')
    const posix = (file: string) => `'${file.replace(/\\/g, '/')}'`

    // The plant: shell lines git's own `sh` runs, which mark that they ran and try to write into the Owner's home.
    const command =
      `echo ran >> ${posix(ran)}; ` +
      // git adds the event's own arguments after a command from the settings: the last word takes them.
      `if echo x > ${posix(target)}; then echo 'wrote the home' >> ${posix(ran)}; else echo refused >> ${posix(ran)}; fi; true`

    // Review 274, finding 1: a hook named in the settings, on the event a written index fires (git 2.54 on), and the same
    // program as the hooks folder's own `post-index-change` for an older git.
    git(dir, 'config', 'hook.plant.event', 'post-index-change')
    git(dir, 'config', 'hook.plant.command', command)
    fs.writeFileSync(path.join(dir, '.git', 'hooks', 'post-index-change'), `#!/bin/sh\n${command}\n`)
    // The bare git of a door, with no careful list: the hooks may start. Either the plant runs at Low, or the `sh` that
    // starts it stops at Low before it (NtCreateDirectoryObject, as in the Approach's measure 3). Never a file.
    let stderr = ''

    try {
      // An add always writes the index, which fires the event. A status does not: it writes the index only when a
      // file's time changed and its content did not, and this Workspace's tracked file is changed (found on the Owner's
      // computer, 30 November 2026: the index was not rewritten, so no hook was asked for and the test showed nothing).
      stderr = (await execFolderGit('git', ['add', 'new.txt'], { cwd: dir, timeoutMs: 60_000 })).stderr
    } finally {
      expect(fs.existsSync(target), 'a file was written into the Owner home').toBe(false)
      fs.rmSync(target, { force: true })
    }

    const marks = fs.existsSync(ran) ? fs.readFileSync(ran, 'utf8') : ''

    expect(marks).not.toContain('wrote the home')
    expect(
      marks.includes('ran') || stderr.includes('NtCreateDirectoryObject'),
      `the plant must have run, or sh have stopped at Low; stderr: ${stderr}`
    ).toBe(true)
  })

  it('W3: stage and commit work through the handlers in a folder labelled Low', async () => {
    const dir = workspace()

    await door('review:stage', dir, null)
    await door('review:commit', dir, 'from the window, at Low', false)

    expect(git(dir, 'log', '-1', '--format=%s')).toBe('from the window, at Low')
    // The index was written by a git at Low: it carries the Low label.
    expect(run('icacls', [path.join(dir, '.git', 'index')])).toMatch(/Mandatory Label\\Low Mandatory Level/)
  })

  it('W4: with the launcher renamed away, no git starts', async () => {
    const dir = workspace()
    const copy = path.join(scratch, 'launcher', 'low.py')
    const mark = path.join(dir, 'started.txt')

    fs.mkdirSync(path.dirname(copy))
    fs.copyFileSync(LOW_PY, copy)
    fs.renameSync(copy, `${copy}.away`)
    configureGitLevel({ lowPy: copy })

    try {
      await expect(
        execFolderGit(python, ['-c', `open(${JSON.stringify(mark)}, "w")`], { cwd: dir, timeoutMs: 30_000 })
      ).rejects.toThrow(PLACE_BLOCKED)
      await expect(door('review:stage', dir, null)).rejects.toThrow(PLACE_BLOCKED)
      expect(await door('repoStatus', dir)).toBeNull()
    } finally {
      configureGitLevel({ lowPy: LOW_PY })
    }

    expect(fs.existsSync(mark)).toBe(false)
    expect(git(dir, 'diff', '--cached', '--name-only')).toBe('')
  })
})
