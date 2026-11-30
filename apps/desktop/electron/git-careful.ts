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
// JOYBOT: a call that talks to a remote (push, fetch, gh) leaves the credential helper alone no longer (send-back 1
// of brief 268): it takes remoteGitSettingsIn below, where only the Owner's own helpers, from outside the folder, run.
//
// simple-git refuses these settings on its command line unless its own guards are switched off, so for
// simple-git they travel in CAREFUL_GIT_ENV to the app's no-console git host (no-console-git.ts), which
// puts them in front of git's arguments; simple-git never sees them and its guards stay on.

import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { execFolderGit, execGit, gitHostFolder, NO_LAZY_FETCH_ENV } from './no-console-git'
import { PLACE_BLOCKED } from './place-words'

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
    // JOYBOT: the command git runs to find an ssh signing key when the folder asks for one (review 274 of brief 268,
    // finding 5). Emptied: a commit in a folder that asks for ssh signing and names no key fails, and runs nothing.
    'gpg.ssh.defaultKeyCommand=',
    // JOYBOT: git looks into no submodule (review 274, finding 3). A status or a diff started a second git inside
    // each submodule, which read that submodule's own settings: its hooks and filters ran, and the names of its
    // filters are not the outer folder's, so they cannot be emptied from here. The cost: a change inside a submodule
    // does not show in Review; a commit there is made from the submodule's own folder.
    'diff.ignoreSubmodules=all',
    'status.submoduleSummary=false',
    'protocol.ext.allow=never',
    // JOYBOT: what the add-on's own list has and this one lacked (history.py, `_careful`; brief 277, slice 3). No
    // commit or tag is signed, so no signing program starts (the cost: a folder that asks for signed commits gets
    // unsigned ones from Review); no housekeeping after a commit (`gc --auto`, `maintenance`), which runs on its own
    // after the call; no transport by file descriptor; no command goes on into a submodule. Not `diff.external=`, which
    // the add-on has: empty, it breaks `git diff` on git 2.54, so the doors' diffs say `--no-ext-diff` instead.
    'commit.gpgSign=false',
    'tag.gpgSign=false',
    'maintenance.auto=false',
    'gc.auto=0',
    'protocol.fd.allow=never',
    'submodule.recurse=false'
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
      .filter(key => key.startsWith('filter.'))
      .map(key => key.slice('filter.'.length, key.lastIndexOf('.')))
  )

  if ([...names].some(name => /[=\r\n]/.test(name))) {
    throw new Error(FILTER_REFUSED)
  }

  return [...names]
    .sort()
    .flatMap(name => ['clean=', 'smudge=', 'process=', 'required=false'].map(part => `filter.${name}.${part}`))
}

// JOYBOT: from git 2.54 a folder's settings name hooks themselves (`hook.<name>.command`, `hook.<name>.event`), and
// `core.hooksPath` does not stop those: a status ran one (review 274 of brief 268, finding 1). Like the filters, the
// names are the folder's own, so they are read first (reading runs nothing) and each is switched off by name.
export const HOOK_KEYS = '^hook\\..*\\.(command|event|enabled)$'

// JOYBOT: a submodule's own `ignore` setting beats `diff.ignoreSubmodules` (review 276, finding A): with
// `submodule.<name>.ignore=none`, in the folder's settings or in its tracked `.gitmodules`, a status went into the
// submodule again and ran its hooks and filters. Each submodule the settings or `.gitmodules` name gets
// `submodule.<name>.ignore=all` on the command line, which beats both files.
export const SUBMODULE_KEYS = '^submodule\\..*\\.[^.]+$'

// JOYBOT: a conditional include in the folder's own settings is read only where its condition holds, for one inside a
// new worktree, so the names read here miss what it brings: its hooks and filters ran on a new worktree (review 276,
// finding B). A folder whose own settings (not the Owner's global ones) hold one is refused: git is not run there.
export const INCLUDE_IF_KEYS = '^includeif\\..*\\.path$'

// What carefulGitSettingsIn reads in one call: the filters, the hooks and the submodules a folder's settings name,
// and its conditional includes.
export const NAMED_KEYS = `${FILTER_KEYS}|${HOOK_KEYS}|${SUBMODULE_KEYS}|${INCLUDE_IF_KEYS}`

// `git config -z --name-only` output (the settings', `.gitmodules`') to the settings that keep git out of each
// submodule it names. Throws, so git is not run, when a name holds `=` or a line break.
export function submodulePins(keys: string): string[] {
  const names = new Set(
    keys
      .split('\0')
      .filter(key => key.startsWith('submodule.') && key.lastIndexOf('.') > 'submodule.'.length)
      .map(key => key.slice('submodule.'.length, key.lastIndexOf('.')))
  )

  if ([...names].some(name => /[=\r\n]/.test(name))) {
    throw new Error(FILTER_REFUSED)
  }

  return [...names].sort().map(name => `submodule.${name}.ignore=all`)
}

// `git config -z --name-only` output to the settings that switch off each hook it names. Throws, so git is not run,
// when a name holds `=` or a line break (the same sentence as for a filter: the Owner's remedy is the same).
export function hookPins(keys: string): string[] {
  const names = new Set(
    keys
      .split('\0')
      .filter(key => key.startsWith('hook.'))
      .map(key => key.slice('hook.'.length, key.lastIndexOf('.')))
  )

  if ([...names].some(name => /[=\r\n]/.test(name))) {
    throw new Error(FILTER_REFUSED)
  }

  return [...names].sort().map(name => `hook.${name}.enabled=false`)
}

// JOYBOT: the variables with which an environment names the repository git works on (`git rev-parse
// --local-env-vars`). The app's own asking of where a repository is, and of which filters it names, leaves them out:
// the answer is about the folder, and the call that follows is fixed to that answer (git-place.ts; send-back 2 of
// brief 268). simple-git, which ran the Review doors, always left them out.
export const REPO_ENV_KEYS = [
  'GIT_ALTERNATE_OBJECT_DIRECTORIES',
  'GIT_CONFIG',
  'GIT_CONFIG_PARAMETERS',
  'GIT_CONFIG_COUNT',
  'GIT_OBJECT_DIRECTORY',
  'GIT_DIR',
  'GIT_WORK_TREE',
  'GIT_IMPLICIT_WORK_TREE',
  'GIT_GRAFT_FILE',
  'GIT_INDEX_FILE',
  'GIT_NO_REPLACE_OBJECTS',
  'GIT_REPLACE_REF_BASE',
  'GIT_PREFIX',
  'GIT_SHALLOW_FILE',
  'GIT_COMMON_DIR'
]

export function envWithoutRepo(base: NodeJS.ProcessEnv = process.env): NodeJS.ProcessEnv {
  const keys = new Set(REPO_ENV_KEYS)

  return Object.fromEntries(Object.entries(base).filter(([key]) => !keys.has(key.toUpperCase())))
}

// JOYBOT: the careful settings and every filter the folder's config names emptied, as `name=value` (brief 268: `gh`
// gets them through the environment). Rejects, so git is not run, when the names cannot be read. `pin` (git-place.ts,
// pinned) reads the filters of the repository the call is fixed to (send-back 2 of brief 268).
export async function carefulGitSettingsIn(gitBin: string, cwd: string, pin: string[] = []): Promise<string[]> {
  const found = await execFolderGit(
    gitBin,
    carefulGitArgs([...pin, 'config', '--show-scope', '--includes', '-z', '--name-only', '--get-regexp', NAMED_KEYS]),
    { cwd, env: envWithoutRepo(), timeoutMs: 30_000 }
  )

  if (found.code !== 0 && found.code !== 1) {
    throw new Error("The folder's git filters could not be read; git was not run.")
  }

  // `--show-scope -z --name-only` gives `scope NUL name NUL` for each setting.
  const parts = found.stdout.split('\0')
  const names: string[] = []

  for (let at = 0; at + 1 < parts.length; at += 2) {
    const [scope, name] = [parts[at], parts[at + 1]]

    if (name.startsWith('includeif.')) {
      if (scope === 'local' || scope === 'worktree') {
        throw new Error(PLACE_BLOCKED)
      }

      continue
    }

    names.push(name)
  }

  const keys = names.join('\0')

  return [
    ...carefulGitConfig(),
    ...filterPins(keys),
    ...hookPins(keys),
    ...submodulePins(`${keys}\0${await gitmodulesKeys(gitBin, cwd, pin)}`)
  ]
}

// The names in the work tree's `.gitmodules`, as `git config -z --name-only` gives them; empty when there is none.
// Reading it runs nothing, and git follows no include from a file named this way. Rejects when the file is there and
// cannot be read: git is not run. With the file gone from the folder git takes the index's copy, then the last
// commit's (review 278): those are NOT read here, since two more gits on every call made every door half as fast
// again (measured, 28 November 2026). For that case every status and diff of the doors carries NO_SUBMODULES on its
// own command line, which beats any setting, and an add leaves submodules out by path (git-review-ops.ts).
async function gitmodulesKeys(gitBin: string, cwd: string, pin: string[]): Promise<string> {
  const tree = pin.find(arg => arg.startsWith('--work-tree='))?.slice('--work-tree='.length) || cwd
  const file = path.join(tree, '.gitmodules')

  if (!fs.existsSync(file)) {
    return ''
  }

  const found = await execFolderGit(gitBin, carefulGitArgs(['config', '--file', file, '-z', '--name-only', '--list']), {
    cwd,
    env: envWithoutRepo(),
    timeoutMs: 30_000
  })

  if (found.code !== 0) {
    throw new Error("The folder's git filters could not be read; git was not run.")
  }

  return found.stdout
}

// JOYBOT: the option a status or a diff of the app carries so that git goes into no submodule, whatever any setting
// or `.gitmodules` (the folder's, the index's or the last commit's) says of it (review 278 of brief 268).
export const NO_SUBMODULES = '--ignore-submodules=all'

// carefulGitArgs, plus every filter the folder's config names emptied. Rejects, so git is not run,
// when the names cannot be read. JOYBOT: `pin` goes between the settings and `args` (send-back 2 of brief 268).
export async function carefulGitArgsIn(
  gitBin: string,
  cwd: string,
  args: string[],
  pin: string[] = []
): Promise<string[]> {
  return [...(await carefulGitSettingsIn(gitBin, cwd, pin)).flatMap(setting => ['-c', setting]), ...pin, ...args]
}

// JOYBOT: what a folder's own settings may not name when the app's git talks to a remote (send-back 1 of brief 268,
// review 270 finding 3). Each changes where the transport goes or what it runs, writes or sends: a credential helper
// (a command, run at the Owner's level on a sign-in), `http.*` (a proxy, a certificate check switched off, extra
// headers, a cookie file git writes anywhere), `url.*` (a rewrite of the remote), `protocol.*`, a remote's
// `uploadpack`/`receivepack` (a command run here for a local remote), `proxy` and `vcs`. A folder that names one
// is refused: no remote call runs there. `-c` cannot always beat them (`http.<url>.*` is chosen by the URL, not by
// order), so they are refused, not overridden.
export const TRANSPORT_KEYS =
  /^(credential|http|url|protocol)\.|^remote\..+\.(receivepack|uploadpack|proxy|proxyauthmethod|vcs)$/

// JOYBOT: the refusal of a folder whose own settings name one of TRANSPORT_KEYS (send-back 1 of brief 268). Reading
// runs nothing. The app's push and fetch ask it first too (git-owner-remote.ts; brief 277, slice 3).
export async function refuseTransportSettings(gitBin: string, cwd: string, pin: string[] = []): Promise<void> {
  // JOYBOT: a worktree's own settings exist only with `extensions.worktreeConfig`; without it git refuses `--worktree`
  // as soon as a second worktree exists, which refused every push of a Workspace the app had made a worktree in
  // (found in brief 277, slice 3). Without the extension, `--local` is the whole of the folder's settings.
  const extension = await execFolderGit(
    gitBin,
    carefulGitArgs([...pin, 'config', '--local', '--type=bool', '--get', 'extensions.worktreeConfig']),
    { cwd, env: envWithoutRepo(), timeoutMs: 30_000 }
  )

  if (extension.code !== 0 && extension.code !== 1) {
    throw new Error(PLACE_BLOCKED)
  }

  for (const scope of ['--local', ...(extension.stdout.trim() === 'true' ? ['--worktree'] : [])]) {
    const own = await execFolderGit(
      gitBin,
      carefulGitArgs([...pin, 'config', scope, '--includes', '-z', '--name-only', '--list']),
      { cwd, env: envWithoutRepo(), timeoutMs: 30_000 }
    )

    if (own.code !== 0 || own.stdout.split('\0').some(name => TRANSPORT_KEYS.test(name.toLowerCase()))) {
      throw new Error(PLACE_BLOCKED)
    }
  }
}

// JOYBOT: the careful settings for a call that talks to a remote (send-back 1 of brief 268). The folder's own settings
// (`.git/config`, a worktree's, and the files they include) are read first, which runs nothing; one of TRANSPORT_KEYS
// refuses the folder. Then the credential helpers are reset (`credential.helper=` empties the list git built from
// every file) and only the Owner's own come back, read from the system and global settings, outside the folder. So
// a helper the folder gains after the read never runs either. `pin`: the settings read are those of the repository the
// call is fixed to (git-place.ts, pinned; send-back 2 of brief 268).
// GIT_CONFIG_NOSYSTEM as git reads it (a boolean: true, yes, on, or a number other than 0); a value git cannot read
// as one counts as on, so fewer of the computer's settings are taken, never more.
function systemSettingsOff(env: NodeJS.ProcessEnv): boolean {
  const value = (env.GIT_CONFIG_NOSYSTEM ?? '').trim().toLowerCase()

  if (/^(?:false|no|off|)$/.test(value)) {
    return false
  }

  return /^-?\d+$/.test(value) ? Number(value) !== 0 : true
}

export async function remoteGitSettingsIn(gitBin: string, cwd: string, pin: string[] = []): Promise<string[]> {
  await refuseTransportSettings(gitBin, cwd, pin)

  const owners: string[] = []

  // JOYBOT: the system file only when git itself would read it: an explicit `--system` reads it even with
  // GIT_CONFIG_NOSYSTEM set, which plain git honours, so the Owner's choice to switch it off held for his own git and
  // not for the app's push (send-back 2 of brief 277's slice 3: the tests switch it off, and Git for Windows' own
  // helper still came back).
  for (const scope of systemSettingsOff(process.env) ? ['--global'] : ['--system', '--global']) {
    // JOYBOT: the Owner's own settings, read at his level from the app's empty folder, with no repository named: they
    // read no folder, and a git at Low (whose output a program the folder starts could forge) does not hand the
    // Owner's helpers to gh's git (brief 277, slice 3, review 283 F6).
    const found = await execGit(
      gitBin,
      carefulGitArgs(['config', scope, '--includes', '-z', '--get-regexp', '^credential\\..*helper$']),
      { cwd: gitHostFolder(), env: envWithoutRepo(), timeoutMs: 30_000, level: 'owner' }
    )

    for (const entry of found.code === 0 ? found.stdout.split('\0').filter(Boolean) : []) {
      const at = entry.indexOf('\n')
      const [name, value] = at < 0 ? [entry, ''] : [entry.slice(0, at), entry.slice(at + 1)]

      // `-c` splits at the first `=`: a name holding one cannot be given back, so that helper is left out.
      if (!/[=\r\n]/.test(name)) {
        owners.push(`${name}=${value}`)
      }
    }
  }

  return [...(await carefulGitSettingsIn(gitBin, cwd, pin)), 'credential.helper=', ...owners]
}

// JOYBOT: a value from the window that git reads as a ref (a base, a commit), or null (send-back 1 of brief 268,
// review 270 finding 2). It may not start with `-`, so it is never one of git's options (`--output=<path>` wrote any
// file), and git's own check of a ref name must accept it.
export async function refFromWindow(gitBin: string, value: unknown): Promise<null | string> {
  if (typeof value !== 'string' || !value || value.startsWith('-') || /[\0\r\n]/.test(value)) {
    return null
  }

  const checked = await execFolderGit(gitBin, ['check-ref-format', '--allow-onelevel', value], { timeoutMs: 30_000 })

  return checked.code === 0 ? value : null
}

// JOYBOT: the careful settings for a program that runs git itself (`gh`), in git's own environment variables, which
// beat the folder's files (brief 268, review 267 finding 2). Git reads them from 2.31 on; an older git would ignore
// them, so for it there is no environment and the caller does not run the program.
export async function carefulGitEnvFor(
  gitBin: string,
  cwd: string,
  base: NodeJS.ProcessEnv = process.env,
  pin: string[] = []
): Promise<NodeJS.ProcessEnv | null> {
  const version = await execFolderGit(gitBin, ['version'], { timeoutMs: 30_000 })

  if (version.code !== 0 || !readsSettingsFromEnv(version.stdout)) {
    return null
  }

  // JOYBOT: gh's git talks to the remote: the remote settings, its credential helpers reset (send-back 1, brief 268).
  const settings = await remoteGitSettingsIn(gitBin, cwd, pin)
  const env: NodeJS.ProcessEnv = { ...base, ...NO_LAZY_FETCH_ENV, GIT_CONFIG_COUNT: String(settings.length) }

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
