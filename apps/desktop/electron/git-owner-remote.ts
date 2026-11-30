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

/** decision 18: https and ssh only; every other transport refused, also by git's own switch. */
export const OWNER_PROTOCOLS = ['protocol.allow=never', 'protocol.https.allow=always', 'protocol.ssh.allow=always']

/** An https or ssh address git would take as one, or null. Never a folder, a drive, an option or another transport. */
export function allowedRemote(address: string): string | null {
  const value = address.trim()

  if (!value || value !== address || /[\0\r\n\s]/.test(value) || value.startsWith('-')) {
    return null
  }

  const scheme = /^([A-Za-z][A-Za-z0-9+.-]*):\/\//.exec(value)?.[1]?.toLowerCase()

  if (scheme) {
    if (scheme !== 'https' && scheme !== 'ssh') {
      return null
    }

    // A host must follow, and it may not read as one of ssh's options.
    const host = /^[a-z+.-]+:\/\/(?:[^@/]*@)?(\[[^\]]+\]|[^:/]+)/i.exec(value)?.[1]

    return host && !host.startsWith('-') ? value : null
  }

  // scp form `[user@]host:path`. Not a transport helper (`name::address`), not a drive (`C:\x`), not a folder with a
  // colon further on (git takes a slash before the first colon as a path).
  const scp = /^(?:([^@/:]+)@)?([^@/:[\]]+|\[[^\]]+\]):(?!:)(.+)$/.exec(value)

  if (!scp || scp[2].length < 2 || scp[2].startsWith('-') || (scp[1] ?? '').startsWith('-')) {
    return null
  }

  return value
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

    if (lines.some(line => !HEX.test(line))) {
      throw new Error("The folder's git could not be read; git was not run.")
    }

    return { objects: real, format, shallow: lines }
  }

  return { low, value, address, store, reread }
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
function ownerGit(gitBin: string, scratch: string, objects: string, args: string[], site: OwnerLevelSite, timeoutMs?: number) {
  return execFolderGit(
    gitBin,
    [`--git-dir=${scratch}`, ...[...carefulGitConfig(), ...OWNER_PROTOCOLS].flatMap(setting => ['-c', setting]), ...args],
    {
      cwd: gitHostFolder(),
      env: {
        ...envWithoutRepo(),
        ...NO_LAZY_FETCH_ENV,
        GIT_OBJECT_DIRECTORY: objects,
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
  const branch = branchName(await folder.value(['symbolic-ref', '-q', 'HEAD']))

  if (!branch) {
    throw new Error('There is no branch to push.')
  }

  // The push goes only to the branch being shared, under its own name (review 287, N1): the upstream a folder names is
  // the Agent's to write, and plain git's default (push.default=simple) refuses a different one too. The name is
  // checked whole as a branch, so nothing after it is read as more of the address or the refspec.
  if ([...branch].some(char => char <= ' ' || char === '\x7f') || branch.startsWith('-') || (await folder.low(['check-ref-format', `refs/heads/${branch}`])).code !== 0) {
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
      objects,
      ['push', '--no-verify', '--receive-pack=git-receive-pack', '--', address, `${commit}:${target}`],
      'pushCarefully'
    )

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

/** Fetch `refs/heads/<branch>` of `remote` into `refs/remotes/<remote>/<branch>`; true when the remote has it. */
export async function ownerFetch(
  gitBin: string,
  cwd: string,
  remote: string,
  branch: string,
  place: GitPlace | null | undefined
): Promise<boolean> {
  const folder = await folderReader(gitBin, cwd, place)
  const address = await folder.address(remote, false)
  const { objects, format, shallow } = await folder.store()
  const listed = await folder.low(['for-each-ref', '--format=%(objectname)'])
  const haves = [...new Set(listed.stdout.split('\n').map(line => line.trim()))].filter(sha => HEX.test(sha))
  const scratch = scratchRepository(format, shallow, haves)
  let fetched: string | null = null

  try {
    const result = await ownerGit(
      gitBin,
      scratch,
      objects,
      [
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
      30_000
    )

    if (result.code === 0) {
      const ref = path.join(scratch, 'refs', 'heads', 'fetched')

      fetched = fs.existsSync(ref) ? fs.readFileSync(ref, 'utf8').trim() : null
    }
  } finally {
    fs.rmSync(scratch, { recursive: true, force: true })
  }

  if (!fetched || !HEX.test(fetched)) {
    return false
  }

  await folder.reread()

  return (await folder.low(['update-ref', `refs/remotes/${remote}/${branch}`, fetched])).code === 0
}
