// What the screens know about Free's limits. The add-on decides (`licence.py`, `GET /licence`); this
// file reads its answer, words the lines the drawings show, and says whether a step the plugin runs
// itself may go on. The rule and the sentences are the add-on's: nothing here counts or words a limit.
import { t } from '../i18n'

const text = t.licence

export type LimitKind = 'agents' | 'sessions' | 'workers' | 'workspaces'

const KINDS: readonly LimitKind[] = ['workspaces', 'agents', 'sessions', 'workers']

/** One limit as the add-on answers it. `used` is null when the screen did not ask about it;
 *  `limit` is null when there is none. */
export interface Limit {
  used: null | number
  limit: null | number
  may: boolean
  /** Why not, in words for the screen. Set exactly when `may` is false. */
  sentence: null | string
}

export interface Licence {
  pro: boolean
  workspaces: Limit
  agents: Limit
  sessions: Limit
  workers: Limit
}

const isCount = (value: unknown): value is null | number => value === null || (typeof value === 'number' && Number.isFinite(value))

function toLimit(wire: unknown): Limit | null {
  if (typeof wire !== 'object' || wire === null) {
    return null
  }

  const { used, limit, may, sentence } = wire as Record<string, unknown>

  if (!isCount(used) || !isCount(limit) || typeof may !== 'boolean' || (sentence !== null && typeof sentence !== 'string')) {
    return null
  }

  // A "no" the Owner cannot read is not shown as one.
  if (may === (typeof sentence === 'string' && sentence.length > 0)) {
    return null
  }

  return { used, limit, may, sentence }
}

/** The add-on's answer, or null when it is not one: the screens then say nothing about limits,
 *  and no step is stopped (a check, not a wall). */
export function toLicence(wire: unknown): Licence | null {
  if (typeof wire !== 'object' || wire === null || typeof (wire as { pro?: unknown }).pro !== 'boolean') {
    return null
  }

  const limits = KINDS.map(kind => toLimit((wire as Record<string, unknown>)[kind]))

  if (limits.some(limit => limit === null)) {
    return null
  }

  const [workspaces, agents, sessions, workers] = limits as Limit[]

  return { pro: (wire as { pro: boolean }).pro, workspaces, agents, sessions, workers }
}

/** "2 of 3 Workspaces on Free", under Home's Workspaces. Nothing on Pro, which has no limit. */
export function freeLine(licence: Licence | null): null | string {
  const { used, limit } = licence?.workspaces ?? {}

  return licence && !licence.pro && typeof used === 'number' && typeof limit === 'number' ? text.freeLine(used, limit) : null
}

/** "This will be 3 of 3 Workspaces on Free", in New Workspace. Nothing when no Workspace may be made:
 *  the dialog says why instead. */
export function willBeLine(licence: Licence | null): null | string {
  const { used, limit, may } = licence?.workspaces ?? {}

  return licence && !licence.pro && may && typeof used === 'number' && typeof limit === 'number' ? text.willBe(used + 1, limit) : null
}

/** Whether a step the plugin starts itself (hiring an Agent, a Session, a team's workers) may go on.
 *  When the add-on could not be asked, it may: Free's limits are a fair line, not a lock, and an
 *  add-on that does not answer must not stop the Owner's work. */
export function mayStart(licence: Licence | null, kind: LimitKind): { may: true } | { may: false; sentence: string } {
  const limit = licence?.[kind]

  return limit && !limit.may && limit.sentence ? { may: false, sentence: limit.sentence } : { may: true }
}

/** Thrown by a step that was stopped by Free's limit: its message is the add-on's own sentence. */
export class LimitMet extends Error {}

/** The add-on's sentence from a door that refused with 402 ("get Pro"), else null. A mistake (422)
 *  is not this. The desktop bridge reports a failed call as an Error whose message ends `402: {"detail":"…"}`. */
export function limitSentence(error: unknown): null | string {
  const message = error instanceof Error ? error.message : ''
  const body = /(?:^|\s)402: (\{.*\})\s*$/s.exec(message)?.[1]

  if (!body) {
    return null
  }

  try {
    const detail: unknown = (JSON.parse(body) as { detail?: unknown }).detail

    return typeof detail === 'string' && detail ? detail : null
  } catch {
    return null
  }
}
