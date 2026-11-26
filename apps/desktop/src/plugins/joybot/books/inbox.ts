// The Inbox in JoyBot's web API (joybot-engine/addon/joybot/dashboard/inbox_api.py): what waits on the
// Owner, what needs no answer, and what was done. Which section an item is in is the add-on's rule
// (`inbox.py`); the screen only shows what it is given.
import { call, withQuery } from '../brain/api'
import { startOfToday } from '../brain/model'

import { useLastGood } from './useBooks'

/** What waits on the Owner (all but `note`), or a note that needs no answer. */
export type InboxKind = 'agent_waiting' | 'budget' | 'mission' | 'mission_budget' | 'note' | 'request' | 'worker_stopped'
/** What a note is about. */
export type NoteKind = 'app' | 'key' | 'loop_result' | 'refused' | 'skills'

/** One card. */
export interface InboxItem {
  /** Stable from one reading to the next: 'request:12', 'note:3'. */
  id: string
  kind: InboxKind
  line: string
  /** UTC. When it began; in Done, when it ended or was read. */
  at: string
  /** '' when no Agent is concerned (the Company's Budget). */
  agentId: string
  /** What it is about: a request's or note's number, a Mission's number ('12', or '12:3' for a worker), an Agent. */
  ref: string
  /** A note's address inside the app, or ''. */
  link: string
  read: boolean
  /** In Done, how it ended: a request's outcome, a Mission's state; '' for a note. */
  outcome: string
  /** A note's kind, '' for anything else. */
  note: '' | NoteKind
}

export interface InboxSection {
  /** Every item of the section, listed or not. */
  count: number
  /** Newest first. */
  items: InboxItem[]
}

export interface Inbox {
  needsYou: InboxSection
  forYourInfo: InboxSection
  done: InboxSection
  /** Parts the engine could not read this time: what they would add is missing, not none. */
  unreadable: string[]
}

interface WireItem {
  id: string
  kind: InboxKind
  line: string
  at: string
  agent: string
  ref: string
  link: string
  read: boolean
  outcome: string
  note: '' | NoteKind
}

interface WireSection {
  count: number
  items: WireItem[]
}

function toItem(wire: WireItem): InboxItem {
  return {
    id: wire.id,
    kind: wire.kind,
    line: wire.line,
    at: wire.at,
    agentId: wire.agent,
    ref: wire.ref,
    link: wire.link,
    read: wire.read,
    outcome: wire.outcome,
    note: wire.note
  }
}

const toSection = (wire: WireSection): InboxSection => ({ count: wire.count, items: wire.items.map(toItem) })

/** A note's address: the add-on's own rule (`inbox.py`, `_LINK` and `MAX_LINK`), one slash and then the
 *  characters of a path, a query and a fragment. The add-on refuses any other when the note is made;
 *  the screen checks again before it follows one. */
const INSIDE_LINK = /^\/(?!\/)[A-Za-z0-9._~!$&'()*+,;=:@%/?#-]*$/
const MAX_LINK = 200

export function isInsideLink(link: string): boolean {
  return link.length <= MAX_LINK && INSIDE_LINK.test(link)
}

export const inboxApi = {
  /** `todayFrom` is local midnight as a UTC time; `waitingAgents` are the Agents the engine says wait for the Owner. */
  async look(todayFrom: string, waitingAgents: string[]): Promise<Inbox> {
    const query = new URLSearchParams()

    for (const agent of waitingAgents) {
      query.append('waiting_agent', agent)
    }

    const asked = query.toString()
    const path = withQuery('/inbox', { today_from: todayFrom })

    const wire = await call<{ needs_you: WireSection; for_your_info: WireSection; done: WireSection; unreadable: string[] }>(
      asked ? `${path}&${asked}` : path
    )

    return {
      needsYou: toSection(wire.needs_you),
      forYourInfo: toSection(wire.for_your_info),
      done: toSection(wire.done),
      unreadable: wire.unreadable
    }
  },

  /** The Owner has read a note: it moves to Done. */
  async markRead(noteId: string): Promise<void> {
    await call(`/inbox/notes/${encodeURIComponent(noteId)}/read`, { method: 'POST' })
  }
}

/** The Inbox, kept fresh. `inbox` is null until the engine has answered once: never show that as empty. */
export function useInbox(waitingAgents: string[]): { inbox: Inbox | null; unreachable: boolean; refresh: () => void } {
  const { data, unreachable, refresh } = useLastGood(`inbox:${waitingAgents.join(',')}`, () =>
    inboxApi.look(startOfToday(new Date()), waitingAgents)
  )

  return { inbox: data, unreachable, refresh }
}
