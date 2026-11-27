// JOYBOT: `gh` runs git itself in the window's folder; it gets the app's careful settings through git's environment,
// and is not run with a git too old to read them (brief 268, review 267 finding 2). Real git, in scratch folders only.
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

import { carefulGitEnvFor, readsSettingsFromEnv } from './git-careful'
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
    execFileSync('git', ['config', 'core.fsmonitor', `echo ran > '${marker.replace(/\\/g, '/')}'; exit 1`], { cwd: dir })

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
  it('reviewShipInfo runs gh with the careful settings in git\'s environment', async () => {
    const dir = path.join(scratch, 'ship')

    fs.mkdirSync(dir)
    execFileSync('git', ['init', '-q'], { cwd: dir })

    await expect(reviewShipInfo(dir, 'gh', 'git')).resolves.toEqual({ ghReady: false, pr: null })

    const keys = Object.keys(gh.env ?? {}).filter(key => key.startsWith('GIT_CONFIG_KEY_'))

    expect(Number(gh.env?.GIT_CONFIG_COUNT)).toBe(keys.length)
    expect(keys.map(key => gh.env![key])).toEqual(expect.arrayContaining(['core.fsmonitor', 'core.hooksPath']))
  })
})
