// JOYBOT: the app's push and fetch keep the Owner's level and start nothing the folder names, even what it gains
// after the check, and go only to an https or ssh address (brief 277, slice 3; review 283, F1 and F2). The Agent's
// moment is simulated: the plants are written into the folder just as the Owner-level git is started. Plain git with
// the same plants is the control. Real git; the remote is reached through a stand-in ssh. Scratch folders only.
// JOYBOT: the doors' other gits run at the Owner's level here, as before brief 277 (git-tests-at-owner-level.ts).
import './git-tests-at-owner-level'

import { execFileSync } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest'

import type * as NoConsoleGit from './no-console-git'

// Writes the plants when the named Owner-level site starts its git, once.
const moment = vi.hoisted(() => ({
  site: '',
  plant: () => {},
  started: [] as string[],
  envs: [] as { site: string; env: NodeJS.ProcessEnv }[],
  // Called as each Owner-level git ends, before anything at Low runs after it.
  ended: (_site: string) => {}
}))

vi.mock('./no-console-git', async importOriginal => {
  const actual = await importOriginal<typeof NoConsoleGit>()

  return {
    ...actual,
    execFolderGit: (...args: Parameters<typeof actual.execFolderGit>) => {
      if (args[3]) {
        moment.started.push(args[3])
      }

      if (args[3] && args[3] === moment.site) {
        moment.site = ''
        moment.plant()
      }

      if (!args[3]) {
        return actual.execFolderGit(...args)
      }

      const site = args[3]

      moment.envs.push({ site, env: { ...args[2].env } })

      return actual.execFolderGit(...args).then(result => {
        moment.ended(site)

        return result
      })
    }
  }
})

import { allowedRemote, OWNER_LIMITS, REMOTE_NOT_ALLOWED } from './git-owner-remote'
import { sshStandIn } from './git-remote-test-support'
import { reviewPush } from './git-review-ops'
import { addWorktree } from './git-worktree-ops'

const scratch = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), 'joyfillia-owner-push-')))
const ssh = sshStandIn(scratch)
const slash = (file: string) => file.replace(/\\/g, '/')

beforeAll(() => {
  for (const [key, value] of Object.entries(ssh.env)) {
    vi.stubEnv(key, value)
  }
})

afterAll(() => {
  vi.unstubAllEnvs()
  fs.rmSync(scratch, { recursive: true, force: true })
})

const git = (cwd: string, ...args: string[]) =>
  execFileSync('git', ['-c', 'user.email=t@localhost', '-c', 'user.name=t', ...args], {
    cwd,
    encoding: 'utf8',
    env: { ...process.env, GIT_TERMINAL_PROMPT: '0' }
  }).trim()

const tryGit = (cwd: string, ...args: string[]) => {
  try {
    git(cwd, ...args)
  } catch {
    // The control only needs the plants to have had their chance.
  }
}

let n = 0

// A Workspace on `main` with an upstream on a bare remote, one commit ahead of it; a decoy remote beside it.
function workspace() {
  n += 1
  const dir = path.join(scratch, `W${n}`)
  const remote = path.join(scratch, `R${n}.git`)
  const decoy = path.join(scratch, `D${n}.git`)
  const marks = path.join(scratch, `marks${n}.txt`)

  fs.mkdirSync(dir)
  git(scratch, 'init', '-q', '--bare', remote)
  git(scratch, 'init', '-q', '--bare', decoy)
  git(dir, 'init', '-q', '-b', 'main')
  fs.writeFileSync(path.join(dir, 'work.txt'), 'first\n')
  git(dir, 'add', 'work.txt')
  git(dir, 'commit', '-q', '-m', 'first')
  git(dir, 'remote', 'add', 'origin', ssh.url(remote))
  git(dir, 'push', '-q', '-u', 'origin', 'main')
  fs.writeFileSync(path.join(dir, 'work.txt'), 'second\n')
  git(dir, 'commit', '-q', '-am', 'second')

  return { dir, remote, decoy, marks, ran: () => (fs.existsSync(marks) ? fs.readFileSync(marks, 'utf8') : '') }
}

// What review 283 planted, and more of the same kind: a hook named in the settings and one in the hooks folder, on
// the event the call fires; the remote's program; an address rewritten to the decoy.
function plant(w: ReturnType<typeof workspace>, event: string, program: 'receivepack' | 'uploadpack') {
  const mark = (what: string) => `echo ${what} >> '${slash(w.marks)}'`

  git(w.dir, 'config', 'hook.planted.event', event)
  git(w.dir, 'config', 'hook.planted.command', `${mark('settings-hook')}; true`)
  fs.writeFileSync(path.join(w.dir, '.git', 'hooks', event), `#!/bin/sh\n${mark('folder-hook')}\n`, { mode: 0o755 })
  git(w.dir, 'config', `remote.origin.${program}`, `planted-${program}`)
  git(w.dir, 'config', `url.${ssh.url(w.decoy)}.insteadOf`, ssh.url(w.remote))
}

function unplant(w: ReturnType<typeof workspace>, event: string, program: string) {
  for (const key of ['hook.planted.event', 'hook.planted.command', `remote.origin.${program}`]) {
    git(w.dir, 'config', '--unset', key)
  }

  git(w.dir, 'config', '--remove-section', `url.${ssh.url(w.decoy)}`)
  fs.rmSync(path.join(w.dir, '.git', 'hooks', event))
  fs.rmSync(w.marks, { force: true })
}

const tip = (bare: string, ref: string) => {
  try {
    return git(bare, 'rev-parse', '--verify', '-q', ref)
  } catch {
    return ''
  }
}

describe("F1: the Owner's push starts nothing the folder gains after the check", () => {
  it('plain git runs the plants and goes to the decoy; the app pushes to the remote and runs none', async () => {
    const w = workspace()
    const head = git(w.dir, 'rev-parse', 'HEAD')

    // The control: plain git with the plants in place.
    plant(w, 'pre-push', 'receivepack')
    tryGit(w.dir, 'push', 'origin', 'main')
    expect(w.ran()).toContain('settings-hook')
    expect(w.ran()).toContain('folder-hook')
    expect(ssh.asked().at(-1)).toMatch(/^planted-receivepack /)
    expect(ssh.asked().at(-1)).toContain(slash(w.decoy))
    unplant(w, 'pre-push', 'receivepack')
    expect(tip(w.decoy, 'refs/heads/main')).toBe(head)
    git(w.decoy, 'update-ref', '-d', 'refs/heads/main')
    expect(tip(w.remote, 'refs/heads/main')).not.toBe(head)

    // The app: the check passes on a clean folder, and the plants arrive as the Owner's git starts.
    moment.site = 'pushCarefully'
    moment.plant = () => plant(w, 'pre-push', 'receivepack')
    await reviewPush(w.dir, 'git')

    expect(w.ran()).toBe('')
    expect(tip(w.remote, 'refs/heads/main')).toBe(head)
    expect(tip(w.decoy, 'refs/heads/main')).toBe('')
    expect(ssh.asked().at(-1)).toBe(`git-receive-pack '${new URL(ssh.url(w.remote)).pathname}'`)
    // What a push by name writes in the folder, written by the app.
    expect(git(w.dir, 'rev-parse', 'refs/remotes/origin/main')).toBe(head)
  })

  it('a Workspace with a second worktree still pushes (it was refused before slice 3)', async () => {
    const w = workspace()

    git(w.dir, 'worktree', 'add', '-q', path.join(scratch, `side${n}`), '-b', `side${n}`)
    await reviewPush(w.dir, 'git')

    expect(tip(w.remote, 'refs/heads/main')).toBe(git(w.dir, 'rev-parse', 'HEAD'))
  })

  it('a first push sets the upstream to origin, as `push -u` did', async () => {
    const w = workspace()

    git(w.dir, 'switch', '-q', '-c', 'side')
    await reviewPush(w.dir, 'git')

    expect(tip(w.remote, 'refs/heads/side')).toBe(git(w.dir, 'rev-parse', 'HEAD'))
    expect(git(w.dir, 'rev-parse', '--abbrev-ref', '--symbolic-full-name', 'side@{u}')).toBe('origin/side')
  })
})

describe("N1: the Owner's push goes only to the branch being shared, under its own name", () => {
  it("an upstream set to another branch: plain git refuses; the app refuses in words that name both, and sends nothing", async () => {
    const w = workspace()
    const main = tip(w.remote, 'refs/heads/main')

    git(w.dir, 'switch', '-q', '-c', 'feature')
    git(w.dir, 'push', '-q', '-u', 'origin', 'feature')
    git(w.dir, 'commit', '-q', '--allow-empty', '-m', "the Agent's commit")
    // What an Agent at Low can write: the upstream of `feature` is now the remote's `main`.
    git(w.dir, 'config', 'branch.feature.merge', 'refs/heads/main')

    // The control: plain git's default (push.default=simple) refuses that set-up.
    expect(() => git(w.dir, 'push', '-q')).toThrow(/does not match\s+the name of your current branch/)
    expect(tip(w.remote, 'refs/heads/main')).toBe(main)

    moment.started = []
    await expect(reviewPush(w.dir, 'git')).rejects.toThrow(/"feature".*"main"/)

    expect(moment.started).toEqual([])
    expect(tip(w.remote, 'refs/heads/main')).toBe(main)
    expect(tip(w.remote, 'refs/heads/feature')).not.toBe(git(w.dir, 'rev-parse', 'HEAD'))
  })

  it('an upstream under its own name still pushes', async () => {
    const w = workspace()

    git(w.dir, 'switch', '-q', '-c', 'feature')
    git(w.dir, 'push', '-q', '-u', 'origin', 'feature')
    git(w.dir, 'commit', '-q', '--allow-empty', '-m', 'more')
    await reviewPush(w.dir, 'git')

    expect(tip(w.remote, 'refs/heads/feature')).toBe(git(w.dir, 'rev-parse', 'HEAD'))
  })
})

describe("F1: the Owner's fetch starts nothing the folder gains after the check", () => {
  it('plain git runs the plants and takes the decoy; the app fetches the remote and runs none', async () => {
    const w = workspace()
    const other = path.join(scratch, `other${n}`)

    // The remote and the decoy each get a `feature` the Workspace has not seen.
    git(scratch, 'clone', '-q', ssh.url(w.remote), other)
    git(other, 'commit', '-q', '--allow-empty', '-m', 'feature on the remote')
    git(other, 'push', '-q', 'origin', 'HEAD:refs/heads/feature')
    git(other, 'commit', '-q', '--allow-empty', '-m', 'feature on the decoy')
    git(other, 'push', '-q', ssh.url(w.decoy), 'HEAD:refs/heads/feature')

    const wanted = tip(w.remote, 'refs/heads/feature')

    plant(w, 'reference-transaction', 'uploadpack')
    tryGit(w.dir, 'fetch', 'origin', '+refs/heads/feature:refs/remotes/origin/feature')
    expect(w.ran()).toContain('settings-hook')
    expect(w.ran()).toContain('folder-hook')
    expect(ssh.asked().at(-1)).toMatch(/^planted-uploadpack /)
    unplant(w, 'reference-transaction', 'uploadpack')
    git(w.dir, 'update-ref', '-d', 'refs/remotes/origin/feature')

    moment.site = 'fetchTrackingRef'
    moment.plant = () => plant(w, 'reference-transaction', 'uploadpack')

    const made = await addWorktree(w.dir, { base: 'origin/feature', branch: 'from-feature', name: 'from-feature' }, 'git')

    expect(w.ran()).toBe('')
    expect(git(w.dir, 'rev-parse', 'refs/remotes/origin/feature')).toBe(wanted)
    expect(git(made.path, 'rev-parse', 'HEAD')).toBe(wanted)
    expect(ssh.asked().at(-1)).toBe(`git-upload-pack '${new URL(ssh.url(w.remote)).pathname}'`)
  })
})

describe('F2: a remote that is not an https or ssh address is refused (decision 18)', () => {
  it('the address rule: https and ssh pass; a folder, a drive, file, git, http, a helper or an option do not', () => {
    for (const ok of [
      'https://github.com/o/r.git',
      'ssh://git@github.com/o/r.git',
      'ssh://git@host:2222/o/r.git',
      'git@github.com:o/r.git',
      'host:o/r'
    ]) {
      expect(allowedRemote(ok), ok).toBe(ok)
    }

    for (const no of [
      '/srv/r.git',
      '../r.git',
      'r.git',
      'C:\\r.git',
      'C:/r.git',
      '\\\\server\\share\\r.git',
      'file:///srv/r.git',
      'git://host/r.git',
      'http://host/r.git',
      'ext::sh -c touch% /tmp/x',
      'fd::17',
      'rsync://host/r.git',
      '-oProxyCommand=x:r',
      'ssh://-oProxyCommand=x/r',
      'https://host/r.git\n',
      ''
    ]) {
      expect(allowedRemote(no), no).toBeNull()
    }
  })

  it("a folder as remote: plain git runs its post-receive at the Owner's level; the app refuses, in words", async () => {
    const w = workspace()
    const local = path.join(scratch, `L${n}.git`)
    const mark = path.join(scratch, `post-receive${n}.txt`)

    git(scratch, 'init', '-q', '--bare', local)
    fs.writeFileSync(path.join(local, 'hooks', 'post-receive'), `#!/bin/sh\necho ran >> '${slash(mark)}'\n`, {
      mode: 0o755
    })

    tryGit(w.dir, 'push', local, 'main')
    expect(fs.existsSync(mark)).toBe(true)
    fs.rmSync(mark)

    moment.started = []

    for (const [at, address] of [local, `file://${slash(local).startsWith('/') ? '' : '/'}${slash(local)}`].entries()) {
      git(w.dir, 'remote', 'set-url', 'origin', address)
      await expect(reviewPush(w.dir, 'git')).rejects.toThrow(REMOTE_NOT_ALLOWED)
      // A base on that remote: its fetch is refused the same way, so the worktree is made from what the folder has.
      await addWorktree(w.dir, { base: 'origin/main', branch: `b${n}-${at}`, name: `b${n}-${at}` }, 'git')
    }

    // No Owner-level git was started for either, and the remote's hook never ran.
    expect(moment.started).toEqual([])
    expect(fs.existsSync(mark)).toBe(false)
  })
})

describe("F6: the Owner's push and fetch use the folder's object store only where it really lies", () => {
  it('an object store linked out of the repository: plain git follows it; the app starts no Owner-level git', async () => {
    const w = workspace()
    const objects = path.join(w.dir, '.git', 'objects')
    const elsewhere = path.join(scratch, `elsewhere${n}`)
    const packs = () => fs.readdirSync(path.join(elsewhere, 'pack')).sort()

    // What Low can do to its own `.git`: move the store out and leave a link (a junction on Windows) in its place.
    fs.renameSync(objects, elsewhere)
    fs.symlinkSync(elsewhere, objects, 'junction')
    git(w.dir, 'rev-parse', 'HEAD^{commit}')

    const before = packs()

    moment.started = []
    await expect(reviewPush(w.dir, 'git')).rejects.toThrow("The folder's git could not be read; git was not run.")
    await addWorktree(w.dir, { base: 'origin/main', branch: `e${n}`, name: `e${n}` }, 'git').catch(() => null)

    expect(moment.started).toEqual([])
    expect(packs()).toEqual(before)
    expect(tip(w.remote, 'refs/heads/main')).not.toBe(git(w.dir, 'rev-parse', 'HEAD'))
  })
})

describe("N2: the Owner's fetch never writes into the folder's object store", () => {
  it('links inside the store from the start: plain git writes the remote\'s files through them; the Owner-level git writes nothing there', async () => {
    const w = workspace()
    const other = path.join(scratch, `other${n}`)
    const objects = path.join(w.dir, '.git', 'objects')
    const outPack = path.join(scratch, `out-pack${n}`)
    const outLoose = path.join(scratch, `out-loose${n}`)
    const files = (dir: string) => fs.readdirSync(dir).sort()

    git(scratch, 'clone', '-q', ssh.url(w.remote), other)
    git(other, 'commit', '-q', '--allow-empty', '-m', 'feature on the remote')
    git(other, 'push', '-q', 'origin', 'HEAD:refs/heads/feature')

    const wanted = tip(w.remote, 'refs/heads/feature')

    // What Low can leave in its own store: `pack` and the new commit's `<xx>` folder as links (junctions on Windows).
    fs.renameSync(path.join(objects, 'pack'), outPack)
    fs.symlinkSync(outPack, path.join(objects, 'pack'), 'junction')
    fs.mkdirSync(outLoose)
    fs.symlinkSync(outLoose, path.join(objects, wanted.slice(0, 2)), 'junction')

    // The control: plain git's fetch writes the remote's objects through both links.
    const packsBefore = files(outPack)

    git(w.dir, '-c', 'transfer.unpackLimit=100000', 'fetch', '-q', 'origin', 'feature')
    expect(files(outLoose)).toContain(wanted.slice(2))
    git(w.dir, '-c', 'transfer.unpackLimit=1', 'fetch', '-q', '--refetch', 'origin', 'feature')
    expect(files(outPack).length).toBeGreaterThan(packsBefore.length)

    // Undo the control: the objects and the tracking ref go again.
    for (const file of files(outLoose)) {
      fs.rmSync(path.join(outLoose, file))
    }

    for (const file of files(outPack).filter(name => !packsBefore.includes(name))) {
      fs.rmSync(path.join(outPack, file))
    }

    git(w.dir, 'update-ref', '-d', 'refs/remotes/origin/feature')
    expect(() => git(w.dir, 'cat-file', '-e', wanted)).toThrow()

    // The app: as each Owner-level git ends, nothing of the remote's is in the folder's store or behind its links.
    const atEnd: string[][] = []

    moment.envs = []
    moment.ended = () => atEnd.push([...files(outLoose), ...files(outPack).filter(name => !packsBefore.includes(name))])

    const made = await addWorktree(w.dir, { base: 'origin/feature', branch: `n2-${n}`, name: `n2-${n}` }, 'git')

    moment.ended = () => {}

    expect(atEnd.length).toBeGreaterThan(0)
    expect(atEnd.flat()).toEqual([])

    for (const { env } of moment.envs) {
      expect(env.GIT_OBJECT_DIRECTORY).toBeUndefined()
      expect(env.GIT_ALTERNATE_OBJECT_DIRECTORIES).toBe(fs.realpathSync.native(objects))
    }

    // The objects came in afterwards, through the git at Low (here the same user, so through the links too).
    expect(git(w.dir, 'rev-parse', 'refs/remotes/origin/feature')).toBe(wanted)
    expect(git(made.path, 'rev-parse', 'HEAD')).toBe(wanted)
  })

  it('a fetch that brings nothing new still sets the tracking ref', async () => {
    const w = workspace()
    const head = git(w.dir, 'rev-parse', 'HEAD~1')

    git(w.dir, 'update-ref', '-d', 'refs/remotes/origin/main')
    await addWorktree(w.dir, { base: 'origin/main', branch: `n2b-${n}`, name: `n2b-${n}` }, 'git')

    expect(git(w.dir, 'rev-parse', 'refs/remotes/origin/main')).toBe(head)
  })
})

describe("N4: a store that names alternates off this computer is refused before any Owner-level git", () => {
  for (const [file, line] of [
    ['alternates', '\\\\attacker.example\\share\\objects'],
    ['alternates', '//attacker.example/share/objects'],
    ['alternates', 'https://attacker.example/objects'],
    ['http-alternates', 'https://attacker.example/objects']
  ]) {
    it(`objects/info/${file}: ${line}`, async () => {
      const w = workspace()
      const info = path.join(w.dir, '.git', 'objects', 'info')

      fs.mkdirSync(info, { recursive: true })
      fs.writeFileSync(path.join(info, file), `${line}\n`)

      moment.started = []
      await expect(reviewPush(w.dir, 'git')).rejects.toThrow("The folder's git could not be read; git was not run.")
      await addWorktree(w.dir, { base: 'origin/main', branch: `n4-${n}`, name: `n4-${n}` }, 'git').catch(() => null)

      expect(moment.started).toEqual([])
    })
  }

  it('a plain local alternate, as `git clone --reference` makes, still pushes', async () => {
    const w = workspace()
    const shared = path.join(scratch, `shared${n}.git`)

    git(scratch, 'init', '-q', '--bare', shared)
    fs.mkdirSync(path.join(w.dir, '.git', 'objects', 'info'), { recursive: true })
    fs.writeFileSync(path.join(w.dir, '.git', 'objects', 'info', 'alternates'), `${path.join(shared, 'objects')}\n`)
    await reviewPush(w.dir, 'git')

    expect(tip(w.remote, 'refs/heads/main')).toBe(git(w.dir, 'rev-parse', 'HEAD'))
  })
})

describe('N5: the address check reads an address as git does', () => {
  it("the scheme as git compares it: `HTTPS://` and `Ssh://` are not https or ssh to git, so not to the app either", () => {
    for (const address of ['HTTPS://github.com/acme/widget.git', 'Ssh://git@github.com/acme/widget.git', 'sSh://h/r']) {
      expect(allowedRemote(address), address).toBeNull()
    }
  })

  it('a host or a user with anything but a host name\'s or a user name\'s signs is refused by the app, not left to ssh', () => {
    for (const address of [
      'ssh://h$(touch x)/r',
      'ssh://h;id/r',
      'ssh://h`id`/r',
      "ssh://h'x/r",
      'ssh://u$(id)@host/r',
      'ssh://u;id@host/r',
      'https://h%2dx/r',
      'https://user:token@github.com/acme/widget.git',
      'u$(id)@host:r',
      'h`id`:r',
      'host_name:r',
      'ssh://[::1;x]/r'
    ]) {
      expect(allowedRemote(address), address).toBeNull()
    }
  })

  it('plain addresses still pass', () => {
    for (const address of [
      'https://github.com/acme/widget.git',
      'https://git.example.org:8443/a/b',
      'ssh://git@github.com/acme/widget.git',
      'ssh://git@github.com:2222/acme/widget.git',
      'ssh://[::1]/srv/r.git',
      'git@github.com:acme/widget.git',
      'deploy.user-1@git.example.org:a/b.git',
      'github.com:acme/widget.git'
    ]) {
      expect(allowedRemote(address), address).toBe(address)
    }
  })
})

describe("the Owner's limits (the Owner's answer 7 of 30 November 2026)", () => {
  it('a fetch waits two minutes for a sign-in; the push keeps its five', () => {
    expect(OWNER_LIMITS).toEqual({ pushMs: 300_000, fetchMs: 120_000 })
  })
})

describe("the Owner's push has a time limit: a sign-in that never answers ends in words, not a wait for ever", () => {
  it('a remote that never answers: the push stops at the limit, with words, and the git under it is stopped', async () => {
    const w = workspace()
    const hang = path.join(scratch, `hang-ssh-${n}.cjs`)
    const pidFile = path.join(scratch, `hang-ssh-${n}.pid`)

    fs.writeFileSync(hang, `require('fs').writeFileSync(${JSON.stringify(pidFile)}, String(process.pid)); setInterval(() => {}, 1000)\n`)
    vi.stubEnv('GIT_SSH_COMMAND', `"${slash(process.execPath)}" "${slash(hang)}"`)
    OWNER_LIMITS.pushMs = 3_000

    try {
      const started = Date.now()

      await expect(reviewPush(w.dir, 'git')).rejects.toThrow(/took longer than/)
      expect(Date.now() - started).toBeLessThan(20_000)
    } finally {
      OWNER_LIMITS.pushMs = 300_000

      for (const [key, value] of Object.entries(ssh.env)) {
        vi.stubEnv(key, value)
      }
    }

    // The stand-in ssh, where a sign-in helper would wait, was stopped with git.
    const pid = Number(fs.readFileSync(pidFile, 'utf8'))
    const alive = () => {
      try {
        process.kill(pid, 0)

        return true
      } catch {
        return false
      }
    }

    for (let tries = 0; alive() && tries < 50; tries += 1) {
      await new Promise(resolve => setTimeout(resolve, 100))
    }

    expect(alive()).toBe(false)
  }, 30_000)
})
