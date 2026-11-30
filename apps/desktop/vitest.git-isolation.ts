/**
 * JOYBOT: no test reads the computer's own git settings or starts their helpers (brief 277, send-back 1 of slice 3).
 * On the Owner's computer a test's git asked Git Credential Manager, from Git's own system settings, for a sign-in
 * and waited for ever. Every git a test starts now runs with the system settings off, the global settings in an
 * empty file this run made, no prompt, and askpass programs that fail at once; workers inherit these. The per-worker
 * part (vitest.git-isolation.setup.ts) refuses to run without them and fails any test whose git starts without them.
 */
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

const MARK = 'JOYFILLIA_TEST_GIT_GLOBAL'

/** What would make a git started with `env` read the computer's own settings, or null when nothing would. A
 *  global file of the test's own (inside this run's folder or the temp folder) is allowed: rule 3, a stand-in helper. */
export function isolationProblem(env: NodeJS.ProcessEnv, ours: string | undefined = process.env[MARK]): null | string {
  if (!ours) {
    return 'the git isolation of the tests was not set up'
  }

  const within = (file: string, folder: string) => {
    const relative = path.relative(path.resolve(folder), path.resolve(file))

    return relative !== '' && !relative.startsWith('..') && !path.isAbsolute(relative)
  }

  const home = path.dirname(ours)
  const testsOwn = (file: string) => file === ours || within(file, home) || within(file, os.tmpdir())

  // The system settings: switched off, or a stand-in file of the test's own (GIT_CONFIG_SYSTEM; rule 3).
  if (env.GIT_CONFIG_SYSTEM ? !testsOwn(env.GIT_CONFIG_SYSTEM) : env.GIT_CONFIG_NOSYSTEM !== '1') {
    return 'git would read the system settings (GIT_CONFIG_NOSYSTEM is not 1)'
  }

  const global = env.GIT_CONFIG_GLOBAL

  // A git whose GIT_CONFIG_GLOBAL was dropped on the way (simple-git's guard refuses it) reads $HOME/.gitconfig and
  // $XDG_CONFIG_HOME/git/config: both the run's own empty folder.
  if (!global) {
    return env.HOME === home && (!env.XDG_CONFIG_HOME || env.XDG_CONFIG_HOME === home)
      ? null
      : 'git would read the global settings (no GIT_CONFIG_GLOBAL, and HOME is not the test\'s own)'
  }

  if (!testsOwn(global)) {
    return `git would read a global settings file that is not the test's own: ${global}`
  }

  return null
}

export default function setup(): () => void {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'vitest-git-isolation-'))
  const global = path.join(dir, 'global.gitconfig')
  const askpass = path.join(dir, process.platform === 'win32' ? 'askpass.cmd' : 'askpass')

  fs.writeFileSync(global, '')
  fs.writeFileSync(askpass, process.platform === 'win32' ? '@exit /b 1\r\n' : '#!/bin/sh\nexit 1\n', { mode: 0o755 })

  Object.assign(process.env, {
    GIT_CONFIG_NOSYSTEM: '1',
    GIT_CONFIG_GLOBAL: global,
    GIT_TERMINAL_PROMPT: '0',
    GCM_INTERACTIVE: 'never',
    GIT_ASKPASS: askpass,
    SSH_ASKPASS: askpass,
    // A dial that stalls gives up instead of waiting.
    GIT_HTTP_LOW_SPEED_LIMIT: '1',
    GIT_HTTP_LOW_SPEED_TIME: '20',
    [MARK]: global
  })
  delete process.env.GIT_CONFIG_SYSTEM

  return () => fs.rmSync(dir, { recursive: true, force: true })
}
