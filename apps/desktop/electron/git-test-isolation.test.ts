// JOYBOT: the rule of every test (brief 277, send-back 1 of slice 3): no test reads the computer's own git settings
// or starts their helpers. This tests the set-up that holds it (vitest.git-isolation.ts and its .setup.ts).
import { spawnSync } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { afterEach, expect, it, vi } from 'vitest'

import { isolationProblem } from '../vitest.git-isolation'
import { takeCaught } from '../vitest.git-isolation.setup'

afterEach(() => vi.unstubAllEnvs())

const realHome = os.userInfo().homedir

it("this worker's gits read none of the computer's settings: no system file, the run's own empty global file", () => {
  expect(isolationProblem(process.env)).toBeNull()
  expect(process.env.GIT_CONFIG_NOSYSTEM).toBe('1')
  expect(fs.readFileSync(process.env.GIT_CONFIG_GLOBAL!, 'utf8')).toBe('')
  expect(process.env.GIT_TERMINAL_PROMPT).toBe('0')
  expect(process.env.GCM_INTERACTIVE).toBe('never')

  // The askpass stand-in fails at once.
  const asked = spawnSync(process.env.GIT_ASKPASS!, ['Password: '], { shell: process.platform === 'win32', timeout: 10_000 })

  expect(asked.status).not.toBe(0)
})

it("the computer's own settings are a problem: the real global file, the system file, a home of the computer's", () => {
  expect(isolationProblem({ ...process.env, GIT_CONFIG_GLOBAL: path.join(realHome, '.gitconfig') })).toMatch(/not the test's own/)
  expect(isolationProblem({ ...process.env, GIT_CONFIG_NOSYSTEM: undefined })).toMatch(/system settings/)
  expect(isolationProblem({ ...process.env, GIT_CONFIG_SYSTEM: path.join(realHome, 'x') })).toMatch(/system settings/)
  expect(isolationProblem({ ...process.env, GIT_CONFIG_GLOBAL: undefined, HOME: realHome })).toMatch(/HOME is not/)
  // No mark of the set-up: an empty one, as a default argument would stand in for undefined.
  expect(isolationProblem(process.env, '')).toMatch(/not set up/)
})

it("the set-up refuses to run when GIT_CONFIG_GLOBAL is not the test's own", async () => {
  vi.stubEnv('GIT_CONFIG_GLOBAL', path.join(realHome, '.gitconfig'))
  vi.resetModules()

  await expect(import('../vitest.git-isolation.setup')).rejects.toThrow(/Refusing to run the tests/)
})

it("a git started with the computer's own settings is caught, and given a time limit", () => {
  const started = spawnSync('git', ['--version'], { env: { PATH: process.env.PATH, SystemRoot: process.env.SystemRoot } })

  expect(started.status).toBe(0)
  expect(takeCaught()).toEqual([expect.stringMatching(/a git started with the computer's own settings is caught.*system settings/)])
})
