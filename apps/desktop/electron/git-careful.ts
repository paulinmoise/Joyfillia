// JOYBOT: settings for every git call the app makes in a folder, so that git starts no program the
// folder's own history names (review 032 of brief 031). An Agent's command runs at Windows' Low level
// and can replace a Workspace's `.git`; the app's git runs at the Owner's level. The list is the
// add-on's (`joybot-engine/addon/joybot/history.py`, `_careful`), kept so the app's commit and push
// still work: ssh is the plain `ssh`, and the credential helper (the Owner's sign-in for push) is left
// alone. No transport may run a command (`protocol.ext.allow=never`). The diff commands pass
// `--no-ext-diff` instead of an empty `diff.external`, which breaks `git diff` on git 2.54, and
// `--no-textconv`, so no textconv a folder names runs.
//
// Filters a folder names itself cannot be listed ahead: their names are read from git's config first
// (reading runs nothing) and each filter's commands are emptied, with required=false, before git runs;
// if the names cannot be read, git is not run. git splits `-c name=value` at the first `=`, so a name
// holding `=` (or a line break) cannot be emptied: such a folder is refused and git is not run (send
// back 3 of brief 031). carefulGitArgsIn does it for the app's own git calls, the no-console host for
// simple-git's. Merge drivers are not covered here.
//
// simple-git refuses these settings on its command line unless its own guards are switched off, so for
// simple-git they travel in CAREFUL_GIT_ENV to the app's no-console git host (no-console-git.ts), which
// puts them in front of git's arguments; simple-git never sees them and its guards stay on.

import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { execGit } from './no-console-git'

export const CAREFUL_GIT_ENV = 'HERMES_GIT_CAREFUL'

let noHooks: string | null = null

// An empty folder of the app's own, given to git as the place of its hooks, so none runs. Under the
// Owner's temporary folder, where a program at Low cannot write.
function emptyHooksFolder(): string {
  try {
    if (noHooks && fs.readdirSync(noHooks).length === 0) {
      return noHooks
    }
  } catch {
    // Gone: make another below.
  }

  noHooks = fs.mkdtempSync(path.join(os.tmpdir(), 'joyfillia-no-hooks-'))

  return noHooks
}

export function carefulGitConfig(): string[] {
  return [
    'core.fsmonitor=false',
    `core.hooksPath=${emptyHooksFolder()}`,
    'core.editor=true',
    'sequence.editor=true',
    'core.pager=cat',
    'core.askPass=',
    'core.sshCommand=ssh',
    'core.gitProxy=',
    'core.alternateRefsCommand=',
    'gpg.program=gpg',
    'gpg.openpgp.program=gpg',
    'gpg.ssh.program=ssh-keygen',
    'gpg.x509.program=gpgsm',
    'protocol.ext.allow=never'
  ]
}

// The environment for a simple-git call through the no-console host: the host puts the settings in
// front of git's arguments and empties every filter the folder's config names.
export function carefulGitEnv(base: NodeJS.ProcessEnv = process.env): NodeJS.ProcessEnv {
  return { ...base, [CAREFUL_GIT_ENV]: JSON.stringify(carefulGitConfig()) }
}

// The same pattern the no-console host reads (no-console-git.ts).
export const FILTER_KEYS = '^filter\\..*\\.(clean|smudge|process)$'

// What the Owner reads when a folder names a filter that cannot be emptied. The no-console host
// (no-console-git.ts) writes the same sentence.
export const FILTER_REFUSED =
  "This folder's git settings name a filter Joyfillia cannot switch off safely, so git was not run. Remove that filter from the folder's git settings to use the folder here again."

// `git config -z --name-only` output to the settings that empty each filter it names. Throws, so git is
// not run, when a name holds `=` or a line break.
export function filterPins(keys: string): string[] {
  const names = new Set(
    keys
      .split('\0')
      .filter(Boolean)
      .map(key => key.slice('filter.'.length, key.lastIndexOf('.')))
  )

  if ([...names].some(name => /[=\r\n]/.test(name))) {
    throw new Error(FILTER_REFUSED)
  }

  return [...names]
    .sort()
    .flatMap(name => ['clean=', 'smudge=', 'process=', 'required=false'].map(part => `filter.${name}.${part}`))
}

// JOYBOT: the careful settings and every filter the folder's config names emptied, as `name=value` (brief 268: `gh`
// gets them through the environment). Rejects, so git is not run, when the names cannot be read.
export async function carefulGitSettingsIn(gitBin: string, cwd: string): Promise<string[]> {
  const found = await execGit(
    gitBin,
    carefulGitArgs(['config', '--includes', '-z', '--name-only', '--get-regexp', FILTER_KEYS]),
    { cwd, timeoutMs: 30_000 }
  )

  if (found.code !== 0 && found.code !== 1) {
    throw new Error("The folder's git filters could not be read; git was not run.")
  }

  return [...carefulGitConfig(), ...filterPins(found.stdout)]
}

// carefulGitArgs, plus every filter the folder's config names emptied. Rejects, so git is not run,
// when the names cannot be read.
export async function carefulGitArgsIn(gitBin: string, cwd: string, args: string[]): Promise<string[]> {
  return [...(await carefulGitSettingsIn(gitBin, cwd)).flatMap(setting => ['-c', setting]), ...args]
}

// JOYBOT: the careful settings for a program that runs git itself (`gh`), in git's own environment variables, which
// beat the folder's files (brief 268, review 267 finding 2). Git reads them from 2.31 on; an older git would ignore
// them, so for it there is no environment and the caller does not run the program.
export async function carefulGitEnvFor(
  gitBin: string,
  cwd: string,
  base: NodeJS.ProcessEnv = process.env
): Promise<NodeJS.ProcessEnv | null> {
  const version = await execGit(gitBin, ['version'], { timeoutMs: 30_000 })

  if (version.code !== 0 || !readsSettingsFromEnv(version.stdout)) {
    return null
  }

  const settings = await carefulGitSettingsIn(gitBin, cwd)
  const env: NodeJS.ProcessEnv = { ...base, GIT_CONFIG_COUNT: String(settings.length) }

  settings.forEach((setting, index) => {
    const at = setting.indexOf('=')

    env[`GIT_CONFIG_KEY_${index}`] = setting.slice(0, at)
    env[`GIT_CONFIG_VALUE_${index}`] = setting.slice(at + 1)
  })

  return env
}

// `git version 2.45.1.windows.1` → true from 2.31 on.
export function readsSettingsFromEnv(versionLine: string): boolean {
  const found = /git version (\d+)\.(\d+)/.exec(versionLine)

  if (!found) {
    return false
  }

  const [major, minor] = [Number(found[1]), Number(found[2])]

  return major > 2 || (major === 2 && minor >= 31)
}

export function carefulGitArgs(args: string[]): string[] {
  return [...carefulGitConfig().flatMap(setting => ['-c', setting]), ...args]
}
