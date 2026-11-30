// JOYBOT: what the tests of the git doors' level share (brief 277, send-back 1): the Python the host runs on, and the
// least environment a program needs to start on either system. Windows has no `python3`: its set-up (`activate.ps1`)
// gives `__HERMES_TEST_PYTHON`, Linux's `HERMES_PYTHON` (vitest.hermes-python.ts); a plain `python3` or `python` last.
import { execFileSync } from 'node:child_process'

export const WINDOWS = process.platform === 'win32'

export const TEST_PYTHON: string = (() => {
  for (const candidate of [process.env.HERMES_PYTHON, process.env.__HERMES_TEST_PYTHON, 'python3', 'python']) {
    if (!candidate) {
      continue
    }

    try {
      return execFileSync(candidate, ['-c', 'import sys; print(sys.executable)'], {
        encoding: 'utf8',
        windowsHide: true
      }).trim()
    } catch {
      continue
    }
  }

  return ''
})()

/** PATH, and on Windows the folders Python and git need to start (SystemRoot first of all). */
export function startEnv(): NodeJS.ProcessEnv {
  // And the tests' switch-off of the computer's own git settings (vitest.git-isolation.ts; send-back 1 of slice 3).
  const keep = [
    'PATH',
    'SYSTEMROOT',
    'WINDIR',
    'SYSTEMDRIVE',
    'USERPROFILE',
    'HOME',
    'TEMP',
    'TMP',
    'LOCALAPPDATA',
    'APPDATA',
    'GIT_CONFIG_NOSYSTEM',
    'GIT_CONFIG_GLOBAL',
    'GIT_TERMINAL_PROMPT',
    'GCM_INTERACTIVE',
    'GIT_ASKPASS',
    'SSH_ASKPASS',
    'XDG_CONFIG_HOME'
  ]

  return Object.fromEntries(Object.entries(process.env).filter(([key]) => keep.includes(key.toUpperCase())))
}
