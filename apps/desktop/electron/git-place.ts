// JOYBOT: where the app's git may change files, asked once and then fixed on git's command line (brief 268, from
// review 267). A Workspace's folder is written by an Agent at Windows' Low level, `.git` included. Its own settings
// could send the app's git, which runs at the Owner's level, to another folder: `core.worktree` names any folder as
// the work tree (a revert there removed its files; a branch switch wrote the Agent's `evil.bat` into it), and a `.git`
// that is a file (`gitdir:`) or a link puts the index and history in another repository. So, for every bridge call
// that changes something:
// - the work tree is the folder that holds `.git`, found by walking up the folder's real path, as git itself does;
//   git must agree (`--show-toplevel`), so a folder whose settings name another work tree is refused;
// - the repository's own folder (the one that holds the common `.git`) must hold that work tree, so a `.git` that
//   points at another repository is refused, and a linked worktree is allowed only inside its repository;
// - the folder, the work tree and the repository's folder each go through the one refusal of Joyfillia's own and the
//   Owner's places (refusePlace in fs-ipc.ts, `move`: also a folder that holds one);
// - the calls that write the work tree then pass `--git-dir` and `--work-tree`: the command line beats the folder's
//   files, so a change to them after the check changes nothing, and git clears both for a submodule's own git.

import path from 'node:path'

import type { PlaceHow } from './fs-ipc'
import { carefulGitArgsIn, envWithoutRepo } from './git-careful'
import { execFolderGit } from './no-console-git'
import { PLACE_BLOCKED } from './place-words'
import { pathTools } from './plugin-files-guards'
import { lstatOrNull, realpathOrNull } from './plugin-files-ops'

export type RefusePlace = (target: string, how: PlaceHow, options?: { onlyOwn?: boolean }) => Promise<void>

/** What the git doors are handed by main: the one refusal, and the bin. */
export interface GitGuard {
  refuse: RefusePlace
  /** Moves a path to the bin; rejects when the bin refuses it (shell.trashItem). */
  trash: (target: string) => Promise<void>
}

export interface GitPlace {
  /** The work tree, a real path: the folder that holds `.git`. */
  tree: string
  /** The repository's own git folder, a real path (a linked worktree's is inside the common one). */
  gitDir: string
  /** The folder that holds the common `.git`, a real path; it holds `tree`. */
  root: string
}

// The first folder at or above `real` that holds a `.git` of any kind, or null.
async function holderOfDotGit(real: string): Promise<null | string> {
  for (let current = real; ; current = path.dirname(current)) {
    if (await lstatOrNull(path.join(current, '.git'))) {
      return current
    }

    if (path.dirname(current) === current) {
      return null
    }
  }
}

/** The checked place of the repository `folder` belongs to, or null when no `.git` is at or above it. Throws the
 *  refusal for a protected place, a work tree other than the one that holds `.git`, or a `.git` that belongs to a
 *  repository elsewhere. */
export async function pinRepo(gitBin: string, folder: string, guard: GitGuard): Promise<GitPlace | null> {
  const blocked = (): never => {
    throw new Error(PLACE_BLOCKED)
  }

  await guard.refuse(folder, 'move')

  const real = (await realpathOrNull(folder)) ?? blocked()
  const tree = await holderOfDotGit(real)

  if (!tree) {
    return null
  }

  const asked = await execFolderGit(
    gitBin,
    await carefulGitArgsIn(gitBin, tree, [
      'rev-parse',
      '--path-format=absolute',
      '--show-toplevel',
      '--absolute-git-dir',
      '--git-common-dir'
    ]),
    { cwd: tree, env: envWithoutRepo(), timeoutMs: 30_000 }
  )

  if (asked.code !== 0) {
    throw new Error(asked.stderr || `git exited ${asked.code}`)
  }

  const [top, gitDirRaw, commonRaw] = asked.stdout.split(/\r?\n/)
  const { inside } = pathTools(process.platform)

  const [topReal, gitDir, common] = await Promise.all(
    [top, gitDirRaw, commonRaw].map(p => (p ? realpathOrNull(p) : null))
  )

  if (!topReal || !gitDir || !common || path.resolve(topReal) !== path.resolve(tree)) {
    return blocked()
  }

  const root = path.basename(common).toLowerCase() === '.git' ? path.dirname(common) : common

  if (!inside(tree, root)) {
    return blocked()
  }

  await guard.refuse(tree, 'move')
  await guard.refuse(root, 'move')

  return { tree, gitDir, root }
}

/** `args` with the checked repository and work tree fixed in front of them. Two settings travel with them, because
 *  these calls write the work tree: git keeps refusing a name Windows would read as `.git` (`core.protectNTFS`, on by
 *  default; a folder's settings could switch it off), and a checkout does not go on into submodules on the folder's
 *  say (`submodule.recurse`). */
export const PIN_SETTINGS = ['core.protectNTFS=true', 'submodule.recurse=false']

export function pinned(place: GitPlace | null | undefined, args: string[]): string[] {
  return place
    ? [
        ...PIN_SETTINGS.flatMap(setting => ['-c', setting]),
        `--git-dir=${place.gitDir}`,
        `--work-tree=${place.tree}`,
        ...args
      ]
    : args
}

/** The same pin for a program that takes no git options (simple-git, gh): git's own variables, which beat the
 *  folder's files as the command line does, and which git clears for a submodule's own git. */
export function pinnedEnv(place: GitPlace): NodeJS.ProcessEnv {
  return { GIT_DIR: place.gitDir, GIT_WORK_TREE: place.tree }
}

/** For a caller inside main that has no window behind it (and the tests of the ops): the place is checked as the
 *  bridge checks it, without the refusal, which is the bridge's (git-ipc.ts). */
export const NO_WINDOW: GitGuard = {
  refuse: async () => {},
  trash: async () => {
    throw new Error(PLACE_BLOCKED)
  }
}
