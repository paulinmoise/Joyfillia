// JOYBOT: settings for every git call the app makes in a folder, so that git starts no program the
// folder's own history names (review 032 of brief 031). An Agent's command runs at Windows' Low level
// and can replace a Workspace's `.git`; the app's git runs at the Owner's level. The list is the
// add-on's (`joybot-engine/addon/joybot/history.py`, `_careful`), kept so the app's commit and push
// still work: ssh is the plain `ssh`, and the credential helper (the Owner's sign-in for push) is left
// alone. No transport may run a command (`protocol.ext.allow=never`). The diff commands pass
// `--no-ext-diff` instead of an empty `diff.external`, which breaks `git diff` on git 2.54.
//
// Filters a folder names itself cannot be listed ahead: their names are read from git's config first
// (reading runs nothing) and each filter's commands are emptied, with required=false, before git runs;
// if the names cannot be read, git is not run. carefulGitArgsIn does it for the app's own git calls,
// the no-console host for simple-git's. Textconv and merge drivers are not covered here.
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

// `git config -z --name-only` output to the settings that empty each filter it names.
export function filterPins(keys: string): string[] {
  const names = new Set(
    keys
      .split('\0')
      .filter(Boolean)
      .map(key => key.slice('filter.'.length, key.lastIndexOf('.')))
  )

  return [...names]
    .sort()
    .flatMap(name => ['clean=', 'smudge=', 'process=', 'required=false'].map(part => `filter.${name}.${part}`))
}

// carefulGitArgs, plus every filter the folder's config names emptied. Rejects, so git is not run,
// when the names cannot be read.
export async function carefulGitArgsIn(gitBin: string, cwd: string, args: string[]): Promise<string[]> {
  const found = await execGit(
    gitBin,
    carefulGitArgs(['config', '--includes', '-z', '--name-only', '--get-regexp', FILTER_KEYS]),
    { cwd, timeoutMs: 30_000 }
  )

  if (found.code !== 0 && found.code !== 1) {
    throw new Error("The folder's git filters could not be read; git was not run.")
  }

  return carefulGitArgs([...filterPins(found.stdout).flatMap(setting => ['-c', setting]), ...args])
}

export function carefulGitArgs(args: string[]): string[] {
  return [...carefulGitConfig().flatMap(setting => ['-c', setting]), ...args]
}
