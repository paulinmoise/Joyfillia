// JOYBOT: brief 282, slice 1. The one place that knows which Approval cards wait and is the only sender of their answer
// (`approval.respond`). Until now the Owner answered a card in the app's window, and a command at Low that drives the
// window could answer its own Agent's card (brief 275, known issues). Now:
//
// - Main learns that a card MAY wait, or may have ended, from the engine's frames to the window (socket-relay.ts
//   `observe`): only which session, never the card's text, and never from a frame the window sent.
// - Main then READS that session's cards on its own connection to the engine (`connect`, with a ticket main mints and
//   keeps: it never passes a window) with `approval.pending`, which attaches nothing (gateway/session_ancillary.py:201).
//   Main is never a viewer while it reads: a viewer fires the plugins' `on_session_open`, cancels a pending close, and
//   kept a conversation the window had left from being ended (review 288; run on the engine with a scratch data folder).
// - While cards wait, main reads their sessions again every `pollMs`, and at once when the window's frames say a card
//   settled: a card no longer listed has ended, whatever ended it, in a session a window has open or not.
// - A session of an Agent that is not the connection's own (a named profile) is reached only by naming that profile in
//   each call; the engine says `not_found` otherwise (gateway/session_controls.py:313-327). Main asks the engine which
//   profile holds it (`profiles.list`, then `approval.pending` with each), never the window.
// - `answer` sends `once` or `deny` for one card. The engine takes an answer only from a viewer
//   (gateway/session_authority.py:1067), so each answer has a connection of its own: it attaches (`session.resume`,
//   never the transcript: `omit_messages`), reads the card again there, sends exactly the fields of the engine's owner
//   road (gateway/session_controls.py:968), and is then DROPPED, never detached. A dropped connection is a viewer gone
//   (gateway/session_controls.py:985-998): when no one else watches, the engine arms the conversation's own close again
//   as if main had never come. What that attach costs is in brief 282's Report ("After review 288").
//
// The log says what happened by kind and count only: never a command, a path, a session, a prompt, an Agent or a ticket.

import crypto from 'node:crypto'

import { agentName, nameFromId, shownName } from '../src/plugins/joybot/agentName'
import { faceInList } from '../src/plugins/joybot/faces'
import { shell } from '../src/plugins/joybot/i18n/en/shell'

import { cutOnCard, type Named, type Place, type Who } from './approval-words'
import { type GatewayEndpoint, localGatewayDial } from './local-gateway'
import { engineDial, type EngineSocket } from './socket-relay'
import { FOLDER_REFUSED, type Judgement, STILL_SETTING_UP } from './work-folders'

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
  command: string
  description: string
  choices: readonly string[]
  /** The command or the description is longer than main keeps: what is shown is not all of it. */
  cut: boolean
  /** Whether "allow once" may be sent: the card offers it, is shown in full, and carries nothing main does not show (an
   *  `edit`, found when an answer attaches). "Deny" agrees to nothing and may always be sent. */
  canAllow: boolean
  /** A digest of all of what the "yes" agrees to, the text past what is shown included (checked again when the answer
   *  is sent): what is shown is what is answered. */
  fingerprint: string
  /** Why main did not send a yes for this card (brief 282, slice 3): the folder judge's sentence. With `canAllow` false
   *  the folder was refused; with it still true, Joyfillia was still setting up and a later yes is judged again. */
  refused?: string
}

export interface ApprovalDoorView {
  /** The card to show now: the oldest waiting. */
  current: ApprovalCard | null
  /** How many wait, the current one included. */
  waiting: number
  /** At least this many more may wait than main keeps or reads now (cards past its limit, sessions put off): never a
   *  silent card. They show as room frees. */
  unseen: number
  /** Main lost the engine while cards waited and is dialling it again: its cards show again when it is back. */
  reconnecting: boolean
}

/** A session or prompt id as the engine writes one. Anything else is not looked at. */
const PLAIN_ID = /^[A-Za-z0-9._:-]{1,256}$/
/** The most sessions main reads at once, and the most cards it keeps. Past them, a session is put off (read when room
 *  frees, up to MOST_PUT_OFF) and a card is counted in the view's `unseen` until it can be kept. */
const MOST_SESSIONS = 64
const MOST_CARDS = 256
const MOST_PUT_OFF = 1024
/** How long a connection may take to open. */
const CONNECT_MS = 15_000
/** A lost engine is dialled again after RETRY_MS, then twice as long each time, MOST_REDIALS times (about a minute). */
const RETRY_MS = 1_000
const MOST_REDIALS = 6
/** A session main was told of whose reads fail is read again after the same doubling wait, MOST_READ_TRIES times
 *  after the first, and counted in `unseen` meanwhile: a card frame comes once, so dropping it at once would hide the
 *  card for good (re-review 290). */
const MOST_READ_TRIES = 6
/** The Chief of Staff's name, from the one place the app's words are written (the screens read it there too). */
const CHIEF_OF_STAFF = shell.roster.chiefOfStaff.name

/** The most of a card's text main keeps and shows. The engine never cuts a command (gateway/run.py
 *  `_format_exec_approval_fallback`), so a card past it says so and can only be refused. */
const MOST_TEXT = 64 * 1024
const CALL_MS = 30_000
/** Brief 282, slice 6 (review 306, finding 1): how long the window's card waits for who asks (`whoOf`); then it shows
 *  the Agent's name alone. Well under the window's LOAD_MS (approval-window.ts, 5 s), after which a page that shows
 *  nothing counts as broken: an engine call alone may take CALL_MS. */
const WHO_MS = 1_500
/** Slice 6b: how long it waits for where the conversation works, inside WHO_MS; then no line, and the face and the title
 *  still show. The add-on's list alone may take 5 s to read. */
const PLACE_MS = 1_000
/** How often the sessions with waiting cards are read again. */
const POLL_MS = 2_000
/** JOYBOT: brief 282, slice 5a. How long "Show the question" waits for main to look again before it says no card waits. */
const LOOK_AGAIN_MS = 3_000
/** The most Agents asked about one session before main gives up. */
const MOST_PROFILES = 64
/** An engine's reason as it writes one (`not_found`, `permission_denied`): the only part of an error main logs. */
const REASON = /^[a-z][a-z_]{0,39}$/
/** How much of a frame to the window main reads to learn which session it names. */
const HEAD = 4096
const EVENT_HEAD = /^\{\s*"jsonrpc"\s*:\s*"2\.0"\s*,\s*"method"\s*:\s*"event"\s*,\s*"params"\s*:\s*\{/
const CARD_TYPE = /(?<!\\)"type"\s*:\s*"approval\.(?:request|settled)"/
const SESSION_FIELD = /(?<!\\)"session_id"\s*:\s*"([^"\\]{1,256})"/
const REPLY_HEAD = /^\{\s*"jsonrpc"\s*:\s*"2\.0"\s*,\s*"id"\s*:\s*(?:"[^"\\]{0,256}"|-?\d{1,20})\s*,\s*"result"\s*:\s*\{\s*"session_id"\s*:\s*"([^"\\]{1,256})"/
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
const whole = (value: unknown) => (typeof value === 'string' ? value : '')
const strings = (value: unknown) => (Array.isArray(value) ? value.filter((item): item is string => typeof item === 'string') : [])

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

/** One connection of main's to the engine: the long-lived one that reads for a label, or one answer's own. */
interface Link {
  ready: Promise<EngineSocket>
  socket: EngineSocket | null
  calls: Map<string, { resolve: (frame: Record<string, unknown>) => void; timer: ReturnType<typeof setTimeout> }>
  closed: boolean
}

/** A session main reads: its Agent once the engine named it (undefined: the connection's own), and its read's state. */
interface Tracked {
  label: string; sessionId: string; profile?: string; found: boolean; reading: boolean; again: boolean
  /** Cards the engine listed for it that main could not keep (MOST_CARDS). */
  overflow: number
  /** Reads that failed since the last one that worked, and when the next may be tried. */
  failures: number
  notBefore: number
}

/** A failure of main's own, by kind: what the log may say of it. */
const failure = (mine: string) => Object.assign(new Error(mine), { mine })
const failureOf = (error: unknown) => (error instanceof Error && typeof (error as { mine?: unknown }).mine === 'string' ? (error as Error & { mine: string }).mine : 'failed')

export function createApprovalDoor(deps: {
  /** A connection of main's to the engine and profile `label` names, dialled with a ticket main minted for it. */
  connect: (label: string) => Promise<EngineSocket>
  log: (line: string) => void
  /** Called whenever the waiting cards change. */
  onChange?: (view: ApprovalDoorView) => void
  /** How long a call may wait for the engine (tests). */
  callMs?: number
  /** How often sessions with waiting cards are read again (tests). */
  pollMs?: number
  /** How long a connection may take to open (tests). */
  connectMs?: number
  /** The first wait before a lost engine is dialled again (tests). */
  retryMs?: number
  /** Smaller limits (tests). */
  limits?: { cards?: number; sessions?: number }
  /** Brief 282, slice 3 (ledger, 30 November 2026: a yes is judged like a turn). Whether something may run now in
   *  conversation `sessionId`, whose folder is `engineCwd` as the engine named it on main's own connection: socket-relay.ts
   *  `mayRun` (brief 275, part B). Asked before every yes; a no is never judged. */
  mayRun: (sessionId: string, engineCwd: unknown) => Promise<Judgement>
  /** The sentence a person reads for a judgement that is not a yes: socket-relay.ts `folderWords`, so the window and the
   *  relay say the same thing. */
  folderWords: (judged: Judgement) => null | string
  /** Brief 282, slice 6b. Where conversation `sessionId` works, for the window's line under the Agent's name: main.ts
   *  reads the relay's record of its folder (socket-relay.ts `keptFolder`) against the add-on's Workspaces
   *  (work-folders.ts `placeOf`). Null when main keeps none. */
  placeOf: (sessionId: string) => Promise<null | Place>
  /** How long `placeOf` may take (tests). */
  placeMs?: number
  /** How long `whoOf` may take in all (tests). */
  whoMs?: number
}) {
  const mostCards = deps.limits?.cards ?? MOST_CARDS
  const mostSessions = deps.limits?.sessions ?? MOST_SESSIONS
  const readers = new Map<string, Link>()
  const tracked = new Map<string, Tracked>()
  /** Sessions a frame named while MOST_SESSIONS were read: read, in order, when room frees. */
  const putOff = new Map<string, { label: string; sessionId: string }>()
  /** The engines main lost and dials again: how many times, and not before when. */
  const retry = new Map<string, { tries: number; notBefore: number }>()
  let lastUnseen = 0
  /** The labels whose waiting sessions are being listed now: one sweep at a time each. */
  const sweeping = new Set<string>()
  const cards: ApprovalCard[] = []
  const answering = new Set<string>()
  let calls = 0
  let poller: ReturnType<typeof setInterval> | null = null
  let shut = false

  const log = (line: string) => {
    try {
      deps.log(`[approval-door] ${line}`)
    } catch {
      // The log never stands in the way of a card.
    }
  }

  const view = (): ApprovalDoorView => {
    let unseen = putOff.size
    let reconnecting = false

    for (const entry of tracked.values()) {
      unseen += entry.overflow + (entry.failures && !cards.some(inSession(entry)) ? 1 : 0)
      reconnecting ||= retry.has(entry.label)
    }

    return { current: cards[0] ?? null, waiting: cards.length, unseen, reconnecting }
  }

  const changed = () => {
    const now = view()

    if (now.unseen !== lastUnseen) {
      lastUnseen = now.unseen

      if (now.unseen) {log(`more wait than can be shown (${now.unseen})`)}
    }

    try {
      deps.onChange?.(now)
    } catch {
      // A listener's failure changes no card.
    }
  }

  const trackKey = (label: string, sessionId: string) => `${label}\n${sessionId}`
  const inSession = (entry: { label: string; sessionId: string }) => (card: ApprovalCard) => card.label === entry.label && card.sessionId === entry.sessionId

  /** The digest of what a "yes" agrees to, from the engine's own fields, whole: which Agent and conversation, which
   *  card, the command and the description, the choices, and an `edit` (none on a card main read: `approval.pending`
   *  carries none, so none is shown). The card's time limit and the turn's generation do not change what "yes" means. */
  const fingerprintOf = (sessionId: string, profile: string | undefined, promptId: string, command: string, description: string,
    choices: readonly string[], edit: unknown = null) =>
    crypto.createHash('sha256')
      .update(JSON.stringify([sessionId, profile ?? null, promptId, command, description, [...choices].sort(), edit ?? null]))
      .digest('hex')

  /** Keeps a card the engine listed, unless it is kept already. False when main keeps as many as it can. */
  function add(entry: Tracked, approval: Record<string, unknown>): boolean {
    const promptId = approval.request_id

    if (typeof promptId !== 'string' || !PLAIN_ID.test(promptId)) {return true}

    // Kept already, by this route or another window's route to the same engine: one card per prompt.
    if (cards.some(card => card.sessionId === entry.sessionId && card.promptId === promptId)) {return true}

    if (cards.length >= mostCards) {return false}

    const choices = strings(approval.choices)
    const command = whole(approval.command)
    const description = whole(approval.description)
    const cut = command.length > MOST_TEXT || description.length > MOST_TEXT

    cards.push({
      key: crypto.randomUUID(),
      label: entry.label,
      sessionId: entry.sessionId,
      ...(entry.profile === undefined ? {} : { profile: entry.profile }),
      promptId,
      command: command.slice(0, MOST_TEXT),
      description: description.slice(0, MOST_TEXT),
      choices,
      cut,
      // A command the add-on cut on its card is never allowed from the window: the rest is shown nowhere (slice 3e).
      canAllow: !cut && choices.includes('once') && !cutOnCard({ description }),
      fingerprint: fingerprintOf(entry.sessionId, entry.profile, promptId, command, description, choices)
    })
    log(`a card waits (${cards.length} waiting)`)
    changed()

    return true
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

  /** The engine's answers to main's calls. Main reads as no viewer, so its connection carries nothing else it needs. */
  function heard(link: Link, data: unknown) {
    if (typeof data !== 'string') {return}
    let frame: unknown

    try {
      frame = JSON.parse(data)
    } catch {
      return
    }

    if (!isRecord(frame) || typeof frame.id !== 'string' || 'method' in frame) {return}
    const waiting = link.calls.get(frame.id)

    if (!waiting) {return}
    link.calls.delete(frame.id)
    clearTimeout(waiting.timer)
    waiting.resolve(frame)
  }

  function ended(link: Link) {
    if (link.closed) {return}
    link.closed = true

    for (const waiting of link.calls.values()) {
      clearTimeout(waiting.timer)
      waiting.resolve(own('connection lost'))
    }

    link.calls.clear()
  }

  function hangUp(link: Link) {
    try {
      link.socket?.close(1000)
    } catch {
      // Already closed.
    }

    ended(link)
  }

  /** A new connection of main's for `label`; `ready` settles when it is open or has failed. */
  function dial(label: string): Link {
    const link: Link = { ready: new Promise<EngineSocket>(() => {}), socket: null, calls: new Map(), closed: false }

    link.ready = (async () => {
      let timer: ReturnType<typeof setTimeout> | undefined
      const late = new Promise<never>((_, reject) => { timer = setTimeout(() => reject(failure('no answer in time')), deps.connectMs ?? CONNECT_MS) })
      const dialling = deps.connect(label)

      // A socket that comes after the time limit is closed at once.
      late.catch(() => dialling.then(socket => {
        if (link.socket !== socket) {
          try {
            socket.close(1000)
          } catch {
            // Already closed.
          }
        }
      }, () => {}))

      try {
        const socket = await Promise.race([dialling, late])
        link.socket = socket
        socket.addEventListener('message', event => heard(link, event?.data))
        socket.addEventListener('close', () => ended(link))
        socket.addEventListener('error', () => hangUp(link))

        if (socket.readyState !== OPEN) {
          await Promise.race([late, new Promise<void>((resolve, reject) => {
            socket.addEventListener('open', () => resolve())
            socket.addEventListener('close', () => reject(failure('closed before it opened')))
            socket.addEventListener('error', () => reject(failure('could not open')))
          })])
        }

        if (link.closed) {throw failure('closed before it opened')}

        return socket
      } finally {
        clearTimeout(timer)
      }
    })()
    link.ready.catch(() => hangUp(link))

    return link
  }

  /** The long-lived connection that reads cards for `label`, or null while a lost engine's next dial must wait. */
  function readerFor(label: string): Link | null {
    if (shut) {return null}
    const known = readers.get(label)

    if (known && !known.closed) {return known}
    const wait = retry.get(label)

    if (wait && Date.now() < wait.notBefore) {return null}
    const link = dial(label)
    readers.set(label, link)
    link.ready.then(socket => {
      if (retry.delete(label)) {
        log('the engine is back')
        changed()
      }

      socket.addEventListener('close', () => lost(label, link))
      void sweep(label, link)
    }, error => {
      log(`could not reach the engine: ${failureOf(error)}`)
      lost(label, link)
    })

    return link
  }

  /** Main's connection for `label` is lost or could not be made: its cards are no longer shown (they cannot be answered),
   *  its sessions are kept, and the engine is dialled again after a wait that doubles, MOST_REDIALS times. */
  function lost(label: string, link: Link) {
    if (readers.get(label) !== link) {return}
    readers.delete(label)
    const shown = drop(card => card.label === label, 'lost the engine: its cards are no longer shown')
    const wait = retry.get(label) ?? { tries: 0, notBefore: 0 }

    wait.tries += 1

    if (wait.tries > MOST_REDIALS) {
      retry.delete(label)
      let given = 0

      for (const [key, entry] of [...tracked]) {
        if (entry.label === label) {
          untrack(key)
          given += 1
        }
      }

      log(`gave up on the engine (${given} sessions not read)`)
    } else {
      if (!shown && wait.tries === 1) {log('lost the engine')}
      wait.notBefore = Date.now() + (deps.retryMs ?? RETRY_MS) * 2 ** (wait.tries - 1)
      retry.set(label, wait)
    }

    changed()
    pollIfNeeded()
  }

  /** Lists each Agent's live sessions (`session.active_list`, read-only) and reads the ones whose turn waits on a
   *  question: a card raised before main connected, or in a session no window has open, is found without a frame. Run
   *  each time main's reader connects, and when the window's start finds the engine (`engineReady`). */
  async function sweep(label: string, link: Link) {
    if (sweeping.has(label) || shut) {return}
    sweeping.add(label)

    try {
      const agents = await call(link, 'profiles.list', {})

      const named = isRecord(agents.result) && Array.isArray(agents.result.profiles)
        ? agents.result.profiles.slice(0, MOST_PROFILES).map(agent => (isRecord(agent) ? agent.name : null))
          .filter((name): name is string => typeof name === 'string' && PLAIN_ID.test(name))
        : []

      for (const profile of [undefined, ...named]) {
        if (link.closed || shut) {return}
        const reply = await call(link, 'session.active_list', profile === undefined ? {} : { profile })
        const rows = isRecord(reply.result) && Array.isArray(reply.result.sessions) ? reply.result.sessions : null

        if (!rows) {
          if (profile === undefined) {log(`could not list the waiting sessions: ${reasonOf(reply)}`)}

          continue
        }

        for (const row of rows) {
          if (isRecord(row) && row.status === 'waiting' && typeof row.id === 'string') {look(label, row.id)}
        }
      }
    } finally {
      sweeping.delete(label)
    }
  }

  /** Stops reading a session, and reads the next one put off if there is room. */
  function untrack(key: string) {
    tracked.delete(key)
    let moved = false

    while (tracked.size < mostSessions && putOff.size && !shut) {
      const [next, wanted] = putOff.entries().next().value as [string, { label: string; sessionId: string }]
      putOff.delete(next)
      moved = true
      look(wanted.label, wanted.sessionId)
    }

    if (moved) {changed()}
  }

  /** `approval.pending` for one session: the connection's own Agent first; when the engine does not find the session
   *  there (another Agent's: the window reaches it by naming its profile), each Agent the engine lists. The profile
   *  comes from the engine, never from the window. */
  async function pending(link: Link, entry: Tracked): Promise<{ approvals: unknown[]; profile?: string } | { reason: string }> {
    const readAt = (profile: string | undefined) => call(link, 'approval.pending', at(entry.sessionId, profile))

    const listed = (reply: Record<string, unknown>) =>
      (isRecord(reply.result) && Array.isArray(reply.result.approvals) ? reply.result.approvals : null)

    const first = await readAt(entry.found ? entry.profile : undefined)
    const approvals = listed(first)

    if (approvals) {return { approvals, profile: entry.found ? entry.profile : undefined }}
    const reason = reasonOf(first)

    if (reason !== 'not_found' || entry.found) {return { reason }}
    const agents = await call(link, 'profiles.list', {})
    const profiles = isRecord(agents.result) && Array.isArray(agents.result.profiles) ? agents.result.profiles : null

    if (!profiles) {return { reason: `not_found, and the Agents could not be listed: ${reasonOf(agents)}` }}

    for (const agent of profiles.slice(0, MOST_PROFILES)) {
      const name = isRecord(agent) ? agent.name : null

      if (typeof name !== 'string' || !PLAIN_ID.test(name) || link.closed) {continue}
      const tried = await readAt(name)
      const found = listed(tried)

      if (found) {return { approvals: found, profile: name }}
      const why = reasonOf(tried)

      if (why !== 'not_found') {return { reason: why }}
    }

    return { reason: 'not_found' }
  }

  /** Reads one session's cards: new ones are kept in the order they came, ones no longer listed have ended. A session
   *  with no card left is no longer read. */
  async function read(entry: Tracked) {
    if (entry.reading) {
      entry.again = true

      return
    }

    entry.reading = true

    try {
      do {
        entry.again = false

        if (Date.now() < entry.notBefore) {return}
        const link = readerFor(entry.label)

        if (!link) {return}

        try {
          await link.ready
        } catch {
          return
        }

        const found = await pending(link, entry)

        if (shut || tracked.get(trackKey(entry.label, entry.sessionId)) !== entry || link.closed) {return}
        const known = cards.some(inSession(entry))

        if ('reason' in found) {
          if (found.reason === 'not_found') {
            // No Agent holds the conversation: it is gone, and so are its cards.
            if (known) {drop(inSession(entry), 'a card ended')} else {log(`could not look at a session: ${found.reason}`)}
            untrack(trackKey(entry.label, entry.sessionId))
          } else if (!known) {
            // Not read yet: tried again after a doubling wait, counted in `unseen`, then given up.
            entry.failures += 1

            if (entry.failures === 1) {log(`could not look at a session: ${found.reason}`)}

            if (entry.failures > MOST_READ_TRIES) {
              log(`gave up on a session: ${found.reason}`)
              untrack(trackKey(entry.label, entry.sessionId))
            } else {
              entry.notBefore = Date.now() + (deps.retryMs ?? RETRY_MS) * 2 ** (entry.failures - 1)
            }

            changed()
          }

          // A card already shown stays, and is read again on the poll.
          continue
        }

        entry.found = true

        if (entry.failures) {
          entry.failures = 0
          entry.notBefore = 0
          changed()
        }

        if (found.profile !== undefined) {entry.profile = found.profile}
        const approvals = found.approvals.filter(isRecord)
        const listed = new Set(approvals.map(approval => approval.request_id))

        // Ended cards go first, so the room they free takes the next ones.
        drop(card => inSession(entry)(card) && !listed.has(card.promptId), 'a card ended')
        let overflow = 0

        for (const approval of approvals) {
          if (!add(entry, approval)) {overflow += 1}
        }

        if (overflow !== entry.overflow) {
          entry.overflow = overflow
          changed()
        }

        if (!overflow && !cards.some(inSession(entry))) {untrack(trackKey(entry.label, entry.sessionId))}
      } while (entry.again)
    } finally {
      entry.reading = false
      pollIfNeeded()
    }
  }

  /** Reads one session (a frame of the engine's to the window named it). */
  function look(label: string, sessionId: string) {
    if (shut || !label || !PLAIN_ID.test(sessionId)) {return}
    const key = trackKey(label, sessionId)
    let entry = tracked.get(key)

    if (!entry) {
      if (tracked.size >= mostSessions) {
        if (putOff.has(key)) {return}

        if (putOff.size >= MOST_PUT_OFF) {
          log('a session was not looked at: too many wait to be read')

          return
        }

        putOff.set(key, { label, sessionId })
        changed()

        return
      }

      entry = { label, sessionId, found: false, reading: false, again: false, overflow: 0, failures: 0, notBefore: 0 }
      tracked.set(key, entry)
    }

    void read(entry)
  }

  /** Reads the sessions with waiting cards again, while there are any. */
  function pollIfNeeded() {
    if (shut) {return}

    if (tracked.size && !poller) {
      poller = setInterval(() => {
        for (const entry of [...tracked.values()]) {void read(entry)}
      }, deps.pollMs ?? POLL_MS)
    } else if (!tracked.size && poller) {
      clearInterval(poller)
      poller = null
    }
  }

  /** The session a frame of the engine's to the window names when its cards may have changed, or null. Only the
   *  frame's head is read (HEAD), never the whole frame, and never a card's text: the card is read on main's own
   *  connection. Two shapes, in the engine's own key order:
   *  - an event: its turn's stamp, then `type` and `session_id` before `payload` (gateway/session_events.py:79), for
   *    `approval.request` and `approval.settled`. Only the fields before the payload count, so a text that quotes them
   *    does not;
   *  - a reply whose result names a session first (a window's `session.resume`, gateway/session_controls.py:729). Its
   *    prompts come after the transcript, past the head, so main reads that session's cards to know. */
  function sessionNamed(raw: string): string | null {
    const head = raw.slice(0, HEAD)

    if (EVENT_HEAD.test(head)) {
      const end = head.indexOf('"payload"')
      const fields = end < 0 ? head : head.slice(0, end)

      return CARD_TYPE.test(fields) ? (SESSION_FIELD.exec(fields)?.[1] ?? null) : null
    }

    return REPLY_HEAD.exec(head)?.[1] ?? null
  }

  /** The folder judge's answer for a yes; a judge that fails says no. */
  async function judgedYes(sessionId: string, engineCwd: unknown): Promise<Judgement> {
    try {
      return await deps.mayRun(sessionId, engineCwd)
    } catch {
      return { verdict: 'no' }
    }
  }

  /** The sentence for a refused yes, from the one `folderWords`; the plain sentences if it gives none. */
  function refusalWords(judged: Judgement): string {
    let words: null | string = null

    try {
      words = deps.folderWords(judged)
    } catch {
      // The plain sentence below.
    }

    return words || (judged.verdict === 'setting-up' ? STILL_SETTING_UP : FOLDER_REFUSED)
  }

  /** Attaches on a connection of the answer's own, reads the card again there, sends `choice`, and drops the
   *  connection: 'resolved', 'gone' (the card no longer waits), 'changed', 'edit' (an allow for a card that carries
   *  an edit), or why it failed. A yes is first judged by the folder the engine names for the conversation, on this same
   *  connection, never by a folder from a window: `{ refused }` when the judge does not say yes. */
  async function send(card: ApprovalCard, choice: ApprovalChoice): Promise<string | { refused: Judgement }> {
    const link = dial(card.label)

    try {
      try {
        await link.ready
      } catch {
        return 'not connected'
      }

      const attached = await call(link, 'session.resume', at(card.sessionId, card.profile, { omit_messages: true }))
      const result = isRecord(attached.result) ? attached.result : null

      if (!result) {return reasonOf(attached) === 'not_found' ? 'gone' : reasonOf(attached)}

      const prompt = (Array.isArray(result.prompts) ? result.prompts : [])
        .find((p): p is Record<string, unknown> => isRecord(p) && p.kind === 'approval' && p.prompt_id === card.promptId)

      if (!prompt) {return 'gone'}

      // An edit is what "allow" would write, and main does not show it: it is never allowed. "Deny" agrees to nothing.
      if (choice === 'once' && 'edit' in prompt) {return 'edit'}
      const choices = strings(prompt.choices)

      const now = fingerprintOf(card.sessionId, card.profile, card.promptId, whole(prompt.command), whole(prompt.description), choices,
        choice === 'once' ? prompt.edit : null)

      if (now !== card.fingerprint || !choices.includes(choice) || !Number.isSafeInteger(prompt.execution_generation)) {return 'changed'}

      // The same card, read again (its fingerprint): only now is its folder judged, like a turn's. A no is never judged.
      if (choice === 'once') {
        const judged = await judgedYes(card.sessionId, isRecord(result.info) ? result.info.cwd : undefined)

        if (judged.verdict !== 'yes') {return { refused: judged }}
      }

      const reply = await call(link, 'approval.respond',
        at(card.sessionId, card.profile, { execution_generation: prompt.execution_generation, prompt_id: card.promptId, choice }))

      const status = isRecord(reply.result) ? reply.result.status : null

      return status === 'resolved' ? 'resolved' : status === 'already_resolved' ? 'gone' : reasonOf(reply)
    } finally {
      // Dropped, never detached: the engine then counts main as a viewer that left, and arms the conversation's own
      // close again if no one else watches (review 288).
      hangUp(link)
    }
  }

  /** The Agents `ids` (`namesOf`), as main reads them; `alone` when the list of Agents cannot be read. */
  async function readNames(ids: string[], alone: Named[]): Promise<Named[]> {
    const link = readerFor(approvalLabel({ profile: '' }))

    if (!link) {return alone}
    await link.ready
    const listed = await call(link, 'profiles.list', {})

    if (!isRecord(listed.result) || !Array.isArray(listed.result.profiles)) {return alone}
    const profiles = listed.result.profiles

    return ids.map(id => {
      const row = profiles.find(agent => isRecord(agent) && agent.name === id)
      const name = isRecord(row) ? agentName({ name: id, display_name: row.display_name as string | null, ui_meta: isRecord(row.ui_meta) ? row.ui_meta : null }) : nameFromId(id)

      return { name: shownName(id, name, CHIEF_OF_STAFF), mascot: faceInList(id, profiles) }
    })
  }

  /** Who asks in `card` (`whoOf`), as main reads it; `alone` when the list of Agents cannot be read. */
  async function readWho(card: ApprovalCard, id: string, alone: Who): Promise<Who> {
    const link = readerFor(card.label)

    const place = new Promise<null | Place>(resolve => {
      const slow = setTimeout(() => resolve(null), deps.placeMs ?? PLACE_MS)

      deps.placeOf(card.sessionId).then(resolve, () => resolve(null)).finally(() => clearTimeout(slow))
    })

    const unlisted = async (): Promise<Who> => ({ ...alone, place: await place })

    if (!link) {return unlisted()}

    try {
      await link.ready
    } catch {
      return unlisted()
    }

    const [listed, live] = await Promise.all([
      call(link, 'profiles.list', {}),
      call(link, 'session.active_list', card.profile === undefined ? {} : { profile: card.profile })
    ])

    if (!isRecord(listed.result) || !Array.isArray(listed.result.profiles)) {return unlisted()}
    const profiles = listed.result.profiles
    const row = profiles.find(agent => isRecord(agent) && agent.name === id)
    const name = isRecord(row) ? agentName({ name: id, display_name: row.display_name as string | null, ui_meta: isRecord(row.ui_meta) ? row.ui_meta : null }) : nameFromId(id)
    const sessions = isRecord(live.result) && Array.isArray(live.result.sessions) ? live.result.sessions : []
    const session = sessions.find(each => isRecord(each) && each.id === card.sessionId)
    const title = isRecord(session) && typeof session.title === 'string' ? session.title : ''

    return { name: shownName(id, name, CHIEF_OF_STAFF), mascot: faceInList(id, profiles), place: await place, conversation: title }
  }

  return {
    /** A text frame the engine sent the window on the relay labelled `label` (socket-relay.ts `observe`). Read only to
     *  learn which session to read; the card itself is read on main's own connection. Never throws. */
    observe(label: string, raw: string): void {
      try {
        const sessionId = typeof raw === 'string' ? sessionNamed(raw) : null

        if (sessionId) {look(label, sessionId)}
      } catch {
        // A frame main cannot read is not a card.
      }
    },

    view,

    /** Who asks in `card`, from main's own reads, never the window's (brief 282, slice 6; was `agentOf`, the name
     *  only). The name and the face from the engine's list of Agents (agentName.ts, faces.ts): its id written as a name,
     *  and no face, when the list cannot be read. The Chief of Staff goes by the name the app's screens give it
     *  (`shownName`, slice 3a). The conversation's title from the Agent's live sessions (`session.active_list`); where
     *  it works from main's record of its folder (`placeOf`). Within WHO_MS in all (review 306, finding 1): past it, the
     *  name alone. Never throws. */
    async whoOf(card: ApprovalCard): Promise<Who> {
      const id = card.profile ?? (approvalRoute(card.label)?.profile || 'default')
      // Review 306, finding 1: the whole of it within WHO_MS. Past it the name alone: no face, place or title read late.
      const alone: Who = { name: shownName(id, nameFromId(id), CHIEF_OF_STAFF), mascot: '', place: null, conversation: '' }
      let late: ReturnType<typeof setTimeout> | undefined

      const limit = new Promise<Who>(resolve => {
        late = setTimeout(() => resolve(alone), deps.whoMs ?? WHO_MS)
      })

      return Promise.race([readWho(card, id, alone).catch(() => alone), limit]).finally(() => clearTimeout(late))
    },

    /** JOYBOT: brief 304, slice 3. The Agents `ids` a setting question names (approval-window.ts), in order: each one's
     *  name and face from the engine's list of Agents on main's own connection to the local engine, as `whoOf` reads them.
     *  Within WHO_MS; past it, or when the list cannot be read, each id written as a name and no face. Never throws. */
    async namesOf(ids: string[]): Promise<Named[]> {
      const alone = ids.map(id => ({ name: shownName(id, nameFromId(id), CHIEF_OF_STAFF), mascot: '' }))

      if (!ids.length) {return []}
      let late: ReturnType<typeof setTimeout> | undefined

      const limit = new Promise<Named[]>(resolve => {
        late = setTimeout(() => resolve(alone), deps.whoMs ?? WHO_MS)
      })

      return Promise.race([readNames(ids, alone).catch(() => alone), limit]).finally(() => clearTimeout(late))
    },

    /** The window's own start found the engine `label` names (main.ts, at the window's dial). Main dials it now, even
     *  in the middle of a redial's wait, and lists its waiting sessions. Main never starts an engine itself. */
    engineReady(label: string): void {
      if (shut || !label) {return}
      // A redial's wait ends now; its record stays until the engine answers, so the reconnect still says so.
      const wait = retry.get(label)

      if (wait) {wait.notBefore = 0}
      const known = readers.get(label)

      if (known && !known.closed) {
        void known.ready.then(() => sweep(label, known), () => {})
      } else {
        readerFor(label)
      }
    },

    /** Brief 282, slice 5a: "Show the question" found no card here. Every engine main already reads is read again now
     *  (each Agent's waiting sessions, as `sweep`), and main waits for those reads, at most LOOK_AGAIN_MS. Dials no engine
     *  main does not read already, starts none, never throws. */
    async lookAgain(): Promise<void> {
      if (shut) {return}
      const until = Date.now() + LOOK_AGAIN_MS
      const live = [...readers].filter(([, link]) => !link.closed)

      if (live.length === 0) {return}
      const sweeps = Promise.all(live.map(([label, link]) => link.ready.then(() => sweep(label, link), () => {})))
      const left = () => Math.max(0, until - Date.now())

      await Promise.race([sweeps, new Promise(resolve => setTimeout(resolve, left()))])

      // The sweep starts each session's read; wait for those reads too.
      while (!shut && Date.now() < until && [...tracked.values()].some(entry => entry.reading)) {
        await new Promise(resolve => setTimeout(resolve, 25))
      }
    },

    /** Sends `choice` for the one card `key` names, if it still waits with the same `fingerprint`. True when the engine
     *  took it. Only `once` or `deny`, and only a choice the card offers. */
    async answer(key: string, fingerprint: string, choice: ApprovalChoice): Promise<boolean> {
      if (shut) {
        log('an answer was refused: the app is quitting')

        return false
      }

      if (choice !== 'once' && choice !== 'deny') {
        log('an answer was refused: not once or deny')

        return false
      }

      const card = cards.find(waiting => waiting.key === key)

      if (!card || card.fingerprint !== fingerprint || !card.choices.includes(choice) || answering.has(key)) {
        log('an answer was refused: no such card waits')

        return false
      }

      if (choice === 'once' && card.cut) {
        log('an answer was refused: the card is not shown in full')

        return false
      }

      if (choice === 'once' && !card.canAllow) {
        log('an answer was refused: the card holds a change that is not shown')

        return false
      }

      answering.add(key)

      try {
        const outcome = await send(card, choice)

        if (typeof outcome === 'object') {
          // Nothing was sent. The same card stays, with the sentence; a refused folder turns its Allow off.
          const later = outcome.refused.verdict === 'setting-up'

          log(later ? 'an allow was refused: still setting up' : 'an allow was refused: the folder')
          const index = cards.findIndex(waiting => waiting.key === key)

          if (index >= 0) {
            cards[index] = { ...cards[index], refused: refusalWords(outcome.refused), canAllow: later && cards[index].canAllow }
            changed()
          }

          return false
        }

        if (outcome === 'resolved') {
          drop(waiting => waiting.key === key, `answered ${choice}`)
        } else if (outcome === 'gone') {
          drop(waiting => waiting.key === key, 'a card was already answered')
        } else if (outcome === 'edit') {
          log('an answer was refused: the card holds a change that is not shown')
          const index = cards.findIndex(waiting => waiting.key === key)

          if (index >= 0) {
            cards[index] = { ...cards[index], canAllow: false }
            changed()
          }
        } else if (outcome === 'changed') {
          log('an answer was refused: the card changed')
          look(card.label, card.sessionId)
        } else {
          log(`the engine did not take an answer: ${outcome}`)
        }

        return outcome === 'resolved'
      } finally {
        answering.delete(key)
      }
    },

    /** Closes main's connections and stops reading (the app quits). */
    /** Stops reading and redialling, closes main's connections, and answers nothing more: the quit began (main.ts,
     *  on the fence the window's start obeys). */
    close(): void {
      if (shut) {return}
      shut = true

      if (poller) {clearInterval(poller)}
      poller = null

      for (const link of readers.values()) {hangUp(link)}
      readers.clear()
      tracked.clear()
      putOff.clear()
      retry.clear()

      if (cards.splice(0).length) {changed()}
    }
  }
}

/** What the window's start found for a route: the engine's address and the endpoint a ticket is minted for. */
export interface ApprovalEngine { baseUrl: string; gatewayEndpoint?: GatewayEndpoint }

/** Main's own connections to the engines the window's start found, for the approval door. The door never starts an
 *  engine (re-review 290): `running` is told what the window's own start found (main.ts, at the window's dial), and
 *  `connect` dials only that. A ticket is minted for it in main (local-gateway.ts `localGatewayDial`). When the ticket
 *  cannot be had (the engine stopped), the engine found is forgotten and the dial fails until the window's start finds
 *  one again. The ticket goes in the socket's protocol, never in its address (socket-relay.ts `engineDial`). */
export function approvalConnector(deps: {
  /** The app's data folder; read when a connection is made (main.ts declares it after the door). */
  launchHome: () => string
  /** The ticket's mint (tests). */
  mint?: Parameters<typeof localGatewayDial>[0]['mint']
  /** Opens the socket (tests). */
  open?: (url: string, protocols: string[]) => EngineSocket
}) {
  const engines = new Map<string, ApprovalEngine>()

  const known = (label: string) => {
    const engine = engines.get(label)

    if (!engine?.gatewayEndpoint) {throw failure('no engine running')}

    return engine
  }

  return {
    /** The window's own start found `engine` for `label`. */
    running(label: string, engine: ApprovalEngine): void {
      if (approvalRoute(label) && engine?.gatewayEndpoint) {engines.set(label, engine)}
    },

    async connect(label: string): Promise<EngineSocket> {
      const route = approvalRoute(label)

      if (!route) {throw new Error('Not an approval route')}
      known(label)
      let dial: { url: string; protocols: string[] } | null = null

      await localGatewayDial({
        ensure: async () => known(label),
        forget: () => { engines.delete(label) },
        launchHome: deps.launchHome(),
        ...(deps.mint ? { mint: deps.mint } : {}),
        prepare: (baseUrl, ticket) => {
          dial = engineDial(baseUrl, ticket)

          return ''
        },
        profile: route.profile
      })

      if (!dial) {throw failure('no engine running')}
      const { url, protocols } = dial as { url: string; protocols: string[] }

      return deps.open ? deps.open(url, protocols) : (new globalThis.WebSocket(url, protocols) as unknown as EngineSocket)
    }
  }
}
