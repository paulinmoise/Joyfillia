// JOYBOT: brief 282, slice 1. The one place that knows which Approval cards wait and is the only sender of their answer
// (`approval.respond`). Until now the Owner answered a card in the app's window, and a command at Low that drives the
// window could answer its own Agent's card (brief 275, known issues). Now:
//
// - Main learns that a card MAY wait from the engine's frames to the window (socket-relay.ts `observe`): only which
//   session, never the card's text, and never from a frame the window sent.
// - Main then looks at that session on its OWN connection to the engine (`connect`, with a ticket main mints and keeps:
//   it never passes a window), never asking for the transcript (`omit_messages`). The engine answers only a viewer of the session (gateway/session_authority.py:1067), so
//   main subscribes (`session.resume`, which lists the waiting prompts), keeps each approval card in the order it came,
//   and stops watching (`session.detach`) when the session has none left.
// - A session of an Agent that is not the connection's own (a named profile) is reached only by naming that profile in
//   each call; the engine says `not_found` otherwise (gateway/session_controls.py:313-327). Main asks the engine which
//   profile holds it (`profiles.list`, then `session.resume` with each), never the window (brief 282's send-back).
// - A card ends when the engine says so on main's own connection (`approval.settled`, sent for every viewer whatever
//   answered it: gateway/session_pending_controls.py:63 and :85), or when main's connection is lost.
// - `answer` sends `once` or `deny` for one card, by its id, with exactly the four fields of the engine's owner road
//   (gateway/session_controls.py:968). Slice 3 puts the person's press in front of it; nothing else calls it.
//
// The log says what happened by kind and count only: never a command, a path, a session, a prompt or a ticket.

import crypto from 'node:crypto'

import type { EngineSocket } from './socket-relay'

export type ApprovalChoice = 'deny' | 'once'

/** A card as main keeps it. Its text is the engine's, read on main's own connection. */
export interface ApprovalCard {
  /** Main's own id for this card; what an answer names. */
  key: string
  /** Which engine and profile it waits on (the relay's label). */
  label: string
  sessionId: string
  /** The Agent (the engine's profile) the session belongs to, when it is not the connection's own: every call about it
   *  names it, or the engine answers `not_found`. */
  profile?: string
  promptId: string
  generation: number
  command: string
  description: string
  choices: readonly string[]
  /** A digest of everything above: what is shown is what is answered (slice 3 checks it against the window's showing). */
  fingerprint: string
}

export interface ApprovalDoorView {
  /** The card to show now: the oldest waiting. */
  current: ApprovalCard | null
  /** How many wait, the current one included. */
  waiting: number
}

/** A session or prompt id as the engine writes one. Anything else is not looked at. */
const PLAIN_ID = /^[A-Za-z0-9._:-]{1,256}$/
/** The most sessions main watches at once, and the most cards it keeps. */
const MOST_SESSIONS = 64
const MOST_CARDS = 256
/** The most of a card's text main keeps; the engine already shortens what it sends. */
const MOST_TEXT = 64 * 1024
const CALL_MS = 30_000
/** The most Agents asked about one session before main gives up. */
const MOST_PROFILES = 64
/** An engine's reason as it writes one (`not_found`, `permission_denied`): the only part of an error main logs. */
const REASON = /^[a-z][a-z_]{0,39}$/
const OPEN = 1

/** Which engine and profile a relay reaches: the app's own engine for `profile`, or a saved connection's. */
export interface ApprovalRoute { connectionId?: string; profile: string }

/** The relay's label for a route (socket-relay.ts `reserve`): main's own text, never the window's. */
export function approvalLabel(route: ApprovalRoute): string {
  return JSON.stringify(route.connectionId === undefined ? { p: route.profile } : { c: route.connectionId, p: route.profile })
}

/** The route a label names, or null. */
export function approvalRoute(label: string): ApprovalRoute | null {
  try {
    const read: unknown = JSON.parse(label)

    if (!read || typeof read !== 'object' || Array.isArray(read)) {return null}
    const { c, p } = read as { c?: unknown; p?: unknown }

    if (typeof p !== 'string') {return null}

    if (c === undefined) {return { profile: p }}

    return typeof c === 'string' ? { connectionId: c, profile: p } : null
  } catch {
    return null
  }
}

const isRecord = (value: unknown): value is Record<string, unknown> => !!value && typeof value === 'object' && !Array.isArray(value)
const text = (value: unknown) => (typeof value === 'string' ? value.slice(0, MOST_TEXT) : '')

/** Why a call failed, by kind: main's own words for no connection or no answer, else the engine's reason when it is
 *  plainly written, else "error". Never the engine's message, which can carry a session or a path. */
function reasonOf(reply: Record<string, unknown>): string {
  const error = isRecord(reply.error) ? reply.error : null

  if (!error) {return 'no result'}

  if (typeof error.mine === 'string') {return error.mine}
  const reason = isRecord(error.data) ? error.data.reason : error.message

  return typeof reason === 'string' && REASON.test(reason) ? reason : 'error'
}

/** Main's own failure, in the shape of an engine's error. */
const own = (mine: string) => ({ error: { mine } })

/** The params that address a session, with its Agent named when it is not the connection's own. */
const at = (sessionId: string, profile: string | undefined, rest: Record<string, unknown> = {}) =>
  (profile === undefined ? { session_id: sessionId, ...rest } : { session_id: sessionId, ...rest, profile })

interface Watch { subscription: string | null; profile?: string }

interface Link {
  ready: Promise<EngineSocket>
  socket: EngineSocket | null
  calls: Map<string, { resolve: (frame: Record<string, unknown>) => void; timer: ReturnType<typeof setTimeout> }>
  /** Sessions watched on this connection: the engine's subscription id once it gave one, and the session's Agent. */
  watched: Map<string, Watch | null>
  closed: boolean
}

export function createApprovalDoor(deps: {
  /** Main's own connection to the engine and profile `label` names, dialled with a ticket main minted for it. */
  connect: (label: string) => Promise<EngineSocket>
  log: (line: string) => void
  /** Called whenever the waiting cards change. */
  onChange?: (view: ApprovalDoorView) => void
  /** How long a call may wait for the engine (tests). */
  callMs?: number
}) {
  const links = new Map<string, Link>()
  const cards: ApprovalCard[] = []
  const answering = new Set<string>()
  let calls = 0

  const log = (line: string) => {
    try {
      deps.log(`[approval-door] ${line}`)
    } catch {
      // The log never stands in the way of a card.
    }
  }

  const view = (): ApprovalDoorView => ({ current: cards[0] ?? null, waiting: cards.length })

  const changed = () => {
    try {
      deps.onChange?.(view())
    } catch {
      // A listener's failure changes no card.
    }
  }

  const fingerprintOf = (card: Omit<ApprovalCard, 'fingerprint' | 'key'>) =>
    crypto.createHash('sha256')
      .update(JSON.stringify([card.label, card.sessionId, card.profile ?? null, card.promptId, card.generation, card.command, card.description, card.choices]))
      .digest('hex')

  function add(label: string, sessionId: string, profile: string | undefined, prompt: unknown) {
    if (!isRecord(prompt) || prompt.kind !== 'approval') {return}
    const promptId = prompt.prompt_id
    const generation = prompt.execution_generation

    if (typeof promptId !== 'string' || !PLAIN_ID.test(promptId) || !Number.isSafeInteger(generation)) {return}

    if (cards.some(card => card.label === label && card.sessionId === sessionId && card.promptId === promptId)) {return}

    if (cards.length >= MOST_CARDS) {
      log('a card was not kept: too many wait')

      return
    }

    const choices = Array.isArray(prompt.choices) ? prompt.choices.filter((choice): choice is string => typeof choice === 'string') : []

    const read = { label, sessionId, ...(profile === undefined ? {} : { profile }), promptId, generation: generation as number,
      command: text(prompt.command), description: text(prompt.description), choices }

    cards.push({ ...read, key: crypto.randomUUID(), fingerprint: fingerprintOf(read) })
    log(`a card waits (${cards.length} waiting)`)
    changed()
  }

  function drop(match: (card: ApprovalCard) => boolean, why: string) {
    let dropped = 0

    for (let index = cards.length - 1; index >= 0; index -= 1) {
      if (match(cards[index])) {
        cards.splice(index, 1)
        dropped += 1
      }
    }

    if (dropped) {
      log(`${why} (${cards.length} waiting)`)
      changed()
    }

    return dropped
  }

  function call(link: Link, method: string, params: Record<string, unknown>): Promise<Record<string, unknown>> {
    return new Promise(resolve => {
      const socket = link.socket

      if (!socket || socket.readyState !== OPEN || link.closed) {
        resolve(own('not connected'))

        return
      }

      const id = `approval-door-${++calls}`

      const timer = setTimeout(() => {
        link.calls.delete(id)
        resolve(own('no answer in time'))
      }, deps.callMs ?? CALL_MS)

      link.calls.set(id, { resolve, timer })

      try {
        socket.send(JSON.stringify({ jsonrpc: '2.0', id, method, params }))
      } catch {
        clearTimeout(timer)
        link.calls.delete(id)
        resolve(own('not sent'))
      }
    })
  }

  /** The engine's frames on main's own connection: answers to main's calls, and the session's events. */
  function heard(label: string, link: Link, data: unknown) {
    if (typeof data !== 'string') {return}
    let frame: unknown

    try {
      frame = JSON.parse(data)
    } catch {
      return
    }

    if (!isRecord(frame)) {return}

    if (typeof frame.id === 'string' && link.calls.has(frame.id) && !('method' in frame)) {
      const waiting = link.calls.get(frame.id)
      link.calls.delete(frame.id)
      clearTimeout(waiting?.timer)
      waiting?.resolve(frame)

      return
    }

    const params = frame.method === 'event' && isRecord(frame.params) ? frame.params : null
    const sessionId = params?.session_id

    if (!params || typeof sessionId !== 'string' || !link.watched.has(sessionId)) {return}

    if (params.type === 'approval.request') {
      add(label, sessionId, link.watched.get(sessionId)?.profile, params.payload)
    } else if (params.type === 'approval.settled' && isRecord(params.payload)) {
      const promptId = params.payload.prompt_id
      drop(card => card.label === label && card.sessionId === sessionId && card.promptId === promptId, 'a card ended')
      leaveIfDone(label, link, sessionId)
    }
  }

  function lost(label: string, link: Link) {
    if (link.closed) {return}
    link.closed = true

    if (links.get(label) === link) {links.delete(label)}

    for (const waiting of link.calls.values()) {
      clearTimeout(waiting.timer)
      waiting.resolve(own('connection lost'))
    }

    link.calls.clear()
    const dropped = drop(card => card.label === label, 'lost the engine: its cards are no longer shown')

    if (!dropped) {log('lost the engine')}
  }

  function linkFor(label: string): Link {
    const known = links.get(label)

    if (known && !known.closed) {return known}

    const link: Link = { ready: Promise.resolve(null as never), socket: null, calls: new Map(), watched: new Map(), closed: false }
    links.set(label, link)
    link.ready = (async () => {
      const socket = await deps.connect(label)
      link.socket = socket
      socket.addEventListener('message', event => heard(label, link, event?.data))
      socket.addEventListener('close', () => lost(label, link))
      socket.addEventListener('error', () => {
        try {
          socket.close()
        } catch {
          // Already closed.
        }

        lost(label, link)
      })

      if (socket.readyState !== OPEN) {
        await new Promise<void>((resolve, reject) => {
          socket.addEventListener('open', () => resolve())
          socket.addEventListener('close', () => reject(new Error('closed before it opened')))
          socket.addEventListener('error', () => reject(new Error('could not open')))
        })
      }

      return socket
    })()
    link.ready.catch(() => {
      log('could not reach the engine')
      lost(label, link)
    })

    return link
  }

  function leaveIfDone(label: string, link: Link, sessionId: string) {
    if (cards.some(card => card.label === label && card.sessionId === sessionId)) {return}
    const watch = link.watched.get(sessionId)
    link.watched.delete(sessionId)

    if (typeof watch?.subscription === 'string') {
      void call(link, 'session.detach', at(sessionId, watch.profile, { subscription_id: watch.subscription }))
      log(`stopped watching a session (${link.watched.size} watched)`)
    }
  }

  /** Subscribes to a session on main's connection. The connection's own Agent first; when the engine does not find the
   *  session there (another Agent's: the window reaches it by naming its profile), each Agent the engine lists. The
   *  profile comes from the engine, never from the window. */
  async function resume(link: Link, sessionId: string): Promise<{ result: Record<string, unknown>; profile?: string } | { reason: string }> {
    const first = await call(link, 'session.resume', { session_id: sessionId, omit_messages: true })

    if (isRecord(first.result)) {return { result: first.result }}
    const reason = reasonOf(first)

    if (reason !== 'not_found') {return { reason }}
    const listed = await call(link, 'profiles.list', {})
    const profiles = isRecord(listed.result) && Array.isArray(listed.result.profiles) ? listed.result.profiles : null

    if (!profiles) {return { reason: `not_found, and the Agents could not be listed: ${reasonOf(listed)}` }}

    for (const entry of profiles.slice(0, MOST_PROFILES)) {
      const name = isRecord(entry) ? entry.name : null

      if (typeof name !== 'string' || !PLAIN_ID.test(name) || link.closed) {continue}
      const tried = await call(link, 'session.resume', { session_id: sessionId, omit_messages: true, profile: name })

      if (isRecord(tried.result)) {return { result: tried.result, profile: name }}
      const why = reasonOf(tried)

      if (why !== 'not_found') {return { reason: why }}
    }

    return { reason: 'not_found' }
  }

  /** Looks at one session on main's own connection: watches it and keeps the approval cards the engine lists. */
  async function look(label: string, sessionId: string) {
    if (!label || typeof sessionId !== 'string' || !PLAIN_ID.test(sessionId)) {return}
    const link = linkFor(label)

    if (link.watched.has(sessionId)) {return}

    if (link.watched.size >= MOST_SESSIONS) {
      log('a session was not looked at: too many are watched')

      return
    }

    link.watched.set(sessionId, null)

    try {
      await link.ready
    } catch {
      return
    }

    const found = await resume(link, sessionId)

    if (!('result' in found) || link.closed) {
      link.watched.delete(sessionId)

      if (!link.closed) {log(`could not look at a session: ${'reason' in found ? found.reason : 'connection lost'}`)}

      return
    }

    const { result, profile } = found
    link.watched.set(sessionId, { subscription: typeof result.subscription_id === 'string' ? result.subscription_id : null, profile })
    log(`watching a session (${link.watched.size} watched)`)

    for (const prompt of Array.isArray(result.prompts) ? result.prompts : []) {add(label, sessionId, profile, prompt)}
    leaveIfDone(label, link, sessionId)
  }

  /** The session a frame from the engine to the window says may have a card waiting, or null. Never its text. */
  function sessionNamed(raw: string): string | null {
    if (!raw.includes('approval') && !raw.includes('"prompts"')) {return null}
    let frame: unknown

    try {
      frame = JSON.parse(raw)
    } catch {
      return null
    }

    if (!isRecord(frame)) {return null}

    if (frame.method === 'event' && isRecord(frame.params) && frame.params.type === 'approval.request') {
      return typeof frame.params.session_id === 'string' ? frame.params.session_id : null
    }

    const result = 'method' in frame ? null : frame.result

    if (isRecord(result) && Array.isArray(result.prompts) && result.prompts.some(p => isRecord(p) && p.kind === 'approval')) {
      return typeof result.session_id === 'string' ? result.session_id : null
    }

    return null
  }

  return {
    /** A text frame the engine sent the window on the relay labelled `label` (socket-relay.ts `observe`). Read only to
     *  learn which session to look at; the card itself is read on main's own connection. Never throws. */
    observe(label: string, raw: string): void {
      try {
        const sessionId = typeof raw === 'string' ? sessionNamed(raw) : null

        if (sessionId) {void look(label, sessionId)}
      } catch {
        // A frame main cannot read is not a card.
      }
    },

    view,

    /** Sends `choice` for the one card `key` names, if it still waits with the same `fingerprint`. True when the engine
     *  took it. Only `once` or `deny`, and only a choice the card offers. */
    async answer(key: string, fingerprint: string, choice: ApprovalChoice): Promise<boolean> {
      const card = cards.find(waiting => waiting.key === key)

      if (choice !== 'once' && choice !== 'deny') {
        log('an answer was refused: not once or deny')

        return false
      }

      if (!card || card.fingerprint !== fingerprint || !card.choices.includes(choice) || answering.has(key)) {
        log('an answer was refused: no such card waits')

        return false
      }

      const link = links.get(card.label)

      if (!link || link.closed) {return false}
      answering.add(key)

      try {
        const reply = await call(link, 'approval.respond',
          at(card.sessionId, card.profile, { execution_generation: card.generation, prompt_id: card.promptId, choice }))

        const status = isRecord(reply.result) ? reply.result.status : null

        if (status === 'resolved' || status === 'already_resolved') {
          drop(waiting => waiting.key === key, status === 'resolved' ? `answered ${choice}` : 'a card was already answered')
          leaveIfDone(card.label, link, card.sessionId)
        } else {
          log(`the engine did not take an answer: ${reasonOf(reply)}`)
        }

        return status === 'resolved'
      } finally {
        answering.delete(key)
      }
    },

    /** Closes main's own connections (the app quits). */
    close(): void {
      for (const [label, link] of [...links]) {
        try {
          link.socket?.close(1000)
        } catch {
          // Already closed.
        }

        lost(label, link)
      }
    }
  }
}
