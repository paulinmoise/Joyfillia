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

/** Whether a conversation was started in the home folder itself (brief 275, step 4, part B; JF-32): it can then only be
 *  read. Never a folder inside it or another folder, and never when either is not known. Main is the one that refuses;
 *  this only says what to draw. */
export function startedInHome(cwd: null | string | undefined, home: null | string | undefined): boolean {
  const at = cwd ? spelled(cwd) : ''

  return at.length > 0 && !!home && at === spelled(home)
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
    .filter(row => belongs(row, folder, known.standing) && !row.archived)
    .map(row => {
      const status = known.live[row.id] ?? (row.session_key ? known.live[row.session_key] : undefined) ?? ''

      // 'unread' is the app's own word for a turn that ended while the Owner looked elsewhere.
      return toSession(row, BUSY.has(status) ? 'working' : status === 'waiting' ? 'needs-owner' : status === 'unread' || row.unread ? 'ready' : 'idle')
    })
    .sort((a, b) => b.lastActive - a.lastActive)
}

/** Whether a conversation is one of the folder's Sessions, open or closed. */
function belongs(row: ConversationRow, folder: null | string | undefined, standing: ReadonlySet<string>): boolean {
  return inFolder(row.cwd, folder) && !row.hidden && !row.is_internal_child && !row.scheduler_owned && !standing.has(row.id)
}

function toSession(row: ConversationRow, state: SessionState): Session {
  return {
    id: row.id,
    title: (row.title ?? '').trim() || (row.preview ?? '').trim(),
    // The engine calls the first Agent's conversations by no name at all, or 'default'.
    agentId: (row.profile ?? '').trim() || 'default',
    state,
    lastActive: typeof row.last_active === 'number' && row.last_active > 0 ? row.last_active * 1000 : 0
  }
}

/**
 * The closed Sessions of the Workspace whose folder is `folder`, the last worked on first.
 * `archived` is the engine's list of the conversations it keeps closed.
 */
export function closedIn(folder: null | string | undefined, archived: readonly ConversationRow[], standing: ReadonlySet<string>): Session[] {
  return archived
    .filter(row => belongs(row, folder, standing))
    .map(row => toSession(row, 'idle'))
    .sort((a, b) => b.lastActive - a.lastActive)
}

/**
 * Sessions in the order the Owner gave them. One he has not placed yet (a new one) comes first,
 * newest work first, so a Session that was just started is never below the fold.
 */
export function inOwnersOrder(sessions: readonly Session[], order: readonly string[]): Session[] {
  const place = new Map(order.map((id, index) => [id, index]))

  return [
    ...sessions.filter(session => !place.has(session.id)),
    ...sessions.filter(session => place.has(session.id)).sort((a, b) => (place.get(a.id) ?? 0) - (place.get(b.id) ?? 0))
  ]
}

/** The ids with `id` moved to where `before` is, or to the end when `before` is null. */
export function moved(ids: readonly string[], id: string, before: null | string): string[] {
  if (id === before || !ids.includes(id)) {
    return [...ids]
  }

  const rest = ids.filter(other => other !== id)
  const at = before === null ? -1 : rest.indexOf(before)

  return at < 0 ? [...rest, id] : [...rest.slice(0, at), id, ...rest.slice(at)]
}

/** A copy the add-on made for a Session (`session_copies.py`): only it names one, in this form. */
const SESSION_COPY = /^session-[0-9a-f]{8}$/

/**
 * The name of the copy a Session works on, when its folder is a copy of the Workspace's folder made for
 * a Session (brief 040): `<folder>/.worktrees/session-<8 hex>`, or anywhere inside it. Null for any other
 * folder, a team worker's copy among them. Like the Workspace, it is read from the Session's folder.
 */
export function copyOf(cwd: null | string | undefined, folder: null | string | undefined): null | string {
  if (!cwd || !folder || !inFolder(cwd, folder)) {
    return null
  }

  // The name is read as written: the add-on writes it in small letters, and nothing else is one.
  const written = cwd.trim().replace(/\\/g, '/').replace(/\/+$/, '')
  const [place, name] = written.slice(spelled(folder).length + 1).split('/')

  return place?.toLowerCase() === '.worktrees' && name !== undefined && SESSION_COPY.test(name) ? name : null
}

/** The Workspace a folder belongs to: the one whose folder holds it most closely. */
export function workspaceOfFolder<W extends { folder?: null | string }>(cwd: null | string | undefined, workspaces: readonly W[]): undefined | W {
  return workspaces
    .filter(workspace => inFolder(cwd, workspace.folder))
    .sort((a, b) => spelled(b.folder ?? '').length - spelled(a.folder ?? '').length)[0]
}

/**
 * Where the Owner's waiting requests are, for the "!" on the rail: the Workspace whose folder holds each
 * request's Session, and the Agents whose every request was placed so. An Agent who is a Member of two
 * Workspaces marks only the one it asks in (brief 140). A request whose Session is not listed, or is in
 * no Workspace, is not placed: its Agent then marks each of its Workspaces, as before.
 */
export function waitingPlaces<W extends { folder?: null | string; id: number }>(
  requests: readonly { agentId: string; sessionId: string }[],
  rows: readonly ConversationRow[],
  workspaces: readonly W[]
): { agentIds: ReadonlySet<string>; workspaceIds: ReadonlySet<number> } {
  const workspaceIds = new Set<number>()
  const placed = new Set<string>()
  const unplaced = new Set<string>()

  for (const request of requests) {
    const row = request.sessionId ? rows.find(found => found.id === request.sessionId || found.session_key === request.sessionId) : undefined
    const workspace = row ? workspaceOfFolder(row.cwd, workspaces) : undefined

    if (workspace) {
      workspaceIds.add(workspace.id)
      placed.add(request.agentId)
    } else {
      unplaced.add(request.agentId)
    }
  }

  return { agentIds: new Set([...placed].filter(id => !unplaced.has(id))), workspaceIds }
}
