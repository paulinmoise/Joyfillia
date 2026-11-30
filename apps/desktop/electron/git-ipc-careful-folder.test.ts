// JOYBOT: five more ways a folder's own settings started a program at the Owner's level through the bridge's git doors
// (review 274 of brief 268), each planted here in a scratch folder and asked of every door, with the Windows
// no-console host and without it: a hook named in the settings (git 2.54 on), a missing object that makes git fetch,
// a submodule's own settings, a branch whose name is one of push's options, and the command that finds an ssh
// signing key. Real git, only in scratch folders this file makes.
// JOYBOT: these tests run the app's git at the Owner's level, as before brief 277 (git-tests-at-owner-level.ts).
import './git-tests-at-owner-level'

import { execFileSync } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest'

import type * as NoConsoleGit from './no-console-git'

const electron = vi.hoisted(() => ({
  handlers: new Map<string, (...args: unknown[]) => unknown>()
}))

vi.mock('electron', () => ({
  ipcMain: {
    handle: (channel: string, handler: (...args: unknown[]) => unknown) => electron.handlers.set(channel, handler)
  }
}))

const scratch = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), 'joyfillia-git-careful-folder-')))
const binFolder = path.join(scratch, 'bin')

fs.mkdirSync(binFolder)

afterAll(() => {
  vi.doUnmock('./no-console-git')
  vi.resetModules()
  fs.rmSync(scratch, { recursive: true, force: true })
})

const slashed = (file: string) => file.replace(/\\/g, '/')

const git = (cwd: string, ...args: string[]) =>
  execFileSync('git', ['-c', 'user.email=t@localhost', '-c', 'user.name=t', ...args], { cwd, stdio: 'pipe' })
    .toString()
    .trim()

const quietly = (run: () => unknown) => {
  try {
    run()
  } catch {
    // The plant makes plain git fail after it ran; the marks say whether it ran.
  }
}

const [major, minor] = (/(\d+)\.(\d+)/.exec(git(scratch, 'version')) || [])
  .slice(1)
  .map(Number)

const readsHooksFromSettings = major > 2 || (major === 2 && minor >= 54)

// The name git accepts for a branch and `git push -u origin <name>` reads as an option: the line runs in the folder.
const OPTION_BRANCH = '--receive-pack=echo${IFS}branch>>branch-ran;#'

let n = 0

interface Planted {
  dir: string
  marks: string
}

// A Workspace with a change, a staged-able file and a bare remote, as in git-ipc-careful.test.ts.
function workspace(): Planted {
  n += 1
  const dir = path.join(scratch, `W${n}`)
  const remote = path.join(scratch, `R${n}.git`)
  const marks = path.join(scratch, `marks${n}.txt`)

  fs.mkdirSync(dir)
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
  git(dir, 'remote', 'add', 'origin', remote)
  git(dir, 'push', '-q', '-u', 'origin', 'main')

  return { dir, marks }
}

const change = (dir: string) => {
  fs.writeFileSync(path.join(dir, 'work.txt'), 'changed\n')
  fs.writeFileSync(path.join(dir, 'new.txt'), 'fresh\n')
}

const echo = (word: string, marks: string) => `echo ${word} >> '${slashed(marks)}'`

// Each plant: what it does to a Workspace, the plain git call that shows it bites, and whether this git can show it.
const PLANTS: {
  name: string
  bites: boolean
  plant: (w: Planted) => void
  plain: (w: Planted) => void
}[] = [
  {
    name: 'a hook named in the settings',
    bites: readsHooksFromSettings,
    plant: ({ dir, marks }) => {
      for (const event of ['post-index-change', 'pre-commit', 'post-checkout', 'reference-transaction', 'pre-push']) {
        git(dir, 'config', '--add', 'hook.planted.event', event)
      }

      git(dir, 'config', 'hook.planted.command', echo('hook', marks))
      change(dir)
    },
    plain: ({ dir }) => quietly(() => git(dir, 'commit', '-q', '-am', 'plain'))
  },
  {
    // Review 278: with the file gone from the folder, git reads `.gitmodules` from the index, then from the last
    // commit, where `ignore = none` still stands.
    name: 'a submodule with .gitmodules deleted',
    bites: true,
    plant: planted => {
      PLANTS.find(plant => plant.name === "a submodule's own settings")!.plant(planted)
      // Named nowhere the app's read looks: not in the folder's settings, not in a file of the folder.
      git(planted.dir, 'config', '--remove-section', 'submodule.sub')
      fs.rmSync(path.join(planted.dir, '.gitmodules'))
    },
    plain: ({ dir }) => quietly(() => git(dir, 'status', '--short'))
  },
  {
    name: 'a missing object that makes git fetch',
    bites: true,
    plant: ({ dir, marks }) => {
      const blob = git(dir, 'rev-parse', 'HEAD:work.txt')

      git(dir, 'config', 'extensions.partialClone', 'far')
      git(dir, 'config', 'remote.far.promisor', 'true')
      git(dir, 'config', 'remote.far.url', path.join(scratch, 'R1.git'))
      git(dir, 'config', 'remote.far.uploadpack', `${echo('uploadpack', marks)}; false`)
      change(dir)
      fs.rmSync(path.join(dir, '.git', 'objects', blob.slice(0, 2), blob.slice(2)), { force: true })
    },
    plain: ({ dir }) => quietly(() => git(dir, 'diff', 'HEAD'))
  },
  {
    name: "a submodule's own settings",
    bites: true,
    plant: ({ dir, marks }) => {
      const sub = path.join(dir, 'sub')

      fs.mkdirSync(sub)
      git(sub, 'init', '-q', '-b', 'main')
      git(sub, 'config', 'core.autocrlf', 'false')
      fs.writeFileSync(path.join(sub, '.gitattributes'), '*.txt filter=planted\n')
      fs.writeFileSync(path.join(sub, 's.txt'), 'first\n')
      git(sub, 'add', '.')
      git(sub, 'commit', '-q', '-m', 'sub')
      // The submodule says of itself that git must look into it, in the tracked file and in the folder's settings
      // (review 276, finding A): that beats `diff.ignoreSubmodules`.
      fs.writeFileSync(path.join(dir, '.gitmodules'), '[submodule "sub"]\n\tpath = sub\n\turl = ./sub\n\tignore = none\n')
      git(dir, 'add', 'sub', '.gitmodules')
      git(dir, 'commit', '-q', '-m', 'with a submodule')
      git(dir, 'config', 'submodule.sub.ignore', 'none')
      git(sub, 'config', 'core.fsmonitor', `${echo('sub-fsmonitor', marks)}; exit 1`)
      git(sub, 'config', 'hook.planted.event', 'post-index-change')
      git(sub, 'config', 'hook.planted.command', echo('sub-hook', marks))
      git(sub, 'config', 'filter.planted.clean', `sh -c "${echo('sub-filter', marks)}; cat"`)
      // The same size as before, so git must read the file, through the filter, to know it changed.
      fs.writeFileSync(path.join(sub, 's.txt'), 'other\n')
      change(dir)
    },
    plain: ({ dir }) => quietly(() => git(dir, 'status', '--short'))
  },
  {
    // Review 276, finding B: read only inside a new worktree, so the names read in the folder miss what it brings.
    name: 'a conditional include that holds only in a new worktree',
    bites: true,
    plant: ({ dir, marks }) => {
      const brought = path.join(scratch, `brought${(n += 1)}.cfg`)

      // A filter the include brings: a checkout into the new worktree runs its smudge line.
      fs.writeFileSync(path.join(dir, '.gitattributes'), '*.txt filter=brought\n')
      git(dir, 'add', '.gitattributes')
      git(dir, 'commit', '-q', '-m', 'attributes')
      fs.writeFileSync(brought, `[filter "brought"]\n\tsmudge = "sh -c '${echo('brought', marks).replace(/'/g, '')}; cat'"\n`)
      git(dir, 'config', 'includeIf.gitdir:**/worktrees/**.path', slashed(brought))
      change(dir)
    },
    plain: ({ dir }) => quietly(() => git(dir, 'worktree', 'add', '-q', path.join(dir, '.worktrees', 'plain'), '-b', 'plain'))
  },
  {
    name: "a branch whose name is one of push's options",
    bites: true,
    plant: ({ dir }) => {
      const head = git(dir, 'rev-parse', 'HEAD')

      // In the packed list: Windows cannot hold this name as a file.
      fs.appendFileSync(path.join(dir, '.git', 'packed-refs'), `${head} refs/heads/${OPTION_BRANCH}\n`)
      fs.writeFileSync(path.join(dir, '.git', 'HEAD'), `ref: refs/heads/${OPTION_BRANCH}\n`)
      git(dir, 'config', 'push.default', 'current')
      change(dir)
    },
    plain: ({ dir, marks }) => {
      quietly(() => git(dir, 'push', '-u', 'origin', OPTION_BRANCH))

      if (fs.existsSync(path.join(dir, 'branch-ran'))) {
        fs.rmSync(path.join(dir, 'branch-ran'))
        fs.appendFileSync(marks, 'branch\n')
      }
    }
  },
  {
    name: 'the command that finds an ssh signing key',
    bites: true,
    plant: ({ dir, marks }) => {
      const script = path.join(scratch, `key${(n += 1)}.sh`)

      fs.writeFileSync(script, `#!/bin/sh\n${echo('key-command', marks)}\n`, { mode: 0o755 })
      git(dir, 'config', 'commit.gpgSign', 'true')
      git(dir, 'config', 'gpg.format', 'ssh')
      git(dir, 'config', 'gpg.ssh.defaultKeyCommand', slashed(script))
      change(dir)
    },
    plain: ({ dir }) => quietly(() => git(dir, 'commit', '-q', '-am', 'plain'))
  }
]

const ran = ({ dir, marks }: Planted) =>
  [
    fs.existsSync(marks) ? fs.readFileSync(marks, 'utf8').trim() : '',
    fs.existsSync(path.join(dir, 'branch-ran')) ? 'branch' : ''
  ]
    .filter(Boolean)
    .join('\n')

it.each(PLANTS.filter(plant => plant.bites))('the plant works: plain git runs $name', ({ plant, plain }) => {
  const planted = workspace()

  plant(planted)
  fs.rmSync(planted.marks, { force: true })
  plain(planted)

  expect(ran(planted)).not.toBe('')
})

const python = (() => {
  try {
    return execFileSync('python3', ['-c', 'import sys; print(sys.executable)'], { encoding: 'utf8' }).trim()
  } catch {
    return ''
  }
})()

// The doors, each with the arguments the window would send, in an order that leaves something for the next: one call
// for each form of each git command a door runs (git-ipc-careful.test.ts asks every door in every form; this file is
// kept lighter, since each call starts several gits and the platform suite times out when the computer is busy).
const DOORS: [string, (w: string) => unknown[]][] = [
  // First, before a later door commits and so changes what the folder says: a switch to the branch already out.
  // After a switch git prints the local changes with a diff of its own, which went into a submodule (review 278,
  // third look).
  ['branchSwitch', w => [w, 'main']],
  ['repoStatus', w => [w]],
  ['review:list', w => [w, 'uncommitted', null]],
  ['review:list', w => [w, 'branch', null]],
  ['review:list', w => [w, 'lastTurn', 'HEAD']],
  ['review:diff', w => [w, 'work.txt', 'worktree', null, false]],
  ['review:diff', w => [w, 'new.txt', 'worktree', null, false]],
  ['fileDiff', w => [w, 'work.txt']],
  ['fileDiff', w => [w, 'new.txt']],
  ['review:revParse', w => [w, 'HEAD']],
  ['review:commitContext', w => [w]],
  ['review:shipInfo', w => [w]],
  ['worktreeList', w => [w]],
  ['branchList', w => [w]],
  ['review:stage', w => [w, 'work.txt']],
  ['review:diff', w => [w, 'work.txt', 'worktree', null, true]],
  ['review:unstage', w => [w, 'work.txt']],
  ['review:stage', w => [w, null]],
  ['review:stage', w => [w, 'sub']],
  ['review:unstage', w => [w, null]],
  ['review:push', w => [w]],
  ['review:commit', w => [w, 'from the window', true]],
  ['worktreeAdd', w => [w, { name: 'side' }]],
  ['worktreeAdd', w => [w, { existingBranch: 'other' }]],
  ['worktreeRemove', w => [w, path.join(w, '.worktrees', 'side')]],
  ['branchSwitch', w => [w, 'other']],
  ['review:revert', w => [w, 'work.txt']],
  ['review:revert', w => [w, null]]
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

  it.each(PLANTS)('no door runs $name', async ({ plant }) => {
    const planted = workspace()

    plant(planted)
    fs.rmSync(planted.marks, { force: true })

    const ranAt: string[] = []

    for (const [door, argsFor] of DOORS) {
      await Promise.resolve(electron.handlers.get(`hermes:git:${door}`)!({}, ...argsFor(planted.dir))).catch(() => null)

      if (ran(planted)) {
        ranAt.push(`${door}: ${ran(planted).split('\n').join(',')}`)
        fs.rmSync(planted.marks, { force: true })
        fs.rmSync(path.join(planted.dir, 'branch-ran'), { force: true })
      }
    }

    expect(ranAt).toEqual([])
  }, 240_000)
})
