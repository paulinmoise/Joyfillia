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
import { AGENT_FOLDER_MISSING, FOLDER_REFUSED, type JudgedFolder, type Judgement, NO_FOLDER, STILL_SETTING_UP, WORKSPACE_HOLDS_OWN } from './work-folders'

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
/** JOYBOT: brief 275, slice 3 (re-review 293, N6). The bytes those frames may hold together: more closes the relay. */
const MOST_HELD_BYTES = 16 * 1024 * 1024
/** The window's requests one relay has sent the engine and not had answered: more is refused (re-review 293, N2, N6). */
const MOST_IN_FLIGHT = 4096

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

/** JOYBOT: brief 275, part B, slice 5. How long main waits to ask the engine itself for a conversation's folder (a
 *  connection of its own, opened, and its `session.resume` answered): longer than a check, shorter than the Approval
 *  door's own waits (approval-door.ts CONNECT_MS, CALL_MS). Past it, the yes waiting on it does not go. */
const ASK_LIMIT_MS = 10_000

/** JOYBOT: send-back 1 of part B, F3 (review 298). Conversations main asks the engine about at once, on connections of
 *  its own, across every relay. Asks about one conversation are one ask: the others wait on it. Send-back 2, S1 (review
 *  299): one more waits for a free ask, within the caps on held frames, for ASK_LIMIT_MS at most; then it is refused
 *  with words. The relay is never closed for it. */
const MOST_ASKS = 4

/** Proposed to the Owner (send-back 2 of part B, S2): what a yes reads when the card it answers no longer waits in its
 *  conversation, asked twice of the engine (answered meanwhile, or ended). */
export const CARD_GONE = 'This request is no longer waiting. Open its conversation to see where it stands.'
const CARD_GONE_REFUSAL = { code: -32003, message: CARD_GONE }

/** What a frame that runs something in its conversation is judged: a judgement of its folder, or main's own refusals.
 *  'busy': main asks about as many conversations as it may at once (F3). 'card': a yes names a card that does not wait
 *  in its conversation (F1; words of its own, send-back 2, S2). 'unnamed': a yes names no card, which the window's own
 *  client never sends. */
type Ruled = Judgement | { verdict: 'busy' } | { verdict: 'card' } | { verdict: 'unnamed' }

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

  const because = (judged as { because?: unknown } | null)?.because

  return because === 'workspace-holds-own' || because === 'agent-folder' ? { verdict: 'no', because } : { verdict: 'no' }
}

/** Conversations whose folder main keeps, across every relay of this main process. None is ever dropped: at the cap, a
 *  frame that would need a new record is refused (re-review 293, N3). */
const MOST_RECORDED = 65_536
/** Replies one relay waits for to learn a conversation's folder: more is refused, never dropped (re-review 293, N6). */
const MOST_AWAITED = 256

/** JOYBOT: brief 275, slice 3 (re-review 293, N5). The frames a stop or a cancel drops when it overtakes them: a person's
 *  message, a correction, a command typed in the composer. */
const TURNS: ReadonlySet<null | string> = new Set(['prompt.submit', 'session.steer', 'slash.exec'])
const STOPS: ReadonlySet<null | string> = new Set(['session.interrupt', 'prompt.cancel'])

/** Proposed to the Owner (review 294, finding 4): what a request reads when it finds main's waits full (requests in
 *  flight, replies awaited, an id already in flight), and when main keeps as many conversations as it can. */
export const TOO_MUCH_AT_ONCE = 'Joyfillia has too much to do at once. Wait a moment, then try again.'
export const RESTART_FOR_MORE = 'Joyfillia has opened too many conversations since it started. Restart Joyfillia to start a new one.'

/** Proposed to the Owner (re-review 293, N5): what the window is told of a message a stop overtook, which never ran. */
export const STOPPED_BEFORE_SENT = 'Stopped before it was sent.'
const STOPPED = { code: -32003, message: STOPPED_BEFORE_SENT }
const BUSY = { code: -32003, message: TOO_MUCH_AT_ONCE }
const RESTART = { code: -32003, message: RESTART_FOR_MORE }

/** What main keeps of a conversation's folder: the path the engine answered (null when it answered none), and the
 *  folder's identity when main judged it a Workspace's own or a copy. */
interface Kept {
  path: null | string
  folder: JudgedFolder | null
}

/** The engine's revision in a reply (gateway/session_controls.py resume, hermes_state_runtime.py mutate): 0 without. */
const revisionOf = (reply: { revision?: unknown }) =>
  typeof reply.revision === 'number' && Number.isFinite(reply.revision) ? reply.revision : 0

/** The key of a JSON-RPC id, a number and a string kept apart. */
const idKey = (id: number | string) => `${typeof id}:${id}`

/** The Owner's words (ledger, 30 November 2026, sixteen answers, 5): what a person reads when the window may not send something. */
export const REFUSAL = { code: -32003, message: 'Joyfillia does not allow this from its window.' }

/** JOYBOT: brief 275, slice 3, step 1. While main cannot read the Workspaces, a conversation cannot start: the Owner's
 *  words (ledger, 30 November 2026, answer 3). */
const STILL_SETTING_UP_REFUSAL = { code: -32003, message: STILL_SETTING_UP }

/** A folder main does not let a conversation work in (review 292, point 9): words a person can act on, the Owner's to
 *  give (FOLDER_REFUSED). */
const FOLDER_REFUSAL = { code: -32003, message: FOLDER_REFUSED }

/** A listed Workspace's own folder that main's refusal turns down (the orchestrator, after send-back 1). */
const WORKSPACE_HOLDS_OWN_REFUSAL = { code: -32003, message: WORKSPACE_HOLDS_OWN }

/** An Agent's own folder that main turns down (review 295, point 4): the Owner's folder sentence (sixteen answers, 14). */
const AGENT_FOLDER_REFUSAL = { code: -32003, message: AGENT_FOLDER_MISSING }

/** JOYBOT: brief 275, step 3, slice 4. A new conversation that names no folder: words about a folder, the
 *  Owner's (NO_FOLDER; sixteen answers, 16), never the list's own words. */
const NO_FOLDER_REFUSAL = { code: -32003, message: NO_FOLDER }

/** The words for a folder main does not let a conversation work in. */
function folderRefusal(judged: Judgement) {
  const because = 'because' in judged ? judged.because : undefined

  return because === 'workspace-holds-own' ? WORKSPACE_HOLDS_OWN_REFUSAL : because === 'agent-folder' ? AGENT_FOLDER_REFUSAL : FOLDER_REFUSAL
}

/** JOYBOT: brief 275, step 4, part B, slice 5. The sentence a person reads for a judgement, or null for a yes: one place,
 *  so main's Approval door (approval-door.ts, brief 282) and the relay say the same thing. */
export function folderWords(judged: Judgement): null | string {
  return judged.verdict === 'yes' ? null : judged.verdict === 'setting-up' ? STILL_SETTING_UP : folderRefusal(judged).message
}

/** A frame the list cannot read: the window's own client never sends one, so the relay is closed. */
const UNREADABLE: ReadonlySet<SocketDoorAnswer['why']> = new Set(['not-json', 'not-an-object', 'batch', 'spelling', 'id'])

const REFUSED_WHY: Partial<Record<NonNullable<SocketDoorAnswer['why']>, string>> = {
  'not-listed': 'not on the list',
  params: 'arguments not on the list',
  answer: 'an answer not on the list',
  'no-folder': 'a new conversation with no folder'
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

/** JOYBOT: brief 275, slice 3, step 1, and step 4, part A. What the relay asks of main's folders (work-folders.ts). */
export interface RelayWorkFolders {
  judge: (folder: string) => Promise<Judgement>
  again: (folder: JudgedFolder) => Promise<Judgement>
  /** An Agent's own folder that was deleted, made again by the add-on and judged afresh (work-folders.ts `remade`).
   *  Without it, a deleted folder stays refused. */
  remade?: (folder: string) => Promise<Judgement>
}

/** JOYBOT: brief 275, step 4, part A, send-back 1. main.ts makes its folders after the relay, so it hands them over
 *  through this, asked for at each use. Every member is required here: an adapter written by hand in main.ts left out
 *  `remade`, and on the real app an Agent's deleted folder was refused and never made again. */
export function relayWorkFolders(get: () => Required<RelayWorkFolders>): Required<RelayWorkFolders> {
  return {
    judge: folder => get().judge(folder),
    again: folder => get().again(folder),
    remade: folder => get().remade(folder)
  }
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
  workFolders?: RelayWorkFolders
  /** How long a check may take (CHECK_LIMIT_MS); tests shorten it. */
  checkLimitMs?: number
  /** JOYBOT: brief 275, part B, slice 5 (the orchestrator's ruling of 5 December 2026). Main's own connection to the
   *  engine a relay's `label` names: the Approval door's connector (approval-door.ts approvalConnector `connect`), never
   *  the window's socket. Asked for a yes in a conversation main keeps no record of. Without it, such a yes does not go. */
  connectOwn?: (label: string) => Promise<EngineSocket>
  /** How long that ask may take (ASK_LIMIT_MS); tests shorten it. */
  askLimitMs?: number
  /** How many conversations main keeps the folder of (MOST_RECORDED); tests lower it. */
  mostRecorded?: number
  /** JOYBOT: brief 282, slice 1. A read-only look at each text frame the ENGINE sends the window, with the label the
   *  relay was reserved with (approval-door.ts learns there that a card may wait). Never the window's frames, never
   *  bytes; it cannot change what the window receives, and its failure is ignored. */
  observe?: (label: string, text: string) => void
}) {
  const now = deps.now ?? Date.now
  const limit = deps.checkLimitMs ?? CHECK_LIMIT_MS
  const askLimit = deps.askLimitMs ?? ASK_LIMIT_MS
  const mostRecorded = deps.mostRecorded ?? MOST_RECORDED
  const readable = (target: string) => within(() => readableBy(deps.engineReadable)(target), limit, false, false)
  const NO: Judgement = { verdict: 'no' }
  const SETTING_UP: Judgement = { verdict: 'setting-up' }

  const judge = (folder: string) =>
    within(() => (deps.workFolders ? deps.workFolders.judge(folder) : NO), limit, SETTING_UP, NO).then(plainJudgement)

  const again = (folder: JudgedFolder) =>
    within(() => (deps.workFolders ? deps.workFolders.again(folder) : NO), limit, SETTING_UP, NO).then(plainJudgement)

  const remade = (folder: string) =>
    within(() => (deps.workFolders?.remade ? deps.workFolders.remade(folder) : NO), limit, SETTING_UP, NO).then(plainJudgement)

  // JOYBOT: brief 275, slice 3 (review 292, finding 1; re-review 293, N1 to N3). Each conversation's folder as the
  // ENGINE answered it (`info.cwd` of a create or a resume, `cwd` of a move, its parent's for a branch), judged by main
  // like any folder; never the window's request. Shared by every relay, so a second window or a reconnect is judged the
  // same. `revision` is the engine's revision of that answer: a newer answer may replace an older one, a create never
  // replaces, and an exact retry of an old move (which returns its old receipt, gateway/session_mutations.py) is older.
  // `kept` is a promise while the folder is being judged. Every create, resume and move is recorded, its folder passing
  // or not (brief 275, step 4, part B, slice 1); a null would mean "not recorded", and the entry goes.
  const recorded = new Map<string, { revision: number; kept: Promise<Kept | null> }>()

  const keep = (session: unknown, revision: number, kept: Promise<Kept | null>, replaces: 'never' | 'older') => {
    if (typeof session !== 'string' || session === '') {return}
    const had = recorded.get(session)

    if (had && (replaces === 'never' || revision <= had.revision)) {return}
    const entry = { revision, kept }
    recorded.set(session, entry)
    void kept.then(found => {
      if (!found && recorded.get(session) === entry) {recorded.delete(session)}
    })
  }

  /** The folder the engine answered, judged: kept with its identity when it passes; when it does not, kept as the path to
   *  judge again, so the conversation is refused until it passes; with no folder, kept as nothing to judge (refused). */
  const judgedAnswer = (cwd: unknown): Promise<Kept> => {
    if (typeof cwd !== 'string') {return Promise.resolve({ path: null, folder: null })}

    return judge(cwd).then(judged => (judged.verdict === 'yes' ? { path: cwd, folder: judged.folder } : { path: cwd, folder: null }))
  }

  /** What a conversation's recorded folder says now: its identity judged again, or its path judged afresh (then its
   *  identity is kept), or no. An Agent's own folder that fails is made again by the add-on and judged afresh (brief 275,
   *  step 4, part A: the person's turn is the click); a folder that passes then is recorded in its place. Only an Agent's
   *  (`because: 'agent-folder'`): a Workspace's folder deleted and made again by anyone stays refused. */
  const stillThere = async (session: string, entry: { kept: Promise<Kept | null> }, kept: Kept): Promise<Judgement> => {
    const target = kept.folder?.real ?? kept.path

    if (target === null) {return NO}
    const now = kept.folder ? await again(kept.folder) : await judge(target)
    const judged = now.verdict === 'no' && now.because === 'agent-folder' ? await remade(target) : now

    if (judged.verdict === 'yes' && (judged !== now || !kept.folder) && recorded.get(session) === entry) {
      entry.kept = Promise.resolve({ path: kept.path ?? target, folder: judged.folder })
    }

    return judged
  }

  /** JOYBOT: brief 275, step 4, part B, slice 5 (the orchestrator's go of 5 December 2026). Whether something may run
   *  now in conversation `sessionId`: what main's own Approval door (approval-door.ts, brief 282) asks before it sends a
   *  yes. A conversation main keeps is judged by its record (`stillThere`: again, and an Agent's deleted folder made
   *  again), whatever `engineCwd` says. One it does not keep is judged by `engineCwd`, the folder the ENGINE answered on
   *  main's own connection (its `session.resume`'s `info.cwd`), never a folder from the window; it is then recorded as a
   *  resume is (slice 1), older than any answer a window's relay learns, so the window's own resume replaces it. At the
   *  cap it is judged without being kept. No folder, or one that fails: no. Each check is bounded (`within`); never
   *  rejects. */
  async function mayRun(sessionId: string, engineCwd: unknown): Promise<Judgement> {
    try {
      if (typeof sessionId !== 'string' || sessionId === '') {return NO}
      let entry = recorded.get(sessionId)

      if (!entry) {
        const fresh = judgedAnswer(engineCwd)

        if (recorded.size >= mostRecorded) {return await stillThere(sessionId, { kept: fresh }, await fresh)}
        keep(sessionId, -1, fresh, 'older')
        entry = recorded.get(sessionId)

        if (!entry) {return NO}
      }

      const kept = await entry.kept

      return kept ? await stillThere(sessionId, entry, kept) : NO
    } catch {
      return NO
    }
  }

  let asks = 0

  type Asked = { result: Record<string, unknown>; cards: string[] } | 'error' | 'unreachable'

  /** JOYBOT: brief 275, part B, slice 5 (the orchestrator's ruling of 5 December 2026). What the engine answers for
   *  conversation `sessionId`, asked as main's Approval door asks (approval-door.ts `send`): on a connection of main's
   *  own (`connectOwn`), `session.resume` with `omit_messages`, then dropped, never detached. With `cards` (send-back 1
   *  of part B, F1), then `approval.pending` for the conversation the engine answered: the cards waiting there, by the id
   *  the engine finds each by (gateway/session_ancillary.py lists `request_id`, which is the canonical `prompt_id`).
   *  `{ result, cards }` when it answered (no list of cards: none), 'error' when the resume was answered with an error,
   *  'unreachable' with no connection, no reply, or none within `askLimit`. Never rejects; the connection
   *  is always closed. */
  const engineAnswer = (label: string, sessionId: string, profile: string | undefined, cards: boolean) =>
    new Promise<Asked>(resolve => {
      let socket: EngineSocket | null = null
      let done = false
      const id = `main-asks-${++asks}`
      const listId = `${id}-cards`
      let resumed: null | Record<string, unknown> = null
      const routed = profile === undefined ? {} : { profile }

      const finish = (answer: Asked) => {
        if (done) {return}
        done = true
        clearTimeout(timer)

        try {
          socket?.close(1000)
        } catch {
          // Already closed.
        }

        resolve(answer)
      }

      const timer = setTimeout(() => finish('unreachable'), askLimit)

      if (!deps.connectOwn || !label) {
        finish('unreachable')

        return
      }

      const ask = (frame: Record<string, unknown>) => {
        try {
          socket?.send(JSON.stringify({ jsonrpc: '2.0', ...frame }))
        } catch {
          finish('unreachable')
        }
      }

      const resume = () => ask({ id, method: 'session.resume', params: { session_id: sessionId, omit_messages: true, ...routed } })
      const record = (value: unknown) => (value && typeof value === 'object' && !Array.isArray(value) ? (value as Record<string, unknown>) : null)

      Promise.resolve()
        .then(() => deps.connectOwn!(label))
        .then(opened => {
          // A connection that comes after the limit is closed at once.
          if (done) {
            try {
              opened.close(1000)
            } catch {
              // Already closed.
            }

            return
          }

          socket = opened

          opened.addEventListener('message', event => {
            try {
              const frame = typeof event?.data === 'string' ? JSON.parse(event.data) : null

              if (!frame || (frame.id !== id && (frame.id !== listId || !resumed))) {return}
              const result = record(frame.result)

              // No list of cards (the conversation has none live): no card waits there.
              if (!result) {
                finish(frame.id === listId && resumed ? { result: resumed, cards: [] } : 'error')

                return
              }

              if (frame.id === id && cards) {
                resumed = result
                const answered = typeof result.session_id === 'string' && result.session_id !== '' ? result.session_id : sessionId
                ask({ id: listId, method: 'approval.pending', params: { session_id: answered, ...routed } })

                return
              }

              if (frame.id === id) {
                finish({ result, cards: [] })

                return
              }

              const listed = Array.isArray(result.approvals) ? result.approvals : null

              finish({ result: resumed ?? result, cards: (listed ?? []).map(card => record(card)?.request_id).filter((card): card is string => typeof card === 'string' && card !== '') })
            } catch {
              // A frame main cannot read is not its answer.
            }
          })
          opened.addEventListener('close', () => finish('unreachable'))
          opened.addEventListener('error', () => finish('unreachable'))

          if (opened.readyState === 1) {resume()} else {opened.addEventListener('open', resume)}
        }, () => finish('unreachable'))
    })

  // The asks on main's own connections now, by what is asked (F3): one per conversation, profile and kind, shared.
  // `running` counts them: at most MOST_ASKS. `freed` wakes, in turn, what waits for one.
  const asking = new Map<string, Promise<Asked>>()
  let running = 0
  const freed: (() => void)[] = []
  const BUSY_RULED: Ruled = { verdict: 'busy' }
  const CARD_RULED: Ruled = { verdict: 'card' }

  /** True when an ask is free before `until`; false at `until`. */
  const freeBy = (until: number) =>
    new Promise<boolean>(resolve => {
      const wake = () => {
        clearTimeout(timer)
        resolve(true)
      }

      const timer = setTimeout(() => {
        const at = freed.indexOf(wake)

        if (at >= 0) {freed.splice(at, 1)}
        resolve(false)
      }, Math.max(0, until - Date.now()))

      freed.push(wake)
    })

  /** The ask in flight for the same question, or a new one (F3). At MOST_ASKS, wait for a free ask for ASK_LIMIT_MS
   *  (S1); 'busy' then. An ask leaves `asking` as it is answered, before anyone waiting on it reads the answer. */
  const askShared = async (label: string, sessionId: string, profile: string | undefined, cards: boolean): Promise<'busy' | Asked> => {
    const key = JSON.stringify([label, sessionId, profile ?? null, cards])
    const until = Date.now() + askLimit

    for (;;) {
      const now = asking.get(key)

      if (now) {return now}

      if (running < MOST_ASKS) {break}

      if (!(await freeBy(until))) {return 'busy'}
    }

    running++
    const answer = engineAnswer(label, sessionId, profile, cards)
    asking.set(key, answer)
    void answer.then(() => {
      running--
      asking.delete(key)
      freed.shift()?.()
    })

    return answer
  }

  /** Something that runs in a conversation, asked of the engine on main's own connection (part B, slice 5; send-back 1,
   *  F2): its folder judged by mayRun and kept, so the record decides when there is one. With `cards` (F1), a yes: it
   *  goes only when every card it names waits in that conversation, as the engine lists them. 'setting-up' when the
   *  engine could not be asked; no on an error or no folder; 'busy' when main asks about too many at once. */
  const askedRun = async (label: string, sessionId: string, profile: string | undefined, cards?: readonly string[]): Promise<Ruled> => {
    if (cards !== undefined && cards.length === 0) {return { verdict: 'unnamed' }}
    let answer = await askShared(label, sessionId, profile, cards !== undefined)
    const missing = (listed: Asked) => typeof listed === 'object' && cards !== undefined && !cards.every(card => listed.cards.includes(card))

    // A card the list missed may have come after it was taken (S2): asked once more, once only. The ask it joined has
    // left `asking` by now, so this one was started after this frame arrived, and lists every card that waited then.
    if (answer !== 'busy' && missing(answer)) {answer = await askShared(label, sessionId, profile, true)}

    if (answer === 'busy') {return BUSY_RULED}

    if (answer === 'unreachable') {return SETTING_UP}

    if (answer === 'error') {return NO}

    if (missing(answer)) {return CARD_RULED}
    const info = answer.result.info

    return mayRun(sessionId, info && typeof info === 'object' ? (info as { cwd?: unknown }).cwd : undefined)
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
    mayRun,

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
    // Which engine and profile this relay reaches (brief 282): main asks that one itself for a yes it keeps no record of.
    const label = entry.label
    const logged = new Set<string>()
    // The engine's requests to this window still open, id → kind, learnt from the engine's own frames on this relay
    // only (brief 275, slice 2: the orchestrator's condition on answers). An answer spends its id.
    const openRequests = new Map<string, { kind: string; session: string | undefined }>()
    let ended = false
    // Frames held while main checks a file or a folder, by lane: one conversation's frames keep their order behind a held
    // one; another conversation's, a stop and an answer do not wait (review 292, point 4).
    // A lane's held turns, which a stop or a cancel of that conversation drops (re-review 293, N5).
    const lanes = new Map<string, { tail: Promise<void>; waiting: number; turns: Set<{ dropped: boolean }> }>()
    let held = 0
    let heldBytes = 0
    // Frames held for a judgement of what runs in their conversation: counted apart, and refused at the cap, never the
    // relay closed (send-back 1 of part B, F3).
    let heldRuns = 0
    let fresh = 0
    // A conversation's resumes sent on this relay and not yet answered (send-back 1 of part B, F2): what runs in it waits
    // for the engine's answer, so it is judged by the record that answer makes. By conversation, and by request.
    const resuming = new Map<string, Promise<void>>()
    const resumeDone = new Map<string, () => void>()
    // The window's requests sent or held and not yet answered by the engine, by id: an id in flight is not taken twice,
    // so a reply is the reply to one request (re-review 293, N2).
    const inFlight = new Set<string>()
    // The window's requests whose reply teaches main a conversation's folder, by id.
    type Awaited =
      | { kind: 'branch'; parent: string }
      | { kind: 'create' }
      | { kind: 'resume' }
      | { kind: 'workspace' }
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

      for (const done of [...resumeDone.values()]) {done()}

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
        const pass = typeof frame === 'string' ? socketDoorPass(frame, id => openRequests.get(id)?.kind, id => openRequests.get(id)?.session) : null

        if (!pass || pass.send === undefined) {
          refuse(pass)

          return
        }

        // An answer, once: its request leaves the open set as it goes.
        if (pass.answer.method === null && typeof pass.id === 'string') {openRequests.delete(pass.id)}
        frame = pass.send

        // A request: its id not already in flight, and room for it (re-review 293, N2, N3, N6).
        if (pass.answer.method !== null && pass.id !== null) {
          const full = room(pass)

          if (full) {
            refuseNow(pass, full)

            return
          }

          inFlight.add(idKey(pass.id))
        }

        // A stop or an answer the engine waits for goes at once, whatever is held. A stop or a cancel drops the turns its
        // conversation still holds: what the person stopped never runs after it (re-review 293, N5).
        if (pass.urgent) {
          if (STOPS.has(pass.answer.method) && pass.session !== undefined) {
            for (const turn of lanes.get(pass.session)?.turns ?? []) {turn.dropped = true}
          }

          // An answer that acts in its conversation (`clarify.lock`), and an Approval's yes, are judged like a turn, in a
          // lane of their own, so they never wait behind a held frame (brief 275, step 4, part A; part B, slice 5). A yes
          // that names no conversation does not go. A no is never a `yes`: it passes below.
          if (pass.yes || (pass.runs && pass.session !== undefined)) {
            const session = pass.session
            const cards = pass.yes?.cards
            hold(frame, pass, `\u0000now${++fresh}`, () => (session === undefined ? Promise.resolve(NO) : judgeRun(session, pass.yes?.profile ?? pass.profile, cards)))

            return
          }

          toEngine(frame)

          return
        }

        // A resume: what runs in its conversation after it waits for the engine's answer (F2). A move does not hold the
        // conversation's answers back (review 292, point 4): it is judged as a folder, and its reply recorded.
        if (pass.learns === 'resume' && pass.session !== undefined && pass.id !== null) {awaitAnswer(pass.session, pass.id)}

        // A frame that names a file for the engine to read or a folder for a conversation to work in, or that runs in a
        // conversation, waits for main's check; the frames of that conversation after it wait behind it, so none overtakes
        // another. A new conversation's frame has a lane of its own.
        const session = pass.session
        const runs = pass.runs && session !== undefined ? () => judgeRun(session, pass.profile) : undefined
        const checks = pass.reads !== undefined || pass.worksIn !== undefined || runs !== undefined
        const lane = pass.session ?? (checks ? `\u0000new${++fresh}` : '')

        if (checks || lanes.has(lane)) {
          hold(frame, pass, lane, runs)

          return
        }

        expect(pass)
      }

      toEngine(frame)
    }

    /** Send-back 1 of part B, F2: waits for the engine's answer to this resume of `session` before what runs in it is
     *  judged. Released when the request is answered, by the engine or by main, or the relay ends. */
    function awaitAnswer(session: string, id: number | string) {
      let release: () => void = () => {}
      const answer = new Promise<void>(resolve => { release = resolve })
      const before = resuming.get(session)
      const all = before ? Promise.all([before, answer]).then(() => undefined) : answer
      resuming.set(session, all)
      resumeDone.set(idKey(id), () => {
        resumeDone.delete(idKey(id))
        release()

        if (resuming.get(session) === all) {resuming.delete(session)}
      })
    }

    /** Whether what runs in `session` may go (send-back 1 of part B, F2; F1 for a yes's `cards`): once this relay's
     *  resumes of it are answered, by main's record when it keeps one; with none, or for a yes's cards, asked
     *  of the engine on main's own connection (`askedRun`), judged and kept. Never rejects. */
    async function judgeRun(session: string, profile: string | undefined, cards?: readonly string[]): Promise<Ruled> {
      try {
        // The engine owes the resume's answer; past ASK_LIMIT_MS, what waits on it is refused (send-back 2, N2).
        const resumed = resuming.get(session)

        if (resumed && !(await within(() => resumed.then(() => true), askLimit, false, false))) {return SETTING_UP}
        const entry = recorded.get(session)

        if (cards !== undefined || !entry) {return await askedRun(label, session, profile, cards)}
        const kept = await entry.kept

        return kept ? await stillThere(session, entry, kept) : NO
      } catch {
        return NO
      }
    }

    /** Why a request may not go now, and what the person reads, or null: its id is in flight, or a cap is reached. Each
     *  cap refuses, never drops. */
    function room(pass: ReturnType<typeof socketDoorPass>): null | { why: string; error: typeof REFUSAL } {
      if (pass.id === null) {return null}

      if (inFlight.has(idKey(pass.id))) {return { why: 'an id already in flight', error: BUSY }}

      if (inFlight.size >= MOST_IN_FLIGHT) {return { why: 'too many requests in flight', error: BUSY }}

      if (!pass.learns) {return null}

      if (awaited.size >= MOST_AWAITED) {return { why: 'too many replies awaited', error: BUSY }}

      // At the cap, a resume or a move of a conversation main already keeps adds no record. A create always names a
      // folder now (the door refuses one that does not: brief 275, slice 4), so it always needs a record.
      const keeps = pass.session !== undefined && recorded.has(pass.session) && (pass.learns === 'resume' || pass.learns === 'workspace')

      return recorded.size >= mostRecorded && !keeps ? { why: 'too many conversations recorded', error: RESTART } : null
    }

    /** A request refused before it is sent or held: the window is told why, in words a person can act on. */
    function refuseNow(pass: ReturnType<typeof socketDoorPass>, full: { why: string; error: typeof REFUSAL }) {
      logRefusal(`refused ${pass.answer.method ?? 'a request'} (${full.why})`)
      port.post({ t: 'message', data: JSON.stringify({ jsonrpc: '2.0', id: pass.id, error: full.error }) })
    }

    /** Remembers a request whose reply teaches main a conversation's folder (`learnt`). Only the request's kind: what is
     *  recorded is the engine's answer. */
    function expect(pass: ReturnType<typeof socketDoorPass>) {
      if (pass.id === null || !pass.learns) {return}

      const what: Awaited | null =
        pass.learns === 'create' ? { kind: 'create' }
          : pass.learns === 'resume' ? { kind: 'resume' }
            : pass.learns === 'workspace' ? { kind: 'workspace' }
              : pass.session !== undefined ? { kind: 'branch', parent: pass.session } : null

      if (what) {awaited.set(idKey(pass.id), what)}
    }

    /** `runs`: the judgement of what the frame runs in its conversation (`judgeRun`), started once the frame is held, so
     *  a frame refused at the cap asks the engine nothing. */
    function hold(frame: Frame, pass: ReturnType<typeof socketDoorPass>, lane: string, runs?: () => Promise<Ruled>) {
      const bytes = sizeOf(frame)

      // What waits on a judgement of its conversation is refused at the cap, in words; the relay stays open (F3).
      if (runs && (heldRuns >= MOST_HELD || heldBytes + bytes > MOST_HELD_BYTES)) {
        answered(pass.id)
        refuseNow(pass, { why: 'too many frames waiting on a check', error: BUSY })

        return
      }

      if (!runs && (held >= MOST_HELD || heldBytes + bytes > MOST_HELD_BYTES)) {
        logOnce('closed a relay: too many frames waiting on a check')
        end({ t: 'close', code: 1008, reason: 'too many frames waiting on a check', wasClean: false }, 1000)

        return
      }

      if (runs) {heldRuns++} else {held++}
      heldBytes += bytes
      const line = lanes.get(lane) ?? { tail: Promise.resolve(), waiting: 0, turns: new Set<{ dropped: boolean }>() }
      line.waiting++
      lanes.set(lane, line)
      const turn = TURNS.has(pass.answer.method) ? { dropped: false } : null

      if (turn) {line.turns.add(turn)}

      const verdict = Promise.all([
        pass.reads === undefined ? true : readable(pass.reads),
        pass.worksIn === undefined ? null : judge(pass.worksIn),
        runs ? runs() : null
      ])

      line.tail = line.tail.then(async () => {
        const [passes, works, still] = await verdict

        if (runs) {heldRuns--} else {held--}
        heldBytes -= bytes
        line.waiting--

        if (turn) {line.turns.delete(turn)}

        if (line.waiting === 0 && lanes.get(lane) === line) {lanes.delete(lane)}

        if (ended) {return}

        // A stop or a cancel of this conversation overtook it: it is not sent, and the window is told (N5).
        if (turn?.dropped) {
          answered(pass.id)
          logRefusal(`dropped ${pass.answer.method} (a stop overtook it)`)

          if (pass.id !== null) {port.post({ t: 'message', data: JSON.stringify({ jsonrpc: '2.0', id: pass.id, error: STOPPED }) })}

          return
        }

        const refused = !passes
          ? { why: 'a file main does not let the engine read', error: REFUSAL }
          : works && works.verdict !== 'yes'
            ? works.verdict === 'setting-up'
              ? { why: 'main could not read the Workspaces yet', error: STILL_SETTING_UP_REFUSAL }
              : { why: 'a folder main does not let a conversation work in', error: folderRefusal(works) }
            : still && still.verdict !== 'yes'
              ? still.verdict === 'busy'
                ? { why: 'too many conversations asked about at once', error: BUSY }
                : still.verdict === 'card'
                  ? { why: 'a yes for no card waiting in its conversation', error: CARD_GONE_REFUSAL }
                  : still.verdict === 'unnamed'
                    ? { why: 'a yes that names no card', error: REFUSAL }
                  : still.verdict === 'setting-up'
                    ? { why: 'main could not read the Workspaces yet', error: STILL_SETTING_UP_REFUSAL }
                    : { why: 'its conversation\'s folder is no longer the one main judged', error: folderRefusal(still) }
              : null

        if (!refused) {
          // The engine is handed the real path main judged, never the typed one (review 292, finding 1).
          const judged = works?.verdict === 'yes' ? works.folder : null
          expect(pass)
          toEngine(judged && pass.sendWith ? pass.sendWith(judged.real) : frame)

          return
        }

        answered(pass.id)
        logRefusal(`refused ${pass.answer.method} (${refused.why})`)

        if (pass.id !== null) {
          port.post({ t: 'message', data: JSON.stringify({ jsonrpc: '2.0', id: pass.id, error: refused.error }) })
        }
      })
    }

    /** A request of the window's is answered, by the engine or by main: its id leaves the flight. */
    function answered(id: null | number | string) {
      if (id === null) {return}
      inFlight.delete(idKey(id))
      resumeDone.get(idKey(id))?.()
    }

    /** What the engine's reply teaches main (re-review 293, N1 and N2): the reply spends its request's id, and a reply to
     *  a create, a resume, a move or a branch records the conversation's folder the ENGINE answered, judged by main. A
     *  create never replaces what main keeps; a resume or a move replaces it only with a newer revision; a branch takes
     *  its parent's record, when the branch has none. */
    function learnt(data: string) {
      if (inFlight.size === 0 && awaited.size === 0) {return}
      let message: unknown

      try {
        message = JSON.parse(data)
      } catch {
        return
      }

      if (!message || typeof message !== 'object' || Array.isArray(message) || 'method' in message) {return}
      const { id, result } = message as { id?: unknown; result?: unknown }

      if (typeof id !== 'string' && typeof id !== 'number') {return}
      answered(id)
      const what = awaited.get(idKey(id))

      if (!what) {return}
      awaited.delete(idKey(id))

      if (!result || typeof result !== 'object') {return}

      const reply = result as {
        branched_session_id?: unknown
        cwd?: unknown
        info?: { cwd?: unknown }
        revision?: unknown
        session_id?: unknown
        stored_session_id?: unknown
      }

      const revision = revisionOf(reply)

      if (what.kind === 'create' || what.kind === 'resume') {
        for (const session of new Set([reply.session_id, reply.stored_session_id])) {
          // A folder that fails is kept, to refuse: for a create (every create names one: slice 4), and for a resume
          // (brief 275, step 4, part B, slice 1): a conversation opened again in the home folder, or with no folder in the
          // reply, is recorded so that what runs there is refused; reading it, renaming and archiving it still pass.
          keep(session, revision, judgedAnswer(reply.info?.cwd), what.kind === 'create' ? 'never' : 'older')
        }
      } else if (what.kind === 'workspace') {
        keep(reply.session_id, revision, judgedAnswer(reply.cwd), 'older')
      } else {
        const parent = recorded.get(what.parent)

        // Older than any answer the engine gives about the branch itself.
        if (parent) {keep(reply.branched_session_id, -1, parent.kept, 'never')}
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
        port.post({ t: 'message', data: JSON.stringify({ jsonrpc: '2.0', id, error: answer.why === 'no-folder' ? NO_FOLDER_REFUSAL : REFUSAL }) })
      }
    }

    /** What a frame of the engine's opens and closes among its requests to the window. The set is capped: a request past
     *  the cap is not answerable from this window, and the engine's own wait ends it. */
    function learn(data: string) {
      const { opened, closed } = engineRequestsIn(data)

      for (const id of closed) {openRequests.delete(id)}

      for (const [id, kind, session] of opened) {
        if (openRequests.size >= MOST_OPEN_REQUESTS && !openRequests.has(id)) {
          logOnce('an engine request past the cap: not answerable')

          continue
        }

        openRequests.set(id, { kind, session })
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
