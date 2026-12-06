import fs from 'node:fs'
import path from 'node:path'

import type { Place } from './approval-words'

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
//
// Review 292: the engine is handed the real path judged, never the typed one (an alias the Agent re-points later is
// then nothing to the engine), and a conversation's folder is judged again, against the identity recorded for it, each
// time something runs in it (`again`): a copy swapped for a junction after its conversation started is refused.
//
// Brief 275, slice 3, step 3 (the orchestrator's go of 30 November 2026): an Agent's own folder, which the add-on lists
// beside the Workspaces (`/summary` `agents`, agent_folders.py), passes too, exactly as itself (no copies, no subfolder),
// only while its listed path is its own real path, through the same refusal, identity and judging again.

/** The Owner's words (ledger, 30 November 2026, answer 3). */
export const STILL_SETTING_UP = 'Joyfillia is still setting up. Try again in a moment.'

/** The Owner's words (ledger, 30 November 2026, sixteen answers, 13): what a person reads when main does not let a
 *  conversation work in a folder (review 292, point 9). */
export const FOLDER_REFUSED = "A conversation can only work in a Workspace's own folder. Start it from a Workspace, or choose another folder for that Workspace."

/** The Owner's words (ledger, 30 November 2026, sixteen answers, 12): what a person reads when a listed Workspace's own
 *  folder is turned down by main's refusal because it holds Joyfillia's own files (the home folder, made a Workspace
 *  before the add-on refused it; re-review 293, N8). The add-on's sentence too (plugin_api.py HOLDS_OWN). */
export const WORKSPACE_HOLDS_OWN = "A Workspace cannot be a folder that holds Joyfillia's own files. Choose another folder."

/** The Owner's words (sixteen answers, 14; review 295, point 4): what a person reads when main turns down an Agent's
 *  own folder, listed by the add-on but gone, swapped or refused. Never FOLDER_REFUSED, which speaks of Workspaces. */
export const AGENT_FOLDER_MISSING = 'Joyfillia could not make a folder for this Agent. Check that your home folder has room, then try again.'

/** The Owner's words (sixteen answers, 16; step 3, slice 4): what a person reads when a new conversation names no folder (the
 *  quick entry, a new chat with no Workspace chosen). AGENT_FOLDER_MISSING does not fit: no folder failed to be made. */
export const NO_FOLDER = "A new conversation needs a folder to work in. Start it from a Workspace, or open an Agent's own conversation."

export type WorkFolderVerdict = 'no' | 'setting-up' | 'yes'

/** The folder main judged: its real path, which is what the engine is handed (review 292, finding 1), and its identity
 *  (volume and file id), which a conversation's later frames are compared against. */
export interface JudgedFolder {
  real: string
  dev: bigint
  ino: bigint
}

/** `because: 'workspace-holds-own'`: the folder is a listed Workspace's own, and main's refusal turned it down.
 *  `because: 'agent-folder'`: the folder is, by its path, an Agent's own as the add-on lists it, and is turned down. */
export type Judgement =
  | { verdict: 'no'; because?: 'agent-folder' | 'workspace-holds-own' }
  | { verdict: 'setting-up' }
  | { verdict: 'yes'; folder: JudgedFolder }

/** A copy's own folder, as session_copies.py names it (`COPIES` and `_NAME`). */
const COPIES = '.worktrees'
const COPY_NAME = /^session-[0-9a-f]{8}$/

/** How long one read of the Workspaces serves: a folder's own checks are made fresh for every frame. */
const LIST_FOR_MS = 2000

/** Review 297 (F1): after a make of an Agent's folder that failed, how long before the add-on is asked again. */
const REMAKE_WAIT_MS = 5000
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

/** Whether two real paths name the same folder: case-blind on Windows, where the disk is, exact elsewhere. */
export function samePlace(a: string, b: string, platform: NodeJS.Platform = process.platform): boolean {
  return platform === 'win32' ? a.toLowerCase() === b.toLowerCase() : a === b
}

interface WorkFoldersDeps {
  /** The add-on's answer to `GET /api/plugins/joybot/summary` (`{reachable, workspaces: [{id, folder}], agents: [{id,
   *  folder, place}]}`), read by main. With `makeFolder`, an Agent's id from that answer, the read asks the add-on to make
   *  that Agent's own folder first (`make_folder`; brief 275, step 4, part A).
   *  Throws when it cannot be read. */
  readWorkspaces: (makeFolder?: string) => Promise<unknown>
  /** Main's refusal of a folder a conversation would work in (fs-ipc.ts refuseWorkFolder): throws to refuse. An error
   *  with `holdsJoyfilliaOwnFiles: true` (fs-ipc.ts HOLDS_OWN_FILES) says the folder holds Joyfillia's own files. */
  refuse: (folder: string) => Promise<void>
  platform?: NodeJS.Platform
  now?: () => number
}

/** The folders the add-on lists for a conversation. Each Agent's own folder (`agents`, agent_folders.py) passes only as
 *  itself, never a copy (brief 275, slice 3, step 3). */
interface Listed {
  /** Each Workspace's folder and its name (brief 282, slice 6b: the Approval window's line names the Workspace). */
  workspaces: { folder: string; name: string }[]
  agents: string[]
  /** Where each Agent's own folder goes (`place`, agent_folders.place), also while it is gone or not ready: main finds
   *  the Agent of a conversation whose folder was deleted by it (brief 275, step 4, part A). */
  places: { id: string; place: string }[]
}

const folderOf = (row: unknown) => (row && typeof row === 'object' ? (row as { folder?: unknown }).folder : null)

const foldersOf = (rows: unknown[]) =>
  rows.map(folderOf).filter((folder): folder is string => typeof folder === 'string' && folder.length > 0)

/** An Agent's id as the engine names a profile (agent_folders.py `_ID`, and `default`): the only name main asks the
 *  add-on to make a folder for. */
const AGENT_ID = /^[a-z0-9][a-z0-9_-]{0,63}$/

const workspacesOf = (rows: unknown[]) =>
  rows.flatMap(row => {
    const folder = folderOf(row)
    const name = row && typeof row === 'object' ? (row as { name?: unknown }).name : null

    return typeof folder === 'string' && folder.length > 0 ? [{ folder, name: typeof name === 'string' ? name : '' }] : []
  })

const placesOf = (rows: unknown[]) =>
  rows.flatMap(row => {
    const { id, place } = row && typeof row === 'object' ? (row as { id?: unknown; place?: unknown }) : {}

    return typeof id === 'string' && AGENT_ID.test(id) && typeof place === 'string' && place.length > 0 ? [{ id, place }] : []
  })

/** The listed folders in the add-on's answer, or null when it is not an answer from a running add-on. An answer without
 *  `agents` (an add-on before version 158) lists no Agent's folder. */
function foldersIn(answer: unknown): Listed | null {
  if (!answer || typeof answer !== 'object' || (answer as { reachable?: unknown }).reachable !== true) {
    return null
  }

  const { workspaces, agents } = answer as { workspaces?: unknown; agents?: unknown }

  if (!Array.isArray(workspaces)) {
    return null
  }

  return {
    workspaces: workspacesOf(workspaces),
    agents: Array.isArray(agents) ? foldersOf(agents) : [],
    places: Array.isArray(agents) ? placesOf(agents) : []
  }
}

// The system's own resolution (Windows: the final path of the opened folder, long names, junctions and links followed).
const realOrNull = (target: string) =>
  new Promise<null | string>(resolve => fs.realpath.native(target, (error, real) => resolve(error ? null : real)))

const statOrNull = (target: string) => fs.promises.stat(target, { bigint: true }).catch(() => null)

export function createWorkFolders({ readWorkspaces, refuse, platform = process.platform, now = Date.now }: WorkFoldersDeps) {
  const same = (a: string, b: string) => samePlace(a, b, platform)
  let listed: { at: number; folders: Promise<Listed | null> } | null = null

  /** The listed folders, read at most once per LIST_FOR_MS unless `fresh`; a read that fails is not kept. With
   *  `makeFolder`, the add-on is asked to make that Agent's own folder first (`make_folder`), a fresh read. */
  function workspaceFolders(fresh = false, makeFolder?: string): Promise<Listed | null> {
    if (!fresh && makeFolder === undefined && listed && now() - listed.at < LIST_FOR_MS) {
      return listed.folders
    }

    const folders = Promise.resolve()
      .then(() => (makeFolder === undefined ? readWorkspaces() : readWorkspaces(makeFolder)))
      .then(foldersIn, () => null)
      .then(found => {
        if (!found && listed?.folders === folders) {listed = null}

        return found
      })

    listed = { at: now(), folders }

    return folders
  }

  /** Whether `real` is a Workspace's own folder or one of its copies (with that Workspace's name), or an Agent's own
   *  folder, by real path; null when it is none of them. An Agent's folder counts only when its listed path is its own
   *  real path: `Agents` turned into a junction after the add-on listed it leads nowhere (brief 275, slice 3, step 3). */
  async function whose(real: string, listed: Listed): Promise<null | { kind: 'agent' } | { kind: 'copy' | 'workspace'; name: string }> {
    const parent = path.dirname(real)
    const copyOf = same(path.basename(parent), COPIES) && COPY_NAME.test(path.basename(real)) ? path.dirname(parent) : null

    for (const { folder, name } of listed.workspaces) {
      const workspace = await realOrNull(folder)

      if (workspace && same(real, workspace)) {
        return { kind: 'workspace', name }
      }

      if (workspace && copyOf !== null && same(copyOf, workspace)) {
        return { kind: 'copy', name }
      }
    }

    for (const folder of listed.agents) {
      const own = await realOrNull(folder)

      if (own && same(real, own) && same(own, path.resolve(folder))) {
        return { kind: 'agent' }
      }
    }

    return null
  }

  const isWorkspaceOrCopy = async (real: string, listed: Listed) => (await whose(real, listed))?.kind ?? null

  /** The Agent whose own folder `folder` is, by its path, as the add-on lists it (its folder, or its place while the
   *  folder is gone), or null. */
  async function agentAt(folder: string): Promise<null | string> {
    const listed = await workspaceFolders()
    const at = (listedPath: string) => same(path.resolve(listedPath), path.resolve(folder))

    return listed?.places.find(row => at(row.place))?.id ?? (listed?.agents.some(at) ? '' : null)
  }

  /** Whether `folder`, by its path, is an Agent's own folder as the add-on lists it (gone or not). */
  async function listedForAnAgent(folder: string): Promise<boolean> {
    return (await agentAt(folder)) !== null
  }

  /** A refusal of an Agent's own folder carries the Agent folder's words (review 295, point 4). */
  async function saying(folder: unknown, refused: Judgement): Promise<Judgement> {
    return refused.verdict === 'no' && typedWorkFolder(folder, platform) && (await listedForAnAgent(folder))
      ? { verdict: 'no', because: 'agent-folder' }
      : refused
  }

  async function judge(cwd: unknown): Promise<Judgement> {
    return saying(cwd, await judgeFolder(cwd))
  }

  async function judgeFolder(cwd: unknown): Promise<Judgement> {
    if (!typedWorkFolder(cwd, platform)) {
      return { verdict: 'no' }
    }

    const folders = await workspaceFolders()

    if (!folders) {
      return { verdict: 'setting-up' }
    }

    const before = await statOrNull(cwd)
    const real = before?.isDirectory() ? await realOrNull(cwd) : null

    // A file id of 0 is no identity: a compare against it would always hold (review 292, finding 7).
    if (!before || !real || before.ino === 0n) {
      return { verdict: 'no' }
    }

    // A Workspace made a moment ago is not in a list read before it: on a miss, one fresh read (review 292, finding 6).
    let found = await isWorkspaceOrCopy(real, folders)

    if (!found) {
      const again = await workspaceFolders(true)

      if (!again) {
        return { verdict: 'setting-up' }
      }

      found = await isWorkspaceOrCopy(real, again)

      if (!found) {
        return { verdict: 'no' }
      }
    }

    try {
      await refuse(cwd)
    } catch (error) {
      // The add-on's words only when they are true: a listed Workspace that holds Joyfillia's own files (re-review 293, N8).
      const holdsOwn = (error as Record<string, unknown> | null)?.holdsJoyfilliaOwnFiles === true

      return found === 'workspace' && holdsOwn ? { verdict: 'no', because: 'workspace-holds-own' } : { verdict: 'no' }
    }

    // The folder handed on is the one judged: the same identity at the start and at the end, by its name and its real path.
    const [after, atReal] = await Promise.all([statOrNull(cwd), statOrNull(real)])
    const one = (found: typeof after) => !!found && found.isDirectory() && found.dev === before.dev && found.ino === before.ino

    return one(after) && one(atReal) ? { verdict: 'yes', folder: { real, dev: before.dev, ino: before.ino } } : { verdict: 'no' }
  }

  // Review 297 (F1): the make of an Agent's folder in flight, and when the last one failed, by Agent id.
  const remaking = new Map<string, Promise<Judgement>>()
  const remakeFailedAt = new Map<string, number>()

  return {
    judge,
    /** JOYBOT: brief 282, slice 6b. Where a conversation works, for the Approval window's line under the Agent's name:
     *  the Workspace whose folder `real` is, or holds as a copy, by its name; an Agent's own folder; or null. `real` is
     *  the folder main recorded and judged for the conversation (socket-relay.ts `keptFolder`), never the window's. */
    async placeOf(real: string): Promise<null | Place> {
      const folders = await workspaceFolders()
      const found = folders ? await whose(real, folders) : null

      return !found ? null : found.kind === 'agent' ? { own: true } : { workspace: found.name }
    },
    /** JOYBOT: brief 275, step 4, part A. An Agent's own folder that was deleted, made again: the add-on is asked to
     *  make it (`make_folder`, only for the Agent whose place `folder` is), then it is judged afresh, as a new chat's
     *  folder is. Called by main's relay when a conversation's recorded folder fails on the person's turn. Never for a
     *  Workspace's folder or any other: those are refused, with nothing asked. */
    async remade(folder: string): Promise<Judgement> {
      if (!typedWorkFolder(folder, platform)) {
        return { verdict: 'no' }
      }

      const agent = await agentAt(folder)

      if (!agent) {
        return saying(folder, { verdict: 'no' })
      }

      // Only a folder that is not there (review 297, F2): another folder at the place is not the one judged, and stays
      // refused, as a Workspace's does. A place that cannot be looked at is taken as there.
      const there = await fs.promises.lstat(folder).then(() => true, (error: NodeJS.ErrnoException) => error?.code !== 'ENOENT')
      const failed = remakeFailedAt.get(agent)

      if (there || (failed !== undefined && now() - failed < REMAKE_WAIT_MS)) {
        return { verdict: 'no', because: 'agent-folder' }
      }

      // One make at a time per Agent, and a wait after one that failed (review 297, F1).
      const running = remaking.get(agent)

      if (running) {
        return running
      }

      const run = workspaceFolders(true, agent)
        .then(() => judge(folder))
        .then(judged => {
          if (judged.verdict === 'yes') {remakeFailedAt.delete(agent)} else {remakeFailedAt.set(agent, now())}

          return judged
        })
        .finally(() => remaking.delete(agent))

      remaking.set(agent, run)

      return run
    },
    /** A conversation's folder, judged again when something runs in it (review 292, finding 1): it passes only when it is
     *  still a Workspace's own folder or copy, or an Agent's own folder, passes main's refusal, and is the very folder judged before. */
    async again(folder: JudgedFolder): Promise<Judgement> {
      const now = await judge(folder.real)

      if (now.verdict !== 'yes') {
        return now
      }

      return now.folder.dev === folder.dev && now.folder.ino === folder.ino && same(now.folder.real, folder.real)
        ? now
        : saying(folder.real, { verdict: 'no' })
    }
  }
}
