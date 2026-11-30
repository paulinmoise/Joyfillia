// JOYBOT: brief 275, slice 1. Main owns the engine's main socket (`/api/ws`). Until now the window was handed a one-use
// ticket and dialled the socket itself, so main never saw a frame, and a command at Low that drives the window could
// run any of the socket's methods (docs/engineering/the-main-socket-methods.md). Now main keeps the ticket: the window
// is handed a relay address that names the engine and a one-use relay, never the ticket (`reserve`); it asks main to
// open it (preload `openGatewayRelay`) and gets a port. Main dials the engine with Node's own WebSocket (no Origin, the
// ticket in the subprotocol, as the window did) and passes the engine's frames to the window as they were sent.
// Slice 2: every frame the window sends on the main socket is asked of the socket door's list (socket-door.ts) at the
// top of `fromWindow`, before it is sent or queued; what passes is sent as the door read it, written again, never the
// text the window gave. What is not on the list never reaches the engine, and a request is answered with a refusal; a
// frame the list cannot read closes the relay. Voice streams are relayed too, unread: no ticket of any kind reaches
// the window.

import crypto from 'node:crypto'

import { engineRequestsIn, type SocketDoorAnswer, socketDoorPass } from './socket-door'
import { FOLDER_REFUSED, type JudgedFolder, type Judgement, STILL_SETTING_UP, WORKSPACE_HOLDS_OWN } from './work-folders'

/** The engine's canonical protocol; the ticket rides beside it as `hermes-gateway-ticket.<ticket>`. */
export const RELAY_PROTOCOL = 'hermes-gateway-v1'
const TICKET_PROTOCOL = 'hermes-gateway-ticket.'

/** The sockets main relays: the main socket and the two voice streams (brief 275, slice 2, point 1: no ticket of any kind
 *  reaches the window). Compared whole: no other path, spelling or encoding. */
export const RELAYED_PATHS: ReadonlySet<string> = new Set(['/api/ws', '/api/audio/speak-stream', '/api/audio/transcribe-stream'])

/** A frame: text, bytes, or a view of bytes. */
type Frame = string | ArrayBuffer | ArrayBufferView<ArrayBuffer>

/** What the window posts to main on its port. */
export type WindowMessage = { t: 'send'; data: Frame } | { t: 'close'; code?: number; reason?: string }

/** What main posts to the window on its port. */
export type RelayMessage =
  | { t: 'open'; protocol: string }
  | { t: 'message'; data: string | ArrayBuffer }
  | { t: 'error' }
  | { t: 'close'; code: number; reason: string; wasClean: boolean }

/** Main's end of the port the window holds (Electron's `MessagePortMain`, adapted in main.ts). */
export interface RelayPort {
  post(message: RelayMessage): void
  onMessage(listener: (message: unknown) => void): void
  onClose(listener: () => void): void
  close(): void
}

/** The engine's socket as main dials it: the WHATWG WebSocket Node provides. */
export interface EngineSocket {
  binaryType: string
  readonly protocol: string
  readonly readyState: number
  /** What was handed to `send` and not yet written to the engine. */
  readonly bufferedAmount?: number
  send(data: Frame): void
  close(code?: number, reason?: string): void
  addEventListener(type: string, listener: (event: any) => void): void
}

interface Pending { baseUrl: string; path: string; ticket: string; webContentsId: number; expires: number; label: string }

const LIFETIME_MS = 25_000
/** Relays one window may have reserved and not yet opened. Per window, so one window cannot lock out the others (review
 *  289, finding 5). */
const MOST_PENDING_PER_WINDOW = 32
/** Refusal lines one relay may log; then one line says more were not (review 289, finding 6). */
const MOST_LOGGED = 32
/** A refused name is logged as itself only in a method's shape: the list's spelling and at most 64 characters. */
const METHOD_SHAPE = /^[a-z][a-z0-9_]*(?:\.[a-z][a-zA-Z0-9_]*)*$/
const shapedLikeAMethod = (name: string) => name.length <= 64 && METHOD_SHAPE.test(name)
/** What may wait for the engine to answer the dial; more closes the relay. */
const MOST_QUEUED_BYTES = 16 * 1024 * 1024
/** The largest frame the window may send: the engine's own limit. */
const MOST_FRAME_BYTES = 8 * 1024 * 1024
/** What may wait in main for an engine that is slow to read; more closes the relay (review 285, finding 2). */
const MOST_BUFFERED_BYTES = 16 * 1024 * 1024
/** Relays one window may hold open at once: its main sockets (one per Agent's route), voice, a reconnect's overlap. */
const MOST_LIVE_PER_WINDOW = 64
/** The engine's requests to one window open at once that main keeps track of. */
const MOST_OPEN_REQUESTS = 256
const OPEN = 1

/** What the window's request is told when the list refuses it. Words a person may read: the Owner's to change. */
/** Frames one relay holds while main checks a file one of them names: more closes the relay. */
const MOST_HELD = 64

/** Main's check of a file the engine is asked to read: false when there is none, it throws, or it says anything but yes. */
function readableBy(check: ((target: string) => Promise<boolean>) | undefined) {
  return (target: string): Promise<boolean> =>
    Promise.resolve()
      .then(() => (check ? check(target) : false))
      .then(answer => answer === true, () => false)
}

/** JOYBOT: brief 275, slice 3 (review 292, point 4). How long a frame waits for main's check of a file or a folder;
 *  then it is refused, as if main could not tell. */
const CHECK_LIMIT_MS = 3000

/** `work` within `limit`: `late` past it, `failed` when it throws. Never rejects. */
function within<T>(work: () => Promise<T> | T, limit: number, late: T, failed: T): Promise<T> {
  return new Promise(resolve => {
    const timer = setTimeout(() => resolve(late), limit)

    const done = (value: T) => {
      clearTimeout(timer)
      resolve(value)
    }

    Promise.resolve().then(work).then(done, () => done(failed))
  })
}

/** A judgement main can act on: 'yes' only with the folder judged, its real path and its identity. */
function plainJudgement(judged: unknown): Judgement {
  const folder = (judged as { folder?: Partial<JudgedFolder> } | null)?.folder
  const verdict = (judged as { verdict?: unknown } | null)?.verdict

  if (verdict === 'yes' && folder && typeof folder.real === 'string' && typeof folder.dev === 'bigint' && typeof folder.ino === 'bigint') {
    return { verdict: 'yes', folder: { real: folder.real, dev: folder.dev, ino: folder.ino } }
  }

  if (verdict === 'setting-up') {
    return { verdict: 'setting-up' }
  }

  return (judged as { because?: unknown } | null)?.because === 'workspace-holds-own'
    ? { verdict: 'no', because: 'workspace-holds-own' }
    : { verdict: 'no' }
}

/** Conversations whose folder main keeps, across every relay of this main process: more drops the oldest. */
const MOST_RECORDED = 4096
/** Replies one relay waits for to learn a conversation's folder: more drops the oldest. */
const MOST_AWAITED = 256

/** The key of a JSON-RPC id, a number and a string kept apart. */
const idKey = (id: number | string) => `${typeof id}:${id}`

export const REFUSAL = { code: -32003, message: 'Not on the list of what this app may send to its engine.' }

/** JOYBOT: brief 275, slice 3, step 1. While main cannot read the Workspaces, a conversation cannot start: the Owner's
 *  words (ledger, 30 November 2026, answer 3). */
const STILL_SETTING_UP_REFUSAL = { code: -32003, message: STILL_SETTING_UP }

/** A folder main does not let a conversation work in (review 292, point 9): words a person can act on, the Owner's to
 *  give (FOLDER_REFUSED). */
const FOLDER_REFUSAL = { code: -32003, message: FOLDER_REFUSED }

/** A listed Workspace's own folder that main's refusal turns down (the orchestrator, after send-back 1). */
const WORKSPACE_HOLDS_OWN_REFUSAL = { code: -32003, message: WORKSPACE_HOLDS_OWN }

/** The words for a folder main does not let a conversation work in. */
const folderRefusal = (judged: Judgement) => ('because' in judged && judged.because === 'workspace-holds-own' ? WORKSPACE_HOLDS_OWN_REFUSAL : FOLDER_REFUSAL)

/** A frame the list cannot read: the window's own client never sends one, so the relay is closed. */
const UNREADABLE: ReadonlySet<SocketDoorAnswer['why']> = new Set(['not-json', 'not-an-object', 'batch', 'spelling'])

const REFUSED_WHY: Partial<Record<NonNullable<SocketDoorAnswer['why']>, string>> = {
  'not-listed': 'not on the list',
  params: 'arguments not on the list',
  answer: 'an answer not on the list'
}

/** Where and how main dials the engine's socket at `path` with `ticket`: no Origin, the ticket in the subprotocol. The
 *  relay dials so for the window; the approval door (brief 282) dials its own connection the same way. */
export function engineDial(baseUrl: string, ticket: string, path = '/api/ws'): { url: string; protocols: string[] } {
  return { url: new URL(path, baseUrl.replace(/^http/, 'ws')).toString(), protocols: [RELAY_PROTOCOL, `${TICKET_PROTOCOL}${ticket}`] }
}

const sizeOf = (data: Frame) => (typeof data === 'string' ? Buffer.byteLength(data) : data.byteLength)

/** A code a client may send when it closes (1000, or 3000 to 4999); anything else becomes 1000. */
const closeCode = (code: unknown) =>
  typeof code === 'number' && Number.isInteger(code) && (code === 1000 || (code >= 3000 && code <= 4999)) ? code : 1000

/** A close frame holds a reason of 123 bytes at most: cut by bytes, at a whole character (review 285, finding 3). */
function closeReason(reason: unknown): string {
  if (typeof reason !== 'string') {return ''}
  let out = ''
  let bytes = 0

  for (const character of reason) {
    // A half of a pair is not a character: it is left out.
    if (character.length === 1 && /[\ud800-\udfff]/.test(character)) {continue}
    const size = Buffer.byteLength(character)

    if (bytes + size > 123) {break}
    out += character
    bytes += size
  }

  return out
}

/** A frame as the window may send one: text, bytes, or a view of bytes. Anything else is not a frame. */
function frameOf(message: unknown): Frame | null {
  if (!message || typeof message !== 'object' || (message as { t?: unknown }).t !== 'send') {
    return null
  }

  const data = (message as { data?: unknown }).data

  if (typeof data === 'string' || data instanceof ArrayBuffer) {
    return data
  }

  if (!ArrayBuffer.isView(data)) {
    return null
  }

  // A view of shared memory is copied: the engine is sent bytes, never a buffer another thread can still change.
  return data.buffer instanceof ArrayBuffer
    ? (data as ArrayBufferView<ArrayBuffer>)
    : new Uint8Array(data.buffer, data.byteOffset, data.byteLength).slice()
}

export function createSocketRelay(deps: {
  dial: (url: string, protocols: string[]) => EngineSocket
  log: (line: string) => void
  now?: () => number
  /** JOYBOT: brief 275, slice 2 (the Owner's decision 2). Whether the engine may read the file a frame names (socket-door.ts
   *  ENGINE_READ_PATHS): main.ts asks the file doors' refusal (fs-ipc.ts refuseEngineRead). Without it, none passes. */
  engineReadable?: (target: string) => Promise<boolean>
  /** JOYBOT: brief 275, slice 3, step 1. Whether a conversation may work in the folder a frame names (socket-door.ts
   *  WORK_FOLDER_PARAMS), and whether a conversation's recorded folder is still the one judged (`again`): main.ts asks
   *  work-folders.ts. Without it, no frame that names a folder passes. */
  workFolders?: { judge: (folder: string) => Promise<Judgement>; again: (folder: JudgedFolder) => Promise<Judgement> }
  /** How long a check may take (CHECK_LIMIT_MS); tests shorten it. */
  checkLimitMs?: number
  /** JOYBOT: brief 282, slice 1. A read-only look at each text frame the ENGINE sends the window, with the label the
   *  relay was reserved with (approval-door.ts learns there that a card may wait). Never the window's frames, never
   *  bytes; it cannot change what the window receives, and its failure is ignored. */
  observe?: (label: string, text: string) => void
}) {
  const now = deps.now ?? Date.now
  const limit = deps.checkLimitMs ?? CHECK_LIMIT_MS
  const readable = (target: string) => within(() => readableBy(deps.engineReadable)(target), limit, false, false)
  const NO: Judgement = { verdict: 'no' }
  const SETTING_UP: Judgement = { verdict: 'setting-up' }

  const judge = (folder: string) =>
    within(() => (deps.workFolders ? deps.workFolders.judge(folder) : NO), limit, SETTING_UP, NO).then(plainJudgement)

  const again = (folder: JudgedFolder) =>
    within(() => (deps.workFolders ? deps.workFolders.again(folder) : NO), limit, SETTING_UP, NO).then(plainJudgement)

  // JOYBOT: brief 275, slice 3 (review 292, finding 1). Each conversation's folder as main judged it, learnt from the
  // engine's reply to the create, the move, the branch or the resume that named it; shared by every relay, so a second
  // window or a reconnect is judged the same. A promise while a resume's folder is being judged.
  const recorded = new Map<string, Promise<JudgedFolder | null>>()

  const record = (session: unknown, folder: Promise<JudgedFolder | null>, replace = true) => {
    if (typeof session !== 'string' || session === '' || (!replace && recorded.has(session))) {return}
    recorded.delete(session)
    recorded.set(session, folder)

    if (recorded.size > MOST_RECORDED) {recorded.delete(recorded.keys().next().value as string)}
    void folder.then(found => {
      if (!found && recorded.get(session) === folder) {recorded.delete(session)}
    })
  }

  const pending = new Map<string, Pending>()
  const live = new Map<number, Set<() => void>>()

  const log = (line: string) => {
    try {
      deps.log(`[socket-relay] ${line}`)
    } catch {
      // The log never stands in the way of the socket.
    }
  }

  const sweep = () => {
    for (const [nonce, entry] of pending) {if (entry.expires <= now()) {pending.delete(nonce)}}
  }

  return {
    /** A relay for this window to the engine's socket at `path` (the main socket unless a voice stream is named), with
     *  `ticket` kept here: the address the window is handed. `label` (brief 282): which engine and profile it reaches,
     *  for `observe`; '' is not observed. */
    reserve(baseUrl: string, ticket: string, webContentsId: number, label = '', path = '/api/ws'): string {
      if (!RELAYED_PATHS.has(path)) {throw new Error('Not a relayed socket')}
      sweep()

      let mine = 0

      for (const entry of pending.values()) {if (entry.webContentsId === webContentsId) {mine++}}

      if (mine >= MOST_PENDING_PER_WINDOW) {throw new Error('Too many pending gateway relays')}
      const nonce = crypto.randomUUID()
      pending.set(nonce, { baseUrl, path, ticket, webContentsId, expires: now() + LIFETIME_MS, label })
      const url = new URL(path, baseUrl.replace(/^http/, 'ws'))
      url.searchParams.set('native_dial', nonce)
      url.searchParams.set('relay', '1')

      return url.toString()
    },

    /** Opens the relay `nonce` names for the window that asked, on `port`. One use; false when it is not that window's,
     *  is spent or has run out (the port is then left to the caller). */
    open(nonce: unknown, webContentsId: number, port: RelayPort): boolean {
      sweep()
      const entry = typeof nonce === 'string' ? pending.get(nonce) : undefined

      if (typeof nonce === 'string') {pending.delete(nonce)}

      if (!entry || entry.webContentsId !== webContentsId) {
        log('refused a relay that is not this window\'s, is spent or ran out')

        return false
      }

      if ((live.get(webContentsId)?.size ?? 0) >= MOST_LIVE_PER_WINDOW) {
        log('refused a relay: this window has too many open')

        return false
      }

      relay(entry, port, webContentsId)

      return true
    },

    /** Closes every open relay of a window (it reloaded or went away). */
    closeFor(webContentsId: number): void {
      for (const close of [...(live.get(webContentsId) ?? [])]) {close()}
    }
  }

  function relay(entry: Pending, port: RelayPort, webContentsId: number) {
    // The main socket is judged by the list; a voice stream carries sound and passes unread.
    const door = entry.path === '/api/ws'
    const logged = new Set<string>()
    // The engine's requests to this window still open, id → kind, learnt from the engine's own frames on this relay
    // only (brief 275, slice 2: the orchestrator's condition on answers). An answer spends its id.
    const openRequests = new Map<string, string>()
    let ended = false
    // Frames held while main checks a file or a folder, by lane: one conversation's frames keep their order behind a held
    // one; another conversation's, a stop and an answer do not wait (review 292, point 4).
    const lanes = new Map<string, { tail: Promise<void>; waiting: number }>()
    let held = 0
    let fresh = 0
    // The window's requests whose reply teaches main a conversation's folder, by id.
    type Awaited =
      | { kind: 'branch'; parent: Promise<JudgedFolder | null> }
      | { kind: 'create'; folder: JudgedFolder }
      | { kind: 'resume' }
      | { kind: 'workspace'; folder: JudgedFolder; session: string }
    const awaited = new Map<string, Awaited>()
    let queued: Frame[] = []
    let queuedBytes = 0
    let socket: EngineSocket | null = null

    const forget = () => {
      const set = live.get(webContentsId)
      set?.delete(stop)

      if (set && set.size === 0) {live.delete(webContentsId)}
    }

    /** The end of the relay, once: the window is told how, its port closed, the engine's socket closed. */
    const end = (told: RelayMessage | null, code = 1000, reason = '') => {
      if (ended) {return}
      ended = true
      forget()
      queued = []

      try {
        if (told) {port.post(told)}
      } catch {
        // A window already gone.
      }

      try {
        port.close()
      } catch {
        // Already closed.
      }

      // Node's WebSocket takes only 1000 or 3000 to 4999 from a client, and a reason of 123 bytes. A socket that will not
      // take the reason is closed without it, so a close never leaves the engine's socket open (review 285, finding 3).
      const closing = closeCode(code)
      const why = closeReason(reason)

      for (const close of [() => socket?.close(closing, why), () => socket?.close(closing), () => socket?.close()]) {
        try {
          close()

          break
        } catch {
          // Try the next, plainer close.
        }
      }
    }

    function stop() {
      end({ t: 'close', code: 1001, reason: 'window closed', wasClean: true }, 1001)
    }

    const set = live.get(webContentsId) ?? new Set()
    set.add(stop)
    live.set(webContentsId, set)

    port.onClose(() => {
      if (!ended) {end(null, 1001)}
    })

    port.onMessage(message => {
      if (ended) {return}

      if (message && typeof message === 'object' && (message as { t?: unknown }).t === 'close') {
        const { code, reason } = message as { code?: unknown; reason?: unknown }
        const sent = closeCode(code)
        end({ t: 'close', code: sent, reason: closeReason(reason), wasClean: true }, sent, closeReason(reason))

        return
      }

      const frame = frameOf(message)

      if (frame !== null) {fromWindow(frame)}
    })

    /** Once per kind of refusal and relay: a plain method name (socket-door.ts PLAIN_METHOD) and why, never a value. */
    const logOnce = (line: string) => {
      if (logged.has(line)) {return}
      logged.add(line)
      log(line)
    }

    /** A refusal, once, and at most MOST_LOGGED of them per relay: a script sending made-up names writes one more line. */
    let refusalsLogged = 0

    const logRefusal = (line: string) => {
      if (logged.has(line) || refusalsLogged > MOST_LOGGED) {return}
      refusalsLogged++
      logOnce(refusalsLogged > MOST_LOGGED ? 'more refusals on this relay, not logged' : line)
    }

    /** A frame from the window. The checks stand first, before anything is sent or queued. */
    function fromWindow(frame: Frame) {
      if (sizeOf(frame) > MOST_FRAME_BYTES) {
        logOnce('closed a relay: a frame too large')
        end({ t: 'close', code: 1009, reason: 'a frame too large', wasClean: false }, 1000)

        return
      }

      if (door) {
        const pass = typeof frame === 'string' ? socketDoorPass(frame, id => openRequests.get(id)) : null

        if (!pass || pass.send === undefined) {
          refuse(pass)

          return
        }

        // An answer, once: its request leaves the open set as it goes.
        if (pass.answer.method === null && typeof pass.id === 'string') {openRequests.delete(pass.id)}
        frame = pass.send

        // A stop or an answer the engine waits for goes at once, whatever is held.
        if (pass.urgent) {
          toEngine(frame)

          return
        }

        // A frame that names a file for the engine to read or a folder for a conversation to work in, or that runs in a
        // conversation whose folder main recorded, waits for main's check; the frames of that conversation after it wait
        // behind it, so none overtakes another. A new conversation's frame has a lane of its own.
        const kept = pass.runs && pass.session !== undefined ? recorded.get(pass.session) : undefined
        const checks = pass.reads !== undefined || pass.worksIn !== undefined || kept !== undefined
        const lane = pass.session ?? (checks ? `\u0000new${++fresh}` : '')

        if (checks || lanes.has(lane)) {
          hold(frame, pass, lane, kept)

          return
        }

        expect(pass, null)
      }

      toEngine(frame)
    }

    /** Remembers a request whose reply teaches main a conversation's folder (`learnt`). */
    function expect(pass: ReturnType<typeof socketDoorPass>, judged: JudgedFolder | null) {
      if (pass.id === null || !pass.learns) {return}
      let what: Awaited | null = null

      if (pass.learns === 'resume') {what = { kind: 'resume' }}

      if (pass.learns === 'create' && judged) {what = { kind: 'create', folder: judged }}

      if (pass.learns === 'workspace' && judged && pass.session !== undefined) {what = { kind: 'workspace', folder: judged, session: pass.session }}
      const parent = pass.learns === 'branch' && pass.session !== undefined ? recorded.get(pass.session) : undefined

      if (parent) {what = { kind: 'branch', parent }}

      if (!what) {return}
      awaited.set(idKey(pass.id), what)

      if (awaited.size > MOST_AWAITED) {awaited.delete(awaited.keys().next().value as string)}
    }

    function hold(frame: Frame, pass: ReturnType<typeof socketDoorPass>, lane: string, kept: Promise<JudgedFolder | null> | undefined) {
      if (held >= MOST_HELD) {
        logOnce('closed a relay: too many frames waiting on a check')
        end({ t: 'close', code: 1008, reason: 'too many frames waiting on a check', wasClean: false }, 1000)

        return
      }

      held++
      const line = lanes.get(lane) ?? { tail: Promise.resolve(), waiting: 0 }
      line.waiting++
      lanes.set(lane, line)

      const verdict = Promise.all([
        pass.reads === undefined ? true : readable(pass.reads),
        pass.worksIn === undefined ? null : judge(pass.worksIn),
        kept === undefined ? null : kept.then(folder => (folder ? again(folder) : null), () => NO)
      ])

      line.tail = line.tail.then(async () => {
        const [passes, works, still] = await verdict
        held--
        line.waiting--

        if (line.waiting === 0 && lanes.get(lane) === line) {lanes.delete(lane)}

        if (ended) {return}

        const refused = !passes
          ? { why: 'a file main does not let the engine read', error: REFUSAL }
          : works && works.verdict !== 'yes'
            ? works.verdict === 'setting-up'
              ? { why: 'main could not read the Workspaces yet', error: STILL_SETTING_UP_REFUSAL }
              : { why: 'a folder main does not let a conversation work in', error: folderRefusal(works) }
            : still && still.verdict !== 'yes'
              ? still.verdict === 'setting-up'
                ? { why: 'main could not read the Workspaces yet', error: STILL_SETTING_UP_REFUSAL }
                : { why: 'its conversation\'s folder is no longer the one main judged', error: folderRefusal(still) }
              : null

        if (!refused) {
          // The engine is handed the real path main judged, never the typed one (review 292, finding 1).
          const judged = works?.verdict === 'yes' ? works.folder : null
          expect(pass, judged)
          toEngine(judged && pass.sendWith ? pass.sendWith(judged.real) : frame)

          return
        }

        logRefusal(`refused ${pass.answer.method} (${refused.why})`)

        if (pass.id !== null) {
          port.post({ t: 'message', data: JSON.stringify({ jsonrpc: '2.0', id: pass.id, error: refused.error }) })
        }
      })
    }

    /** What the engine's reply to a remembered request teaches main: the conversation and the folder main judged for it.
     *  A resume's folder is judged now; a conversation main already keeps is not replaced by it. */
    function learnt(data: string) {
      if (awaited.size === 0) {return}
      let message: unknown

      try {
        message = JSON.parse(data)
      } catch {
        return
      }

      if (!message || typeof message !== 'object' || Array.isArray(message)) {return}
      const { id, result } = message as { id?: unknown; result?: unknown }

      if (typeof id !== 'string' && typeof id !== 'number') {return}
      const what = awaited.get(idKey(id))

      if (!what) {return}
      awaited.delete(idKey(id))

      if (!result || typeof result !== 'object') {return}
      const reply = result as { branched_session_id?: unknown; info?: { cwd?: unknown }; session_id?: unknown; stored_session_id?: unknown }

      if (what.kind === 'create') {
        for (const session of [reply.session_id, reply.stored_session_id]) {record(session, Promise.resolve(what.folder))}
      } else if (what.kind === 'workspace') {
        record(what.session, Promise.resolve(what.folder))
      } else if (what.kind === 'branch') {
        record(reply.branched_session_id, what.parent)
      } else if (typeof reply.info?.cwd === 'string') {
        const cwd = reply.info.cwd
        const folder = judge(cwd).then(judged => (judged.verdict === 'yes' ? judged.folder : null))

        for (const session of [reply.session_id, reply.stored_session_id]) {record(session, folder, false)}
      }
    }

    function refuse(pass: ReturnType<typeof socketDoorPass> | null) {
      if (!pass || UNREADABLE.has(pass.answer.why)) {
        logOnce('closed a relay: a frame this app cannot read')
        end({ t: 'close', code: 1008, reason: 'a frame this app cannot read', wasClean: false }, 1000)

        return
      }

      const { answer, id } = pass
      const name = answer.method === null ? 'an answer' : shapedLikeAMethod(answer.method) ? answer.method : 'a name that is not a method\'s'
      logRefusal(`refused ${name} (${REFUSED_WHY[answer.why ?? 'not-listed'] ?? 'not on the list'})`)

      // A request waits for its answer: it is told, as the engine would tell it. An answer of the window's waits for none.
      if (answer.method !== null && id !== null) {
        port.post({ t: 'message', data: JSON.stringify({ jsonrpc: '2.0', id, error: REFUSAL }) })
      }
    }

    /** What a frame of the engine's opens and closes among its requests to the window. The set is capped: a request past
     *  the cap is not answerable from this window, and the engine's own wait ends it. */
    function learn(data: string) {
      const { opened, closed } = engineRequestsIn(data)

      for (const id of closed) {openRequests.delete(id)}

      for (const [id, kind] of opened) {
        if (openRequests.size >= MOST_OPEN_REQUESTS && !openRequests.has(id)) {
          logOnce('an engine request past the cap: not answerable')

          continue
        }

        openRequests.set(id, kind)
      }
    }

    /** The one place a frame is handed to the engine's socket: the direct send and the queue's flush both come here,
     *  and only with a frame `fromWindow` already passed. */
    function sendNow(frame: Frame) {
      if (ended || !socket) {return}
      socket.send(frame)

      if ((socket.bufferedAmount ?? 0) > MOST_BUFFERED_BYTES) {
        logOnce('closed a relay: the engine is not reading')
        end({ t: 'close', code: 1009, reason: 'the engine is not reading', wasClean: false }, 1000)
      }
    }

    /** A frame for the engine: now, or after the engine answered, in order. */
    function toEngine(frame: Frame) {
      if (socket && socket.readyState === OPEN) {
        sendNow(frame)

        return
      }

      queuedBytes += sizeOf(frame)

      if (queuedBytes > MOST_QUEUED_BYTES) {
        log('closed a relay: too much sent before the engine answered')
        end({ t: 'close', code: 1009, reason: 'too much sent before the engine answered', wasClean: false }, 1000)

        return
      }

      queued.push(frame)
    }

    const target = engineDial(entry.baseUrl, entry.ticket, entry.path)

    try {
      socket = deps.dial(target.url, target.protocols)
    } catch {
      log('could not dial the engine')

      try {
        port.post({ t: 'error' })
      } catch {
        // A window already gone.
      }

      // The window's end hears the close after the error, as a socket's would.
      end({ t: 'close', code: 1006, reason: '', wasClean: false })

      return
    }

    socket.binaryType = 'arraybuffer'
    let opened = false

    socket.addEventListener('open', () => {
      if (ended) {return}
      opened = true
      port.post({ t: 'open', protocol: socket?.protocol ?? '' })

      for (const frame of queued) {sendNow(frame)}
      queued = []
      queuedBytes = 0
    })

    socket.addEventListener('message', event => {
      if (ended) {return}
      const data = event.data

      if (door && typeof data === 'string') {
        learn(data)
        learnt(data)
      }

      if (typeof data === 'string' || data instanceof ArrayBuffer) {
        port.post({ t: 'message', data })

        if (typeof data === 'string' && entry.label && deps.observe) {
          try {
            deps.observe(entry.label, data)
          } catch {
            // The observer never stands in the way of the window's frames.
          }
        }
      } else if (ArrayBuffer.isView(data)) {
        port.post({ t: 'message', data: new Uint8Array(data.buffer, data.byteOffset, data.byteLength).slice().buffer })
      }
    })

    socket.addEventListener('error', () => {
      if (ended) {return}

      try {
        port.post({ t: 'error' })
      } catch {
        // A window already gone.
      }
    })

    socket.addEventListener('close', event => {
      if (ended) {return}

      if (!opened) {log('the engine did not open the relay\'s socket')}
      end({ t: 'close', code: typeof event.code === 'number' ? event.code : 1006, reason: closeReason(event.reason), wasClean: event.wasClean === true })
    })
  }
}
