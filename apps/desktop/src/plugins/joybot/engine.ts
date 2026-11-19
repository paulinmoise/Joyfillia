// Reads the engine's own answers (`profiles.list`, `session.active_list`) into
// the rows `agents.ts` works with. Pure: the calls themselves live in hermes.ts.
import type { ProfileRow } from './agents'

/** One conversation or worker as `profiles.list` describes it. Times are in seconds. */
export interface EngineSession {
  id?: string | null
  /** The newest link of a conversation that has been compressed; open this one. */
  resolved_id?: string | null
  preview?: string | null
  last_active?: number | null
}

/** One row of `profiles.list` with `include_sessions`. */
export interface EngineProfile {
  name: string
  display_name?: string | null
  ui_meta?: Record<string, unknown> | null
  /** The Agent's one standing conversation. */
  canonical_session?: EngineSession | null
  last_session?: EngineSession | null
  worker_session?: EngineSession | null
}

/** One row of `session.active_list`. `session_key` is the stored id of the conversation. */
export interface EngineLiveSession {
  session_key: string
  /** 'idle' | 'starting' | 'waiting' | 'working'. `waiting` means it has asked the Owner something. */
  status: string
}

const BUSY = new Set(['working', 'starting', 'streaming', 'resuming'])

function text(value: unknown): string {
  return typeof value === 'string' ? value : ''
}

function millis(seconds: unknown): number | null {
  return typeof seconds === 'number' && Number.isFinite(seconds) && seconds > 0 ? seconds * 1000 : null
}

function newest(...times: (number | null)[]): number | null {
  const known = times.filter((time): time is number => time !== null)

  return known.length ? Math.max(...known) : null
}

export function toProfileRows(
  profiles: EngineProfile[],
  live: EngineLiveSession[]
): { rows: ProfileRow[]; waiting: Set<string> } {
  const statusByKey = new Map<string, string>()

  for (const session of live) {
    if (session.session_key) {
      statusByKey.set(session.session_key, session.status)
    }
  }

  const waiting = new Set<string>()

  const rows = profiles.map((profile): ProfileRow => {
    const sessions = [profile.canonical_session, profile.last_session, profile.worker_session]

    const statuses = sessions
      .flatMap(session => [text(session?.id), text(session?.resolved_id)])
      .filter(Boolean)
      .map(id => statusByKey.get(id))

    if (statuses.includes('waiting')) {
      waiting.add(profile.name)
    }

    return {
      name: profile.name,
      display_name: profile.display_name,
      ui_meta: profile.ui_meta,
      lastActiveAt: newest(...sessions.map(session => millis(session?.last_active))),
      workerActiveAt: millis(profile.worker_session?.last_active),
      busy: statuses.some(status => status !== undefined && BUSY.has(status)),
      lastMessagePreview: text(profile.canonical_session?.preview) || text(profile.last_session?.preview) || null,
      chatSessionId: text(profile.canonical_session?.resolved_id) || text(profile.canonical_session?.id) || null
    }
  })

  return { rows, waiting }
}
