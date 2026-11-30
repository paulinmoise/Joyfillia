/**
 * JOYBOT: the per-worker half of vitest.git-isolation.ts (brief 277, send-back 1 of slice 3). It refuses to run when
 * the global git settings are not the test's own, and it watches every child the test starts: a git or gh (or the
 * app's git host, known by its HERMES_GIT_ variables) started with an environment that would read the computer's own
 * settings fails the test it belongs to, and each gets a time limit, so a git that waits fails instead of hanging.
 */
import { createRequire, syncBuiltinESMExports } from 'node:module'
import path from 'node:path'
import { promisify } from 'node:util'

import { afterEach, beforeEach, expect } from 'vitest'

import { isolationProblem } from './vitest.git-isolation'

const problem = isolationProblem(process.env)

if (problem) {
  throw new Error(`Refusing to run the tests: ${problem}.`)
}

const LIMIT_MS = 120_000
const MARK = 'JOYFILLIA_TEST_GIT_GLOBAL'
const caught: string[] = []
const childProcess = createRequire(import.meta.url)('node:child_process')
const WRAPPED = Symbol.for('joyfillia.git-isolation')

const isGit = (file: unknown, env: NodeJS.ProcessEnv) =>
  (typeof file === 'string' && /^(?:git|gh)(?:\.exe)?$/i.test(path.basename(file))) ||
  Object.keys(env).some(key => key.startsWith('HERMES_GIT_'))

// The arguments of a start, with the git rules applied: the environment checked (and, for a git that lost
// GIT_CONFIG_GLOBAL on the way, a home of this run's own) and a time limit.
function prepared(file: unknown, given: unknown[], hasArgs: boolean): unknown[] {
  const rest = [...given]
  const args = hasArgs && (Array.isArray(rest[0]) || rest[0] === undefined) && rest.length > 0 ? [rest.shift()] : []
  const options = rest[0] && typeof rest[0] === 'object' && !Array.isArray(rest[0]) ? (rest.shift() as Record<string, unknown>) : null
  let env = (options?.env as NodeJS.ProcessEnv | undefined) ?? process.env

  if (!isGit(file, env)) {
    return [file, ...given]
  }

  // The doors' simple-git drops GIT_CONFIG_GLOBAL on purpose (its guard refuses it; review-ops, simpleGitHostEnv):
  // such a git, and what it starts, gets this run's empty folder as its home, so it reads no global file of the
  // computer's. Only that child: the tests' own HOME stays the computer's.
  if (!env.GIT_CONFIG_GLOBAL && process.env[MARK]) {
    const home = path.dirname(process.env[MARK]!)

    env = { ...env, HOME: home, ...(env.XDG_CONFIG_HOME ? { XDG_CONFIG_HOME: home } : {}) }
  }

  const found = isolationProblem(env)

  if (found) {
    caught.push(`${expect.getState().currentTestName ?? '(no test)'}: ${path.basename(String(file))}: ${found}`)
  }

  return [file, ...args, { ...options, env, timeout: options?.timeout ?? LIMIT_MS }, ...rest]
}

function watch(name: string, hasArgs: boolean) {
  const original = childProcess[name]
  const custom = original[promisify.custom]

  const watched = function (this: unknown, file: unknown, ...rest: unknown[]) {
    return original.apply(this, prepared(file, rest, hasArgs))
  }

  // `promisify(execFile)` resolves to { stdout, stderr } through execFile's own form: kept, and watched too.
  if (custom) {
    Object.defineProperty(watched, promisify.custom, {
      value(this: unknown, file: unknown, ...rest: unknown[]) {
        return custom.apply(this, prepared(file, rest, hasArgs))
      }
    })
  }

  childProcess[name] = watched
}

if (!childProcess[WRAPPED]) {
  childProcess[WRAPPED] = true

  for (const name of ['spawn', 'spawnSync', 'execFile', 'execFileSync']) {
    watch(name, true)
  }

  syncBuiltinESMExports()
}

/** What the guard caught in this test so far, taken out of its hands (for the test of the guard itself). */
export function takeCaught(): string[] {
  return caught.splice(0)
}

beforeEach(() => {
  caught.length = 0
})

afterEach(() => {
  if (caught.length > 0) {
    const found = [...new Set(caught.splice(0))]

    throw new Error(`A git of this test would read the computer's own settings:\n${found.join('\n')}`)
  }
})
