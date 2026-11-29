// JOYBOT: the three calls that keep the Owner's level (brief 277, slice 3, from review 283): push, fetch and gh start
// nothing the folder names and go to no place the folder picks after the check. Real git and a stand-in gh, only in
// scratch folders this file makes.
// JOYBOT: the doors' other gits run at the Owner's level here, as before brief 277 (git-tests-at-owner-level.ts):
// these tests are about the named sites, which keep that level whatever Low says.
import './git-tests-at-owner-level'

import { execFileSync } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { afterAll, afterEach, describe, expect, it, vi } from 'vitest'

import { reviewPrList, reviewShipInfo } from './git-review-ops'
import {
  configureGitLevel,
  execFolderGit,
  gitHostFolder,
  gitSubcommand,
  planNoConsoleGitSpawn,
  simpleGitPlacement
} from './no-console-git'
import { PLACE_BLOCKED } from './place-words'

const WINDOWS = process.platform === 'win32'
const scratch = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), 'joyfillia-owner-sites-')))

afterEach(() => vi.unstubAllEnvs())
afterAll(() => fs.rmSync(scratch, { recursive: true, force: true }))

const git = (cwd: string, ...args: string[]) =>
  execFileSync('git', ['-c', 'user.email=t@localhost', '-c', 'user.name=t', ...args], { cwd, encoding: 'utf8' }).trim()

let n = 0

function repository(): string {
  n += 1
  const dir = path.join(scratch, `W${n}`)

  fs.mkdirSync(dir)
  git(dir, 'init', '-q', '-b', 'main')
  fs.writeFileSync(path.join(dir, 'work.txt'), 'first\n')
  git(dir, 'add', 'work.txt')
  git(dir, 'commit', '-q', '-m', 'work')

  return dir
}

// A stand-in gh: Node itself under the name gh, made to run a recorder first (NODE_OPTIONS), which writes where it
// stands and which repository git's variables name, then fails as a gh signed in to nothing does. The same program on
// every system, so the test needs no shell.
const record = path.join(scratch, 'gh-started.jsonl')
const recorder = path.join(scratch, 'gh-recorder.cjs')

fs.writeFileSync(
  recorder,
  `require('fs').appendFileSync(${JSON.stringify(record)}, JSON.stringify({ cwd: process.cwd(), gitDir: process.env.GIT_DIR || null, tree: process.env.GIT_WORK_TREE || null }) + '\\n'); process.exit(1)\n`
)

function standInGh(folder: string, name = WINDOWS ? 'gh.exe' : 'gh'): string {
  const file = path.join(folder, name)

  if (WINDOWS) {
    fs.copyFileSync(process.execPath, file)
  } else {
    fs.symlinkSync(process.execPath, file)
  }

  return file
}

const starts = () =>
  fs.existsSync(record)
    ? fs
        .readFileSync(record, 'utf8')
        .split('\n')
        .filter(Boolean)
        .map(line => JSON.parse(line) as { cwd: string; gitDir: string | null; tree: string | null })
    : []

describe('F3: gh is never started by its bare name, nor from the Workspace', () => {
  it('a gh planted in the Workspace never starts, though the Owner has no gh and the search would find it', async () => {
    const dir = repository()

    standInGh(dir)

    if (WINDOWS) {
      // Node refuses a .cmd without a shell, and Windows looks for gh.exe first: both are planted all the same.
      fs.writeFileSync(path.join(dir, 'gh.cmd'), `@echo off\r\necho cmd>> "${record}"\r\n`)
    }

    fs.rmSync(record, { force: true })
    // The search for a bare name: the folder it starts in first on Windows; here, a PATH that names that folder.
    vi.stubEnv('PATH', `.${path.delimiter}${process.env.PATH}`)
    vi.stubEnv('NODE_OPTIONS', `--require "${recorder.replace(/\\/g, '/')}"`)

    // What main hands the doors when it finds no gh (main.ts, resolveGhBinary): the bare name.
    await expect(reviewShipInfo(dir, 'gh', 'git')).resolves.toEqual({ ghReady: false, pr: null })
    await expect(reviewPrList(dir, 'gh', ['main'], [], 'git')).resolves.toEqual({ ghReady: false, prs: [] })
    await expect(reviewShipInfo(dir, '', 'git')).resolves.toEqual({ ghReady: false, pr: null })
    expect(starts()).toEqual([])
  })

  it('a gh at a full path inside the Workspace is not started either', async () => {
    const dir = repository()
    const inside = standInGh(dir)

    fs.rmSync(record, { force: true })
    vi.stubEnv('NODE_OPTIONS', `--require "${recorder.replace(/\\/g, '/')}"`)

    await expect(reviewShipInfo(dir, inside, 'git')).resolves.toEqual({ ghReady: false, pr: null })
    expect(starts()).toEqual([])
  })

  it("a gh found outside starts from the app's empty folder, the repository given by git's own variables", async () => {
    const dir = repository()
    const outside = path.join(scratch, `gh-home-${n}`)

    fs.mkdirSync(outside)

    const gh = standInGh(outside)

    fs.rmSync(record, { force: true })
    vi.stubEnv('NODE_OPTIONS', `--require "${recorder.replace(/\\/g, '/')}"`)

    await expect(reviewShipInfo(dir, gh, 'git')).resolves.toEqual({ ghReady: false, pr: null })

    const [started] = starts()

    expect(started, 'the stand-in gh must have started').toBeTruthy()
    // The native real path on both sides: Windows' temp folder can come with a short name (RUNNER~1) one way only.
    const real = (file: string) => fs.realpathSync.native(file)

    expect(real(started.cwd)).toBe(real(gitHostFolder()))
    expect(fs.readdirSync(started.cwd)).toEqual([])
    expect(real(started.gitDir!)).toBe(real(path.join(dir, '.git')))
    expect(real(started.tree!)).toBe(real(dir))
  })

  it('on Windows with no host, git in a folder starts only by a full path found outside it, at the Owner level too', () => {
    const dir = repository()

    const plan = (gitBin: string) =>
      planNoConsoleGitSpawn({ gitBin, args: ['push'], isWindows: true, pythonBin: null, level: 'owner', cwd: dir })

    const planted = path.join(dir, WINDOWS ? 'git.exe' : 'git')

    fs.writeFileSync(planted, '')
    // A PATH that names the folder, relatively and in full, before the real git.
    vi.stubEnv('PATH', ['.', dir, process.env.PATH].join(path.delimiter))

    const found = plan('git').command

    expect(path.isAbsolute(found), found).toBe(true)
    expect(path.relative(dir, found).startsWith('..'), found).toBe(true)
    expect(() => plan('joyfillia-no-such-git-277')).toThrow(PLACE_BLOCKED)
    expect(() => plan(planted)).toThrow(PLACE_BLOCKED)
    expect(plan(process.execPath).command).toBe(process.execPath)

    configureGitLevel({ isWindows: true })

    try {
      expect(simpleGitPlacement('git', dir, {}, 'owner', null).binary).toBe(found)
      expect(() => simpleGitPlacement(planted, dir, {}, 'owner', null)).toThrow(PLACE_BLOCKED)
      expect(() => simpleGitPlacement('joyfillia-no-such-git-277', dir, {}, 'owner', null)).toThrow(PLACE_BLOCKED)
    } finally {
      configureGitLevel({ isWindows: WINDOWS })
    }
  })
})

describe('F5: a site that keeps the Owner level runs its one git command and no other', () => {
  it('git is told what each site may run; another command is refused before anything starts', async () => {
    const dir = repository()
    // Node stands in for git: refused, it never starts, so the NODE_OPTIONS recorder below never marks.
    vi.stubEnv('NODE_OPTIONS', `--require "${recorder.replace(/\\/g, '/')}"`)
    fs.rmSync(record, { force: true })

    expect(gitSubcommand(['-c', 'a=b', '--git-dir=/x', 'push', '--no-verify'])).toBe('push')
    expect(gitSubcommand(['-C', '/x', '-c', 'fetch=1', 'status'])).toBe('status')

    for (const [site, args] of [
      ['pushCarefully', ['status']],
      ['pushCarefully', ['-c', 'x=push', 'config', 'core.hooksPath', '/x']],
      ['fetchTrackingRef', ['push', 'origin']],
      ['fetchTrackingRef', []]
    ] as const) {
      await expect(execFolderGit(process.execPath, [...args], { cwd: dir }, site)).rejects.toThrow(/may run git/)
    }

    expect(starts()).toEqual([])

    // The site's own command is let through: Node stands in for git and is asked to run a script named `push`.
    const passed = await execFolderGit(process.execPath, ['-c', 'a=b', 'push'], { cwd: dir }, 'pushCarefully')

    expect(passed.stderr).not.toMatch(/may run git/)
  })
})
