// The copies of a Workspace's folder, for the part "Copies" of Save and share (brief 365): the doors under
// `/folders/history/copies/`, and the Sessions the copies belong to. What is known of a copy is the add-on's
// (`history_copies.py`); an answer that leaves something out is read as "not known", never as "nothing".
import { call, LONG_WAIT_MS } from '../brain/api'
import { copiesApi } from '../chat/copies'
import { closedConversations, storedConversation } from '../hermes'
import { namesOf, NoAnswer } from '../history'
import { saidWhy } from '../missions/api'
import type { ConversationRow } from '../sessions'
import { teamApi } from '../team/api'

/** Whose a copy is. Null: nobody's. */
export type Whose =
  | null
  | { kind: 'session'; sessionId: string }
  | { kind: 'worker'; missionId: number; position: number; agent: string; title: string; lead: string; sessionId: null | string }

export interface FolderCopy {
  name: string
  /** Saves not yet in the folder. Null, here and below: not known. */
  unmerged: null | number
  unsaved: boolean | null
  /** Whether it holds files its history leaves out. */
  leftOut: boolean | null
  /** The folders in it with a history of their own: no save of the copy holds them. */
  ownHistory?: string[]
  /** Its worker switched to another branch than the copy's own, or to none. */
  leftItsBranch?: boolean
  /** Why a merge would refuse such a copy, in the add-on's own sentence. */
  notMerged?: string
  /** False when the folder's history no longer knows the copy: nothing is run in it, and no door takes it. */
  usable: boolean
  madeAt: null | string
  /** Null while it is being counted. `more`: the count was cut short. */
  size: null | { bytes: number; more: boolean }
  whose: Whose
}

/** A copy the engine's tidy-up put away with work in it. */
export interface PutAwayCopy {
  id: string
  name: string
  putAwayAt: null | string
  whose: Whose
}

export interface CopiesRead {
  copies: FolderCopy[]
  putAway: PutAwayCopy[]
}

/** The Session a copy belongs to, as the engine knows it. */
export type SessionFound = { is: 'closed' | 'open'; row: ConversationRow } | { is: 'gone' | 'not known' }

export type Held = 'left out' | 'not known' | 'nothing' | 'work'

/** What a copy holds that the folder does not. 'nothing' only when saves, changes and left out files are all known to be none. */
export function held(copy: Pick<FolderCopy, 'leftOut' | 'ownHistory' | 'unmerged' | 'unsaved'>): Held {
  if ((copy.unmerged ?? 0) > 0 || copy.unsaved || copy.ownHistory) {
    return 'work'
  }

  if (copy.unmerged === null || copy.unsaved === null || copy.leftOut === null) {
    return 'not known'
  }

  return copy.leftOut ? 'left out' : 'nothing'
}

type Wire = Record<string, unknown>

const isWire = (value: unknown): value is Wire => typeof value === 'object' && value !== null && !Array.isArray(value)
const aNumber = (value: unknown) => (typeof value === 'number' ? value : null)
const aYesOrNo = (value: unknown) => (typeof value === 'boolean' ? value : null)
const words = (value: unknown) => (typeof value === 'string' && value ? value : null)

const unreadable = () => new Error('The list of copies was not in the shape this screen reads.')

function needed<T>(value: null | T): T {
  if (value === null) {
    throw unreadable()
  }

  return value
}

function rows(value: unknown): Wire[] {
  if (!Array.isArray(value) || !value.every(isWire)) {
    throw unreadable()
  }

  return value
}

function toWhose(value: unknown): Whose {
  if (value === null) {
    return null
  }

  if (isWire(value) && value.kind === 'session') {
    return { kind: 'session', sessionId: needed(words(value.session_id)) }
  }

  if (isWire(value) && value.kind === 'worker') {
    return {
      kind: 'worker',
      missionId: needed(aNumber(value.mission_id)),
      position: needed(aNumber(value.position)),
      agent: needed(words(value.agent)),
      title: words(value.title) ?? '',
      lead: words(value.lead) ?? '',
      sessionId: words(value.session_id)
    }
  }

  // An owner this screen does not know: calling the copy nobody's would offer it the wrong door.
  throw unreadable()
}

function toCopy(wire: Wire): FolderCopy {
  const bytes = isWire(wire.size) ? aNumber(wire.size.bytes) : null
  const ownHistory = namesOf(wire.own_history)
  const notMerged = words(wire.not_merged)

  return {
    name: needed(words(wire.name)),
    unmerged: aNumber(wire.unmerged),
    unsaved: aYesOrNo(wire.unsaved),
    leftOut: aYesOrNo(wire.left_out),
    ...(ownHistory ? { ownHistory } : {}),
    ...(wire.left_its_branch === true ? { leftItsBranch: true } : {}),
    ...(notMerged ? { notMerged } : {}),
    usable: wire.usable === true,
    madeAt: words(wire.made_at),
    size: bytes === null ? null : { bytes, more: isWire(wire.size) && wire.size.more === true },
    whose: toWhose(wire.whose)
  }
}

const toPutAway = (wire: Wire): PutAwayCopy => ({
  id: needed(words(wire.id)),
  name: needed(words(wire.name)),
  putAwayAt: words(wire.archived_at),
  whose: toWhose(wire.whose)
})

/** The add-on's own sentence when it refused; anything else is no answer, whose raw text is never shown. */
const answered = async <T>(work: () => Promise<T>): Promise<T> => {
  try {
    return await work()
  } catch (error) {
    const why = saidWhy(error)

    throw why ? new Error(why) : new NoAnswer(error)
  }
}

const post = (door: string, body: Wire, timeoutMs?: number) =>
  call<unknown>(`/folders/history/copies/${door}`, { method: 'POST', body, ...(timeoutMs ? { timeoutMs } : {}) })

const noRecord = (error: unknown) => error instanceof Error && /(?:^|\s)404: /.test(error.message)

/** One Session by the engine's own records. Gone only when every Agent's engine answered that it has none. */
async function recorded(id: string, agentIds: readonly string[]): Promise<SessionFound> {
  let gone = agentIds.length > 0

  for (const agentId of agentIds) {
    try {
      const row = await storedConversation(id, agentId)

      return { is: 'open', row: { ...row, profile: row.profile ?? agentId } }
    } catch (error) {
      gone &&= noRecord(error)
    }
  }

  return { is: gone ? 'gone' : 'not known' }
}

/** Whether a row of the engine's list is this Session: by its id, or by the engine's other name for it. */
export const isSession = (row: ConversationRow, id: string) => row.id === id || row.session_key === id

export const copiesList = {
  read(workspaceId: number): Promise<CopiesRead> {
    return answered(async () => {
      const wire = await post('list', { workspace_id: workspaceId })

      if (!isWire(wire)) {
        throw unreadable()
      }

      return { copies: rows(wire.copies).map(toCopy), putAway: rows(wire.archived ?? []).map(toPutAway) }
    })
  },

  /** Only after the Owner's own "Yes, throw it away". Each copy goes through the door of whose it is, which checks that nothing runs in it. */
  async throwAway(workspaceId: number, { name, whose }: FolderCopy): Promise<void> {
    await answered<unknown>(() =>
      whose?.kind === 'session'
        ? copiesApi.throwAway(workspaceId, name)
        : whose?.kind === 'worker'
          ? teamApi.throwAway(whose.missionId, whose.position)
          : post('throw-away', { workspace_id: workspaceId, name, yes: true })
    )
  },

  /** Make a copy that was put away again, at its own place. */
  async bringBack(workspaceId: number, id: string): Promise<void> {
    await answered(() => post('bring-back', { workspace_id: workspaceId, id }, LONG_WAIT_MS))
  },

  /** The Sessions that are not on the list of open ones: closed, known only to the engine's records, or gone. */
  async sessions(ids: readonly string[], agentIds: readonly string[]): Promise<Record<string, SessionFound>> {
    const closed = await closedConversations()

    const found = await Promise.all(
      ids.map(async (id): Promise<[string, SessionFound]> => {
        const row = closed.find(one => isSession(one, id))

        return [id, row ? { is: 'closed', row } : await recorded(id, agentIds)]
      })
    )

    return Object.fromEntries(found)
  }
}
