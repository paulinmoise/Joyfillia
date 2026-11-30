// JOYBOT: the app's push and fetch, the two git calls that keep the Owner's level because they need the Owner's
// sign-in (brief 277, slice 3; review 283, F1 and F2). What the Owner's git reads from the Workspace is its objects,
// nothing else: everything else is read first at Low, checked, and given by argument.
//
// - The folder is checked at Low as before (remoteGitSettingsIn's refusal of a transport setting), then the remote's
//   address, the commit and the folder's object store are read at Low.
// - The address must be an https or ssh one (the Owner's decision 18, 29 November 2026): a folder, `file:`, `git:`,
//   `http:` or any transport helper is refused in words; git is also told `protocol.allow=never` with https and ssh on.
// - The Owner's git runs in a scratch repository of the app's own, under the Owner's temporary folder (Low cannot
//   write it), with an empty config, the Workspace's objects given by GIT_OBJECT_DIRECTORY, and the app's empty
//   folder as its working folder. So no setting the folder has or gains after the check reaches it: no hook
//   (`hook.*` or the hooks folder), no `remote.*.receivepack`/`uploadpack`, no `url.*`, `http.*`, `credential.*`,
//   `protocol.*` or proxy. The Owner's own system and global settings still apply, his credential helpers included.
// - A push names the address and `<commit>:refs/heads/<branch>` after `--` (a branch named like an option is never
//   read as one: review 274, finding 4), with `--no-verify` and `--receive-pack` fixed; a
//   fetch names the address and the branch, with `--upload-pack` fixed, no tags, no submodules, no maintenance.
// - What git would write in the folder after the transfer (the tracking ref, the upstream) is written at Low.
//
// The cost: the push and the fetch see none of the folder's own transport settings (a folder that relies on them was
// already refused), and a push does not show a remote's per-branch push rules (`remote.*.push`).
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { carefulGitConfig, carefulGitSettingsIn, envWithoutRepo, refuseTransportSettings } from './git-careful'
import { type GitPlace, pinned } from './git-place'
import { execFolderGit, gitHostFolder, NO_LAZY_FETCH_ENV, type OwnerLevelSite } from './no-console-git'
import { pathTools } from './plugin-files-guards'

/** What the Owner reads when a remote is not an https or ssh address. */
export const REMOTE_NOT_ALLOWED =
  "This folder's remote is not a web (https) or ssh address, so Joyfillia does not push to it or fetch from it here."

/** How long the Owner's push and fetch may take. A sign-in helper (Git Credential Manager) may open a window and wait
 *  for the person: the push gives that five minutes, then stops git and everything it started, the helper included,
 *  and says so; the fetch, which only helps "Start work in a new worktree", gives two minutes (the Owner's answer
 *  7 of 30 November 2026: 30 seconds was too short to sign in) and then makes the worktree from what the folder has
 *  (brief 277, send-back 1 of slice 3: a push with no limit waited for ever). */
export const OWNER_LIMITS = { pushMs: 300_000, fetchMs: 120_000 }

/** decision 18: https and ssh only; every other transport refused, also by git's own switch. */
export const OWNER_PROTOCOLS = ['protocol.allow=never', 'protocol.https.allow=always', 'protocol.ssh.allow=always']

// The parts of an address, in plain signs only (review 287, N5): a host name or an IPv6 address in brackets, a user
// name, a port. Anything else in them is refused here, not left to ssh or to the network.
const HOST = '(?:[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?|\\[[0-9A-Fa-f:.]+\\])'
const USER = '[A-Za-z0-9._-]+'
const URL_FORM = new RegExp(`^(https|ssh)://(?:${USER}@)?${HOST}(?::[0-9]{1,5})?(?:/|$)`)
const SCP_FORM = new RegExp(`^(?:${USER}@)?(${HOST}):(?!:)(?!-)(.+)$`)

/** An https or ssh address git would take as one, or null. Never a folder, a drive, an option or another transport.
 *  The scheme is compared as git compares it, letter case included: to git `HTTPS://` names a transport `HTTPS`,
 *  which is not https and which `protocol.allow=never` refuses. */
export function allowedRemote(address: string): string | null {
  if (!address || address !== address.trim() || /\s/.test(address) || address.startsWith('-') || [...address].some(char => char < ' ' || char === '\x7f')) {
    return null
  }

  if (/^[A-Za-z][A-Za-z0-9+.-]*:\/\//.test(address)) {
    return URL_FORM.test(address) ? address : null
  }

  // scp form `[user@]host:path`. Not a transport helper (`name::address`), not a drive (`C:\x`: a host has two signs
  // or more), not a folder with a colon further on (git takes a slash before the first colon as a path).
  const scp = SCP_FORM.exec(address)

  return scp && scp[1].length >= 2 ? address : null
}

interface Read {
  code: number | null
  stdout: string
  stderr: string
}

const HEX = /^[0-9a-f]{40}(?:[0-9a-f]{24})?$/

// The folder's facts, read at Low with the careful settings, on the repository the call is fixed to.
const { inside } = pathTools(process.platform)

const realOrNull = (file: string): null | string => {
  try {
    return fs.realpathSync.native(file)
  } catch {
    return null
  }
}

// A store whose alternates stay on this computer (review 287, N4): no `info/http-alternates` line, and every line of `info/alternates` and
// of the alternates they name, down git's own five levels, a local path; never a share
// (`\\host` or `//host`), a URL, or a link. Read by the app itself, before any Owner-level git opens the store: a
// share named there would make Windows sign in to a host the Agent picked. Checked once, before the transfer.
// A share, or a scheme of two letters or more (a drive is one letter), or `://` anywhere.
const OFF_THIS_COMPUTER = /^(?:\\\\|\/\/|[A-Za-z][A-Za-z0-9+.-]+:)|:\/\//

function localAlternates(objects: string, depth = 0): boolean {
  const info = path.join(objects, 'info')
  const kind = lstatOrNull(info)

  if (!kind) {
    return true
  }

  if (!kind.isDirectory() || depth > 5) {
    return false
  }

  for (const name of ['alternates', 'http-alternates']) {
    const file = path.join(info, name)
    const found = lstatOrNull(file)

    if (!found) {
      continue
    }

    if (!found.isFile()) {
      return false
    }

    const entries = fs
      .readFileSync(file, 'utf8')
      .split(/\r?\n/)
      .map(line => line.trim())
      .filter(line => line && !line.startsWith('#'))

    for (const entry of entries) {
      if (name === 'http-alternates' || entry.startsWith('"') || OFF_THIS_COMPUTER.test(entry)) {
        return false
      }

      const next = path.resolve(objects, entry)
      const at = lstatOrNull(next)

      if (at && (!at.isDirectory() || !localAlternates(next, depth + 1))) {
        return false
      }
    }
  }

  return true
}

function lstatOrNull(file: string): fs.Stats | null {
  try {
    return fs.lstatSync(file)
  } catch {
    return null
  }
}

async function folderReader(gitBin: string, cwd: string, place: GitPlace | null | undefined) {
  const pin = pinned(place, [])

  await refuseTransportSettings(gitBin, cwd, pin)

  let settings = (await carefulGitSettingsIn(gitBin, cwd, pin)).flatMap(setting => ['-c', setting])

  const low = (args: string[]): Promise<Read> =>
    execFolderGit(gitBin, [...settings, ...pin, ...args], { cwd, env: envWithoutRepo(), timeoutMs: 30_000 })

  // After the transfer the folder is written at Low: the careful settings read again, so a hook or filter it gained
  // meanwhile is switched off by name too (the second wall; the first is the level).
  const reread = async () => {
    settings = (await carefulGitSettingsIn(gitBin, cwd, pin)).flatMap(setting => ['-c', setting])
  }

  const value = async (args: string[]): Promise<string | null> => {
    const read = await low(args)

    return read.code === 0 ? read.stdout.trim() : null
  }

  const address = async (remote: string, push: boolean): Promise<string> => {
    const found = /^[A-Za-z0-9._-]+$/.test(remote) && !remote.startsWith('-')
      ? await value(['remote', 'get-url', ...(push ? ['--push'] : []), '--', remote])
      : null

    const allowed = found && allowedRemote(found)

    if (!allowed) {
      throw new Error(REMOTE_NOT_ALLOWED)
    }

    return allowed
  }

  // The object store, its format and its shallow list: what the scratch repository needs to stand for the folder.
  const store = async () => {
    const objects = await value(['rev-parse', '--path-format=absolute', '--git-path', 'objects'])
    const format = (await value(['rev-parse', '--show-object-format'])) || 'sha1'
    const shallow = (await value(['rev-parse', '--is-shallow-repository'])) === 'true'
    const shallowFile = shallow ? await value(['rev-parse', '--path-format=absolute', '--git-path', 'shallow']) : null

    // The store must really lie in the repository: a `commondir` file or a junction Low wrote cannot send the Owner's
    // fetch to write somewhere else (review 283, F6). It is checked here, before the transfer; Low could still swap a
    // folder in between (open, the brief's Report).
    const real = objects && path.isAbsolute(objects) ? realOrNull(objects) : null
    const home = realOrNull(place?.root ?? cwd)

    if (!real || !home || !inside(real, home) || !/^(sha1|sha256)$/.test(format) || (shallow && !shallowFile)) {
      throw new Error("The folder's git could not be read; git was not run.")
    }

    const lines = shallowFile ? fs.readFileSync(shallowFile, 'utf8').split('\n').filter(Boolean) : []

    if (lines.some(line => !HEX.test(line)) || !localAlternates(real)) {
      throw new Error("The folder's git could not be read; git was not run.")
    }

    return { objects: real, format, shallow: lines }
  }

  // A branch name, checked whole: no space or control sign, not an option, and git's own rules for a branch.
  const branch = async (name: null | string): Promise<null | string> =>
    name &&
    ![...name].some(char => char <= ' ' || char === '\x7f') &&
    !name.startsWith('-') &&
    (await low(['check-ref-format', `refs/heads/${name}`])).code === 0
      ? name
      : null

  return { low, value, address, store, reread, branch }
}

// A bare repository of the app's own that stands for the folder: an empty config, the folder's shallow list, and
// `haves` (commits the folder has) as refs, so a fetch asks only for what is new.
function scratchRepository(format: string, shallow: string[], haves: string[] = []): string {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'joyfillia-owner-git-'))

  for (const sub of ['objects', path.join('refs', 'heads'), path.join('refs', 'tags')]) {
    fs.mkdirSync(path.join(dir, sub), { recursive: true })
  }

  fs.writeFileSync(path.join(dir, 'HEAD'), 'ref: refs/heads/main\n')
  fs.writeFileSync(
    path.join(dir, 'config'),
    format === 'sha256'
      ? '[core]\n\trepositoryformatversion = 1\n\tbare = true\n[extensions]\n\tobjectformat = sha256\n'
      : '[core]\n\trepositoryformatversion = 0\n\tbare = true\n'
  )

  if (shallow.length > 0) {
    fs.writeFileSync(path.join(dir, 'shallow'), `${shallow.join('\n')}\n`)
  }

  if (haves.length > 0) {
    const refs = haves.map((sha, at) => `${sha} refs/haves/${String(at).padStart(8, '0')}`)

    fs.writeFileSync(path.join(dir, 'packed-refs'), `# pack-refs with: sorted\n${refs.join('\n')}\n`)
  }

  return dir
}

// The Owner's git, in the scratch repository, from the app's empty folder.
// `store` says how it sees the folder's objects: as its own store (a push, which only reads), or as a read-only
// alternate beside the scratch's own (a fetch, which writes; review 287, N2).
function ownerGit(
  gitBin: string,
  scratch: string,
  store: { GIT_OBJECT_DIRECTORY: string } | { GIT_ALTERNATE_OBJECT_DIRECTORIES: string },
  args: string[],
  site: OwnerLevelSite,
  timeoutMs?: number
) {
  return execFolderGit(
    gitBin,
    [`--git-dir=${scratch}`, ...[...carefulGitConfig(), ...OWNER_PROTOCOLS].flatMap(setting => ['-c', setting]), ...args],
    {
      cwd: gitHostFolder(),
      env: {
        ...envWithoutRepo(),
        ...NO_LAZY_FETCH_ENV,
        ...store,
        GIT_TERMINAL_PROMPT: process.env.GIT_TERMINAL_PROMPT || '0'
      },
      ...(timeoutMs ? { timeoutMs } : {})
    },
    site
  )
}

const branchName = (ref: string | null) => (ref && ref.startsWith('refs/heads/') ? ref.slice('refs/heads/'.length) : null)

/** Push the branch checked out in `cwd`: to its upstream, or with `setUpstream` to `origin` under its own name, which
 *  then becomes its upstream. Throws git's words, the refusal, or REMOTE_NOT_ALLOWED. */
export async function ownerPush(gitBin: string, cwd: string, place: GitPlace | null | undefined, setUpstream: boolean) {
  const folder = await folderReader(gitBin, cwd, place)
  // The push goes only to the branch being shared, under its own name (review 287, N1): the upstream a folder names is
  // the Agent's to write, and plain git's default (push.default=simple) refuses a different one too. The name is
  // checked whole as a branch, so nothing after it is read as more of the address or the refspec.
  const branch = await folder.branch(branchName(await folder.value(['symbolic-ref', '-q', 'HEAD'])))

  if (!branch) {
    throw new Error('There is no branch to push.')
  }

  const target = `refs/heads/${branch}`
  const remote = setUpstream ? 'origin' : await folder.value(['config', '--get', `branch.${branch}.remote`])
  const merge = setUpstream ? target : await folder.value(['config', '--get', `branch.${branch}.merge`])

  if (!remote || !merge) {
    throw new Error('This branch has no upstream to push to.')
  }

  if (merge !== target) {
    const other = [...(branchName(merge) ?? merge)].filter(char => char >= ' ' && char !== '\x7f').join('').slice(0, 200)

    throw new Error(
      `This branch, "${branch}", is set to share to "${other}" on the remote. Joyfillia shares a branch only under its own name, so nothing was sent.`
    )
  }

  const address = await folder.address(remote, true)
  const commit = await folder.value(['rev-parse', '--verify', '-q', `refs/heads/${branch}^{commit}`])
  const { objects, format, shallow } = await folder.store()

  if (!commit || !HEX.test(commit)) {
    throw new Error('There is no commit to push.')
  }

  const scratch = scratchRepository(format, shallow)

  try {
    const pushed = await ownerGit(
      gitBin,
      scratch,
      { GIT_OBJECT_DIRECTORY: objects },
      ['push', '--no-verify', '--receive-pack=git-receive-pack', '--', address, `${commit}:${target}`],
      'pushCarefully',
      OWNER_LIMITS.pushMs
    ).catch((error: NodeJS.ErrnoException) => {
      if (error?.code === 'ETIMEDOUT') {
        throw new Error(
          `Sharing took longer than ${Math.round(OWNER_LIMITS.pushMs / 60_000) || 1} minutes, so Joyfillia stopped it. If a sign-in window was open, sign in and share again.`
        )
      }

      throw error
    })

    if (pushed.code !== 0) {
      throw new Error(pushed.stderr || `git exited ${pushed.code}`)
    }
  } finally {
    fs.rmSync(scratch, { recursive: true, force: true })
  }

  // What a push by the remote's name writes in the folder, written at Low.
  await folder.reread()
  await folder.low(['update-ref', `refs/remotes/${remote}/${branch}`, commit])

  if (setUpstream) {
    await folder.low(['config', `branch.${branch}.remote`, remote])
    await folder.low(['config', `branch.${branch}.merge`, target])
  }
}

// A fetch sees the folder's store as an alternate; git would then list the alternate's refs by starting a git in the
// folder's repository, at the Owner's level, on its settings. A comment in place of that command lists none (the haves
// are given as refs instead); git appends the path after it, inside the comment.
const NO_ALTERNATE_REFS = ['-c', 'core.alternateRefsCommand=true #']

/** Fetch `refs/heads/<branch>` of `remote` into `refs/remotes/<remote>/<branch>`; true when the remote has it.
 *  The Owner's git writes only in the app's own scratch repository, where the folder's store is a read-only alternate;
 *  what is new comes into the folder through a bundle that a git at Low reads (review 287, N2): a link in the
 *  folder's store can then lead only where Low may write. */
export async function ownerFetch(
  gitBin: string,
  cwd: string,
  remote: string,
  branch: string,
  place: GitPlace | null | undefined
): Promise<boolean> {
  const folder = await folderReader(gitBin, cwd, place)

  if (!(await folder.branch(branch))) {
    return false
  }

  const address = await folder.address(remote, false)
  const { objects, format, shallow } = await folder.store()

  // GIT_ALTERNATE_OBJECT_DIRECTORIES splits on the path separator and reads a leading quote as C quoting.
  if (objects.includes(path.delimiter) || objects.startsWith('"')) {
    return false
  }

  const listed = await folder.low(['for-each-ref', '--format=%(objectname)'])
  const haves = [...new Set(listed.stdout.split('\n').map(line => line.trim()))].filter(sha => HEX.test(sha))
  const scratch = scratchRepository(format, shallow, haves)
  const alternate = { GIT_ALTERNATE_OBJECT_DIRECTORIES: objects }
  const tracking = `refs/remotes/${remote}/${branch}`

  try {
    const result = await ownerGit(
      gitBin,
      scratch,
      alternate,
      [
        ...NO_ALTERNATE_REFS,
        '-c',
        'gc.auto=0',
        '-c',
        'maintenance.auto=false',
        '-c',
        'fetch.writeCommitGraph=false',
        '-c',
        'transfer.bundleURI=false',
        'fetch',
        '--no-tags',
        '--no-recurse-submodules',
        '--no-write-fetch-head',
        '--upload-pack=git-upload-pack',
        '--',
        address,
        `+refs/heads/${branch}:refs/heads/fetched`
      ],
      'fetchTrackingRef',
      OWNER_LIMITS.fetchMs
    )

    const ref = path.join(scratch, 'refs', 'heads', 'fetched')
    const fetched = result.code === 0 && fs.existsSync(ref) ? fs.readFileSync(ref, 'utf8').trim() : null

    if (!fetched || !HEX.test(fetched)) {
      return false
    }

    await folder.reread()

    // Nothing new: the folder has the commit already, and only the tracking ref is written, at Low.
    if ((await folder.low(['cat-file', '-e', `${fetched}^{commit}`])).code === 0) {
      return (await folder.low(['update-ref', tracking, fetched])).code === 0
    }

    // What is new, written by the Owner's git into a bundle in the scratch folder (Low may read it, not write it),
    // then read into the folder by the git at Low, which also writes the tracking ref. No shell at Low.
    const bundle = path.join(scratch, 'fetched.bundle')

    const made = await ownerGit(
      gitBin,
      scratch,
      alternate,
      [...NO_ALTERNATE_REFS, 'bundle', 'create', '-q', bundle, 'refs/heads/fetched', '--not', '--glob=refs/haves'],
      'bundleFetched',
      30_000
    )

    if (made.code !== 0) {
      return false
    }

    const brought = await folder.low([
      '-c',
      'gc.auto=0',
      '-c',
      'maintenance.auto=false',
      'fetch',
      '--no-tags',
      '--no-recurse-submodules',
      '--no-write-fetch-head',
      '--',
      bundle,
      `+refs/heads/fetched:${tracking}`
    ])

    return brought.code === 0 && (await folder.value(['rev-parse', '--verify', '-q', tracking])) === fetched
  } finally {
    fs.rmSync(scratch, { recursive: true, force: true })
  }
}

// A GitHub repository as gh's `--repo` takes it, `HOST/OWNER/REPO`, from an https or ssh address; null for anything
// else. Plain signs only, so nothing in it can read as one of gh's options or a second argument.
const SLUG_PART = '([A-Za-z0-9_][A-Za-z0-9_.-]*?)'
const SLUG_TAIL = `/${SLUG_PART}/${SLUG_PART}(?:\\.git)?/?$`

const SLUG_FORMS = [
  new RegExp(`^(?:https|ssh)://(?:[A-Za-z0-9._-]+@)?([A-Za-z0-9.-]+)(?::[0-9]+)?${SLUG_TAIL}`, 'i'),
  new RegExp(`^(?:[A-Za-z0-9._-]+@)?([A-Za-z0-9.-]+):/?${SLUG_TAIL.slice(1)}`)
]

export function githubRepoOf(address: string): null | string {
  for (const form of SLUG_FORMS) {
    const found = form.exec(address)

    if (found && /^[A-Za-z0-9]/.test(found[1])) {
      const host = found[1].toLowerCase() === 'ssh.github.com' ? 'github.com' : found[1].toLowerCase()

      return `${host}/${found[2]}/${found[3]}`
    }
  }

  return null
}

export interface GhTarget {
  /** `HOST/OWNER/REPO`, for `--repo`. */
  repo: string
  host: string
  /** The branch checked out, checked whole; null when none is. */
  branch: null | string
  /** What `gh pr create --fill` would have read from the folder: the commits of the branch since the remote's default
   *  branch. One commit gives its subject and body; more give the branch's name and their subjects. */
  text: () => Promise<{ title: string; body: string; base: null | string }>
}

/** What gh is told in place of the folder (review 287, N3): gh then needs no git on the folder, and is given none.
 *  Everything is read at Low with the careful settings, after the same refusals as a push. Null when the folder has
 *  no GitHub https or ssh remote for the branch. */
export async function ghTarget(gitBin: string, cwd: string, place: GitPlace | null | undefined): Promise<GhTarget | null> {
  const folder = await folderReader(gitBin, cwd, place)
  const branch = await folder.branch(branchName(await folder.value(['symbolic-ref', '-q', 'HEAD'])))
  const named = branch ? await folder.value(['config', '--get', `branch.${branch}.remote`]) : null
  const remote = named && /^[A-Za-z0-9._-]+$/.test(named) && !named.startsWith('-') ? named : 'origin'
  const address = await folder.address(remote, true).catch(() => null)
  const repo = address && githubRepoOf(address)

  if (!repo) {
    return null
  }

  const text = async () => {
    const head = branchName(await folder.value(['symbolic-ref', '-q', `refs/remotes/${remote}/HEAD`]).then(ref => ref?.replace(`refs/remotes/${remote}/`, 'refs/heads/') ?? null))
    const base = await folder.branch(head)
    const range = base && branch && base !== branch ? [`refs/remotes/${remote}/${base}..refs/heads/${branch}`] : ['-1', 'HEAD']
    const log = await folder.low(['log', '--no-color', '-n', '100', '--format=%s%x1f%b%x1e', ...range, '--'])

    const commits = log.code === 0
      ? log.stdout.split('\x1e').map(entry => entry.trim()).filter(Boolean).map(entry => entry.split('\x1f'))
      : []

    if (commits.length === 1) {
      return { title: commits[0][0].trim(), body: (commits[0][1] ?? '').trim(), base }
    }

    const title = (branch ?? 'Changes').replace(/[-_/]+/g, ' ').trim()

    return { title: title.charAt(0).toUpperCase() + title.slice(1), body: commits.map(([subject]) => `- ${subject.trim()}`).join('\n'), base }
  }

  return { repo, host: repo.split('/')[0], branch, text }
}
