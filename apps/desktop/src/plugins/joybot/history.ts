// The history of a Workspace's folder, through the add-on's doors under /folders/history/:
// what changed since the last save, save, undo all and bring it back, the list of saves.
// A door that refuses throws, with the add-on's own words as the Error's message.
import { call } from './brain/api'

/** The most saves the add-on lists at once. A list this long may have been cut. */
export const MOST_SAVES = 200

export type ChangeKind = 'changed' | 'new' | 'removed' | 'renamed'

/** One file changed since the last save. `was` is a renamed file's earlier path. */
export interface FolderChange {
  path: string
  kind: ChangeKind
  was?: string
}

/** One save: its line, who made it, when, and whether it is also on the folder's online copy. */
export interface FolderSave {
  id: string
  line: string
  by: string
  at: string
  shared: boolean
}

const post = <T>(door: string, body: Record<string, unknown>) => call<T>(`/folders/history/${door}`, { method: 'POST', body })

export const historyApi = {
  /** What changed since the last save. `history` is false when the folder has none yet; none is started. */
  changes(workspaceId: number): Promise<{ changes: FolderChange[]; history: boolean }> {
    return post('changes', { workspace_id: workspaceId })
  },

  /** The saves, newest first. */
  saves(workspaceId: number): Promise<{ history: boolean; online: boolean; saves: FolderSave[] }> {
    return post('saves', { workspace_id: workspaceId, most: MOST_SAVES })
  },

  /** Keep every change as one save, with its line. */
  async save(workspaceId: number, line: string): Promise<FolderSave> {
    return (await post<{ save: FolderSave }>('save', { workspace_id: workspaceId, line })).save
  },

  /** Go back to the last save. Resolves with what was kept, to bring back; null when nothing had changed. */
  async undoAll(workspaceId: number): Promise<null | string> {
    return (await post<{ kept: null | string }>('undo-all', { workspace_id: workspaceId })).kept
  },

  /** Bring back what one Undo all took away. */
  async bringBack(workspaceId: number, kept: string): Promise<void> {
    await post('bring-back', { workspace_id: workspaceId, kept })
  },

  /** Start keeping the folder's history, with a first save of what is there. */
  async start(workspaceId: number): Promise<void> {
    await post('start', { workspace_id: workspaceId })
  }
}

/** A path in plain words: the file's name, and the folder it is in ('' at the top). */
export function plainPath(path: string): { name: string; place: string } {
  const cut = path.lastIndexOf('/')

  return cut < 0 ? { name: path, place: '' } : { name: path.slice(cut + 1), place: path.slice(0, cut) }
}

/** How many of the saves are only on this computer, and whether there may be more than were listed. */
export function onlyHere(saves: readonly FolderSave[]): { count: number; more: boolean } {
  return { count: saves.filter(save => !save.shared).length, more: saves.length >= MOST_SAVES }
}

/** A time of today as "14:05", and an earlier day as "19 Nov". */
export function whenLabel(stamp: string, now: Date): string {
  const at = new Date(stamp)

  return at.toDateString() === now.toDateString()
    ? at.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    : at.toLocaleDateString([], { day: 'numeric', month: 'short' })
}
