// JOYBOT: the git doors of the bridge ask the one refusal of Joyfillia's own and the Owner's places, and fix the work
// tree they change on git's command line (brief 268, from review 267). Real git, only in scratch folders this file
// makes; every protected place is a stand-in under them. Never a person's folder.
// JOYBOT: these tests run the app's git at the Owner's level, as before brief 277 (git-tests-at-owner-level.ts).
import './git-tests-at-owner-level'

import { execFile, execFileSync } from 'node:child_process'
import fs from 'node:fs'
import http from 'node:http'
import os from 'node:os'
import path from 'node:path'

import { afterAll, beforeEach, describe, expect, it, vi } from 'vitest'

const electron = vi.hoisted(() => ({
  handlers: new Map<string, (...args: unknown[]) => unknown>()
}))

vi.mock('electron', () => ({
  app: { getPath: () => process.env.JOYFILLIA_TEST_HOME! },
  BrowserWindow: { fromWebContents: () => null, getAllWindows: () => [] },
  dialog: { showOpenDialog: vi.fn() },
  ipcMain: {
    handle: (channel: string, handler: (...args: unknown[]) => unknown) => electron.handlers.set(channel, handler)
  },
  shell: { showItemInFolder: vi.fn(), openPath: vi.fn(), trashItem: vi.fn() }
}))

vi.mock('./desktop-plugin-install', () => ({ installDesktopPluginFromGit: vi.fn(), probePluginRepo: vi.fn() }))
vi.mock('./desktop-plugins-root', () => ({
  DESKTOP_PLUGINS_DIR: 'desktop-plugins',
  ensureDir: vi.fn(async (dir: string) => dir),
  migrateProfileScopedDesktopPlugins: vi.fn(),
  reconcileUnifiedDesktopHalves: vi.fn()
}))

const scratch = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), 'joyfillia-git-doors-')))
const home = path.join(scratch, 'home')
process.env.JOYFILLIA_TEST_HOME = home

import { JOYFILLIA_DATA_BLOCKED, ownerPlaces, PLACE_BLOCKED, registerFsIpc } from './fs-ipc'
import { registerGitIpc } from './git-ipc'
import type { GitGuard } from './git-place'
import { reviewRevert } from './git-review-ops'
import { switchBranch } from './git-worktree-ops'
import { resolveRequestedPathForIpc } from './hardening'

const above = path.join(scratch, 'Local')
const data = path.join(above, 'Company')
const startup = path.join(scratch, 'Roaming', 'Microsoft', 'Windows', 'Start Menu', 'Programs', 'Startup')
const bin = path.join(scratch, 'bin')

for (const dir of [data, startup, bin, home]) {
  fs.mkdirSync(dir, { recursive: true })
}

fs.writeFileSync(path.join(data, 'config.yaml'), 'low: on\n')
fs.writeFileSync(path.join(data, 'vault.json'), '{}\n')

const { refusePlace } = registerFsIpc({
  hermesHome: data,
  readActiveDesktopProfile: () => null,
  expandUserPath: value => value,
  resolveRequestedPathForIpc,
  directoryExists: value => fs.existsSync(value) && fs.statSync(value).isDirectory(),
  resolveGitBinary: () => 'git',
  ownerPlaces: () =>
    ownerPlaces({
      platform: 'win32',
      home,
      appData: path.join(scratch, 'Roaming'),
      documents: path.join(home, 'Documents'),
      userData: path.join(scratch, 'Roaming', 'Joyfillia'),
      exe: path.join(scratch, 'Programs', 'Joyfillia', 'Joyfillia.exe')
    })
})

// The bin: a scratch folder; `refuseBin` makes it refuse, as a share or a full disk would.
let refuseBin = false
const binned: string[] = []

async function trash(target: string): Promise<void> {
  if (refuseBin) {
    throw new Error('The bin refused it.')
  }

  binned.push(target)
  fs.renameSync(target, path.join(bin, `${binned.length}-${path.basename(target)}`))
}

registerGitIpc({ resolveGitBinary: () => 'git', resolveGhBinary: () => 'gh', refusePlace, trashItem: trash })

const call = (channel: string, ...args: unknown[]) => electron.handlers.get(`hermes:git:${channel}`)!({}, ...args)

const git = (cwd: string, ...args: string[]) =>
  execFileSync('git', ['-c', 'user.email=t@localhost', '-c', 'user.name=t', ...args], { cwd })
    .toString()
    .trim()

let n = 0

// A Workspace: a repository with one committed file and a branch `evil` that adds `evil.bat`.
function workspace(): string {
  const dir = path.join(scratch, `W${(n += 1)}`)

  fs.mkdirSync(dir)
  git(dir, 'init', '-q', '-b', 'main')
  // The repository's own line endings, so what git writes back is byte for byte what was committed (Git for Windows
  // turns `\n` into `\r\n` on checkout by its own system setting).
  git(dir, 'config', 'core.autocrlf', 'false')
  // Who commits, in the repository's own settings: the tests read none of the computer's (vitest.git-isolation.ts).
  git(dir, 'config', 'user.email', 't@localhost')
  git(dir, 'config', 'user.name', 't')
  fs.writeFileSync(path.join(dir, 'work.txt'), 'first\n')
  git(dir, 'add', 'work.txt')
  git(dir, 'commit', '-q', '-m', 'work')
  git(dir, 'switch', '-q', '-c', 'evil')
  fs.writeFileSync(path.join(dir, 'evil.bat'), 'echo ran\n')
  git(dir, 'add', 'evil.bat')
  git(dir, 'commit', '-q', '-m', 'evil')
  git(dir, 'switch', '-q', 'main')

  return dir
}

// A folder of the Owner's that is not a Workspace, with a letter in it.
function ownersFolder(): string {
  const dir = path.join(scratch, `Documents${(n += 1)}`)

  fs.mkdirSync(dir)
  fs.writeFileSync(path.join(dir, 'letter.txt'), 'precious\n')

  return dir
}

beforeEach(() => {
  refuseBin = false
  binned.length = 0
})

afterAll(() => {
  fs.rmSync(scratch, { recursive: true, force: true })
})

describe("a Workspace's own git settings name another folder as the work tree (core.worktree)", () => {
  it('revert is refused and the other folder keeps its files', async () => {
    const w = workspace()
    const other = ownersFolder()

    git(w, 'config', 'core.worktree', other)

    await expect(call('review:revert', w, null)).rejects.toThrow(PLACE_BLOCKED)
    expect(fs.readFileSync(path.join(other, 'letter.txt'), 'utf8')).toBe('precious\n')
  })

  it('a branch switch is refused and writes nothing into the Start-up folder', async () => {
    const w = workspace()

    git(w, 'config', 'core.worktree', startup)

    await expect(call('branchSwitch', w, 'evil')).rejects.toThrow()
    expect(fs.readdirSync(startup)).toEqual([])
  })
})

describe('the data folder and the places that hold it', () => {
  it('worktreeAdd makes no repository in the data folder, nor in a folder that holds it', async () => {
    for (const target of [data, above]) {
      await expect(call('worktreeAdd', target, {}), target).rejects.toThrow(JOYFILLIA_DATA_BLOCKED)
    }

    expect(fs.existsSync(path.join(data, '.git'))).toBe(false)
    expect(fs.existsSync(path.join(above, '.git'))).toBe(false)
  })

  it('revert, stage and commit are refused in the data folder, and its files stay', async () => {
    // As if a repository had been made there before this brief.
    git(data, 'init', '-q')
    git(data, 'commit', '-q', '--allow-empty', '-m', 'Initial commit')

    for (const [door, ...args] of [
      ['review:revert', data, null],
      ['review:stage', data, null],
      ['review:commit', data, 'x', false]
    ] as const) {
      await expect(call(door, ...args), door).rejects.toThrow(JOYFILLIA_DATA_BLOCKED)
    }

    expect(fs.readdirSync(data).sort()).toEqual(['.git', 'config.yaml', 'vault.json'])
    fs.rmSync(path.join(data, '.git'), { recursive: true, force: true })
  })
})

describe('a folder becomes a repository only when it is empty', () => {
  it('a folder with a file, even a hidden one, is refused and gets no .git', async () => {
    const owners = ownersFolder()
    const hidden = path.join(scratch, `Hidden${(n += 1)}`)

    fs.mkdirSync(hidden)
    fs.writeFileSync(path.join(hidden, 'desktop.ini'), '[.ShellClassInfo]\n')

    for (const target of [owners, hidden]) {
      await expect(call('worktreeAdd', target, {}), target).rejects.toThrow(PLACE_BLOCKED)
      expect(fs.existsSync(path.join(target, '.git')), target).toBe(false)
    }
  })

  it('an empty folder is made a repository and gets its worktree', async () => {
    const empty = path.join(scratch, `New${(n += 1)}`)

    fs.mkdirSync(empty)

    const made = (await call('worktreeAdd', empty, { name: 'first' })) as { path: string; repoRoot: string }

    expect(made.repoRoot).toBe(empty)
    expect(fs.existsSync(made.path)).toBe(true)
  })
})

describe('a .git that belongs to another repository', () => {
  it('a .git file pointing at another repository is refused: no index, no history, no files of it change', async () => {
    const owners = workspace()
    const w = path.join(scratch, `W${(n += 1)}`)

    fs.mkdirSync(w)
    fs.writeFileSync(path.join(w, '.git'), `gitdir: ${path.join(owners, '.git')}\n`)
    const head = git(owners, 'rev-parse', 'HEAD')

    for (const [door, ...args] of [
      ['review:stage', w, null],
      ['review:commit', w, 'x', false],
      ['review:revert', w, null],
      ['worktreeAdd', w, { name: 'x' }],
      ['branchSwitch', w, 'evil']
    ] as const) {
      await expect(call(door, ...args), door).rejects.toThrow(PLACE_BLOCKED)
    }

    expect(git(owners, 'rev-parse', 'HEAD')).toBe(head)
    expect(git(owners, 'status', '--porcelain')).toBe('')
    expect(fs.existsSync(path.join(owners, '.worktrees'))).toBe(false)
  })

  it('a .git that is a link (a junction on Windows) to another repository is refused', async () => {
    const owners = workspace()
    const w = path.join(scratch, `W${(n += 1)}`)

    fs.mkdirSync(w)
    fs.symlinkSync(path.join(owners, '.git'), path.join(w, '.git'), 'junction')

    for (const [door, ...args] of [
      ['review:revert', w, null],
      ['review:stage', w, null],
      ['branchSwitch', w, 'evil']
    ] as const) {
      await expect(call(door, ...args), door).rejects.toThrow(PLACE_BLOCKED)
    }

    expect(git(owners, 'status', '--porcelain')).toBe('')
  })

  it('a worktree inside its own repository still reverts', async () => {
    const w = workspace()
    const made = (await call('worktreeAdd', w, { name: 'lane' })) as { path: string }

    fs.writeFileSync(path.join(made.path, 'new.txt'), 'x')
    await expect(call('review:revert', made.path, null)).resolves.toEqual({ ok: true })
    expect(fs.existsSync(path.join(made.path, 'new.txt'))).toBe(false)
    expect(binned).toEqual([path.join(made.path, 'new.txt')])
  })
})

describe('revert bins what git does not know, never git clean', () => {
  it('the untracked files and folders go to the bin; a folder with its own .git and an ignored file stay', async () => {
    const w = workspace()

    fs.writeFileSync(path.join(w, 'work.txt'), 'changed\n')
    fs.writeFileSync(path.join(w, 'new.txt'), 'new\n')
    fs.mkdirSync(path.join(w, 'drafts', 'deep'), { recursive: true })
    fs.writeFileSync(path.join(w, 'drafts', 'deep', 'a.md'), 'a\n')
    fs.writeFileSync(path.join(w, '.gitignore'), 'kept.log\n')
    git(w, 'add', '.gitignore')
    git(w, 'commit', '-q', '-m', 'ignore')
    fs.writeFileSync(path.join(w, 'kept.log'), 'log\n')
    fs.mkdirSync(path.join(w, 'nested'))
    git(path.join(w, 'nested'), 'init', '-q')

    await expect(call('review:revert', w, null)).resolves.toEqual({ ok: true })

    expect(binned.sort()).toEqual([path.join(w, 'drafts') + path.sep, path.join(w, 'new.txt')].sort())
    expect(fs.readFileSync(path.join(w, 'work.txt'), 'utf8')).toBe('first\n')
    expect(fs.existsSync(path.join(w, 'kept.log'))).toBe(true)
    expect(fs.existsSync(path.join(w, 'nested', '.git'))).toBe(true)
    expect(fs.readdirSync(bin).some(name => name.endsWith('new.txt'))).toBe(true)
  })

  it('one file: only that file is binned', async () => {
    const w = workspace()

    fs.writeFileSync(path.join(w, 'a.txt'), 'a\n')
    fs.writeFileSync(path.join(w, 'b.txt'), 'b\n')

    await call('review:revert', w, 'a.txt')

    expect(binned).toEqual([path.join(w, 'a.txt')])
    expect(fs.existsSync(path.join(w, 'b.txt'))).toBe(true)
  })

  it('when the bin refuses, the revert stops: nothing is removed and no tracked file is restored', async () => {
    const w = workspace()

    fs.writeFileSync(path.join(w, 'work.txt'), 'changed\n')
    fs.writeFileSync(path.join(w, 'new.txt'), 'new\n')
    refuseBin = true

    await expect(call('review:revert', w, null)).rejects.toThrow('The bin refused it.')
    expect(fs.readFileSync(path.join(w, 'new.txt'), 'utf8')).toBe('new\n')
    expect(fs.readFileSync(path.join(w, 'work.txt'), 'utf8')).toBe('changed\n')
  })

  it('an untracked link that leads out of the work tree is refused, and its target stays', async () => {
    const w = workspace()
    const other = ownersFolder()

    fs.symlinkSync(other, path.join(w, 'to-letters'), 'junction')

    await expect(call('review:revert', w, null)).rejects.toThrow(PLACE_BLOCKED)
    expect(binned).toEqual([])
    expect(fs.existsSync(path.join(other, 'letter.txt'))).toBe(true)
  })
})

describe("a change to the folder's settings after the check changes nothing", () => {
  // The refusal is the last step before git runs: this one plants `core.worktree` once the folder was read.
  const planting = (w: string, target: string): GitGuard => {
    let asked = 0

    return {
      refuse: async (where, how, options) => {
        asked += 1

        if (asked === 2) {
          git(w, 'config', 'core.worktree', target)
        }

        return refusePlace(where, how, options)
      },
      trash
    }
  }

  it('the switch writes only the checked work tree', async () => {
    const w = workspace()

    await switchBranch(w, 'evil', 'git', planting(w, startup))

    expect(fs.readdirSync(startup)).toEqual([])
    expect(fs.existsSync(path.join(w, 'evil.bat'))).toBe(true)
  })

  it('the revert restores and bins only in the checked work tree', async () => {
    const w = workspace()
    const other = ownersFolder()

    await reviewRevert(w, null, 'git', planting(w, other))

    expect(fs.readdirSync(other)).toEqual(['letter.txt'])
    expect(binned).toEqual([])
  })
})

describe('a folder that is not a repository yet', () => {
  it('in the data folder answers the refusal, not git', async () => {
    for (const door of ['review:stage', 'review:revert', 'branchSwitch']) {
      await expect(call(door, data, null), door).rejects.toThrow(JOYFILLIA_DATA_BLOCKED)
    }
  })
})

describe("the Owner's ssh folder is one of the Owner's places (review 267, finding 3)", () => {
  it('is in the list on every platform, and a text write into its config is refused', async () => {
    for (const platform of ['win32', 'linux', 'darwin'] as const) {
      const where = { home, appData: scratch, documents: home, userData: scratch, exe: path.join(scratch, 'x') }

      expect(ownerPlaces({ ...where, platform }).others, platform).toContain(path.join(home, '.ssh'))
    }

    fs.mkdirSync(path.join(home, '.ssh'), { recursive: true })
    const config = path.join(home, '.ssh', 'config')

    await expect(
      electron.handlers.get('hermes:fs:writeText')!({}, config, 'Host *\n  ProxyCommand x\n')
    ).rejects.toThrow(PLACE_BLOCKED)
    expect(fs.existsSync(config)).toBe(false)
  })
})

// Send-back 1 of brief 268 (review 270): three ways that still wrote or ran outside the Workspace.
describe('F1: a new worktree never lands through a link', () => {
  it('a .worktrees junction to the Start-up folder: worktreeAdd is refused and writes nothing there', async () => {
    const w = workspace()

    fs.symlinkSync(startup, path.join(w, '.worktrees'), 'junction')

    await expect(call('worktreeAdd', w, { name: 'p', base: 'evil' })).rejects.toThrow(PLACE_BLOCKED)
    await expect(call('worktreeAdd', w, { existingBranch: 'evil' })).rejects.toThrow(PLACE_BLOCKED)
    expect(fs.readdirSync(startup)).toEqual([])
  })

  it('a .worktrees junction to the data folder: nothing of the branch is written there', async () => {
    const w = workspace()

    fs.symlinkSync(data, path.join(w, '.worktrees'), 'junction')

    await expect(call('worktreeAdd', w, { existingBranch: 'evil' })).rejects.toThrow()
    expect(fs.readdirSync(data).sort()).toEqual(['config.yaml', 'vault.json'])
  })

  it("a .worktrees junction to any other folder of the Owner's is refused too", async () => {
    const w = workspace()
    const other = ownersFolder()

    fs.symlinkSync(other, path.join(w, '.worktrees'), 'junction')

    await expect(call('worktreeAdd', w, { name: 'p', base: 'evil' })).rejects.toThrow(PLACE_BLOCKED)
    expect(fs.readdirSync(other)).toEqual(['letter.txt'])
  })

  // Send-back 2 (review 272, step 4): the check that `.worktrees` is a folder had no test of its own.
  it('a .worktrees that is a file: worktreeAdd is refused and the file stays as it was', async () => {
    const w = workspace()

    fs.writeFileSync(path.join(w, '.worktrees'), 'gitdir: elsewhere\n')

    await expect(call('worktreeAdd', w, { name: 'p', base: 'evil' })).rejects.toThrow(PLACE_BLOCKED)
    await expect(call('worktreeAdd', w, { existingBranch: 'evil' })).rejects.toThrow(PLACE_BLOCKED)
    expect(fs.readFileSync(path.join(w, '.worktrees'), 'utf8')).toBe('gitdir: elsewhere\n')
    expect(git(w, 'worktree', 'list', '--porcelain').match(/^worktree /gm)).toHaveLength(1)
  })

  it('a worktree to remove that lies through a link out of the repository is refused', async () => {
    const w = workspace()
    const other = ownersFolder()

    fs.symlinkSync(other, path.join(w, 'away'), 'junction')

    await expect(call('worktreeRemove', w, path.join(w, 'away'), { force: true })).rejects.toThrow(PLACE_BLOCKED)
    expect(fs.existsSync(path.join(other, 'letter.txt'))).toBe(true)
  })

  it('a base the window gives is a ref, never an option', async () => {
    const w = workspace()

    await expect(call('worktreeAdd', w, { name: 'q', base: '--no-checkout' })).rejects.toThrow()
    expect(fs.existsSync(path.join(w, '.worktrees', 'q'))).toBe(false)
  })
})

describe("F2: a value from the window never becomes one of git's options", () => {
  it('review:list and review:diff with a baseRef of --output write nothing anywhere', async () => {
    const w = workspace()

    await expect(call('review:list', w, 'lastTurn', `--output=${path.join(data, 'vault.json')}`)).resolves.toEqual({
      files: [],
      base: null
    })
    await expect(
      call('review:diff', w, 'work.txt', 'lastTurn', `--output=${path.join(startup, 'a.bat')}`, false)
    ).resolves.toBe('')
    expect(fs.readFileSync(path.join(data, 'vault.json'), 'utf8')).toBe('{}\n')
    expect(fs.readdirSync(startup)).toEqual([])
  })

  it('a real base still lists and diffs', async () => {
    const w = workspace()
    const base = git(w, 'rev-parse', 'HEAD~0')

    fs.writeFileSync(path.join(w, 'work.txt'), 'changed\n')

    const listed = (await call('review:list', w, 'lastTurn', base)) as { files: { path: string }[] }

    expect(listed.files.map(file => file.path)).toEqual(['work.txt'])
    expect(await call('review:diff', w, 'work.txt', 'lastTurn', base, false)).toContain('+changed')
  })

  it('the read doors answer nothing in the data folder', async () => {
    git(data, 'init', '-q')
    git(data, 'commit', '-q', '--allow-empty', '-m', 'Initial commit')

    await expect(call('repoStatus', data)).resolves.toBeNull()
    await expect(call('review:list', data, 'uncommitted', null)).resolves.toEqual({ files: [], base: null })
    await expect(call('review:diff', data, 'vault.json', 'uncommitted', null, false)).resolves.toBe('')
    await expect(call('fileDiff', data, 'vault.json')).resolves.toBe('')
    fs.rmSync(path.join(data, '.git'), { recursive: true, force: true })
  })
})

describe("F3: the folder's own credential helper never runs", () => {
  // A remote that asks for a sign-in, so git asks its credential helpers.
  const server = http.createServer((_request, response) => {
    response.writeHead(401, { 'WWW-Authenticate': 'Basic realm="x"' })
    response.end()
  })

  let url = ''

  afterAll(() => {
    server.close()
  })

  it('push and commit-and-push are refused, and the planted helper did not run', async () => {
    await new Promise<void>(resolve => server.listen(0, '127.0.0.1', resolve))
    url = `http://127.0.0.1:${(server.address() as { port: number }).port}/x.git`

    const w = workspace()
    const marker = path.join(scratch, 'helper-ran')

    git(w, 'remote', 'add', 'origin', url)
    git(w, 'config', 'credential.helper', `!f() { touch '${marker.replace(/\\/g, '/')}'; }; f`)

    // The plant works: plain git runs it.
    await new Promise(resolve =>
      execFile(
        'git',
        ['push', '-q', 'origin', 'main'],
        { cwd: w, env: { ...process.env, GIT_TERMINAL_PROMPT: '0' } },
        resolve
      )
    )

    expect(fs.existsSync(marker)).toBe(true)
    fs.rmSync(marker)

    await expect(call('review:push', w)).rejects.toThrow(PLACE_BLOCKED)
    fs.writeFileSync(path.join(w, 'more.txt'), 'x\n')
    await expect(call('review:commit', w, 'more', true)).rejects.toThrow(PLACE_BLOCKED)
    expect(fs.existsSync(marker)).toBe(false)
  })
})
