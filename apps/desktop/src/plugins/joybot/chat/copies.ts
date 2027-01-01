// Calls for a Session on its own copy of the Workspace's folder (brief 040): the `/sessions/copies` doors in
// joybot-engine/addon/joybot/dashboard/plugin_api.py. The copy, its merge and its clash are a team worker's
// (`history_copies.py`); only a copy the add-on made for a Session is reached here.
import { call } from '../brain/api'
import type { ClashFile } from '../team/api'

export interface SessionCopy {
  name: string
  path: string
  /** True when the folder had no history and was given one first: said once. */
  historyStarted: boolean
}

/** The copy a Session is held to, with its Workspace. */
export interface BoundCopy {
  name: string
  path: string
  workspaceId: number
}

/** What "Merge into the folder" did. A clash changed nothing in the folder. */
export interface CopyMerged {
  merged: boolean
  removed: boolean
  clash: ClashFile[]
  /** Why a merged copy was kept, in the add-on's own sentence. */
  note?: string
}

const post = <T>(door: string, body: Record<string, unknown>) => call<T>(`/sessions/copies/${door}`, { method: 'POST', body })

export const copiesApi = {
  /** A copy of the Workspace's folder for a new Session, made for the folder the Session was started in. */
  async make(folder: string): Promise<SessionCopy> {
    const { copy } = await post<{ copy: { name: string; path: string; history_started?: boolean } }>('make', { folder })

    return { name: copy.name, path: copy.path, historyStarted: copy.history_started === true }
  },

  /**
   * The copy one of these Sessions (its stored id, its key) is held to, as the add-on binds it, or null. The
   * strip follows this and not the Session's folder, which moves with the Agent's `cd` (review 077, finding 4).
   */
  async bound(sessionIds: string[]): Promise<BoundCopy | null> {
    const { copy } = await post<{ copy: null | { name: string; path: string; workspace_id: number } }>('bound', {
      session_ids: sessionIds
    })

    return copy ? { name: copy.name, path: copy.path, workspaceId: copy.workspace_id } : null
  },

  /** Back to "In the folder" before the first message: the copy goes only when nothing in it can be lost. */
  dropUnused(copyPath: string): Promise<{ dropped: boolean }> {
    return post<{ dropped: boolean }>('drop-unused', { copy: copyPath })
  },

  merge(workspaceId: number, name: string, line: string): Promise<CopyMerged> {
    return post<CopyMerged>('merge', { workspace_id: workspaceId, name, line })
  },

  keepFolders(workspaceId: number, name: string, paths: string[]): Promise<{ kept: string[] }> {
    return post<{ kept: string[] }>('keep-folders', { workspace_id: workspaceId, name, paths })
  },

  /** Only after the Owner's own "Yes, throw it away". */
  throwAway(workspaceId: number, name: string): Promise<{ thrown_away: string }> {
    return post<{ thrown_away: string }>('throw-away', { workspace_id: workspaceId, name, yes: true })
  },

  /** What the copy holds: saves not yet merged, whether it has unsaved changes, and `more`, whether it has anything its
   *  saves leave out (files the history leaves out, a folder with a history of its own). Null when not listed. */
  async state(workspaceId: number, name: string): Promise<null | { more: boolean; unmerged: number; unsaved: boolean | null }> {
    const { copies } = await call<{
      copies: { left_out?: boolean | null; name: string; own_history?: null | string[]; unmerged: number; unsaved: boolean | null }[]
    }>('/folders/history/copies/list', { method: 'POST', body: { workspace_id: workspaceId } })

    const found = copies.find(one => one.name === name)

    return found ? { more: found.left_out === true || Boolean(found.own_history?.length), unmerged: found.unmerged, unsaved: found.unsaved } : null
  }
}
