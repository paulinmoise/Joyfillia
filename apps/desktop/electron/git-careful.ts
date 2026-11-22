// JOYBOT: settings for every git call the app makes in a folder, so that git starts no program the
// folder's own history names (review 032 of brief 031). An Agent's command runs at Windows' Low level
// and can replace a Workspace's `.git`; the app's git runs at the Owner's level. The list is the
// add-on's (`joybot-engine/addon/joybot/history.py`, `_careful`), kept so the app's commit and push
// still work: ssh is the plain `ssh`, and the credential helper (the Owner's sign-in for push) is left
// alone. Drivers a folder names itself (filters, textconv, merge drivers) cannot be listed ahead and
// are not covered here.
//
// simple-git refuses these settings on its command line unless its own guards are switched off, so for
// simple-git they travel in CAREFUL_GIT_ENV to the app's no-console git host (no-console-git.ts), which
// puts them in front of git's arguments; simple-git never sees them and its guards stay on.

import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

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
    'diff.external=',
    'core.askPass=',
    'core.sshCommand=ssh',
    'core.gitProxy=',
    'core.alternateRefsCommand=',
    'gpg.program=gpg',
    'gpg.openpgp.program=gpg',
    'gpg.ssh.program=ssh-keygen',
    'gpg.x509.program=gpgsm'
  ]
}

export function carefulGitArgs(args: string[]): string[] {
  return [...carefulGitConfig().flatMap(setting => ['-c', setting]), ...args]
}
