// JOYBOT: `gh` runs git itself in the window's folder; it gets the app's careful settings through git's environment,
// and is not run with a git too old to read them (brief 268, review 267 finding 2). Real git, in scratch folders only.
// JOYBOT: these tests run the app's git at the Owner's level, as before brief 277 (git-tests-at-owner-level.ts).
import './git-tests-at-owner-level'

import type * as ChildProcess from 'node:child_process'
import { execFileSync } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { afterAll, describe, expect, it, vi } from 'vitest'

// gh itself is not run here: execFile is caught, to read the environment it would be given.
const gh = vi.hoisted(() => ({ env: undefined as NodeJS.ProcessEnv | undefined }))

vi.mock('node:child_process', async importOriginal => {
  const actual = await importOriginal<typeof ChildProcess>()

  return {
    ...actual,
    execFile: vi.fn((_bin: string, _args: string[], options: { env?: NodeJS.ProcessEnv }, callback: Function) => {
      gh.env = options.env
      callback(new Error('not signed in'), '', '')
    })
  }
})

import { carefulGitEnvFor, readsSettingsFromEnv, remoteGitSettingsIn } from './git-careful'
import { reviewShipInfo } from './git-review-ops'

const scratch = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), 'joyfillia-careful-env-')))

afterAll(() => {
  fs.rmSync(scratch, { recursive: true, force: true })
})

describe('which git reads settings from the environment', () => {
  it('2.31 and later, a Windows build included; nothing older, nothing unreadable', () => {
    expect(readsSettingsFromEnv('git version 2.31.0')).toBe(true)
    expect(readsSettingsFromEnv('git version 2.45.1.windows.1\n')).toBe(true)
    expect(readsSettingsFromEnv('git version 3.0.0')).toBe(true)
    expect(readsSettingsFromEnv('git version 2.30.9')).toBe(false)
    expect(readsSettingsFromEnv('git version 1.99.0')).toBe(false)
    expect(readsSettingsFromEnv('')).toBe(false)
  })
})

describe("the environment gh's git runs with", () => {
  it("a folder's planted core.fsmonitor does not run", async () => {
    const dir = path.join(scratch, 'planted')
    const marker = path.join(scratch, 'fsmonitor-ran')

    fs.mkdirSync(dir)
    execFileSync('git', ['init', '-q'], { cwd: dir })
    fs.writeFileSync(path.join(dir, 'work.txt'), 'x\n')
    execFileSync('git', ['config', 'core.fsmonitor', `echo ran > '${marker.replace(/\\/g, '/')}'; exit 1`], {
      cwd: dir
    })

    // The plant works: plain git runs it.
    execFileSync('git', ['status', '--short'], { cwd: dir, stdio: 'ignore' })
    expect(fs.existsSync(marker)).toBe(true)
    fs.rmSync(marker)

    const env = await carefulGitEnvFor('git', dir)

    expect(env).not.toBeNull()
    execFileSync('git', ['status', '--short'], { cwd: dir, env: env!, stdio: 'ignore' })
    expect(fs.existsSync(marker)).toBe(false)
  })

  it.skipIf(process.platform === 'win32')('a git older than 2.31 gives no environment, so gh is not run', async () => {
    const old = path.join(scratch, 'old-git')

    fs.writeFileSync(old, '#!/bin/sh\necho "git version 2.30.2"\n', { mode: 0o755 })

    await expect(carefulGitEnvFor(old, scratch)).resolves.toBeNull()
  })
})

describe('gh is given that environment', () => {
  it("reviewShipInfo runs gh with the careful settings in git's environment", async () => {
    const dir = path.join(scratch, 'ship')

    fs.mkdirSync(dir)
    execFileSync('git', ['init', '-q'], { cwd: dir })

    // JOYBOT: gh is started only by its full path, outside the repository (brief 277, slice 3, F3); it is not run here.
    await expect(reviewShipInfo(dir, path.join(scratch, 'gh'), 'git')).resolves.toEqual({ ghReady: false, pr: null })

    const keys = Object.keys(gh.env ?? {}).filter(key => key.startsWith('GIT_CONFIG_KEY_'))

    expect(Number(gh.env?.GIT_CONFIG_COUNT)).toBe(keys.length)
    expect(keys.map(key => gh.env![key])).toEqual(expect.arrayContaining(['core.fsmonitor', 'core.hooksPath']))
  })
})

describe('the settings of a call that talks to a remote (send-back 1 of brief 268)', () => {
  const fill = (cwd: string, settings: string[], env: NodeJS.ProcessEnv) => {
    try {
      execFileSync('git', [...settings.flatMap(setting => ['-c', setting]), 'credential', 'fill'], {
        cwd,
        env: { ...env, GIT_TERMINAL_PROMPT: '0' },
        input: 'protocol=https\nhost=example.com\n\n',
        stdio: ['pipe', 'ignore', 'ignore']
      })
    } catch {
      // No helper answered: expected.
    }
  }

  it("only the Owner's own helper runs, even one the folder gains after the check", async () => {
    const dir = path.join(scratch, 'helpers')
    const global = path.join(scratch, 'owner.gitconfig')
    const [owner, folder] = [path.join(scratch, 'owner-ran'), path.join(scratch, 'folder-ran')]
    const slash = (file: string) => file.replace(/\\/g, '/')

    fs.mkdirSync(dir)
    execFileSync('git', ['init', '-q'], { cwd: dir })
    fs.writeFileSync(global, `[credential]\n\thelper = "!f() { touch '${slash(owner)}'; }; f"\n`)

    const env = { ...process.env, GIT_CONFIG_GLOBAL: global, GIT_CONFIG_NOSYSTEM: '1' }

    vi.stubEnv('GIT_CONFIG_GLOBAL', global)
    vi.stubEnv('GIT_CONFIG_NOSYSTEM', '1')

    const settings = await remoteGitSettingsIn('git', dir)

    // The Owner's helpers are read from the test's own global file only (send-back 1 of slice 3): the list is reset,
    // then the stand-in, and nothing of the computer's own.
    expect(settings.filter(setting => /^credential\./i.test(setting))).toEqual([
      'credential.helper=',
      `credential.helper=!f() { touch '${slash(owner)}'; }; f`
    ])

    vi.unstubAllEnvs()
    execFileSync('git', ['config', 'credential.https://example.com.helper', `!f() { touch '${slash(folder)}'; }; f`], {
      cwd: dir
    })

    fill(dir, settings, env)
    expect(fs.existsSync(owner)).toBe(true)
    expect(fs.existsSync(folder)).toBe(false)
  })

  it('a folder whose settings, or a file they include, name a transport setting is refused', async () => {
    for (const [name, key, value] of [
      ['cookies', 'http.https://example.com.saveCookies', 'true'],
      ['helper', 'credential.helper', '!true'],
      ['rewrite', 'url.https://elsewhere.example/.pushInsteadOf', 'https://example.com/'],
      ['uploadpack', 'remote.origin.uploadpack', 'true; git-upload-pack']
    ]) {
      const dir = path.join(scratch, `transport-${name}`)
      const included = path.join(scratch, `included-${name}.gitconfig`)

      fs.mkdirSync(dir)
      execFileSync('git', ['init', '-q'], { cwd: dir })
      execFileSync('git', ['config', '--file', included, key, value])
      execFileSync('git', ['config', 'include.path', included], { cwd: dir })

      await expect(remoteGitSettingsIn('git', dir), name).rejects.toThrow('This place cannot be written from here.')
    }
  })
})
