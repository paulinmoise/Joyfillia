import fs from 'node:fs'
import path from 'node:path'

// JOYBOT: brief 275, slice 3, step 1 (the orchestrator's yes of 30 November 2026, on the Owner's four answers in the
// ledger). Which folder a conversation may work in is decided here, in main, whoever proposes it: a frame of the
// window's main socket that names one (socket-door.ts WORK_FOLDER_PARAMS) waits for this judge (socket-relay.ts).
//
// A folder passes when it is a Workspace's own folder, or one of its copies (`<folder>/.worktrees/session-<8 hex>`,
// session_copies.py), compared as the folder it is (its real path), never a subfolder; and when main's own refusal lets
// a conversation work there (fs-ipc.ts refuseWorkFolder: not inside, and not holding, Joyfillia's own folders or the
// places beside them), asked every time, whoever listed it. The Workspaces are read by main itself from the add-on's API
// (main.ts, with main's own credentials), never from a file the engine can write. The folder's identity is taken when it
// is judged and compared again at the end, so a folder swapped while it is judged is refused. When main cannot read the
// Workspaces, nothing passes and the person reads STILL_SETTING_UP (the Owner's sentence).

/** The Owner's words (ledger, 30 November 2026, answer 3). */
export const STILL_SETTING_UP = 'Joyfillia is still setting up. Try again in a moment.'

export type WorkFolderVerdict = 'no' | 'setting-up' | 'yes'

/** A copy's own folder, as session_copies.py names it (`COPIES` and `_NAME`). */
const COPIES = '.worktrees'
const COPY_NAME = /^session-[0-9a-f]{8}$/

/** How long one read of the Workspaces serves: a folder's own checks are made fresh for every frame. */
const LIST_FOR_MS = 2000
const LONGEST = 4096

// eslint-disable-next-line no-control-regex
const CONTROL = /[\u0000-\u001f\u007f]/

/** A folder as main takes it: whole and absolute as typed, on one line, without `~`, `.` or `..` and nothing around it
 *  the engine would strip or expand (tui_gateway/session_workdir.py: `abspath(expanduser(raw))`). On Windows a drive's
 *  folder only: no share, device or long-path prefix (the beta is local only, ledger 27 November 2026). */
export function typedWorkFolder(typed: unknown, platform: NodeJS.Platform = process.platform): typed is string {
  if (typeof typed !== 'string' || typed.length === 0 || typed.length > LONGEST || CONTROL.test(typed) || typed.trim() !== typed) {
    return false
  }

  const absolute = platform === 'win32' ? /^[A-Za-z]:[\\/]/.test(typed) : typed.startsWith('/')
  const segments = typed.split(platform === 'win32' ? /[\\/]/ : '/')

  return absolute && !segments.some(segment => segment === '.' || segment === '..' || segment.startsWith('~'))
}

interface WorkFoldersDeps {
  /** The add-on's answer to `GET /api/plugins/joybot/summary` (`{reachable, workspaces: [{id, folder}]}`), read by main.
   *  Throws when it cannot be read. */
  readWorkspaces: () => Promise<unknown>
  /** Main's refusal of a folder a conversation would work in (fs-ipc.ts refuseWorkFolder): throws to refuse. */
  refuse: (folder: string) => Promise<void>
  platform?: NodeJS.Platform
  now?: () => number
}

/** The Workspaces' folders in the add-on's answer, or null when it is not an answer from a running add-on. */
function foldersIn(answer: unknown): null | string[] {
  if (!answer || typeof answer !== 'object' || (answer as { reachable?: unknown }).reachable !== true) {
    return null
  }

  const rows = (answer as { workspaces?: unknown }).workspaces

  if (!Array.isArray(rows)) {
    return null
  }

  return rows
    .map(row => (row && typeof row === 'object' ? (row as { folder?: unknown }).folder : null))
    .filter((folder): folder is string => typeof folder === 'string' && folder.length > 0)
}

const realOrNull = (target: string) => fs.promises.realpath(target).catch(() => null)
const statOrNull = (target: string) => fs.promises.stat(target, { bigint: true }).catch(() => null)

export function createWorkFolders({ readWorkspaces, refuse, platform = process.platform, now = Date.now }: WorkFoldersDeps) {
  const same = (a: string, b: string) => (platform === 'win32' ? a.toLowerCase() === b.toLowerCase() : a === b)
  let listed: { at: number; folders: Promise<null | string[]> } | null = null

  /** The Workspaces' folders, read at most once per LIST_FOR_MS; a read that fails is not kept. */
  function workspaceFolders(): Promise<null | string[]> {
    if (listed && now() - listed.at < LIST_FOR_MS) {
      return listed.folders
    }

    const folders = Promise.resolve()
      .then(readWorkspaces)
      .then(foldersIn, () => null)
      .then(found => {
        if (!found && listed?.folders === folders) {listed = null}

        return found
      })

    listed = { at: now(), folders }

    return folders
  }

  /** Whether `real` is a Workspace's own folder, or one of its copies, by real path. */
  async function isWorkspaceOrCopy(real: string, folders: string[]): Promise<boolean> {
    const parent = path.dirname(real)
    const copyOf = same(path.basename(parent), COPIES) && COPY_NAME.test(path.basename(real)) ? path.dirname(parent) : null

    for (const folder of folders) {
      const workspace = await realOrNull(folder)

      if (workspace && (same(real, workspace) || (copyOf !== null && same(copyOf, workspace)))) {
        return true
      }
    }

    return false
  }

  return {
    async judge(cwd: unknown): Promise<WorkFolderVerdict> {
      if (!typedWorkFolder(cwd, platform)) {
        return 'no'
      }

      const folders = await workspaceFolders()

      if (!folders) {
        return 'setting-up'
      }

      const before = await statOrNull(cwd)
      const real = before?.isDirectory() ? await realOrNull(cwd) : null

      if (!before || !real || !(await isWorkspaceOrCopy(real, folders))) {
        return 'no'
      }

      try {
        await refuse(cwd)
      } catch {
        return 'no'
      }

      // The folder sent is the one judged: the same identity at the start and at the end, by its name and its real path.
      const [after, atReal] = await Promise.all([statOrNull(cwd), statOrNull(real)])
      const one = (found: typeof after) => !!found && found.isDirectory() && found.dev === before.dev && found.ino === before.ino

      return one(after) && one(atReal) ? 'yes' : 'no'
    }
  }
}
