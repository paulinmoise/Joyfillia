// IPC surface for git-driven features: worktree management ("Start work"),
// the composer coding rail's repo status, the Codex-style review pane, and
// repo-first project discovery. Extracted from main.ts; the git/gh binary
// resolvers stay injected because main.ts also uses them for self-update and
// plugin installs.
import { ipcMain } from 'electron'

import { type GitGuard, type GitPlace, pinRepo, type RefusePlace } from './git-place'
import { scanGitRepos } from './git-repo-scan'
import {
  fileDiffVsHead,
  repoStatus,
  reviewCommit,
  reviewCommitContext,
  reviewCreatePr,
  reviewDiff,
  reviewList,
  reviewPrList,
  reviewPush,
  reviewRevert,
  reviewRevParse,
  reviewShipInfo,
  reviewStage,
  reviewUnstage
} from './git-review-ops'
import {
  addWorktree,
  listBaseBranches,
  listBranches,
  listWorktrees,
  removeWorktree,
  switchBranch
} from './git-worktree-ops'
import { resolveRequestedPathForIpc } from './hardening'

export interface GitIpcDeps {
  resolveGitBinary: () => string
  resolveGhBinary: () => string
  /** JOYBOT: the one refusal of Joyfillia's own and the Owner's places (fs-ipc.ts, refusePlace; brief 268). */
  refusePlace: RefusePlace
  /** JOYBOT: the bin, where a revert puts the files git does not know (shell.trashItem; brief 268). */
  trashItem: (target: string) => Promise<void>
}

export function registerGitIpc({ resolveGitBinary, resolveGhBinary, refusePlace, trashItem }: GitIpcDeps) {
  // JOYBOT: every call below that changes something asks first where it would change it (git-place.ts, brief 268):
  // the folder, the work tree git would use and the repository's own folder, through the one refusal. The window
  // names the folder, and a Workspace's own `.git` may name another; reading is not refused.
  const guard: GitGuard = { refuse: refusePlace, trash: trashItem }

  // JOYBOT: the checked place goes on to the op, which runs git there and only there (send-back 2 of brief 268).
  const checked = async (repoPath, purpose: string): Promise<GitPlace | null> =>
    pinRepo(resolveGitBinary(), resolveRequestedPathForIpc(repoPath, { purpose }), guard)

  // JOYBOT: the read doors refuse the same places, and answer what they answer for a folder they cannot read
  // (send-back 1 of brief 268, review 270 finding 2): a read door reached the data folder and wrote with `--output`.
  // The place comes first to `read`, then the window's arguments.
  const readOr =
    <T>(empty: T, purpose: string, read: (place: GitPlace | null, ...args) => Promise<T>) =>
    async (_event, repoPath, ...args) => {
      let place: GitPlace | null

      try {
        place = await checked(repoPath, purpose)
      } catch {
        return empty
      }

      return read(place, repoPath, ...args)
    }

  // Git-driven worktree management ("Start work" flow). Errors surface to the
  // renderer as rejected promises so it can toast a friendly message.
  ipcMain.handle(
    'hermes:git:worktreeList',
    readOr([], 'Worktree list', (place, repoPath) => listWorktrees(repoPath, resolveGitBinary(), place))
  )

  ipcMain.handle('hermes:git:worktreeAdd', async (_event, repoPath, options) =>
    addWorktree(repoPath, options || {}, resolveGitBinary(), guard)
  )

  ipcMain.handle('hermes:git:worktreeRemove', async (_event, repoPath, worktreePath, options) =>
    removeWorktree(repoPath, worktreePath, options || {}, resolveGitBinary(), guard)
  )

  ipcMain.handle('hermes:git:branchSwitch', async (_event, repoPath, branch) =>
    switchBranch(repoPath, branch, resolveGitBinary(), guard)
  )

  ipcMain.handle(
    'hermes:git:branchList',
    readOr([], 'Branch list', (place, repoPath) => listBranches(repoPath, resolveGitBinary(), place))
  )

  ipcMain.handle(
    'hermes:git:baseBranchList',
    readOr([], 'Base branch list', (place, repoPath) => listBaseBranches(repoPath, resolveGitBinary(), place))
  )

  // Compact repo status (branch, ahead/behind, change counts + files) for the
  // composer coding rail. Returns null on a non-repo / remote backend so the rail
  // hides cleanly rather than erroring.
  ipcMain.handle(
    'hermes:git:repoStatus',
    readOr(null, 'Repo status', (place, repoPath) => repoStatus(repoPath, resolveGitBinary(), place))
  )

  // Codex-style review pane: list changed files for a scope, fetch one file's
  // unified diff, and stage / unstage / revert. Reads return empty on failure;
  // mutations reject so the renderer can toast.
  ipcMain.handle(
    'hermes:git:review:list',
    readOr({ files: [], base: null }, 'Review list', (place, repoPath, scope, baseRef) =>
      reviewList(repoPath, scope, baseRef, resolveGitBinary(), place)
    )
  )
  ipcMain.handle(
    'hermes:git:review:diff',
    readOr('', 'Review diff', (place, repoPath, filePath, scope, baseRef, staged) =>
      reviewDiff(repoPath, filePath, scope, baseRef, staged, resolveGitBinary(), place)
    )
  )
  // Working-tree-vs-HEAD diff for one file (the preview's "show the diff" view).
  ipcMain.handle(
    'hermes:git:fileDiff',
    readOr('', 'File diff', (place, repoPath, filePath) =>
      fileDiffVsHead(repoPath, filePath, resolveGitBinary(), place)
    )
  )
  ipcMain.handle('hermes:git:review:stage', async (_event, repoPath, filePath) => {
    const place = await checked(repoPath, 'Review stage')

    return reviewStage(repoPath, filePath ?? null, resolveGitBinary(), place)
  })
  ipcMain.handle('hermes:git:review:unstage', async (_event, repoPath, filePath) => {
    const place = await checked(repoPath, 'Review unstage')

    return reviewUnstage(repoPath, filePath ?? null, resolveGitBinary(), place)
  })
  // JOYBOT: a revert bins the files git does not know, never `git clean` (brief 268).
  ipcMain.handle('hermes:git:review:revert', async (_event, repoPath, filePath) =>
    reviewRevert(repoPath, filePath ?? null, resolveGitBinary(), guard)
  )
  ipcMain.handle(
    'hermes:git:review:revParse',
    readOr(null, 'Review rev-parse', (place, repoPath, ref) => reviewRevParse(repoPath, ref, resolveGitBinary(), place))
  )
  ipcMain.handle('hermes:git:review:commit', async (_event, repoPath, message, push) => {
    const place = await checked(repoPath, 'Review commit')

    return reviewCommit(repoPath, message, Boolean(push), resolveGitBinary(), place)
  })
  ipcMain.handle(
    'hermes:git:review:commitContext',
    readOr({ diff: '', recent: '' }, 'Review commit context', (place, repoPath) =>
      reviewCommitContext(repoPath, resolveGitBinary(), place)
    )
  )
  ipcMain.handle('hermes:git:review:push', async (_event, repoPath) => {
    const place = await checked(repoPath, 'Review push')

    return reviewPush(repoPath, resolveGitBinary(), place)
  })
  // JOYBOT: gh runs git with the app's careful settings (git-review-ops.ts, runGh; brief 268), so it needs the app's git.
  ipcMain.handle(
    'hermes:git:review:shipInfo',
    readOr({ ghReady: false, pr: null }, 'Review ship info', (place, repoPath) =>
      reviewShipInfo(repoPath, resolveGhBinary(), resolveGitBinary(), place)
    )
  )
  ipcMain.handle(
    'hermes:git:review:prList',
    readOr({ ghReady: false, prs: [] }, 'Review PR list', (place, repoPath, branches, numbers) =>
      reviewPrList(repoPath, resolveGhBinary(), branches, numbers, resolveGitBinary(), place)
    )
  )
  ipcMain.handle('hermes:git:review:createPr', async (_event, repoPath) => {
    const place = await checked(repoPath, 'Review create PR')

    return reviewCreatePr(repoPath, resolveGitBinary(), resolveGhBinary(), place)
  })

  // Repo-first project discovery: scan bounded roots for git repos (pure fs walk,
  // no native addon). Never throws to the renderer — failures yield an empty list.
  ipcMain.handle('hermes:git:scanRepos', async (_event, roots, options) => {
    try {
      return await scanGitRepos(roots || [], options || {})
    } catch {
      return []
    }
  })
}
