// The history of a Workspace's folder, through the add-on's doors under /folders/history/:
// what changed since the last save, save, undo all and bring it back, the list of saves.
// A door that refuses throws, with the add-on's own words as the Error's message. Any other failure
// (the bridge gave up, the engine is not there) throws NoAnswer, which carries no raw text to show.
import { call, LONG_WAIT_MS, refusal } from './brain/api'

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
  /** Folders with a history of their own, a file where the saves have such a folder, and changed files the history was told
   *  not to look at: no save takes them in. */
  ownHistory?: string[]
  inItsPlace?: string[]
  notLookedAt?: string[]
}

/** One save: its line, who made it, when, and whether it is also on the folder's online copy. */
export interface FolderSave {
  id: string
  line: string
  by: string
  at: string
  shared: boolean
  /** Whether it can be brought back: the add-on's rule (`history.saves`), not offered when it is not said. */
  back?: boolean
}

/** What one Undo all took away, and nobody brought back or let go yet. `again`: how many of its files were saved again since. */
export interface UndoneFiles {
  kept: string
  at: string
  files: number
  again: number
}

/** `seen` is the last save this was true for: a yes is given with it, and refused when a newer save was made since. */
export interface UndoneList {
  undone: UndoneFiles[]
  seen: string
}

/**
 * What bringing back an older save would do. `own`: folders with a history of their own, which stay as they are.
 * `letIn`: files left out today that the older save's rules would let in again, a few by name and how many; absent for none.
 */
export interface LookBack {
  files: number
  letIn?: { names: string[]; count: number }
  own: string[]
  seen: string
}

/** One thing said before a Share (`share_look.Row`): a file, a file's name, a save's line, the branch, or files only counted. */
export interface SaidRow {
  what: 'branch' | 'file' | 'files' | 'line' | 'name'
  kind: string
  /** The add-on's own sentence for this kind. */
  sentence: string
  /** The file, already drawn for the screen; '' when its name may hold a key. `folder` then says where, if that can be said. */
  path: string
  folder: string
  inside: string
  line: number
  places: number
  /** The oldest save that puts it there; its `line` is '' when that may hold a key. */
  save: null | { line: string; at: string }
  later: number
  gone: boolean
  /** With `gone`: the file itself is still there; what was found was taken out of it. */
  still: boolean
  files: number
}

/** Why a Share sent nothing: what may hold a key, and what was not looked at. `id` goes back with the person's yes. */
export interface ShareAsk {
  id: string
  saves: number
  found: SaidRow[]
  unseen: SaidRow[]
  /** Everything else was read to its end. */
  rest: boolean
}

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

const isCount = (value: unknown): value is number => typeof value === 'number' && Number.isInteger(value) && value >= 0

/** The files an older save would let in, undefined when the add-on says none, null when its words cannot be read: that is
 *  no "none", for the person would say yes without being told. */
function letInOf(given: unknown, count: unknown): LookBack['letIn'] | null {
  if (given === undefined && count === undefined) {
    return undefined
  }

  const names = namesOf(given)

  return names && isCount(count) && count >= names.length ? { names, count } : null
}

function undoneOf(value: unknown): null | UndoneFiles {
  const { again, at, files, kept } = (value && typeof value === 'object' ? value : {}) as Record<string, unknown>

  return typeof kept === 'string' && kept && typeof at === 'string' && isCount(files) && isCount(again) ? { kept, at, files, again } : null
}

const ROW_KINDS: readonly unknown[] = ['branch', 'file', 'files', 'line', 'name'] satisfies SaidRow['what'][]

function saidRow(value: unknown): value is SaidRow {
  const row = (value && typeof value === 'object' ? value : {}) as Record<string, unknown>
  const save = row.save as null | Record<string, unknown> | undefined

  return (
    ROW_KINDS.includes(row.what) &&
    typeof row.sentence === 'string' &&
    row.sentence !== '' &&
    ['kind', 'path', 'folder', 'inside'].every(key => typeof row[key] === 'string') &&
    ['line', 'places', 'later', 'files'].every(key => isCount(row[key])) &&
    typeof row.gone === 'boolean' &&
    typeof row.still === 'boolean' &&
    (save === null || (typeof save === 'object' && typeof save.line === 'string' && typeof save.at === 'string'))
  )
}

/** The question of a Share, whole. One that cannot be read whole is no answer: a row left out would be a key not said. */
function askOf(value: unknown): ShareAsk {
  const { found, id, rest, saves, unseen } = (value && typeof value === 'object' ? value : {}) as Record<string, unknown>

  if (
    typeof id !== 'string' || !id || !isCount(saves) || typeof rest !== 'boolean' ||
    !Array.isArray(found) || !Array.isArray(unseen) || !found.every(saidRow) || !unseen.every(saidRow)
  ) {
    throw new NoAnswer('The question was not of the shape known.')
  }

  return { id, saves, found, unseen, rest }
}

export const historyApi = {
  /** What changed since the last save. `history` is false when the folder has none yet; none is started. */
  async changes(workspaceId: number): Promise<FolderChanges> {
    const answer = await post<{ changes: (Omit<FolderChange, 'said'> & { said?: unknown })[]; history: boolean; proposed?: unknown; own_history?: unknown; in_its_place?: unknown; not_looked_at?: unknown }>('changes', {
      workspace_id: workspaceId
    })

    const proposed = wordsOf(answer.proposed, 'line')
    const ownHistory = namesOf(answer.own_history)
    const inItsPlace = namesOf(answer.in_its_place)
    const notLookedAt = namesOf(answer.not_looked_at)

    return {
      history: answer.history,
      changes: answer.changes.map(({ said, ...change }) => {
        const words = wordsOf(said, 'sentence')

        return words ? { ...change, said: words } : change
      }),
      ...(proposed ? { proposed } : {}),
      ...(ownHistory ? { ownHistory } : {}),
      ...(inItsPlace ? { inItsPlace } : {}),
      ...(notLookedAt ? { notLookedAt } : {})
    }
  },

  /** The saves, newest first. `older`: there are more, which are kept and not listed. */
  saves(workspaceId: number): Promise<{ history: boolean; older?: boolean; online: boolean; saves: FolderSave[] }> {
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

  /** What each Undo all took away, newest first. What is not of the shape known is left out. */
  async undone(workspaceId: number): Promise<UndoneList> {
    const answer = await post<Partial<Record<keyof UndoneList, unknown>>>('undone', { workspace_id: workspaceId })
    const rows = Array.isArray(answer.undone) ? answer.undone : []

    return { seen: typeof answer.seen === 'string' ? answer.seen : '', undone: rows.map(undoneOf).filter(one => one !== null) }
  },

  /** Bring back the files one Undo all took away. `seen`: of the list the person's yes was given to. */
  async bringBack(workspaceId: number, kept: string, seen?: string): Promise<void> {
    await post('bring-back', { workspace_id: workspaceId, kept, seen }, seen === undefined ? undefined : LONG_WAIT_MS)
  },

  /** Stop keeping what one Undo all took away, on the person's own yes. It cannot be brought back after this. */
  async letGo(workspaceId: number, kept: string): Promise<void> {
    await post('let-go', { workspace_id: workspaceId, kept, yes: true })
  },

  /** What bringing back an older save would do, for the question. Nothing is changed. */
  async lookBack(workspaceId: number, save: string): Promise<LookBack> {
    const answer = await post<Record<string, unknown>>('look-back', { workspace_id: workspaceId, save }, LONG_WAIT_MS)
    const { files, let_in: names, let_in_count: count, own, seen } = answer
    const letIn = letInOf(names, count)

    if (!isCount(files) || typeof seen !== 'string' || !seen || letIn === null) {
      throw new NoAnswer('The answer was not of the shape known.')
    }

    return { files, ...(letIn ? { letIn } : {}), own: Array.isArray(own) ? own.filter(name => typeof name === 'string') : [], seen }
  },

  /** Make the folder as it was at an older save, as changes not saved yet. `seen`: of the look the yes was given to. */
  async backTo(workspaceId: number, save: string, seen: string): Promise<void> {
    await post('back-to', { workspace_id: workspaceId, save, seen }, LONG_WAIT_MS)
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

  /** Send the saves only on this computer to the online copy. Only the Owner's own press calls this. With `ask`, nothing
   *  was sent: something may hold a key. `yes`: the id of that question, when the person said yes to it. */
  async share(workspaceId: number, yes?: string): Promise<{ shared: number; ask?: ShareAsk }> {
    const { ask, shared } = await post<{ shared: number; ask?: unknown }>(
      'online/share',
      yes === undefined ? { workspace_id: workspaceId } : { workspace_id: workspaceId, yes },
      LONG_WAIT_MS
    )

    return ask === undefined ? { shared } : { shared, ask: askOf(ask) }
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
