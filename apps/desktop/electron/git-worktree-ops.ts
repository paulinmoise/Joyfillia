// Git-driven worktree operations for the desktop "Start work" flow: spin up a
// fresh worktree the lightest way (`git worktree add -b`), list real worktrees,
// and remove them. Git is the source of truth; the renderer just drives these.

import fs from 'node:fs'
import path from 'node:path'

import { carefulGitArgsIn, refFromWindow } from './git-careful'
import { ownerFetch } from './git-owner-remote'
import { type GitGuard, type GitPlace, pinned, pinRepo } from './git-place'
import { resolveRequestedPathForIpc } from './hardening'
import { execFolderGit } from './no-console-git'
import { PLACE_BLOCKED } from './place-words'
import { pathTools } from './plugin-files-guards'
import { lstatOrNull, realpathOrNull } from './plugin-files-ops'

// JOYBOT: `place`, when the bridge checked one, is fixed on git's command line (git-place.ts; send-back 2 of brief 268).
async function runGit(gitBin, args, cwd, place?: GitPlace | null): Promise<string> {
  // JOYBOT: git starts no program the folder's history names, its filters included (git-careful.ts).
  return execFolderGit(gitBin, await carefulGitArgsIn(gitBin, cwd, args, pinned(place, [])), { cwd, timeoutMs: 30_000 }).then(
    result => {
      if (result.code !== 0) {
        const error = new Error(result.stderr || `git exited ${result.code}`) as Error & { stderr?: string }

        error.stderr = result.stderr
        throw error
      }

      return result.stdout
    }
  )
}

// Fetch `<remote>/<branch>` by explicit refspec; true when the remote has the
// branch. A tag-pinned narrow clone maps only the tag in remote.<remote>.fetch,
// so a by-name fetch writes FETCH_HEAD without creating the tracking ref
// (#125686). Same refspec as `hermes update`: the `+` matters on a depth-1
// clone, where the new tip need not descend from the old one.
// JOYBOT: a fetch talks to a remote: the remote settings, so no credential helper or transport setting of the
// folder's own runs (git-careful.ts, remoteGitSettingsIn; send-back 1 of brief 268). A folder that names one gets no
// fetch, as an offline one does.
// JOYBOT: one of the three call sites that keep the Owner's level: a fetch needs the Owner's sign-in (brief 277). It
// reads the folder at Low and fetches into a repository of the app's own, from an https or ssh address only, so nothing
// the folder has or gains after the check runs or picks the place (git-owner-remote.ts; slice 3, review 283 F1, F2).
async function fetchTrackingRef(gitBin, root, remote, branch, place?: GitPlace | null): Promise<boolean> {
  return ownerFetch(gitBin, root, remote, branch, place).catch(() => false)
}

// Parse `git worktree list --porcelain`. The first record is the main worktree.
function parseWorktrees(out) {
  const trees = []
  let cur = null

  for (const line of out.split('\n')) {
    if (line.startsWith('worktree ')) {
      if (cur) {
        trees.push(cur)
      }

      cur = { path: line.slice(9).trim(), branch: null, detached: false, bare: false, locked: false }
    } else if (!cur) {
      continue
    } else if (line.startsWith('branch ')) {
      cur.branch = line
        .slice(7)
        .trim()
        .replace(/^refs\/heads\//, '')
    } else if (line === 'detached') {
      cur.detached = true
    } else if (line === 'bare') {
      cur.bare = true
    } else if (line.startsWith('locked')) {
      cur.locked = true
    }
  }

  if (cur) {
    trees.push(cur)
  }

  return trees
}

async function listWorktrees(repoPath, gitBin, place?: GitPlace | null) {
  let resolved

  try {
    resolved = resolveRequestedPathForIpc(repoPath, { purpose: 'Worktree list' })
  } catch {
    return []
  }

  try {
    const out = await runGit(gitBin, ['worktree', 'list', '--porcelain'], resolved, place)

    return parseWorktrees(out).map((tree, index) => ({
      path: tree.path,
      branch: tree.branch,
      isMain: index === 0,
      detached: tree.detached,
      locked: tree.locked
    }))
  } catch {
    return []
  }
}

// A git-ref-safe branch name (spaces → "-", drop forbidden chars, trim edges),
// or "" when nothing usable remains. Mirrors the renderer's `gitRef`, so a bad
// value can't reach `git` no matter the caller (the GUI also enforces live).
function sanitizeBranch(name) {
  return String(name || '')
    .replace(/\s+/g, '-')
    .replace(/[^\w./-]/g, '')
    .replace(/-{2,}/g, '-')
    .replace(/\/{2,}/g, '/')
    .replace(/\.{2,}/g, '.')
    .replace(/^[-./]+|[-./]+$/g, '')
}

function slugify(name) {
  const slug = String(name || '')
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, 40)
    .replace(/-+$/g, '')

  // JOYBOT: never a name Windows reads as a device (`con`, `nul`, `com1`…): the worktree's folder is named after it
  // (send-back 1 of brief 268).
  return /^(con|prn|aux|nul|com[0-9]|lpt[0-9])$/.test(slug) ? `${slug}-work` : slug || 'work'
}

const TRUNK_BRANCHES = ['main', 'master']

async function gitLine(gitBin, args, cwd, place?: GitPlace | null) {
  try {
    return (await runGit(gitBin, args, cwd, place)).trim()
  } catch {
    return ''
  }
}

// True when the command exits 0. Use this function and not `gitLine` for a
// `--quiet` probe. A `--quiet` probe prints nothing when it finds the ref, and
// that output is the same as the output of a failure.
async function gitOk(gitBin, args, cwd, place?: GitPlace | null) {
  try {
    await runGit(gitBin, args, cwd, place)

    return true
  } catch {
    return false
  }
}

// The remote that a ref belongs to ("origin" for "origin/main"), or "" when the
// name is not a remote-tracking ref in this repo. This function asks git. It
// does not assume that the remote has the name "origin", because a repo can
// give its remotes any name.
async function remoteOfRef(gitBin, cwd, name, place?: GitPlace | null) {
  if (!name.includes('/')) {
    return ''
  }

  if (!(await gitOk(gitBin, ['show-ref', '--verify', '--quiet', `refs/remotes/${name}`], cwd, place))) {
    return ''
  }

  return name.slice(0, name.indexOf('/'))
}

async function defaultBranch(gitBin, cwd, place?: GitPlace | null) {
  const remote = (
    await gitLine(gitBin, ['symbolic-ref', '--quiet', '--short', 'refs/remotes/origin/HEAD'], cwd, place)
  ).replace(/^origin\//, '')

  if (remote) {
    return remote
  }

  const configured = await gitLine(gitBin, ['config', '--get', 'init.defaultBranch'], cwd, place)

  if (configured) {
    return configured
  }

  for (const branch of TRUNK_BRANCHES) {
    if (await gitLine(gitBin, ['show-ref', '--verify', `refs/heads/${branch}`], cwd, place)) {
      return branch
    }
  }

  return ''
}

// A brand-new project folder isn't a git repo — and a freshly-init'd one has no
// commit to branch from — so `git worktree add` would fail. Make the dir a repo
// with a root commit on the user's behalf so worktrees "just work". No-op for a
// repo that already has commits; never touches the user's files (the seed commit
// is `--allow-empty`), and never inits a dir that already lives inside a repo.
// JOYBOT: and only a folder that holds nothing at all, judged at the moment of the init (brief 268). Once a repository
// with an empty first commit, every file in it was "untracked", and a revert removed them all; from a driven window
// that was any folder of the Owner's in two calls. A hidden file or a lone `desktop.ini` counts as something.
async function initEmpty(gitBin, dir) {
  if ((await fs.promises.readdir(dir)).length > 0) {
    throw new Error(PLACE_BLOCKED)
  }

  await runGit(gitBin, ['init'], dir)
}

// JOYBOT: from the bridge (`guard`), the seed commit runs on the checked place (git-place.ts; send-back 2 of brief 268);
// the two probes before it are the asking itself, as pinRepo's own is.
async function ensureGitRepo(gitBin, dir, guard?: GitGuard) {
  let needsRoot = false

  try {
    const inside = (await runGit(gitBin, ['rev-parse', '--is-inside-work-tree'], dir)).trim()

    if (inside !== 'true') {
      await initEmpty(gitBin, dir)
      needsRoot = true
    } else {
      // Repo exists; a worktree still needs a HEAD to branch from.
      try {
        await runGit(gitBin, ['rev-parse', '--verify', 'HEAD'], dir)
      } catch {
        needsRoot = true
      }
    }
  } catch (error) {
    if (error instanceof Error && error.message === PLACE_BLOCKED) {
      throw error
    }

    await initEmpty(gitBin, dir)
    needsRoot = true
  }

  if (needsRoot) {
    const place = guard ? await pinRepo(gitBin, dir, guard) : undefined

    if (place === null) {
      throw new Error(PLACE_BLOCKED)
    }

    // Inline identity so the seed commit lands even with no global git config.
    await runGit(
      gitBin,
      [
        '-c',
        'user.email=hermes@localhost',
        '-c',
        'user.name=Hermes',
        'commit',
        '--allow-empty',
        '-m',
        'Initial commit'
      ],
      dir,
      place
    )
  }
}

// Resolve the repo's MAIN worktree root, so `.worktrees/` always nests under the
// primary checkout even when called from a linked worktree.
async function mainRoot(gitBin, cwd) {
  const list = await listWorktrees(cwd, gitBin)
  const main = list.find(tree => tree.isMain)

  return main ? main.path : cwd
}

// JOYBOT: the folder a new worktree is made in, under the repository's own checked folder (send-back 1 of brief 268,
// review 270 finding 1). A `.worktrees` that is a link or a junction sent the checkout of the branch's files into the
// Start-up folder or the data folder. From the bridge (`guard`): `.worktrees` is a real folder whose real path is the
// one inside the repository (or not there yet), the worktree's own folder does not exist at all (not even as a link
// that leads nowhere), and it is asked of the one refusal, by its real path, as every other place is.
async function worktreeDir(root, slug, guard?: GitGuard) {
  const dir = uniqueDir(path.join(root, '.worktrees', slug))

  if (!guard) {
    return dir
  }

  const parent = path.dirname(dir)
  const held = await lstatOrNull(parent)
  const real = held ? await realpathOrNull(parent) : parent

  if (
    (held && (held.isSymbolicLink() || !held.isDirectory())) ||
    !real ||
    path.resolve(real) !== path.resolve(parent) ||
    !pathTools(process.platform).inside(real, root) ||
    (await lstatOrNull(dir))
  ) {
    throw new Error(PLACE_BLOCKED)
  }

  await guard.refuse(dir, 'make')

  return dir
}

function uniqueDir(base) {
  let dir = base
  let n = 1

  while (fs.existsSync(dir)) {
    n += 1
    dir = `${base}-${n}`
  }

  return dir
}

// JOYBOT: the app's switch is quiet (review 278 of brief 268, third look). After a switch git prints the local changes
// with a diff of its own; `switch` takes no option that keeps that diff out of submodules, and with a submodule's own
// `ignore = none` read from the index or the last commit it went into the submodule and ran its hooks and filters.
// With `-q` git prints nothing and makes no such diff. Nobody reads what the switch printed.
const QUIET_SWITCH = ['switch', '-q']

// JOYBOT: `at` is the repository's own folder as checked (git-place.ts), fixed on every git call here (brief 268).
async function addExistingBranchWorktree(gitBin, root, name, guard?: GitGuard, at?: GitPlace | null) {
  const requested = sanitizeBranch(name)

  if (!requested) {
    throw new Error('Branch name is required.')
  }

  // "origin/feature" is a remote-tracking ref and not a branch that git can
  // check out. `git worktree add <dir> origin/feature` detaches HEAD. Make a
  // local branch with the same short name that tracks the remote ref. This is
  // what `git switch feature` does for a branch on exactly one remote.
  let remote = await remoteOfRef(gitBin, root, requested, at)
  let fetched = false

  if (
    !remote &&
    requested.includes('/') &&
    !(await gitOk(gitBin, ['show-ref', '--verify', '--quiet', `refs/heads/${requested}`], root, at))
  ) {
    // A tag-pinned narrow clone has no tracking ref for any branch, so the
    // ref-based reading above misreads "origin/feature" as a local branch. When
    // no such local branch exists and the remote carries the branch, fetching
    // it creates the ref; otherwise keep the local-branch reading and its error.
    const maybeRemote = requested.slice(0, requested.indexOf('/'))

    if (
      (await gitLine(gitBin, ['remote', 'get-url', maybeRemote], root, at)) &&
      (await fetchTrackingRef(gitBin, root, maybeRemote, requested.slice(maybeRemote.length + 1), at))
    ) {
      remote = maybeRemote
      fetched = true
    }
  }

  const branch = remote ? requested.slice(remote.length + 1) : requested

  if (!remote && branch === (await defaultBranch(gitBin, root, at))) {
    // JOYBOT: the switch rewrites the main checkout's files: there, as checked (git-place.ts, brief 268).
    await runGit(gitBin, QUIET_SWITCH.concat(branch), root, at)

    return { path: root, branch, repoRoot: root }
  }

  const dir = await worktreeDir(root, slugify(branch), guard)

  if (remote) {
    // Best effort freshness: after a failure (offline, branch gone from the
    // remote) the last known ref is still there to branch from.
    fetched = fetched || (await fetchTrackingRef(gitBin, root, remote, branch, at))

    if (!(await gitOk(gitBin, ['worktree', 'add', '--track', '-b', branch, dir, requested], root, at))) {
      // `--track` needs remote.<remote>.fetch to map the ref back to a remote
      // branch; a narrow clone maps only its tag. Branch untracked, then
      // register the branch and wire upstream, but only for a branch the fetch
      // just proved exists: a configured refspec whose source is gone makes
      // every later plain `git fetch` fail.
      await runGit(gitBin, ['worktree', 'add', '-b', branch, dir, requested], root, at)

      if (fetched) {
        await gitOk(gitBin, ['remote', 'set-branches', '--add', remote, branch], root, at)
        await gitOk(gitBin, ['branch', `--set-upstream-to=${requested}`, branch], root, at)
      }
    }

    return { path: dir, branch, repoRoot: root }
  }

  await runGit(gitBin, ['worktree', 'add', dir, branch], root, at)

  return { path: dir, branch, repoRoot: root }
}

// The checked place of the repository's own folder, which every call in it is fixed to: the place itself when the
// folder asked is the main checkout, else asked again of that folder, through the same refusal.
async function rootPlace(gitBin, place: GitPlace | null, guard?: GitGuard): Promise<GitPlace | null> {
  if (!place || !guard || place.tree === place.root) {
    return place
  }

  const at = await pinRepo(gitBin, place.root, guard)

  if (!at || at.tree !== place.root) {
    throw new Error(PLACE_BLOCKED)
  }

  return at
}

// JOYBOT: from the bridge, `guard` is the one refusal and the bin (git-place.ts, brief 268): the folder is asked
// before a repository is made in it, and the new worktree goes under the repository's own checked folder.
async function addWorktree(repoPath, options, gitBin, guard?: GitGuard) {
  const resolved = resolveRequestedPathForIpc(repoPath, { purpose: 'Worktree add' })

  if (guard) {
    await guard.refuse(resolved, 'move')
  }

  // A new project's folder may not be a git repo yet — init it (with a root
  // commit) so the worktree has something to branch from.
  await ensureGitRepo(gitBin, resolved, guard)
  const place = guard ? await pinRepo(gitBin, resolved, guard) : null

  if (guard && !place) {
    throw new Error(PLACE_BLOCKED)
  }

  const root = place ? place.root : await mainRoot(gitBin, resolved)
  const at = await rootPlace(gitBin, place, guard)
  const opts = options || {}

  if (opts.existingBranch) {
    return addExistingBranchWorktree(gitBin, root, opts.existingBranch, guard, at)
  }

  const slug = slugify(opts.name || `work-${Date.now().toString(36)}`)
  const branch = sanitizeBranch(opts.branch) || `hermes/${slug}`
  const dir = await worktreeDir(root, slug, guard)

  const args = ['worktree', 'add', '-b', branch, dir]

  if (opts.base) {
    // Remote-tracking branches may be stale or missing if the user hasn't
    // fetched recently. When the base is an `origin/…` ref, fetch just that
    // branch so `git worktree add -b new origin/main` works against the
    // latest remote commit. Local branches are used as-is.
    // JOYBOT: the window's base is a ref, never one of git's options (git-careful.ts, refFromWindow; send-back 1).
    const base = await refFromWindow(gitBin, opts.base)

    if (!base) {
      throw new Error('fatal: invalid reference')
    }

    if (base.startsWith('origin/')) {
      const remoteBranch = base.slice('origin/'.length)

      // `base` comes straight from IPC, and inside a refspec a glob such as
      // "origin/*" would fetch every branch: only fetch valid branch names.
      // The fetch is best effort; git uses the local ref or raises a clear
      // error below if it is entirely missing.
      if (await gitOk(gitBin, ['check-ref-format', '--branch', remoteBranch], root, at)) {
        await fetchTrackingRef(gitBin, root, 'origin', remoteBranch, at)
      }

      // When branching off a remote-tracking ref, git auto-sets up tracking
      // (e.g. `new-branch` → tracks `origin/main`). The user almost certainly
      // wants a standalone local branch — like `git checkout origin/main &&
      // git checkout -b new-branch` — not a branch silently wired to the
      // remote's upstream. `--no-track` prevents that.
      args.push('--no-track')
    }

    args.push(base)
  }

  try {
    await runGit(gitBin, args, root, at)
  } catch (err) {
    // Branch name may already exist — retry checking out the existing branch
    // into a fresh worktree dir instead of failing the whole flow.
    // JOYBOT: asked of git, not read from its words (brief 277, slice 3): git at Low on Windows has no locale of the
    // app's and may answer in the Owner's language.
    const taken = await runGit(gitBin, ['show-ref', '--verify', '--quiet', `refs/heads/${branch}`], root, at).then(
      () => true,
      () => false
    )

    if (taken) {
      await runGit(gitBin, ['worktree', 'add', dir, branch], root, at)
    } else {
      throw err
    }
  }

  return { path: dir, branch, repoRoot: root }
}

// JOYBOT: from the bridge, the worktree to remove and the repository are asked first (git-place.ts, brief 268).
async function removeWorktree(repoPath, worktreePath, options, gitBin, guard?: GitGuard) {
  const resolvedRepo = resolveRequestedPathForIpc(repoPath, { purpose: 'Worktree remove (repo)' })
  const resolvedTree = resolveRequestedPathForIpc(worktreePath, { purpose: 'Worktree remove (tree)' })

  if (guard) {
    await guard.refuse(resolvedTree, 'move')
  }

  const place = guard ? await pinRepo(gitBin, resolvedRepo, guard) : null

  // JOYBOT: the worktree removed lies inside the repository's own folder by its real path, and is not a link (git
  // would remove what it leads to; send-back 1 of brief 268).
  if (guard) {
    const held = await lstatOrNull(resolvedTree)
    const real = await realpathOrNull(resolvedTree)

    if (!place || !held || held.isSymbolicLink() || !real || !pathTools(process.platform).inside(real, place.root)) {
      throw new Error(PLACE_BLOCKED)
    }
  }

  const root = place ? place.root : await mainRoot(gitBin, resolvedRepo)
  const args = ['worktree', 'remove']

  if (options && options.force) {
    args.push('--force')
  }

  args.push(resolvedTree)
  await runGit(gitBin, args, root, await rootPlace(gitBin, place, guard))

  return { removed: resolvedTree }
}

// List the branches for the "convert a branch into a worktree" picker, most
// recently committed first. The local heads come first. Then come the
// remote-tracking refs that have no local branch yet. This is the same set that
// the base-branch picker offers, so "convert" can reach a teammate's branch
// that the user did not check out.
// Each branch carries a flag for a checkout in a worktree, and the path of that
// worktree. Empty on a non-repo or a remote backend, where the probe cannot
// run.
async function listBranches(repoPath, gitBin, place?: GitPlace | null) {
  let resolved

  try {
    resolved = resolveRequestedPathForIpc(repoPath, { purpose: 'Branch list' })
  } catch {
    return []
  }

  try {
    // Both children own cwd handles: a failed probe must still wait for its
    // sibling before the caller may remove or switch the repository directory.
    const probes = await Promise.allSettled([
      runGit(
        gitBin,
        ['for-each-ref', '--format=%(refname:short)', '--sort=-committerdate', 'refs/heads'],
        resolved,
        place
      ),
      runGit(
        gitBin,
        ['for-each-ref', '--format=%(refname:short)', '--sort=-committerdate', 'refs/remotes'],
        resolved,
        place
      )
    ])

    const [local, remote] = probes

    if (local.status === 'rejected' || remote.status === 'rejected') {
      return []
    }

    const [localOut, remoteOut] = [local.value, remote.value]

    const trees = await listWorktrees(resolved, gitBin, place)
    const pathByBranch = new Map(trees.filter(tree => tree.branch).map(tree => [tree.branch, tree.path]))
    const trunk = await defaultBranch(gitBin, resolved, place)

    const names = (out: string) =>
      out
        .split('\n')
        .map(line => line.trim())
        .filter(Boolean)

    const locals = names(localOut)
    const localSet = new Set(locals)

    const remotes = names(remoteOut).filter(name => {
      // "origin/HEAD" is a symbolic alias for the default branch of the remote.
      // It is not a branch, and it shows in the list as a duplicate.
      if (name.endsWith('/HEAD')) {
        return false
      }

      // The user reaches a remote branch that they track locally through its
      // local head. To list both is noise, and a checkout of the
      // remote-tracking ref detaches HEAD.
      return !localSet.has(name.slice(name.indexOf('/') + 1))
    })

    return [
      ...locals.map(name => ({
        name,
        checkedOut: pathByBranch.has(name),
        isDefault: Boolean(trunk && name === trunk),
        isRemote: false,
        worktreePath: pathByBranch.get(name) || null
      })),
      ...remotes.map(name => ({
        // A remote branch has no local checkout, and it cannot be the local
        // trunk. It is therefore never checked out and never the default.
        name,
        checkedOut: false,
        isDefault: false,
        isRemote: true,
        worktreePath: null
      }))
    ]
  } catch {
    return []
  }
}

// JOYBOT: from the bridge, the switch writes only the checked work tree (git-place.ts, brief 268).
async function switchBranch(repoPath, branch, gitBin, guard?: GitGuard) {
  const resolved = resolveRequestedPathForIpc(repoPath, { purpose: 'Branch switch' })
  const place = guard ? await pinRepo(gitBin, resolved, guard) : undefined

  if (place === null) {
    return { branch: null }
  }

  // Sidebar lanes exist for plain folders too (non-repo explicit projects),
  // and their lane label is the folder basename — not a branch. `git switch`
  // there is meaningless, and sanitizing that label would throw a misleading
  // "Branch name is required." — so short-circuit for non-repo roots and let
  // callers (e.g. "+" new session on the project lane) proceed with a plain
  // session instead of aborting.
  let inside = 'false'

  try {
    inside = (await runGit(gitBin, ['rev-parse', '--is-inside-work-tree'], resolved, place)).trim()
  } catch {
    // Not a git repo (or git unavailable): fall through to the short-circuit.
  }

  if (inside !== 'true') {
    return { branch: null }
  }

  const target = sanitizeBranch(branch)

  if (!target) {
    throw new Error('Branch name is required.')
  }

  await runGit(gitBin, QUIET_SWITCH.concat(target), resolved, place)

  return { branch: target }
}

// Branches the new worktree can be based on: local heads + remote-tracking
// refs. Listed most-recently-committed first; the remote's default branch
// (origin/HEAD) is flagged so the UI can preselect it. Empty on a non-repo /
// remote backend where the probe can't run.
async function listBaseBranches(repoPath, gitBin, place?: GitPlace | null) {
  let resolved

  try {
    resolved = resolveRequestedPathForIpc(repoPath, { purpose: 'Base branch list' })
  } catch {
    return []
  }

  try {
    const out = await runGit(
      gitBin,
      [
        'for-each-ref',
        '--format=%(refname:short)\t%(committerdate:iso)',
        '--sort=-committerdate',
        'refs/heads',
        'refs/remotes'
      ],
      resolved,
      place
    )

    const remoteDefault = await gitLine(
      gitBin,
      ['symbolic-ref', '--quiet', '--short', 'refs/remotes/origin/HEAD'],
      resolved,
      place
    )

    const localDefault = await defaultBranch(gitBin, resolved, place)

    return out
      .split('\n')
      .map(line => line.trim())
      .filter(Boolean)
      .map(line => {
        const [name] = line.split('\t')

        return {
          name,
          isRemote: name.startsWith('origin/'),
          // origin/HEAD when a remote exists; otherwise the local default
          // (main/master/init.defaultBranch) so a no-remote repo still flags
          // its trunk.
          isDefault: Boolean(
            (remoteDefault && name === remoteDefault) || (!remoteDefault && localDefault && name === localDefault)
          )
        }
      })
  } catch {
    return []
  }
}

export {
  addWorktree,
  ensureGitRepo,
  listBaseBranches,
  listBranches,
  listWorktrees,
  parseWorktrees,
  removeWorktree,
  sanitizeBranch,
  switchBranch
}
