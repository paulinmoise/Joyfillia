// The history of a Workspace's folder, through the add-on's doors under /folders/history/:
// what changed since the last save, save, undo all and bring it back, the list of saves.
// A door that refuses throws, with the add-on's own words as the Error's message. Any other failure
// (the bridge gave up, the engine is not there) throws NoAnswer, which carries no raw text to show.
import { call, refusal } from './brain/api'

/** The most saves the add-on lists at once. A list this long may have been cut. */
export const MOST_SAVES = 200

export type ChangeKind = 'changed' | 'new' | 'removed' | 'renamed'

/** What the Agent that changed a file said of it: one sentence, and the Agent's name. */
export interface AgentSaid {
  sentence: string
  by: string
}

/** The line an Agent proposes for the next save, and the Agent's name. */
export interface ProposedLine {
  line: string
  by: string
}

/** One file changed since the last save. `was` is a renamed file's earlier path. `said` is an Agent's word, not git's:
 *  there only while the file is what it was when the Agent said it (`own_words.py`). */
export interface FolderChange {
  path: string
  kind: ChangeKind
  was?: string
  said?: AgentSaid
}

export interface FolderChanges {
  changes: FolderChange[]
  history: boolean
  proposed?: ProposedLine
  /** Folders with a history of their own, and changed files the history was told not to look at: no save takes them in. */
  ownHistory?: string[]
  notLookedAt?: string[]
}

/** One save: its line, who made it, when, and whether it is also on the folder's online copy. */
export interface FolderSave {
  id: string
  line: string
  by: string
  at: string
  shared: boolean
}

/**
 * The time a door that may take long is given: one that reaches the online copy, and Undo all, which keeps what it
 * takes away first. The add-on gives git 120 s, then up to 10 s to end it and 10 s more to wait for it
 * (`history._SLOW`, `history_online._ENDING`). The bridge's own 30 s would give up first and leave the Owner not
 * knowing whether his saves went, or his files; this outlasts the add-on, so its own "took too long" sentence is what
 * he sees.
 */
const LONG_WAIT_MS = 180_000

/** No answer came from a door: the bridge gave up or broke. Its message is never shown; the screen says it in its own words. */
export class NoAnswer extends Error {
  constructor(cause: unknown) {
    super('No answer came from the folder history.', { cause })
    this.name = 'NoAnswer'
  }
}

const post = async <T>(door: string, body: Record<string, unknown>, timeoutMs?: number): Promise<T> => {
  try {
    return await call<T>(`/folders/history/${door}`, timeoutMs ? { method: 'POST', body, timeoutMs } : { method: 'POST', body })
  } catch (error) {
    const said = refusal(error)

    throw said ? new Error(said) : new NoAnswer(error)
  }
}

/** Names as the add-on gives them, or undefined when there are none or it is any other shape. */
export const namesOf = (value: unknown): string[] | undefined =>
  Array.isArray(value) && value.length > 0 && value.every(one => typeof one === 'string') ? value : undefined

/** An Agent's words as `{ [key]: words, by }`, or null for any other shape: the change then shows as git gives it. */
function wordsOf<K extends string>(value: unknown, key: K): null | (Record<K, string> & { by: string }) {
  const given = value && typeof value === 'object' ? (value as Record<string, unknown>) : {}
  const words = given[key]

  return typeof words === 'string' && words && typeof given.by === 'string' && given.by
    ? ({ [key]: words, by: given.by } as Record<K, string> & { by: string })
    : null
}

export const historyApi = {
  /** What changed since the last save. `history` is false when the folder has none yet; none is started. */
  async changes(workspaceId: number): Promise<FolderChanges> {
    const answer = await post<{ changes: (Omit<FolderChange, 'said'> & { said?: unknown })[]; history: boolean; proposed?: unknown; own_history?: unknown; not_looked_at?: unknown }>('changes', {
      workspace_id: workspaceId
    })

    const proposed = wordsOf(answer.proposed, 'line')
    const ownHistory = namesOf(answer.own_history)
    const notLookedAt = namesOf(answer.not_looked_at)

    return {
      history: answer.history,
      changes: answer.changes.map(({ said, ...change }) => {
        const words = wordsOf(said, 'sentence')

        return words ? { ...change, said: words } : change
      }),
      ...(proposed ? { proposed } : {}),
      ...(ownHistory ? { ownHistory } : {}),
      ...(notLookedAt ? { notLookedAt } : {})
    }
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
    return (await post<{ kept: null | string }>('undo-all', { workspace_id: workspaceId }, LONG_WAIT_MS)).kept
  },

  /** Bring back what one Undo all took away. */
  async bringBack(workspaceId: number, kept: string): Promise<void> {
    await post('bring-back', { workspace_id: workspaceId, kept })
  },

  /** Start keeping the folder's history, with a first save of what is there. */
  async start(workspaceId: number): Promise<void> {
    await post('start', { workspace_id: workspaceId })
  },

  /** Whether the folder has an online copy: a remote its current branch follows. Nothing goes online. */
  onlineStatus(workspaceId: number): Promise<{ online: boolean }> {
    return post('online/status', { workspace_id: workspaceId })
  },

  /** Bring in what others shared. On a clash nothing is changed, and the clashing files come back. */
  getLatest(workspaceId: number): Promise<GotTheLatest> {
    return post('online/get-latest', { workspace_id: workspaceId }, LONG_WAIT_MS)
  },

  /** The site's own page for a new review request, from the folder's online copy; none when it has no known site. */
  reviewAddress(workspaceId: number): Promise<{ address: null | string }> {
    return post('online/review-address', { workspace_id: workspaceId })
  },

  /** Send the saves only on this computer to the online copy. Only the Owner's own press calls this. */
  share(workspaceId: number): Promise<{ shared: number }> {
    return post('online/share', { workspace_id: workspaceId }, LONG_WAIT_MS)
  }
}

/** One side of a clashing file. `text` is null unless `is` is 'text'. */
export interface ClashSide {
  is: 'not shown' | 'not text' | 'removed' | 'text' | 'too large'
  text: null | string
}

/** What Get the latest did: how many saves it brought in, whether it joined two lines of work with a save, and any clash. */
export interface GotTheLatest {
  brought_in: number
  saved: boolean
  clash: { path: string; here: ClashSide; online: ClashSide }[]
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
