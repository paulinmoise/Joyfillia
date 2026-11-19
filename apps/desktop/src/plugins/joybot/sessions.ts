// A Workspace's Sessions, worked out from the conversations the engine's app holds.
// A Session is a conversation with one Agent, started in the Workspace's folder. Nothing more is
// stored for it: the folder says which Workspace it belongs to. Pure functions only.

/** What a row of the app's list of conversations tells us. Times are in seconds. */
export interface ConversationRow {
  id: string
  /** The folder the conversation works in. */
  cwd?: null | string
  /** The engine's name for the Agent it is with. */
  profile?: null | string
  title?: null | string
  preview?: null | string
  archived?: boolean | null
  hidden?: boolean | null | number
  unread?: boolean | null | number
  last_active?: null | number
  /** The engine's other name for the conversation, the one its list of running work uses. */
  session_key?: null | string
  is_internal_child?: boolean | null
  scheduler_owned?: boolean | null
}

/** `ready`: the Agent has finished and the Owner has not looked yet. `idle`: nothing new. */
export type SessionState = 'idle' | 'needs-owner' | 'ready' | 'working'

export interface Session {
  id: string
  /** '' when the conversation has no name yet. */
  title: string
  agentId: string
  state: SessionState
  /** Milliseconds, 0 when not known. */
  lastActive: number
}

const BUSY = new Set(['working', 'starting', 'streaming', 'resuming'])

/** One spelling for a folder, to compare with: forward slashes, no slash at the end, small letters
 *  (Windows does not tell `D:\Work` from `d:\work`, and a wrong match here only lists a Session
 *  under a second Workspace, while a missed one hides it). */
function spelled(folder: string): string {
  return folder.trim().replace(/\\/g, '/').replace(/\/+$/, '').toLowerCase()
}

/** Whether `cwd` is the folder or anywhere inside it. */
export function inFolder(cwd: null | string | undefined, folder: null | string | undefined): boolean {
  if (!cwd || !folder) {
    return false
  }

  const inner = spelled(cwd)
  const outer = spelled(folder)

  return outer !== '' && (inner === outer || inner.startsWith(`${outer}/`))
}

/**
 * The Sessions of the Workspace whose folder is `folder`, newest work first.
 * `standing` holds the conversations that are an Agent's standing one: those are reached from the
 * staff, not listed as Sessions. `live` is the engine's word on running work, by conversation.
 */
export function sessionsIn(
  folder: null | string | undefined,
  rows: readonly ConversationRow[],
  known: { live: Readonly<Record<string, string>>; standing: ReadonlySet<string> }
): Session[] {
  return rows
    .filter(
      row =>
        inFolder(row.cwd, folder) &&
        !row.archived &&
        !row.hidden &&
        !row.is_internal_child &&
        !row.scheduler_owned &&
        !known.standing.has(row.id)
    )
    .map(row => {
      const status = known.live[row.id] ?? (row.session_key ? known.live[row.session_key] : undefined) ?? ''

      const state: SessionState = BUSY.has(status) ? 'working' : status === 'waiting' ? 'needs-owner' : row.unread ? 'ready' : 'idle'

      return {
        id: row.id,
        title: (row.title ?? '').trim() || (row.preview ?? '').trim(),
        // The engine calls the first Agent's conversations by no name at all, or 'default'.
        agentId: (row.profile ?? '').trim() || 'default',
        state,
        lastActive: typeof row.last_active === 'number' && row.last_active > 0 ? row.last_active * 1000 : 0
      }
    })
    .sort((a, b) => b.lastActive - a.lastActive)
}

/** The Workspace a folder belongs to: the one whose folder holds it most closely. */
export function workspaceOfFolder<W extends { folder?: null | string }>(cwd: null | string | undefined, workspaces: readonly W[]): undefined | W {
  return workspaces
    .filter(workspace => inFolder(cwd, workspace.folder))
    .sort((a, b) => spelled(b.folder ?? '').length - spelled(a.folder ?? '').length)[0]
}
