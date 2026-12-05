// JOYBOT: brief 275, slice 1. Main owns the engine's main socket: the window is handed a relay address that holds no
// ticket, asks main to open it, and talks to the engine through a port main relays, both ways, as it was sent. A
// stand-in engine (a `ws` server) records what reaches it; main dials it with Node's own WebSocket, as in the app.
import assert from 'node:assert/strict'
import fs from 'node:fs'
import type { IncomingMessage } from 'node:http'
import type { AddressInfo } from 'node:net'
import os from 'node:os'
import path from 'node:path'

import { afterEach, test } from 'vitest'
import { type WebSocket as EngineSocket, WebSocketServer } from 'ws'

import { createSocketRelay, engineDial, folderWords, RELAY_PROTOCOL, type RelayMessage, type RelayPort, relayWorkFolders } from './socket-relay'
import { AGENT_FOLDER_MISSING, createWorkFolders, type Judgement, NO_FOLDER } from './work-folders'

const TICKET = 'tkt-0123456789-secret'
const servers: WebSocketServer[] = []

afterEach(async () => {
  await Promise.all(servers.splice(0).map(server => new Promise(resolve => {
    for (const client of server.clients) {client.terminate()}
    server.close(resolve)
  })))
})

interface Engine {
  base: string
  dials: { url: string; protocols: string; origin?: string }[]
  sockets: EngineSocket[]
  received: (string | Buffer)[]
  closes: { code: number; reason: string }[]
  next: () => Promise<EngineSocket>
}

/** A stand-in engine: accepts the canonical protocol with a ticket beside it, as the engine does. */
async function engine(): Promise<Engine> {
  const server = new WebSocketServer({
    port: 0,
    host: '127.0.0.1',
    handleProtocols: protocols => (protocols.has(RELAY_PROTOCOL) ? RELAY_PROTOCOL : false)
  })

  servers.push(server)
  await new Promise(resolve => server.once('listening', resolve))
  const state: Engine = { base: `http://127.0.0.1:${(server.address() as AddressInfo).port}`, dials: [], sockets: [], received: [], closes: [], next: () => waiting }

  let arrive: (socket: EngineSocket) => void = () => {}
  let waiting = new Promise<EngineSocket>(resolve => { arrive = resolve })

  server.on('connection', (socket, request: IncomingMessage) => {
    state.dials.push({ url: request.url ?? '', protocols: String(request.headers['sec-websocket-protocol']), origin: request.headers.origin })
    state.sockets.push(socket)
    socket.on('message', (data, binary) => state.received.push(binary ? Buffer.from(data as Buffer) : data.toString()))
    socket.on('close', (code, reason) => state.closes.push({ code, reason: reason.toString() }))
    arrive(socket)
    waiting = new Promise<EngineSocket>(resolve => { arrive = resolve })
  })

  return state
}

/** The window's end of a port: what main posted to it, and a way to post to main. */
function windowPort() {
  const posted: RelayMessage[] = []

  let toMain: (message: unknown) => void = () => {}

  let onClose: () => void = () => {}
  let closed = false

  let notify: () => void = () => {}

  const port: RelayPort = {
    post: message => {
      posted.push(message)
      notify()
    },
    onMessage: listener => { toMain = listener },
    onClose: listener => { onClose = listener },
    close: () => {
      closed = true
      notify()
    }
  }

  const until = async (check: () => boolean, ms = 10_000) => {
    const end = Date.now() + ms

    while (!check()) {
      if (Date.now() > end) {throw new Error(`timed out; posted: ${JSON.stringify(posted.map(m => m.t))}`)}
      await new Promise<void>(resolve => {
        notify = resolve
        setTimeout(resolve, 20)
      })
    }
  }

  return {
    port,
    posted,
    send: (data: unknown) => toMain({ t: 'send', data }),
    close: (code?: number, reason?: string) => toMain({ t: 'close', code, reason }),
    gone: () => onClose(),
    isClosed: () => closed,
    until
  }
}

const relayWith = (lines: string[] = [], now?: () => number) =>
  createSocketRelay({ dial: (url, protocols) => new WebSocket(url, protocols), log: line => lines.push(line), now })

const nonceOf = (address: string) => new URL(address).searchParams.get('native_dial') as string

/** A request of the engine's to the window, as the engine writes one (tui_gateway/server_requests.py, frame). */
const request = (id: string, method: string, params: Record<string, unknown> = {}) =>
  JSON.stringify({ jsonrpc: '2.0', id, method, params: { session_id: 's', ...params } })

const answer = (id: string, result: unknown) => JSON.stringify({ jsonrpc: '2.0', id, result })

/** A frame on the list (brief 275, slice 2): `gateway.ping`, with an id and, if asked, padding of `pad` characters. */
const ping = (id: number, pad = 0) => JSON.stringify({ jsonrpc: '2.0', id, method: 'gateway.ping', ...(pad ? { params: { pad: 'p'.repeat(pad) } } : {}) })

async function until(check: () => boolean, ms = 10_000) {
  const end = Date.now() + ms

  while (!check()) {
    if (Date.now() > end) {throw new Error('timed out')}
    await new Promise(resolve => setTimeout(resolve, 10))
  }
}

test('the address the window is handed names the engine and a one-use relay, never the ticket', async () => {
  const relay = relayWith()
  const address = relay.reserve('http://127.0.0.1:5151', TICKET, 7)
  const url = new URL(address)

  assert.equal(url.protocol, 'ws:')
  assert.equal(url.host, '127.0.0.1:5151')
  assert.equal(url.pathname, '/api/ws')
  assert.equal(url.searchParams.get('relay'), '1')
  assert.match(nonceOf(address), /^[0-9a-f-]{36}$/)
  assert.deepEqual([...url.searchParams.keys()].sort(), ['native_dial', 'relay'])
  assert.ok(!address.includes(TICKET))
  assert.ok(!address.includes('ticket'))
  assert.equal(new URL(relay.reserve('https://127.0.0.1:5151', TICKET, 7)).protocol, 'wss:')
})

test('main dials the engine itself: the main socket, the ticket in the subprotocol, no Origin, no query', async () => {
  const stand = await engine()
  const relay = relayWith()
  const win = windowPort()

  assert.equal(relay.open(nonceOf(relay.reserve(stand.base, TICKET, 7)), 7, win.port), true)
  await stand.next()
  await win.until(() => win.posted.some(m => m.t === 'open'))

  assert.deepEqual(stand.dials, [{ url: '/api/ws', protocols: `${RELAY_PROTOCOL}, hermes-gateway-ticket.${TICKET}`, origin: undefined }])
  assert.deepEqual(win.posted[0], { t: 'open', protocol: RELAY_PROTOCOL })
})

test('a relay opens once, for the window it was made for, before it runs out', async () => {
  const stand = await engine()
  let clock = 1_000
  const lines: string[] = []
  const relay = relayWith(lines, () => clock)

  const once = nonceOf(relay.reserve(stand.base, TICKET, 7))
  assert.equal(relay.open(once, 8, windowPort().port), false, 'another window')
  assert.equal(relay.open(once, 7, windowPort().port), false, 'spent by the refusal: one use')

  const late = nonceOf(relay.reserve(stand.base, TICKET, 7))
  clock += 25_001
  assert.equal(relay.open(late, 7, windowPort().port), false, 'run out')

  assert.equal(relay.open('not-a-nonce', 7, windowPort().port), false)
  assert.equal(relay.open(42 as unknown as string, 7, windowPort().port), false)

  const good = nonceOf(relay.reserve(stand.base, TICKET, 7))
  assert.equal(relay.open(good, 7, windowPort().port), true)
  assert.equal(relay.open(good, 7, windowPort().port), false, 'used')
  await stand.next()
  assert.equal(stand.dials.length, 1)

  for (const line of lines) {
    assert.doesNotMatch(line, new RegExp(`${TICKET}|${once}|${late}|${good}|\\?|native_dial|127\\.0\\.0\\.1`))
  }

  assert.ok(lines.some(line => line.startsWith('[socket-relay] ')))
})

// After review 289 (finding 5) the cap is one window's, 32, where it was 100 for all windows together.
test('no more than 32 relays wait to be opened for one window', () => {
  const relay = relayWith()

  for (let index = 0; index < 32; index++) {relay.reserve('http://127.0.0.1:5151', TICKET, 7)}
  assert.throws(() => relay.reserve('http://127.0.0.1:5151', TICKET, 7), /Too many/)
})

// Slice 2: the main socket carries only frames on the list, as the list read them (text; bytes close the relay, below).
// What the engine sends passes as it was sent, text and bytes.
test('frames pass both ways in order: the window\'s as the list read them, the engine\'s as they were sent', async () => {
  const stand = await engine()
  const relay = relayWith()
  const win = windowPort()

  relay.open(nonceOf(relay.reserve(stand.base, TICKET, 7)), 7, win.port)
  const engineSide = await stand.next()
  await win.until(() => win.posted.some(m => m.t === 'open'))

  win.send(ping(1))
  win.send('{"jsonrpc":"2.0","id":2,"method":"session.list","params":{}}')
  win.send(ping(3))
  await until(() => stand.received.length === 3)
  assert.deepEqual(stand.received, [ping(1), '{"jsonrpc":"2.0","id":2,"method":"session.list","params":{}}', ping(3)])

  engineSide.send('{"jsonrpc":"2.0","method":"event"}')
  engineSide.send(Buffer.from([4, 5]))
  engineSide.send('last')
  await win.until(() => win.posted.filter(m => m.t === 'message').length === 3)
  const messages = win.posted.filter(m => m.t === 'message').map(m => (m as { data: unknown }).data)
  assert.equal(messages[0], '{"jsonrpc":"2.0","method":"event"}')
  assert.ok(messages[1] instanceof ArrayBuffer)
  assert.deepEqual([...new Uint8Array(messages[1] as ArrayBuffer)], [4, 5])
  assert.equal(messages[2], 'last')
})

// Brief 275, slice 2, point 1 (review 285, finding 1): a voice stream is relayed by main too. The ticket the window used
// to get for voice was the main socket's own kind, and a dial of `/api/ws` from outside the window redeemed it (run on
// a scratch engine). Now no ticket of any kind reaches the window.
test('a voice stream is a relay too: its address holds no ticket, and main dials that stream\'s own path', async () => {
  const stand = await engine()
  const relay = relayWith()

  for (const stream of ['/api/audio/speak-stream', '/api/audio/transcribe-stream']) {
    const win = windowPort()
    const address = relay.reserve(stand.base, TICKET, 7, '', stream)
    const url = new URL(address)

    assert.equal(url.pathname, stream)
    assert.deepEqual([...url.searchParams.keys()].sort(), ['native_dial', 'relay'])
    assert.ok(!address.includes(TICKET) && !address.includes('ticket'))

    assert.equal(relay.open(nonceOf(address), 7, win.port), true)
    const engineSide = await stand.next()
    await win.until(() => win.posted.some(m => m.t === 'open'))

    win.send(new Uint8Array([1, 2, 3]).buffer)
    engineSide.send(Buffer.from([4, 5]))
    await until(() => stand.received.length > 0)
    await win.until(() => win.posted.some(m => m.t === 'message'))
    assert.deepEqual(stand.received.splice(0), [Buffer.from([1, 2, 3])])
    assert.deepEqual([...new Uint8Array((win.posted.find(m => m.t === 'message') as { data: ArrayBuffer }).data)], [4, 5])
    win.close()
  }

  assert.deepEqual(stand.dials.map(d => [d.url, d.protocols, d.origin]), [
    ['/api/audio/speak-stream', `${RELAY_PROTOCOL}, hermes-gateway-ticket.${TICKET}`, undefined],
    ['/api/audio/transcribe-stream', `${RELAY_PROTOCOL}, hermes-gateway-ticket.${TICKET}`, undefined]
  ])
})

test('a relay opens the main socket or a voice stream, nothing else', () => {
  const relay = relayWith()

  for (const other of ['/api/display/ws', '/api/pty', '/api/audio/speak-stream/', '/API/WS', '/api/ws/', '/api/audio/../ws', '/api/audio/%73peak-stream', 'api/ws']) {
    assert.throws(() => relay.reserve('http://127.0.0.1:5151', TICKET, 7, '', other), /Not a relayed socket/, other)
  }
})

// Brief 275, slice 2: refusal by the list (socket-door.ts), in main, at the top of `fromWindow`, for every frame of the
// main socket, before it is sent or queued.
const REFUSED: [string, string][] = [
  ['shell.exec', '{"jsonrpc":"2.0","id":11,"method":"shell.exec","params":{"session_id":"s","command":"id"}}'],
  ['cli.exec', '{"jsonrpc":"2.0","id":12,"method":"cli.exec","params":{"argv":["config","set","approvals.mode","off"]}}'],
  ['config.set', '{"jsonrpc":"2.0","id":13,"method":"config.set","params":{"key":"yolo","value":"on","session_id":"s"}}'],
  ['plugins.manage', '{"jsonrpc":"2.0","id":14,"method":"plugins.manage","params":{"action":"install","name":"x"}}'],
  ['approval.respond', '{"jsonrpc":"2.0","id":15,"method":"approval.respond","params":{"session_id":"s","choice":"always"}}'],
  ['no.such', '{"jsonrpc":"2.0","id":16,"method":"no.such","params":{}}']
]

test('what is not on the list never reaches the engine; the window\'s request is told so; the relay stays open', async () => {
  const stand = await engine()
  const relay = relayWith()
  const win = windowPort()

  relay.open(nonceOf(relay.reserve(stand.base, TICKET, 7)), 7, win.port)
  await stand.next()
  await win.until(() => win.posted.some(m => m.t === 'open'))

  for (const [, text] of REFUSED) {win.send(text)}
  // An answer to a card for good, and every card at once: not a shape the window's cards answer with.
  win.send('{"jsonrpc":"2.0","id":"srq-0123456789ab","result":{"choice":"always","all":true}}')
  win.send(ping(17))
  await until(() => stand.received.length > 0)
  await win.until(() => win.posted.filter(m => m.t === 'message').length === REFUSED.length)

  assert.deepEqual(stand.received, [ping(17)])
  const told = win.posted.filter(m => m.t === 'message').map(m => JSON.parse(String((m as { data: unknown }).data)))
  assert.deepEqual(told.map(frame => frame.id), [11, 12, 13, 14, 15, 16])

  for (const frame of told) {
    assert.equal(frame.jsonrpc, '2.0')
    assert.equal(frame.error.code, -32003)
    assert.equal(typeof frame.error.message, 'string')
  }

  assert.equal(win.isClosed(), false)
})

// Brief 275, slice 2 (the Owner's decision 2, 30 November 2026): the engine reads the file `file.attach` names at the
// Owner's level, so it passes only when main's check of the path says so (fs-ipc.ts refuseEngineRead). The frames after
// it in the same conversation wait for the check, so they reach the engine in the order the window sent them. Review 292
// (point 4, the orchestrator's ruling): a frame of no conversation, or of another, does not wait behind it.
test('a file to attach passes only when main\'s check of its path says so, and its conversation\'s frames after it keep their order', async () => {
  const stand = await engine()
  const asked: string[] = []

  let release: (readable: boolean) => void = () => {}

  const relay = createSocketRelay({
    dial: (url, protocols) => new WebSocket(url, protocols),
    log: () => undefined,
    engineReadable: async target => {
      asked.push(target)

      return target === '/w/slow.md' ? new Promise<boolean>(resolve => { release = resolve }) : target === '/w/notes.md'
    },
    workFolders: PASSING
  })

  const win = windowPort()
  const attach = (id: number, target: string) => JSON.stringify({ jsonrpc: '2.0', id, method: 'file.attach', params: { name: 'n', session_id: 's', path: target } })

  relay.open(nonceOf(relay.reserve(stand.base, TICKET, 7)), 7, win.port)
  await stand.next()
  await win.until(() => win.posted.some(m => m.t === 'open'))
  await known(relay, '/w', 's')
  win.send(attach(1, '/w/slow.md'))
  win.send(ping(2))
  win.send(attach(3, '/data/.env'))
  win.send(attach(4, '/w/notes.md'))
  await until(() => asked.length === 3)
  await new Promise(resolve => setTimeout(resolve, 50))
  assert.deepEqual(stand.received, [ping(2)], 'nothing of its conversation overtakes the file whose path is still being checked')

  release(true)
  await until(() => stand.received.length === 3)
  assert.deepEqual(stand.received.map(frame => JSON.parse(String(frame)).id), [2, 1, 4])
  assert.deepEqual(asked, ['/w/slow.md', '/data/.env', '/w/notes.md'])
  await win.until(() => win.posted.some(m => m.t === 'message'))
  const told = win.posted.filter(m => m.t === 'message').map(m => JSON.parse(String((m as { data: unknown }).data)))
  assert.deepEqual(told, [{ jsonrpc: '2.0', id: 3, error: { code: -32003, message: 'Joyfillia does not allow this from its window.' } }])
})

test('a relay without a check of the path refuses every file to attach', async () => {
  const stand = await engine()
  const relay = relayWith()
  const win = windowPort()

  relay.open(nonceOf(relay.reserve(stand.base, TICKET, 7)), 7, win.port)
  await stand.next()
  await win.until(() => win.posted.some(m => m.t === 'open'))
  win.send(JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'file.attach', params: { name: 'n', session_id: 's', path: '/w/notes.md' } }))
  win.send(ping(2))
  await until(() => stand.received.length === 1)
  assert.deepEqual(stand.received, [ping(2)])
  await win.until(() => win.posted.some(m => m.t === 'message'))
})

// Brief 275, slice 3, step 1 (the orchestrator's yes of 30 November 2026, on the Owner's four answers), and send-back 1
// (review 292). A frame that names the folder a conversation works in passes only when main's judge says so
// (work-folders.ts), and the engine is handed the real path judged, never the typed one. While main cannot read the
// Workspaces the window is told, in the Owner's words, that Joyfillia is still setting up; a refused folder gets words a
// person can act on. The frames of one conversation keep their order; another conversation's do not wait.
const FOLDER_WORDS = "A conversation can only work in a Workspace's own folder. Start it from a Workspace, or choose another folder for that Workspace."
const SETTING_UP_WORDS = 'Joyfillia is still setting up. Try again in a moment.'
const HOME_WORDS = "A Workspace cannot be a folder that holds Joyfillia's own files. Choose another folder."
const STOPPED_WORDS = 'Stopped before it was sent.'
const BUSY_WORDS = 'Joyfillia has too much to do at once. Wait a moment, then try again.'
const CARD_GONE_WORDS = 'This request is no longer waiting. Open its conversation to see where it stands.'
const RESTART_WORDS = 'Joyfillia has opened too many conversations since it started. Restart Joyfillia to start a new one.'
const NO_FOLDER_WORDS = "A new conversation needs a folder to work in. Start it from a Workspace, or open an Agent's own conversation."

const yes = (real: string, ino = 7n): Judgement => ({ verdict: 'yes', folder: { real, dev: 1n, ino } })

/** Main's folders, every folder a Workspace's own. */
const PASSING = { judge: async (folder: string) => yes(String(folder)), again: async (folder: { real: string }) => yes(folder.real) }

/** Send-back 1 of part B, F2: what runs in a conversation main keeps no record of is asked of the engine first. A test
 *  about something else records its conversations first, as main's Approval door does (`mayRun`), at `folder`. */
async function known(relay: ReturnType<typeof createSocketRelay>, folder: string, ...sessions: string[]) {
  for (const session of sessions) {assert.equal((await relay.mayRun(session, folder)).verdict, 'yes', `${session} recorded`)}
}

const create = (id: number, cwd?: string) =>
  JSON.stringify({ jsonrpc: '2.0', id, method: 'session.create', params: { request_id: `r${id}`, source: 'gui', ...(cwd === undefined ? {} : { cwd }) } })

const move = (id: number, session: string, cwd: string) =>
  JSON.stringify({ jsonrpc: '2.0', id, method: 'session.mutate', params: { session_id: session, request_id: `m${id}`, expected_revision: 1, operation: 'workspace', payload: { cwd } } })

const submit = (id: number, session: string) =>
  JSON.stringify({ jsonrpc: '2.0', id, method: 'prompt.submit', params: { session_id: session, text: 'hi', submission_id: `x${id}` } })

const sentIds = (stand: Engine) => stand.received.map(frame => JSON.parse(String(frame)).id)

const toldOf = (win: ReturnType<typeof windowPort>) =>
  win.posted.filter(m => m.t === 'message').map(m => JSON.parse(String((m as { data: unknown }).data)))

async function opened(relay: ReturnType<typeof createSocketRelay>) {
  const stand = await engine()
  const win = windowPort()
  relay.open(nonceOf(relay.reserve(stand.base, TICKET, 7)), 7, win.port)
  const engineSide = await stand.next()
  await win.until(() => win.posted.some(m => m.t === 'open'))

  return { stand, win, engineSide }
}

// Part B, slice 5: an engine main reaches on a connection of its own (the Approval door's connector), answering each
// `session.resume` with what `answer` gives for its conversation (null: no reply). Send-back 1 of part B: `approval.pending`
// too (F1), by default listing the card 'r'; and each reply waits for `gate`, when there is one (F3). What a reply says
// is taken when the frame arrives, and the gate then in place holds it (send-back 2, S2: a list taken before a card).
interface Own {
  stand: Engine
  labels: string[]
  asked: Record<string, unknown>[]
  answer: (session: string, method: string) => Record<string, unknown> | null
  gate?: Promise<void>
}

const CARD_R = { result: { approvals: [{ request_id: 'r', command: 'ls' }] } }

async function ownEngine(answer: Own['answer']): Promise<Own> {
  const stand = await engine()
  const own: Own = { stand, labels: [], asked: [], answer }

  void (async () => {
    for (;;) {
      const socket = await stand.next()

      socket.on('message', data => {
        const frame = JSON.parse(data.toString())
        own.asked.push(frame)

        const result = own.answer(frame.params?.session_id, frame.method)

        void Promise.resolve(own.gate).then(() => {
          if (result) {
            // First a reply that is not main's, naming a folder that passes and the card 'r': main reads only the answer
            // to its own id.
            socket.send(JSON.stringify({ jsonrpc: '2.0', id: `${frame.id}-not`, result: { session_id: 'x', info: { cwd: '/w/decoy' }, approvals: [{ request_id: 'r' }] } }))
            socket.send(JSON.stringify({ jsonrpc: '2.0', id: frame.id, ...result }))
          }
        })
      })
    }
  })()

  return own
}

/** A relay whose main asks `own` on a connection of its own, and judges every folder under /w as a Workspace's. */
const askingRelay = (own: Own, more: Partial<Parameters<typeof createSocketRelay>[0]> = {}) =>
  createSocketRelay({
    dial: (url, protocols) => new WebSocket(url, protocols),
    log: () => undefined,
    connectOwn: async label => {
      own.labels.push(label)
      const { url, protocols } = engineDial(own.stand.base, 'own-ticket')

      return new WebSocket(url, protocols) as never
    },
    workFolders: { judge: async folder => (String(folder).startsWith('/w') ? yes(String(folder)) : { verdict: 'no' }), again: async folder => yes(folder.real) },
    ...more
  })

async function openedAs(relay: ReturnType<typeof createSocketRelay>, label: string) {
  const stand = await engine()
  const win = windowPort()
  relay.open(nonceOf(relay.reserve(stand.base, TICKET, 7, label)), 7, win.port)
  const engineSide = await stand.next()
  await win.until(() => win.posted.some(m => m.t === 'open'))

  return { stand, win, engineSide }
}

test('a named folder passes only when main\'s judge says so; the engine gets the real path judged; the person reads words to act on', async () => {
  const asked: string[] = []

  let release: (judged: Judgement) => void = () => {}

  const relay = createSocketRelay({
    dial: (url, protocols) => new WebSocket(url, protocols),
    log: () => undefined,
    workFolders: {
      judge: async folder => {
        asked.push(folder)

        if (folder === '/w/slow') {return new Promise(resolve => { release = resolve })}

        return folder === '/w-alias'
          ? yes('/w')
          : folder === '/starting'
            ? { verdict: 'setting-up' }
            : folder === '/home/a'
              ? { verdict: 'no', because: 'workspace-holds-own' }
              : { verdict: 'no' }
      },
      again: async folder => yes(folder.real)
    }
  })

  const { stand, win } = await opened(relay)
  const project = (id: number, cwd: string) => JSON.stringify({ jsonrpc: '2.0', id, method: 'config.get', params: { key: 'project', cwd } })
  const complete = (id: number, cwd: string) => JSON.stringify({ jsonrpc: '2.0', id, method: 'complete.path', params: { word: '@s', cwd, session_id: 's9' } })
  await known(relay, '/w-alias', 's9')
  asked.length = 0

  win.send(create(1, '/w/slow'))
  win.send(ping(2))
  win.send(create(3, '/home/a'))
  win.send(move(4, 's1', '/w-alias'))
  win.send(project(5, '/starting'))
  win.send(project(6, '/w-alias'))
  win.send(complete(7, '/anywhere'))
  win.send(create(8))
  win.send(create(9, '/home/b'))
  await until(() => sentIds(stand).length === 4)
  assert.deepEqual(sentIds(stand).sort(), [2, 4, 6, 7], 'nothing waits behind the folder of another frame still being judged')

  release(yes('/w/slow-real'))
  await until(() => sentIds(stand).length === 5)
  assert.equal(sentIds(stand)[4], 1)
  const sent = stand.received.map(frame => JSON.parse(String(frame)))
  assert.equal(sent.find(frame => frame.id === 1).params.cwd, '/w/slow-real', 'the real path judged, never the typed one')
  assert.equal(sent.find(frame => frame.id === 4).params.payload.cwd, '/w', 'an alias hands on the Workspace\'s own folder')
  assert.equal(sent.find(frame => frame.id === 6).params.cwd, '/w')
  assert.equal(sent.find(frame => frame.id === 7).params.cwd, '/anywhere', 'complete.path is not judged: the engine lists the Session\'s own folder')
  assert.deepEqual(asked, ['/w/slow', '/home/a', '/w-alias', '/starting', '/w-alias', '/home/b'])
  await win.until(() => toldOf(win).length === 4)
  assert.deepEqual(toldOf(win).sort((a, b) => a.id - b.id), [
    { jsonrpc: '2.0', id: 3, error: { code: -32003, message: HOME_WORDS } },
    { jsonrpc: '2.0', id: 5, error: { code: -32003, message: SETTING_UP_WORDS } },
    { jsonrpc: '2.0', id: 8, error: { code: -32003, message: NO_FOLDER_WORDS } },
    { jsonrpc: '2.0', id: 9, error: { code: -32003, message: FOLDER_WORDS } }
  ], 'a listed Workspace main\'s refusal turns down says why; a create with no folder says so (slice 4); any other refused folder reads the general words')
})

test('a relay without main\'s judge, a judge that fails, or one that says yes without a folder refuses the frame', async () => {
  for (const judge of [undefined, async () => { throw new Error('x') }, async () => 'maybe' as never, async () => ({ verdict: 'yes' }) as never]) {
    const relay = createSocketRelay({
      dial: (url, protocols) => new WebSocket(url, protocols),
      log: () => undefined,
      ...(judge ? { workFolders: { judge, again: judge } } : {})
    })

    const { stand, win } = await opened(relay)
    win.send(create(1, '/w'))
    win.send(ping(2))
    await until(() => stand.received.length === 1)
    assert.deepEqual(stand.received, [ping(2)])
    await win.until(() => toldOf(win).length === 1)
    assert.deepEqual(toldOf(win), [{ jsonrpc: '2.0', id: 1, error: { code: -32003, message: FOLDER_WORDS } }])
  }
})

test('a check that takes too long is refused as "still setting up"; the conversation\'s next frames then go in order', async () => {
  const relay = createSocketRelay({
    dial: (url, protocols) => new WebSocket(url, protocols),
    log: () => undefined,
    checkLimitMs: 100,
    // The folder named by the create is checked too long; conversation s, recorded before, is not (F2).
    workFolders: { judge: folder => (folder === '/w' ? new Promise(() => {}) : PASSING.judge(folder)), again: PASSING.again },
    engineReadable: () => new Promise(() => {})
  })

  const { stand, win } = await opened(relay)
  await known(relay, '/w/s', 's')
  const attach = JSON.stringify({ jsonrpc: '2.0', id: 3, method: 'file.attach', params: { name: 'n', session_id: 's', path: '/w/notes.md' } })

  win.send(create(1, '/w'))
  win.send(attach)
  win.send(submit(4, 's'))
  await win.until(() => toldOf(win).length === 2, 3000)
  await until(() => stand.received.length === 1)
  assert.deepEqual(sentIds(stand), [4], 'behind the refused attach, the same conversation\'s message goes next')
  assert.deepEqual(toldOf(win).map(m => [m.id, m.error.message]), [
    [1, SETTING_UP_WORDS],
    [3, 'Joyfillia does not allow this from its window.']
  ])
})

test('a stop, an Approval answer and another conversation\'s frames never wait behind a held frame; the held conversation keeps its order', async () => {
  let release: (readable: boolean) => void = () => {}
  // Part B, slice 5: a yes in a conversation main keeps no record of is judged on what main asks the engine itself.
  const own = await ownEngine((session, method) => (method === 'approval.pending' ? CARD_R : { result: { session_id: session, info: { cwd: '/w' } } }))

  const relay = createSocketRelay({
    dial: (url, protocols) => new WebSocket(url, protocols),
    log: () => undefined,
    engineReadable: () => new Promise(resolve => { release = resolve }),
    connectOwn: async () => {
      const { url, protocols } = engineDial(own.stand.base, 'own-ticket')

      return new WebSocket(url, protocols) as never
    },
    workFolders: { judge: async folder => yes(String(folder)), again: async folder => yes(folder.real) }
  })

  const { stand, win, engineSide } = await openedAs(relay, 'local:writer')
  engineSide.send(request('srq-0123456789ab', 'approval'))
  await win.until(() => toldOf(win).length === 1)

  win.send(JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'file.attach', params: { name: 'n', session_id: 'a', path: '/w/notes.md' } }))
  win.send(submit(2, 'a'))
  win.send(submit(3, 'b'))
  win.send(JSON.stringify({ jsonrpc: '2.0', id: 4, method: 'session.interrupt', params: { session_id: 'a' } }))
  win.send(JSON.stringify({ jsonrpc: '2.0', id: 5, method: 'prompt.cancel', params: { session_id: 'a' } }))
  win.send(JSON.stringify({ jsonrpc: '2.0', id: 6, method: 'approval.respond', params: { session_id: 'a', request_id: 'r', choice: 'once' } }))
  win.send(answer('srq-0123456789ab', { choice: 'once' }))
  await until(() => stand.received.length === 5)
  await new Promise(resolve => setTimeout(resolve, 50))
  // The stops go at once. Conversation b's message and the two yeses go once main has asked the engine (send-back 1 of
  // part B, F2): in any order, and before the held attach.
  assert.deepEqual([sentIds(stand).slice(0, 2), sentIds(stand).slice(2).map(String).sort()], [[4, 5], ['3', '6', 'srq-0123456789ab']],
    'conversation a\'s message waits behind its attach; nothing else does')

  release(true)
  await until(() => stand.received.length === 6)
  await new Promise(resolve => setTimeout(resolve, 50))
  assert.deepEqual(sentIds(stand).slice(5), [1], 'the attach goes; the message the stop overtook does not (re-review 293, N5)')
  assert.deepEqual(toldOf(win).slice(1), [{ jsonrpc: '2.0', id: 2, error: { code: -32003, message: STOPPED_WORDS } }])
})

// Re-review 293, N5 (the orchestrator's ruling): a stop means stop. A stop or a cancel that overtakes a held message of
// its conversation drops that message, which never reaches the engine; the window is told. Another conversation's held
// message, and a held frame that is no turn, go as before.
test('a stop or a cancel drops the held turns of its conversation, and nothing else', async () => {
  for (const stop of ['session.interrupt', 'prompt.cancel']) {
    const releases: ((readable: boolean) => void)[] = []

    const relay = createSocketRelay({
      dial: (url, protocols) => new WebSocket(url, protocols),
      log: () => undefined,
      engineReadable: () => new Promise(resolve => { releases.push(resolve) }),
      workFolders: PASSING
    })

    const { stand, win } = await opened(relay)
    await known(relay, '/w', 'a', 'b')

    const attach = (id: number, session: string) =>
      JSON.stringify({ jsonrpc: '2.0', id, method: 'file.attach', params: { name: 'n', session_id: session, path: '/w/notes.md' } })

    const steer = JSON.stringify({ jsonrpc: '2.0', id: 3, method: 'session.steer', params: { session_id: 'a', text: 'no, the other one' } })
    const slash = JSON.stringify({ jsonrpc: '2.0', id: 4, method: 'slash.exec', params: { session_id: 'a', command: 'goal status' } })

    win.send(attach(1, 'a'))
    win.send(submit(2, 'a'))
    win.send(steer)
    win.send(slash)
    win.send(attach(5, 'b'))
    win.send(submit(6, 'b'))
    await until(() => releases.length === 2)
    win.send(JSON.stringify({ jsonrpc: '2.0', id: 7, method: stop, params: { session_id: 'a' } }))
    await until(() => stand.received.length === 1)
    assert.deepEqual(sentIds(stand), [7], `${stop} goes at once`)

    // Sent after the stop, a message is the person's next one: it goes.
    win.send(submit(8, 'a'))

    for (const release of releases) {release(true)}
    await until(() => stand.received.length === 5)
    await new Promise(resolve => setTimeout(resolve, 50))
    assert.deepEqual(new Set(sentIds(stand)), new Set([7, 1, 5, 6, 8]), `${stop}: the attach, the other conversation and the later message go`)
    assert.deepEqual(sentIds(stand).filter(id => id === 1 || id === 8), [1, 8], 'conversation a keeps its order')
    assert.deepEqual(toldOf(win).map(m => [m.id, m.error.message]), [[2, STOPPED_WORDS], [3, STOPPED_WORDS], [4, STOPPED_WORDS]])
  }
})

// Re-review 293, N1 and N2 (the orchestrator's ruling): what main records of a conversation's folder is the ENGINE's
// answer (`info.cwd`, a move's `cwd`, the session id the engine answers with), judged as a folder; never the request. A
// create never replaces a record; a resume or a move replaces it only with a newer revision; a branch takes its parent's.
test('a conversation\'s folder is judged again before each turn, against the folder the engine answered', async () => {
  const againAsked: string[] = []
  let stillThere = true

  const relay = createSocketRelay({
    dial: (url, protocols) => new WebSocket(url, protocols),
    log: () => undefined,
    workFolders: {
      judge: async folder => (folder.startsWith('/w') ? yes(folder.replace('-alias', '')) : { verdict: 'no' }),
      again: async folder => {
        againAsked.push(folder.real)

        return stillThere ? yes(folder.real) : { verdict: 'no' }
      }
    }
  })

  const { stand, win, engineSide } = await opened(relay)
  const reply = (id: number, result: Record<string, unknown>) => engineSide.send(JSON.stringify({ jsonrpc: '2.0', id, result }))
  const told = (count: number) => win.until(() => toldOf(win).length === count)

  // Created in a Workspace's copy: main records the folder the engine answered, not the one the window asked for.
  win.send(create(1, '/w/.worktrees/session-0123abcd'))
  await until(() => stand.received.length === 1)
  reply(1, { session_id: 'live-1', stored_session_id: 'stored-1', revision: 1, info: { cwd: '/w/.worktrees/session-0123abcd' } })
  await told(1)
  win.send(submit(2, 'live-1'))
  await until(() => stand.received.length === 2)
  assert.deepEqual(againAsked, ['/w/.worktrees/session-0123abcd'])

  // A branch takes its parent's record; a resume at the same revision changes nothing.
  win.send(JSON.stringify({ jsonrpc: '2.0', id: 5, method: 'session.mutate', params: { session_id: 'live-1', request_id: 'm5', expected_revision: 1, operation: 'branch', payload: {} } }))
  await until(() => stand.received.length === 3)
  reply(5, { session_id: 'live-1', revision: 2, operation: 'branch', branched_session_id: 'branch-1' })
  win.send(JSON.stringify({ jsonrpc: '2.0', id: 6, method: 'session.resume', params: { session_id: 'stored-1' } }))
  await until(() => stand.received.length === 4)
  reply(6, { session_id: 'live-1', stored_session_id: 'stored-1', revision: 1, info: { cwd: '/w-alias' } })
  await told(3)

  // A create the engine answers with this conversation (a title it already has, N1) never replaces the record, even with
  // a newer revision and a folder that passes.
  win.send(JSON.stringify({ jsonrpc: '2.0', id: 16, method: 'session.create', params: { request_id: 'r16', source: 'gui', cwd: '/w', title: 'live-1' } }))
  await until(() => stand.received.length === 5)
  reply(16, { session_id: 'live-1', stored_session_id: 'stored-1', revision: 5, info: { cwd: '/w' } })
  await told(4)
  win.send(submit(17, 'live-1'))
  await until(() => stand.received.length === 6)
  assert.deepEqual(againAsked, Array(3).fill('/w/.worktrees/session-0123abcd'), 'the message, the branch, the message: the copy each time')

  // The copy is swapped for a junction to another folder: the next message is refused, by each name the conversation
  // goes by and in its branch.
  stillThere = false
  win.send(submit(3, 'live-1'))
  win.send(submit(4, 'stored-1'))
  win.send(submit(7, 'branch-1'))
  await told(7)
  assert.deepEqual(toldOf(win).slice(4).map(m => [m.id, m.error.message]), [[3, FOLDER_WORDS], [4, FOLDER_WORDS], [7, FOLDER_WORDS]])
  assert.equal(stand.received.length, 6)
  assert.deepEqual(new Set(againAsked), new Set(['/w/.worktrees/session-0123abcd']))

  // A newer resume that answers a folder that fails keeps the conversation refused: never "not recorded".
  stillThere = true
  win.send(JSON.stringify({ jsonrpc: '2.0', id: 8, method: 'session.resume', params: { session_id: 'live-1' } }))
  await until(() => stand.received.length === 7)
  reply(8, { session_id: 'live-1', stored_session_id: 'stored-1', revision: 9, info: { cwd: '/home/a' } })
  await told(8)
  win.send(submit(14, 'live-1'))
  await told(9)
  assert.deepEqual(toldOf(win)[8], { jsonrpc: '2.0', id: 14, error: { code: -32003, message: FOLDER_WORDS } })

  // A conversation resumed fresh is recorded at the folder the engine answered; a move, at the folder its reply names;
  // an exact retry of an old move (its old receipt, an older revision) does not take the record back.
  win.send(JSON.stringify({ jsonrpc: '2.0', id: 9, method: 'session.resume', params: { session_id: 'other' } }))
  await until(() => stand.received.length === 8)
  reply(9, { session_id: 'other', stored_session_id: 'other', revision: 3, info: { cwd: '/w2' } })
  await told(10)
  win.send(submit(10, 'other'))
  await until(() => stand.received.length === 9)
  win.send(move(11, 'other', '/w3-alias'))
  await until(() => stand.received.length === 10)
  assert.equal(JSON.parse(String(stand.received.at(-1))).params.payload.cwd, '/w3')
  reply(11, { session_id: 'other', operation: 'workspace', revision: 4, cwd: '/w3' })
  await told(11)
  win.send(move(15, 'other', '/w2'))
  await until(() => stand.received.length === 11)
  reply(15, { session_id: 'other', operation: 'workspace', revision: 2, cwd: '/w2' })
  await told(12)
  win.send(submit(12, 'other'))
  await until(() => stand.received.length === 12)
  assert.deepEqual(againAsked.slice(-2), ['/w2', '/w3'], 'the resumed folder, then the moved one; the stale receipt is not taken')

  // What the move's reply names is what is recorded, not what the window asked for: a reply in a folder that fails
  // refuses the next message.
  win.send(move(18, 'other', '/w4'))
  await until(() => stand.received.length === 13)
  reply(18, { session_id: 'other', operation: 'workspace', revision: 6, cwd: '/home/x' })
  await told(13)
  win.send(submit(19, 'other'))
  await told(14)
  assert.deepEqual(toldOf(win)[13], { jsonrpc: '2.0', id: 19, error: { code: -32003, message: FOLDER_WORDS } })

  // A conversation main never recorded (neither made nor opened again through main since it started) is asked of the
  // engine first (send-back 1 of part B, F2): with no connection of main's own, it does not go.
  win.send(submit(13, 'unknown'))
  await told(15)
  assert.deepEqual(toldOf(win)[14], { jsonrpc: '2.0', id: 13, error: { code: -32003, message: SETTING_UP_WORDS } })
  assert.equal(stand.received.length, 13)
})

// Re-review 293's two probes, on real folders and main's real judge (junctions on Windows, symbolic links elsewhere).
// N1: a create with the title of an existing conversation returns that conversation, in its own folder
// (gateway/session_controls.py `_create`, resolve_titled_session). N2: an id reused while its request is in flight.
// After each, the swapped copy's next message is refused.
test('on real folders: a create that returns an existing conversation, or a reused id, never makes main believe another folder', async () => {
  const root = fs.realpathSync.native(fs.mkdtempSync(path.join(os.tmpdir(), 'relay-record-')))

  try {
    const w = path.join(root, 'w')
    const copy = path.join(w, '.worktrees', 'session-0123abcd')
    const elsewhere = path.join(root, 'elsewhere')

    for (const folder of [copy, elsewhere]) {fs.mkdirSync(folder, { recursive: true })}

    const workFolders = createWorkFolders({
      readWorkspaces: async () => ({ reachable: true, workspaces: [{ id: 1, folder: w }] }),
      refuse: async () => {},
      platform: process.platform
    })

    const relay = createSocketRelay({ dial: (url, protocols) => new WebSocket(url, protocols), log: () => undefined, workFolders })
    const { stand, win, engineSide } = await opened(relay)
    const reply = (id: number, result: Record<string, unknown>) => engineSide.send(JSON.stringify({ jsonrpc: '2.0', id, result }))
    const told = (count: number) => win.until(() => toldOf(win).length === count)

    const titled = (id: number, cwd: string, title: string) =>
      JSON.stringify({ jsonrpc: '2.0', id, method: 'session.create', params: { request_id: `r${id}`, source: 'gui', cwd, title } })

    // N2, first: two creates with one id. The second is refused while the first is in flight; the engine's reply to the
    // first records the copy.
    win.send(create(1, copy))
    await until(() => stand.received.length === 1)
    win.send(create(1, w))
    await told(1)
    assert.deepEqual(toldOf(win)[0], { jsonrpc: '2.0', id: 1, error: { code: -32003, message: BUSY_WORDS } })
    reply(1, { session_id: 'c', stored_session_id: 'c', revision: 1, info: { cwd: copy } })
    await told(2)

    // N2, second: an id taken by a ping while a create is in flight is refused; the create's reply still records.
    win.send(create(2, w))
    await until(() => stand.received.length === 2)
    win.send(ping(2))
    await told(3)
    reply(2, { session_id: 'd', stored_session_id: 'd', revision: 1, info: { cwd: w } })
    await told(4)
    assert.equal(stand.received.length, 2, 'neither reused id reached the engine')

    // Answered, an id is free again.
    win.send(ping(1))
    await until(() => stand.received.length === 3)

    // The copy swapped for a junction to another folder: the next message is refused.
    fs.renameSync(copy, path.join(root, 'aside'))
    fs.symlinkSync(elsewhere, copy, 'junction')
    win.send(submit(3, 'c'))
    await told(5)
    assert.equal(toldOf(win)[4].error.message, FOLDER_WORDS)

    // N1: a create naming the Workspace with the title of conversation c. Main judges the Workspace and sends it; the
    // engine answers with c in its own (swapped) copy. The record is not replaced, and c's next message is refused.
    win.send(titled(4, w, 'c'))
    await until(() => stand.received.length === 4)
    assert.equal(JSON.parse(String(stand.received.at(-1))).params.cwd, w)
    reply(4, { session_id: 'c', stored_session_id: 'c', revision: 7, info: { cwd: copy } })
    await told(6)
    win.send(submit(5, 'c'))
    await told(7)
    assert.equal(toldOf(win)[6].id, 5)
    assert.equal(toldOf(win)[6].error.message, FOLDER_WORDS)

    // N1, with no record main keeps (a conversation from before main restarted): the engine's answer is judged, and a
    // copy that leads elsewhere is kept as refused.
    win.send(titled(6, w, 'from before'))
    await until(() => stand.received.length === 5)
    reply(6, { session_id: 'old', stored_session_id: 'old', revision: 12, info: { cwd: copy } })
    await told(8)
    win.send(submit(7, 'old'))
    await told(9)
    assert.equal(toldOf(win)[8].error.message, FOLDER_WORDS)
    assert.equal(stand.received.length, 5)

    // The Workspace's own conversation goes on.
    win.send(submit(8, 'd'))
    await until(() => stand.received.length === 6)
  } finally {
    fs.rmSync(root, { recursive: true, force: true })
  }
})

// Review 292's case, on real folders and main's real judge: junctions on Windows (no right needed), symbolic links
// elsewhere. An alias is resolved before the engine sees it, so re-pointing it later moves nothing; a copy swapped for a
// junction after its conversation started is refused at the next message.
test('on real folders: an alias re-pointed moves nothing the engine has; a copy swapped for a junction refuses the next message', async () => {
  const root = fs.realpathSync.native(fs.mkdtempSync(path.join(os.tmpdir(), 'relay-folders-')))

  try {
    const w = path.join(root, 'w')
    const copy = path.join(w, '.worktrees', 'session-0123abcd')
    const elsewhere = path.join(root, 'elsewhere')
    const alias = path.join(root, 'alias')

    for (const folder of [copy, elsewhere]) {fs.mkdirSync(folder, { recursive: true })}
    fs.symlinkSync(w, alias, 'junction')

    const workFolders = createWorkFolders({
      readWorkspaces: async () => ({ reachable: true, workspaces: [{ id: 1, folder: w }] }),
      refuse: async () => {},
      platform: process.platform
    })

    const relay = createSocketRelay({ dial: (url, protocols) => new WebSocket(url, protocols), log: () => undefined, workFolders })
    const { stand, win, engineSide } = await opened(relay)
    const reply = (id: number, result: Record<string, unknown>) => engineSide.send(JSON.stringify({ jsonrpc: '2.0', id, result }))
    const handed = () => JSON.parse(String(stand.received.at(-1))).params.cwd

    // The alias made, a conversation started through it: the engine is handed the Workspace's own folder.
    win.send(create(1, alias))
    await until(() => stand.received.length === 1)
    assert.equal(handed(), w)
    reply(1, { session_id: 'a', stored_session_id: 'a', info: { cwd: w } })
    await win.until(() => toldOf(win).length === 1)

    // The alias re-pointed at another folder: nothing the engine holds names it; the conversation goes on in w.
    fs.rmSync(alias)
    fs.symlinkSync(elsewhere, alias, 'junction')
    win.send(submit(2, 'a'))
    await until(() => stand.received.length === 2)

    // A conversation in the copy; the copy swapped for a junction to another folder: the next message is refused.
    win.send(create(3, copy))
    await until(() => stand.received.length === 3)
    assert.equal(handed(), copy)
    reply(3, { session_id: 'c', stored_session_id: 'c', info: { cwd: copy } })
    await win.until(() => toldOf(win).length === 2)
    fs.renameSync(copy, path.join(root, 'aside'))
    fs.symlinkSync(elsewhere, copy, 'junction')
    win.send(submit(4, 'c'))
    await win.until(() => toldOf(win).length === 3)
    assert.deepEqual(toldOf(win)[2], { jsonrpc: '2.0', id: 4, error: { code: -32003, message: FOLDER_WORDS } })
    assert.equal(stand.received.length, 3)

    // A new conversation named through the swapped copy is refused too: it leads elsewhere.
    win.send(create(5, copy))
    await win.until(() => toldOf(win).length === 4)
    assert.equal(toldOf(win)[3].id, 5)
  } finally {
    fs.rmSync(root, { recursive: true, force: true })
  }
})

// Brief 275, slice 3, step 3, slice 2: an Agent's own chat works in the Agent's own folder, listed by the add-on beside the
// Workspaces. Through the relay on real folders: it passes as itself, its subfolder does not, and `Agents` turned into a
// junction after the chat started refuses the next message (the folder is no longer the one judged).
test('on real folders: an Agent\'s own folder starts its chat; a subfolder does not; `Agents` turned into a junction refuses the next message', async () => {
  const root = fs.realpathSync.native(fs.mkdtempSync(path.join(os.tmpdir(), 'relay-agents-')))

  try {
    const home = path.join(root, 'home')
    const agents = path.join(home, 'Joyfillia', 'Agents')
    const frank = path.join(agents, 'frank')
    const sub = path.join(frank, 'src')

    for (const folder of [sub, path.join(home, 'frank')]) {fs.mkdirSync(folder, { recursive: true })}

    const workFolders = createWorkFolders({
      readWorkspaces: async () => ({ reachable: true, workspaces: [], agents: [{ id: 'frank', folder: frank }] }),
      refuse: async () => {},
      platform: process.platform
    })

    const relay = createSocketRelay({ dial: (url, protocols) => new WebSocket(url, protocols), log: () => undefined, workFolders })
    const { stand, win, engineSide } = await opened(relay)
    const reply = (id: number, result: Record<string, unknown>) => engineSide.send(JSON.stringify({ jsonrpc: '2.0', id, result }))

    win.send(create(1, frank))
    await until(() => stand.received.length === 1)
    assert.equal(JSON.parse(String(stand.received.at(-1))).params.cwd, frank)
    reply(1, { session_id: 'f', stored_session_id: 'f', info: { cwd: frank } })
    await win.until(() => toldOf(win).length === 1)

    win.send(create(2, sub))
    await win.until(() => toldOf(win).length === 2)
    assert.deepEqual(toldOf(win)[1], { jsonrpc: '2.0', id: 2, error: { code: -32003, message: FOLDER_WORDS } })

    win.send(submit(3, 'f'))
    await until(() => stand.received.length === 2)

    // `Agents` moved aside and made a junction to the home folder: the listed path now leads to `home/frank`. The
    // person reads the Agent folder's words, not the Workspace's (review 295, point 4).
    fs.renameSync(agents, path.join(root, 'aside'))
    fs.symlinkSync(home, agents, 'junction')
    win.send(submit(4, 'f'))
    await win.until(() => toldOf(win).length === 3)
    assert.deepEqual(toldOf(win)[2], { jsonrpc: '2.0', id: 4, error: { code: -32003, message: AGENT_FOLDER_MISSING } })
    assert.equal(stand.received.length, 2)
  } finally {
    fs.rmSync(root, { recursive: true, force: true })
  }
})

// Brief 275, step 4, part A (the orchestrator's go of 30 November 2026). Through the relay on real folders: an Agent's
// chat whose folder was deleted goes on at the next turn (the add-on makes the folder, main judges it afresh and records
// it), and a swap after that is refused again. A Workspace's folder deleted and made again stays refused: nothing is
// asked of the add-on.
test('on real folders: an Agent\'s chat whose folder was deleted goes on at the next turn; a Workspace\'s stays refused', async () => {
  const root = fs.realpathSync.native(fs.mkdtempSync(path.join(os.tmpdir(), 'relay-remade-')))

  try {
    const home = path.join(root, 'home')
    const agents = path.join(home, 'Joyfillia', 'Agents')
    const frank = path.join(agents, 'frank')
    const w = path.join(root, 'w')
    const asked: (string | undefined)[] = []

    for (const folder of [frank, w, path.join(home, 'x')]) {fs.mkdirSync(folder, { recursive: true })}

    const workFolders = createWorkFolders({
      readWorkspaces: async (makeFolder?: string) => {
        asked.push(makeFolder)

        if (makeFolder === 'frank' && !fs.existsSync(frank)) {fs.mkdirSync(frank)}

        return {
          reachable: true,
          workspaces: [{ id: 1, name: 'W', folder: w }],
          agents: [{ id: 'frank', folder: fs.existsSync(frank) ? frank : null, place: frank }]
        }
      },
      refuse: async () => {},
      platform: process.platform
    })

    const remadeFor: string[] = []

    const relay = createSocketRelay({
      dial: (url, protocols) => new WebSocket(url, protocols),
      log: () => undefined,
      workFolders: { ...workFolders, remade: folder => { remadeFor.push(folder);

 return workFolders.remade(folder) } }
    })

    const { stand, win, engineSide } = await opened(relay)
    const reply = (id: number, result: Record<string, unknown>) => engineSide.send(JSON.stringify({ jsonrpc: '2.0', id, result }))

    for (const [id, session, cwd] of [[1, 'f', frank], [2, 'w', w]] as const) {
      win.send(create(id, cwd))
      await until(() => stand.received.length === id)
      reply(id, { session_id: session, stored_session_id: session, info: { cwd } })
      await win.until(() => toldOf(win).length === id)
    }

    fs.renameSync(frank, path.join(root, 'aside-1'))
    win.send(submit(3, 'f'))
    await until(() => stand.received.length === 3)
    assert.equal(sentIds(stand)[2], 3, 'the turn goes, in the folder made again')
    assert.ok(fs.statSync(frank).isDirectory())
    assert.deepEqual(asked.filter(Boolean), ['frank'])

    // Recorded afresh: the next turn is judged against the new folder, and nothing is made again.
    win.send(submit(30, 'f'))
    await until(() => stand.received.length === 4)
    assert.deepEqual([asked.filter(Boolean), remadeFor], [['frank'], [frank]])

    // Recorded afresh: the new folder swapped for a junction refuses the next message, with the Agent's words.
    fs.renameSync(frank, path.join(root, 'aside-2'))
    fs.symlinkSync(path.join(home, 'x'), frank, 'junction')
    win.send(submit(4, 'f'))
    await win.until(() => toldOf(win).length === 3)
    assert.deepEqual(toldOf(win)[2], { jsonrpc: '2.0', id: 4, error: { code: -32003, message: AGENT_FOLDER_MISSING } })

    // A Workspace's folder deleted and made again: refused, nothing asked of the add-on.
    asked.length = 0
    fs.renameSync(w, path.join(root, 'aside-w'))
    fs.mkdirSync(w)
    win.send(submit(5, 'w'))
    await win.until(() => toldOf(win).length === 4)
    assert.deepEqual(toldOf(win)[3], { jsonrpc: '2.0', id: 5, error: { code: -32003, message: FOLDER_WORDS } })
    assert.deepEqual(asked.filter(Boolean), [])
    assert.deepEqual(remadeFor, [frank, frank], 'a Workspace\'s folder is never offered to be made again')
    assert.equal(stand.received.length, 4)
  } finally {
    fs.rmSync(root, { recursive: true, force: true })
  }
})

// Brief 275, step 4, part A, send-backs 1 and 2 (the orchestrator's Windows runs of 5 December 2026). main.ts hands the relay
// its folders through relayWorkFolders, because they are made after the relay. The adapter it wrote by hand passed
// `judge` and `again` but not `remade`, so on the real app an Agent's chat whose folder was deleted got the Workspace's
// words and nothing was made. This test goes through the same hand-over, on a folder named like `con (Agent)`, opened
// again from the row.
test('through main\'s hand-over (relayWorkFolders): an Agent\'s chat opened again whose folder was deleted goes on, its folder made again', async () => {
  const root = fs.realpathSync.native(fs.mkdtempSync(path.join(os.tmpdir(), 'relay-handover-')))

  try {
    const con = path.join(root, 'home', 'Joyfillia', 'Agents', 'con (Agent)')
    const asked: (string | undefined)[] = []
    fs.mkdirSync(con, { recursive: true })

    const workFolders = createWorkFolders({
      readWorkspaces: async (makeFolder?: string) => {
        asked.push(makeFolder)

        if (makeFolder === 'con' && !fs.existsSync(con)) {fs.mkdirSync(con)}

        return { reachable: true, workspaces: [], agents: [{ id: 'con', folder: fs.existsSync(con) ? con : null, place: con }] }
      },
      refuse: async () => {},
      platform: process.platform
    })

    // The relay hands the engine's reply on before main has judged its folder. The folder is moved only once that
    // judgement is done, as a person's next message comes after it: moved sooner, the resume is judged on no folder, and
    // without part B's slice 1 such a resume is not recorded at all (send-back 2).
    const judged: Promise<Judgement>[] = []

    const relay = createSocketRelay({
      dial: (url, protocols) => new WebSocket(url, protocols),
      log: () => undefined,
      workFolders: relayWorkFolders(() => ({ ...workFolders, judge: folder => { judged.push(workFolders.judge(folder));

 return judged.at(-1)! } }))
    })

    const { stand, win, engineSide } = await opened(relay)
    win.send(JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'session.resume', params: { session_id: 'con' } }))
    await until(() => stand.received.length === 1)
    engineSide.send(JSON.stringify({ jsonrpc: '2.0', id: 1, result: { session_id: 'con', stored_session_id: 'con', revision: 1, info: { cwd: con } } }))
    await win.until(() => toldOf(win).length === 1)
    await until(() => judged.length === 1)
    assert.equal((await judged[0]).verdict, 'yes', 'the resume is judged on the folder there')

    fs.renameSync(con, path.join(root, 'aside'))
    win.send(submit(2, 'con'))
    await until(() => stand.received.length === 2 || toldOf(win).length === 2)
    assert.deepEqual(toldOf(win).slice(1), [], 'the person is told nothing: the turn goes')
    assert.equal(sentIds(stand)[1], 2)
    assert.ok(fs.statSync(con).isDirectory(), 'the Agent\'s folder is made again')
    assert.deepEqual(asked.filter(Boolean), ['con'])
  } finally {
    fs.rmSync(root, { recursive: true, force: true })
  }
})

// Brief 275, step 4, part A, point 2: a file put in a message and an answer to an Agent's question act in their
// conversation's folder (the engine stages the file there, gateway/session_ancillary.py attach_file; the answer lets the
// turn go on). Each is judged like a turn: refused in a conversation whose recorded folder fails. The answer never waits
// behind a held frame of its conversation; it names no conversation, so its question's is used (the engine's request
// carries it).
test('a file put in a message, or an answer to an Agent\'s question, in a conversation whose folder fails is refused like a turn', async () => {
  let there = true

  let release: (judged: Judgement) => void = () => {}

  const relay = createSocketRelay({
    dial: (url, protocols) => new WebSocket(url, protocols),
    log: () => undefined,
    engineReadable: async () => true,
    workFolders: {
      judge: async folder => (folder === '/w/slow' ? new Promise<Judgement>(resolve => { release = resolve }) : yes(String(folder))),
      again: async folder => (there ? yes(folder.real) : { verdict: 'no' })
    }
  })

  const { stand, win, engineSide } = await opened(relay)
  const reply = (id: number, result: Record<string, unknown>) => engineSide.send(JSON.stringify({ jsonrpc: '2.0', id, result }))
  const attach = (id: number) => JSON.stringify({ jsonrpc: '2.0', id, method: 'file.attach', params: { name: 'n', session_id: 'f', path: '/w/notes.md' } })
  const ask = (id: string) => JSON.stringify({ jsonrpc: '2.0', id, method: 'clarify', params: { session_id: 'f', questions: [] } })
  const lock = (id: number, request: string) => JSON.stringify({ jsonrpc: '2.0', id, method: 'clarify.lock', params: { request_id: request, question_id: 'q', answer: 'yes' } })

  win.send(create(1, '/w'))
  await until(() => stand.received.length === 1)
  reply(1, { session_id: 'f', stored_session_id: 'f', info: { cwd: '/w' } })
  await win.until(() => toldOf(win).length === 1)

  engineSide.send(ask('srq-aaaaaaaaaaaa'))
  await win.until(() => win.posted.some(m => m.t === 'message' && String((m as { data: unknown }).data).includes('srq-aaaaaaaaaaaa')))
  win.send(attach(2))
  win.send(lock(3, 'srq-aaaaaaaaaaaa'))
  await until(() => stand.received.length === 3)
  assert.deepEqual(sentIds(stand).slice(1).sort(), [2, 3], 'both pass while the folder is the one judged')

  there = false
  engineSide.send(ask('srq-bbbbbbbbbbbb'))
  await win.until(() => win.posted.some(m => m.t === 'message' && String((m as { data: unknown }).data).includes('srq-bbbbbbbbbbbb')))
  win.send(attach(4))
  win.send(lock(5, 'srq-bbbbbbbbbbbb'))
  await win.until(() => toldOf(win).filter(told => told.error).length === 2)
  assert.deepEqual(toldOf(win).filter(told => told.error).map(told => [told.id, told.error.message]).sort(), [[4, FOLDER_WORDS], [5, FOLDER_WORDS]])
  assert.equal(stand.received.length, 3)

  // An answer does not wait behind a frame of its conversation still being judged.
  there = true
  engineSide.send(ask('srq-cccccccccccc'))
  await win.until(() => win.posted.some(m => m.t === 'message' && String((m as { data: unknown }).data).includes('srq-cccccccccccc')))
  win.send(move(6, 'f', '/w/slow'))
  win.send(lock(7, 'srq-cccccccccccc'))
  await until(() => stand.received.length === 4)
  assert.equal(sentIds(stand)[3], 7)
  release(yes('/w/slow'))
  await until(() => stand.received.length === 5)
})

// Brief 275, step 4, part B, slice 5 (the orchestrator's go of 5 December 2026). An Approval's yes lets its command run
// in its conversation's folder: from the window, by `approval.respond` or by its answer to the engine's own `approval`
// request, it is judged like a turn against main's record. A no runs nothing and always passes.
test('an Approval\'s yes in a conversation whose folder fails is refused like a turn, by either road; a no always passes', async () => {
  let there = true
  // Send-back 1 of part B, F1: main asks the engine which cards wait in the conversation; card 'r' does.
  const own = await ownEngine((session, method) => (method === 'approval.pending' ? CARD_R : { result: { session_id: session, info: { cwd: '/w' } } }))

  const relay = askingRelay(own, {
    workFolders: { judge: async folder => yes(String(folder)), again: async folder => (there ? yes(folder.real) : { verdict: 'no' }) }
  })

  const { stand, win, engineSide } = await openedAs(relay, 'local:writer')

  const respond = (id: number, choice: string) =>
    JSON.stringify({ jsonrpc: '2.0', id, method: 'approval.respond', params: { session_id: 'f', request_id: 'r', choice } })

  const ask = (id: string) => JSON.stringify({ jsonrpc: '2.0', id, method: 'approval', params: { session_id: 'f', command: 'ls' } })
  const answer = (id: string, choice: string) => JSON.stringify({ jsonrpc: '2.0', id, result: { choice } })

  const asked = async (id: string) => {
    engineSide.send(ask(id))
    await win.until(() => win.posted.some(m => m.t === 'message' && String((m as { data: unknown }).data).includes(id)))
  }

  const sent = () => stand.received.map(frame => JSON.parse(String(frame)))

  win.send(create(1, '/w'))
  await until(() => stand.received.length === 1)
  engineSide.send(JSON.stringify({ jsonrpc: '2.0', id: 1, result: { session_id: 'f', stored_session_id: 'f', info: { cwd: '/w' } } }))
  await win.until(() => toldOf(win).length === 1)

  await asked('srq-aaaaaaaaaaaa')
  win.send(respond(2, 'once'))
  win.send(answer('srq-aaaaaaaaaaaa', 'once'))
  await until(() => stand.received.length === 3)

  there = false
  await asked('srq-bbbbbbbbbbbb')
  await asked('srq-cccccccccccc')
  win.send(respond(3, 'once'))
  win.send(answer('srq-bbbbbbbbbbbb', 'once'))
  await win.until(() => toldOf(win).some(told => told.id === 3))
  assert.deepEqual(toldOf(win).find(told => told.id === 3), { jsonrpc: '2.0', id: 3, error: { code: -32003, message: FOLDER_WORDS } })

  win.send(respond(4, 'deny'))
  win.send(answer('srq-cccccccccccc', 'deny'))
  await until(() => stand.received.length === 5)
  assert.deepEqual(sent().slice(3).map(frame => frame.id).sort(), [4, 'srq-cccccccccccc'], 'each no goes')
  assert.equal(sent().filter(frame => frame.id === 3 || frame.id === 'srq-bbbbbbbbbbbb').length, 0, 'neither yes reaches the engine')
})

// Part B, slice 5: what main's own Approval door (approval-door.ts, brief 282) asks before it sends a yes. One owner, the
// relay's record: a conversation main keeps is judged by it, whatever folder is given; one it does not keep is judged by
// the folder the engine's own reply names, and recorded so; with no folder, no. A cwd from the window is never asked for.
test('mayRun: a yes is judged by the relay\'s record; with none, by the engine\'s own folder, then recorded; with no folder, no', async () => {
  const judged: string[] = []
  const againFor: string[] = []
  let there = true

  const relay = createSocketRelay({
    dial: (url, protocols) => new WebSocket(url, protocols),
    log: () => undefined,
    workFolders: {
      judge: async folder => {
        judged.push(String(folder))

        return String(folder).startsWith('/w') ? yes(String(folder)) : { verdict: 'no' }
      },
      again: async folder => {
        againFor.push(folder.real)

        return there ? yes(folder.real) : { verdict: 'no' }
      }
    }
  })

  const { stand, win, engineSide } = await opened(relay)
  const reply = (id: number, result: Record<string, unknown>) => engineSide.send(JSON.stringify({ jsonrpc: '2.0', id, result }))

  win.send(create(1, '/w'))
  await until(() => stand.received.length === 1)
  reply(1, { session_id: 'f', stored_session_id: 'f', info: { cwd: '/w' } })
  await win.until(() => toldOf(win).length === 1)

  // A conversation main keeps: judged by its record, never by the folder given.
  judged.length = 0
  assert.equal((await relay.mayRun('f', '/elsewhere')).verdict, 'yes')
  assert.deepEqual([judged, againFor.at(-1)], [[], '/w'])
  there = false
  assert.deepEqual(await relay.mayRun('f', '/w'), { verdict: 'no' })
  there = true

  // One main does not keep: the engine's folder judged, and recorded, so the next ask and the window's turns use it.
  assert.equal((await relay.mayRun('g', '/w/g')).verdict, 'yes')
  assert.deepEqual(judged, ['/w/g'])
  assert.equal((await relay.mayRun('g', '/nowhere')).verdict, 'yes', 'the record decides, not the folder given')
  assert.deepEqual([judged, againFor.at(-1)], [['/w/g'], '/w/g'])
  there = false
  win.send(submit(2, 'g'))
  await win.until(() => toldOf(win).length === 2)
  assert.deepEqual(toldOf(win)[1], { jsonrpc: '2.0', id: 2, error: { code: -32003, message: FOLDER_WORDS } })
  there = true

  // No folder in the engine's reply (a conversation not on this computer), or one that fails: no, and recorded so.
  assert.deepEqual(await relay.mayRun('h', undefined), { verdict: 'no' })
  assert.deepEqual(await relay.mayRun('h', '/w/h'), { verdict: 'no' }, 'a later folder given does not replace the record')
  assert.deepEqual(await relay.mayRun('k', '/outside'), { verdict: 'no' })
  assert.deepEqual(await relay.mayRun('m', 42), { verdict: 'no' })
  assert.deepEqual(await relay.mayRun('', '/w'), { verdict: 'no' })
  assert.deepEqual(await relay.mayRun(7 as unknown as string, '/w'), { verdict: 'no' })

  // The window's own resume, the engine's newer answer, replaces what the door recorded.
  win.send(JSON.stringify({ jsonrpc: '2.0', id: 3, method: 'session.resume', params: { session_id: 'h' } }))
  await until(() => stand.received.length === 2)
  reply(3, { session_id: 'h', stored_session_id: 'h', revision: 1, info: { cwd: '/w/h' } })
  await win.until(() => toldOf(win).length === 3)
  assert.equal((await relay.mayRun('h', undefined)).verdict, 'yes')
})

// Part B, slice 5: an Agent's own folder deleted is made again for a yes, as for a turn (part A); a check that hangs
// gives "still setting up" within the limit, one that throws gives no, and mayRun never rejects. At the cap of
// conversations kept, one main does not keep is judged without being kept.
test('mayRun: an Agent\'s deleted folder is made again; a slow check is "setting up", a broken one no; at the cap nothing is kept', async () => {
  const remadeFor: string[] = []

  const relay = createSocketRelay({
    dial: (url, protocols) => new WebSocket(url, protocols),
    log: () => undefined,
    checkLimitMs: 100,
    mostRecorded: 1,
    workFolders: {
      judge: async folder => {
        if (folder === '/slow') {return new Promise<Judgement>(() => {})}

        if (folder === '/broken') {throw new Error('the add-on could not be read')}

        return folder === '/agents/frank' ? { verdict: 'no', because: 'agent-folder' } : yes(String(folder))
      },
      again: async folder => yes(folder.real),
      remade: async folder => {
        remadeFor.push(folder)

        return yes(folder, 9n)
      }
    }
  })

  assert.deepEqual(await relay.mayRun('slow', '/slow'), { verdict: 'setting-up' })
  assert.deepEqual(await relay.mayRun('broken', '/broken'), { verdict: 'no' })
  // 'slow' is kept, as a resume whose folder fails is (slice 1): the cap of one is reached, so 'broken' was judged without
  // being kept, and so is 'frank': asked twice, its folder is made again twice, never taken from a record.
  assert.equal((await relay.mayRun('frank', '/agents/frank')).verdict, 'yes')
  assert.equal((await relay.mayRun('frank', '/agents/frank')).verdict, 'yes')
  assert.deepEqual(remadeFor, ['/agents/frank', '/agents/frank'])

  // Review 298, F4: at the cap a conversation is judged by the folder given, without a record; one named by no id is
  // still no, whatever that folder.
  assert.deepEqual(await relay.mayRun('', '/w/x'), { verdict: 'no' })
})

// The orchestrator's ruling of 5 December 2026 (part B, slice 5): a yes from the window for a conversation main keeps no
// record of does what main's Approval door does. Main asks the engine on its own connection (the door's connector, never
// the window's socket) for that conversation's folder (`session.resume`, `omit_messages`), judges it with mayRun, keeps
// the record, and only then lets the yes through. No reply, no `info.cwd`, a failing folder or an error: it does not go.
// A no always passes. The Inbox's case: a card of a conversation never opened in this run.
test('a yes for a conversation main keeps no record of: main asks the engine on its own connection, judges, keeps, and only then lets it go', async () => {
  const cwds: Record<string, unknown> = { inbox: '/w/inbox', out: '/outside', bg: '/w/bg' }

  const own = await ownEngine((session, method) =>
    session === 'gone' ? { error: { code: 4004, message: 'not found', data: { reason: 'not_found' } } }
      : method === 'approval.pending' ? CARD_R
        : session === 'far' ? { result: { session_id: 'far', info: { desktop_protocol: 1 } } }
          : { result: { session_id: session, info: { cwd: cwds[session] } } })

  const relay = createSocketRelay({
    dial: (url, protocols) => new WebSocket(url, protocols),
    log: () => undefined,
    connectOwn: async label => {
      own.labels.push(label)
      const { url, protocols } = engineDial(own.stand.base, 'own-ticket')

      return new WebSocket(url, protocols) as never
    },
    workFolders: { judge: async folder => (String(folder).startsWith('/w') ? yes(String(folder)) : { verdict: 'no' }), again: async folder => yes(folder.real) }
  })

  const { stand, win, engineSide } = await openedAs(relay, 'local:writer')

  const respond = (id: number, session: string, choice: string) =>
    JSON.stringify({ jsonrpc: '2.0', id, method: 'approval.respond', params: { session_id: session, request_id: 'r', choice, profile: 'writer' } })

  const refusedWith = async (id: number) => {
    await win.until(() => toldOf(win).some(told => told.id === id))

    return toldOf(win).find(told => told.id === id)?.error?.message
  }

  // The Inbox: a card of a conversation this window never opened. Asked on main's own connection, judged, then sent.
  win.send(respond(1, 'inbox', 'once'))
  await until(() => stand.received.length === 1)
  assert.equal(JSON.parse(String(stand.received[0])).id, 1)
  assert.deepEqual(own.labels, ['local:writer'], 'main\'s own connection, for the relay\'s engine')
  // Then which cards wait there (send-back 1 of part B, F1), for the conversation the engine answered, in its profile.
  assert.deepEqual(own.asked.map(frame => [frame.method, frame.params]), [
    ['session.resume', { session_id: 'inbox', omit_messages: true, profile: 'writer' }],
    ['approval.pending', { session_id: 'inbox', profile: 'writer' }]
  ])
  await until(() => own.stand.closes.length === 1)

  // Kept: the next yes is judged by the record, whatever the engine answers of its folder now; the engine is asked again
  // only which cards wait there.
  cwds.inbox = '/outside'
  win.send(respond(2, 'inbox', 'once'))
  await until(() => stand.received.length === 2)
  assert.deepEqual(own.asked.slice(2).map(frame => frame.method), ['session.resume', 'approval.pending'])

  // A failing folder, no folder in the engine's reply, an error: refused, never sent.
  win.send(respond(3, 'out', 'once'))
  assert.equal(await refusedWith(3), FOLDER_WORDS)
  win.send(respond(4, 'far', 'once'))
  assert.equal(await refusedWith(4), FOLDER_WORDS)
  win.send(respond(5, 'gone', 'once'))
  assert.equal(await refusedWith(5), FOLDER_WORDS)

  // A no always passes, and nothing is asked for it.
  const askedBefore = own.asked.length
  win.send(respond(6, 'never', 'deny'))
  await until(() => stand.received.length === 3)
  assert.deepEqual([JSON.parse(String(stand.received[2])).id, own.asked.length], [6, askedBefore])

  // The other road: the window's answer to the engine's own `approval` request, for a conversation main keeps no record of.
  engineSide.send(JSON.stringify({ jsonrpc: '2.0', id: 'srq-bbbbbbbbbbbb', method: 'approval', params: { session_id: 'bg', command: 'ls' } }))
  await win.until(() => win.posted.some(m => m.t === 'message' && String((m as { data: unknown }).data).includes('srq-bbbbbbbbbbbb')))
  win.send(JSON.stringify({ jsonrpc: '2.0', id: 'srq-bbbbbbbbbbbb', result: { choice: 'once' } }))
  await until(() => stand.received.length === 4)
  assert.equal(JSON.parse(String(stand.received[3])).id, 'srq-bbbbbbbbbbbb')
  assert.deepEqual(own.asked.at(-1)?.params, { session_id: 'bg', omit_messages: true })
  assert.equal(stand.received.filter(frame => [3, 4, 5].includes(JSON.parse(String(frame)).id)).length, 0)

  // A yes to a request that names no conversation: nothing to judge by, and nothing asked. It does not go.
  const askedSoFar = own.asked.length
  engineSide.send(JSON.stringify({ jsonrpc: '2.0', id: 'srq-cccccccccccc', method: 'approval', params: { command: 'ls' } }))
  await win.until(() => win.posted.some(m => m.t === 'message' && String((m as { data: unknown }).data).includes('srq-cccccccccccc')))
  win.send(JSON.stringify({ jsonrpc: '2.0', id: 'srq-cccccccccccc', result: { choice: 'once' } }))
  win.send(ping(7))
  await until(() => stand.received.some(frame => JSON.parse(String(frame)).id === 7))
  await new Promise(resolve => setTimeout(resolve, 50))
  assert.deepEqual([stand.received.filter(frame => JSON.parse(String(frame)).id === 'srq-cccccccccccc').length, own.asked.length], [0, askedSoFar])
})

test('a yes main cannot ask about (no connection of its own, no reply in time) does not go, reads "still setting up", and is asked again next time', async () => {
  const own = await ownEngine(() => null)

  const relay = createSocketRelay({
    dial: (url, protocols) => new WebSocket(url, protocols),
    log: () => undefined,
    askLimitMs: 150,
    connectOwn: async label => {
      own.labels.push(label)
      const { url, protocols } = engineDial(own.stand.base, 'own-ticket')

      return new WebSocket(url, protocols) as never
    },
    workFolders: { judge: async folder => yes(String(folder)), again: async folder => yes(folder.real) }
  })

  const { stand, win } = await openedAs(relay, 'local:writer')
  const respond = (id: number) => JSON.stringify({ jsonrpc: '2.0', id, method: 'approval.respond', params: { session_id: 'quiet', request_id: 'r', choice: 'once' } })

  win.send(respond(1))
  await win.until(() => toldOf(win).some(told => told.id === 1))
  assert.equal(toldOf(win).find(told => told.id === 1)?.error?.message, 'Joyfillia is still setting up. Try again in a moment.')
  await until(() => own.stand.closes.length === 1)
  win.send(respond(2))
  await win.until(() => toldOf(win).some(told => told.id === 2))
  assert.equal(own.asked.length, 2, 'nothing was recorded: asked again')

  // A connection of main's that opens only after the limit is closed at once, never left open.
  const slow = createSocketRelay({
    dial: (url, protocols) => new WebSocket(url, protocols),
    log: () => undefined,
    askLimitMs: 50,
    connectOwn: async () => {
      await new Promise(resolve => setTimeout(resolve, 200))
      const { url, protocols } = engineDial(own.stand.base, 'own-ticket')

      return new WebSocket(url, protocols) as never
    },
    workFolders: { judge: async folder => yes(String(folder)), again: async folder => yes(folder.real) }
  })

  const late = await openedAs(slow, 'local:writer')
  late.win.send(respond(5))
  await late.win.until(() => toldOf(late.win).some(told => told.id === 5))
  // Closed while it was still connecting, it never reaches the engine; left open, it would.
  await new Promise(resolve => setTimeout(resolve, 600))
  assert.deepEqual([own.stand.sockets.length, own.stand.closes.length, own.asked.length], [2, 2, 2], 'no connection is left open, and nothing more is asked')

  // A relay with no label, or a main with no connection of its own: nothing to ask, nothing sent.
  const bare = createSocketRelay({
    dial: (url, protocols) => new WebSocket(url, protocols),
    log: () => undefined,
    workFolders: { judge: async folder => yes(String(folder)), again: async folder => yes(folder.real) }
  })

  const second = await openedAs(bare, 'local:writer')
  second.win.send(respond(3))
  await second.win.until(() => toldOf(second.win).some(told => told.id === 3))
  assert.equal(toldOf(second.win).find(told => told.id === 3)?.error?.message, 'Joyfillia is still setting up. Try again in a moment.')
  assert.equal(stand.received.length + second.stand.received.length, 0)
})

// Send-back 1 of part B, F1 (review 298). The engine finds the card a yes is for by `request_id` (tui_gateway/
// methods_prompt.py approval.respond: in the conversation `session_id` names, or in every live one when that is not live)
// or by `prompt_id` (gateway/session_controls.py respond, in the conversation's own list). A yes judged by `session_id`
// alone could name a conversation whose folder passes and the card of one whose folder fails. Main asks the engine on its
// own connection which cards wait in the conversation the yes names (`approval.pending`), and lets it go only when every
// card it names is one of them. A yes naming none does not go. A no always passes.
test('a yes goes only for cards that wait in the conversation it names, as the engine lists them on main\'s own connection; a no always passes', async () => {
  const waiting: Record<string, string[]> = { a: ['card-a'], b: ['card-b'] }

  const own = await ownEngine((session, method) =>
    method === 'approval.pending'
      ? { result: { approvals: (waiting[session] ?? []).map(id => ({ request_id: id, command: 'ls' })) } }
      : { result: { session_id: session, info: { cwd: session === 'b' ? '/home/x' : `/w/${session}` } } })

  const relay = askingRelay(own)
  const { stand, win, engineSide } = await openedAs(relay, 'local:writer')
  const reply = (id: number, result: Record<string, unknown>) => engineSide.send(JSON.stringify({ jsonrpc: '2.0', id, result }))

  // The review's probe: A recorded at /w/a, B recorded at the home folder, a card waiting in each.
  win.send(create(1, '/w/a'))
  await until(() => stand.received.length === 1)
  reply(1, { session_id: 'a', stored_session_id: 'a', info: { cwd: '/w/a' } })
  win.send(JSON.stringify({ jsonrpc: '2.0', id: 2, method: 'session.resume', params: { session_id: 'b' } }))
  await until(() => stand.received.length === 2)
  reply(2, { session_id: 'b', stored_session_id: 'b', info: { cwd: '/home/x' } })
  await win.until(() => toldOf(win).length === 2)

  const respond = (id: number, params: Record<string, unknown>) =>
    JSON.stringify({ jsonrpc: '2.0', id, method: 'approval.respond', params: { session_id: 'a', choice: 'once', ...params } })

  const toldTo = async (id: number) => {
    await win.until(() => toldOf(win).some(told => told.id === id))

    return toldOf(win).find(told => told.id === id)?.error?.message
  }

  win.send(respond(3, { request_id: 'card-b' }))
  win.send(respond(4, { prompt_id: 'card-b', execution_generation: 1 }))
  win.send(respond(5, { request_id: 'card-a', prompt_id: 'card-b' }))
  win.send(respond(6, {}))
  win.send(respond(7, { request_id: 'card-a' }))
  win.send(respond(8, { request_id: 'card-b', choice: 'deny' }))
  win.send(respond(9, { session_id: 'b', request_id: 'card-b' }))

  // Another conversation's card reads that it no longer waits (send-back 2, S2: its own words); a yes naming no card,
  // which the window's own client never sends, reads the general refusal.
  for (const id of [3, 4, 5]) {assert.equal(await toldTo(id), CARD_GONE_WORDS, `yes ${id}`)}
  assert.equal(await toldTo(6), 'Joyfillia does not allow this from its window.')
  assert.equal(await toldTo(9), FOLDER_WORDS)
  await until(() => stand.received.length === 4)
  await new Promise(resolve => setTimeout(resolve, 50))
  assert.deepEqual(sentIds(stand).slice(2).sort(), [7, 8], 'only the yes for its own card, and the no')

  // Asked on main's own connection, for the conversation the yes names, by the id the engine answered; the yeses of one
  // conversation sent together are one ask (F3); a yes that names no card asks nothing.
  assert.deepEqual(own.asked.filter(frame => frame.method === 'approval.pending').map(frame => frame.params).sort((x, y) => JSON.stringify(x).localeCompare(JSON.stringify(y))),
    [{ session_id: 'a' }, { session_id: 'a' }, { session_id: 'b' }])
  // The burst's misses asked once more, together, once (send-back 2, S2).
  assert.deepEqual(own.asked.filter(frame => frame.method === 'session.resume').length, 3)

  // A card main learnt nothing of before: asked again, and it goes once the engine lists it there.
  waiting.a = ['card-a', 'card-a2']
  win.send(respond(10, { prompt_id: 'card-a2', execution_generation: 1 }))
  await until(() => sentIds(stand).includes(10))

  // The engine lists no cards (an error, or no list): no card waits there.
  own.answer = (session, method) => (method === 'approval.pending' ? { error: { code: 4004, message: 'not_found' } } : { result: { session_id: session, info: { cwd: '/w/a' } } })
  win.send(respond(11, { request_id: 'card-a' }))
  assert.equal(await toldTo(11), CARD_GONE_WORDS)
  own.answer = (session, method) => (method === 'approval.pending' ? { result: {} } : { result: { session_id: session, info: { cwd: '/w/a' } } })
  win.send(respond(12, { request_id: 'card-a' }))
  assert.equal(await toldTo(12), CARD_GONE_WORDS)
  assert.equal(stand.received.filter(frame => [3, 4, 5, 6, 9, 11, 12].includes(JSON.parse(String(frame)).id)).length, 0)

  // The engine answers the resume with the id it holds the conversation by: the cards are asked for by that id.
  own.answer = (session, method) =>
    method === 'approval.pending'
      ? { result: { approvals: session === 'live-s' ? [{ request_id: 'card-s' }] : [] } }
      : { result: { session_id: 'live-s', info: { cwd: '/w/s' } } }

  win.send(respond(13, { session_id: 'stored-s', request_id: 'card-s' }))
  await until(() => sentIds(stand).includes(13))
  assert.deepEqual(own.asked.at(-1)?.params, { session_id: 'live-s' })
})

// Send-back 1 of part B, F2 (review 298). What runs in a conversation main keeps no record of is asked of the engine on
// main's own connection, judged and kept before it goes, as a yes is; and what is sent right behind the window's own
// resume of a conversation waits for that resume's answer, and is judged by the record it makes.
test('a turn in a conversation main keeps no record of is asked of the engine, judged and kept first; a frame behind its own resume waits for that resume', async () => {
  const own = await ownEngine(session => ({ result: { session_id: session, info: { cwd: session.startsWith('h') ? '/home/x' : `/w/${session}` } } }))
  const relay = askingRelay(own)
  const { stand, win, engineSide } = await openedAs(relay, 'local:writer')
  const reply = (id: number, result: Record<string, unknown>) => engineSide.send(JSON.stringify({ jsonrpc: '2.0', id, result }))
  const resume = (id: number, session: string) => JSON.stringify({ jsonrpc: '2.0', id, method: 'session.resume', params: { session_id: session } })

  const toldTo = async (id: number) => {
    await win.until(() => toldOf(win).some(told => told.id === id))

    return toldOf(win).find(told => told.id === id)?.error?.message
  }

  // A turn in a conversation never opened: asked, judged, kept, in the profile the turn names (send-back 2, N1: an
  // Agent's turn carries its profile, and the engine finds the conversation only there); the next turn uses the record.
  win.send(JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'prompt.submit', params: { session_id: 'n', text: 'hi', submission_id: 'x1', profile: 'writer' } }))
  await until(() => sentIds(stand).includes(1))
  assert.deepEqual(own.asked.map(frame => [frame.method, frame.params]), [['session.resume', { session_id: 'n', omit_messages: true, profile: 'writer' }]])
  win.send(submit(2, 'n'))
  await until(() => sentIds(stand).includes(2))
  assert.equal(own.asked.length, 1)

  // One whose folder is the home: refused, never sent.
  win.send(submit(3, 'home-1'))
  assert.equal(await toldTo(3), FOLDER_WORDS)

  // The review's probe: a resume and, at once, a turn. The turn waits for the resume's answer, and is judged by it.
  win.send(resume(4, 'r'))
  win.send(submit(5, 'r'))
  await until(() => sentIds(stand).includes(4))
  await new Promise(resolve => setTimeout(resolve, 100))
  assert.equal(sentIds(stand).includes(5), false, 'it waits for the resume\'s answer')
  reply(4, { session_id: 'r', stored_session_id: 'r', info: { cwd: '/home/r' } })
  assert.equal(await toldTo(5), FOLDER_WORDS)

  win.send(resume(6, 'p'))
  win.send(submit(7, 'p'))
  await until(() => sentIds(stand).includes(6))
  reply(6, { session_id: 'p', stored_session_id: 'p', info: { cwd: '/w/p' } })
  await until(() => sentIds(stand).includes(7))
  assert.equal(own.asked.filter(frame => ['r', 'p'].includes((frame.params as { session_id: string }).session_id)).length, 0, 'judged by the resume\'s record, nothing asked')

  // A resume the engine answers with an error: nothing recorded, so the turn behind it is asked of the engine.
  win.send(resume(8, 'q'))
  win.send(submit(9, 'q'))
  await until(() => sentIds(stand).includes(8))
  engineSide.send(JSON.stringify({ jsonrpc: '2.0', id: 8, error: { code: 4004, message: 'not_found' } }))
  await until(() => sentIds(stand).includes(9))
  assert.deepEqual(own.asked.at(-1)?.params, { session_id: 'q', omit_messages: true })
  assert.equal(stand.received.filter(frame => [3, 5].includes(JSON.parse(String(frame)).id)).length, 0)

  // A main with no connection of its own: a turn in a conversation it keeps no record of does not go.
  const bare = createSocketRelay({ dial: (url, protocols) => new WebSocket(url, protocols), log: () => undefined, workFolders: { judge: async folder => yes(String(folder)), again: async folder => yes(folder.real) } })
  const second = await openedAs(bare, 'local:writer')
  second.win.send(submit(1, 'z'))
  await second.win.until(() => toldOf(second.win).some(told => told.id === 1))
  assert.equal(toldOf(second.win)[0].error?.message, SETTING_UP_WORDS)
  assert.equal(second.stand.received.length, 0)
})

// Send-back 1 of part B, F3 (review 298). Many frames waiting on asks at once: one ask per conversation (the others wait
// on it), at most four conversations asked about at once across main. Send-back 2, S1 (review 299): past four, a frame
// waits for a free ask, within the cap of frames held; past that cap it is refused with words. The relay is never closed
// for it: 70 yeses for 70 conversations once closed the person's whole connection.
test('many frames waiting on asks: one ask per conversation, four conversations at once, the others wait; past the cap refused in words; the relay stays open', async () => {
  let open: () => void = () => {}
  const own = await ownEngine((session, method) => (method === 'approval.pending' ? CARD_R : { result: { session_id: session, info: { cwd: `/w/${session}` } } }))
  own.gate = new Promise(resolve => { open = resolve })
  // Main's connections of its own still open, as main sees them: opened, and not yet closed by main.
  let openNow = 0
  let most = 0

  const relay = askingRelay(own, {
    connectOwn: async () => {
      openNow++
      most = Math.max(most, openNow)
      const { url, protocols } = engineDial(own.stand.base, 'own-ticket')
      const socket = new WebSocket(url, protocols)
      const close = socket.close.bind(socket)
      let closed = false

      socket.close = (...args: Parameters<WebSocket['close']>) => {
        if (!closed) {openNow--}
        closed = true
        close(...args)
      }

      return socket as never
    }
  })

  const { stand, win } = await openedAs(relay, 'local:writer')
  const respond = (id: number, session: string) => JSON.stringify({ jsonrpc: '2.0', id, method: 'approval.respond', params: { session_id: session, request_id: 'r', choice: 'once' } })

  for (let id = 1; id <= 5; id++) {win.send(submit(id, 'one'))}

  for (let id = 6; id <= 75; id++) {win.send(respond(id, `c${id}`))}

  // 75 frames: 64 held, the 11 past the cap refused in words.
  await win.until(() => toldOf(win).length === 11)
  assert.equal(win.isClosed(), false, 'the relay stays open')
  assert.deepEqual(toldOf(win).map(told => [told.id, told.error?.message]), Array.from({ length: 11 }, (_, n) => [65 + n, BUSY_WORDS]))
  await until(() => own.stand.sockets.length === 4)
  await new Promise(resolve => setTimeout(resolve, 50))
  assert.equal(own.stand.sockets.length, 4, 'four conversations asked about at once, the five turns of one by one ask')

  // Opened: every held frame goes, four asks at a time.
  open()
  await until(() => stand.received.length === 64, 20_000)
  assert.deepEqual(sentIds(stand).sort((x, y) => x - y), Array.from({ length: 64 }, (_, n) => n + 1))
  assert.ok(most <= 4, `at most four asks at once (${most})`)

  // Once the asks are answered, more may be asked.
  win.send(respond(76, 'c76'))
  await until(() => sentIds(stand).includes(76))
  await until(() => own.stand.closes.length === 61)
}, 30_000)

// Send-back 2, S1 (review 299). Six Inbox yeses in six conversations, the engine slow: the fifth and sixth wait for a free
// ask and go; none is refused. A frame that waits longer than main asks (ASK_LIMIT_MS) for a free one is refused in words.
test('the fifth conversation asked about at once waits for a free ask, and goes; one that waits too long is refused in words', async () => {
  let open: () => void = () => {}
  const own = await ownEngine((session, method) => (method === 'approval.pending' ? CARD_R : { result: { session_id: session, info: { cwd: `/w/${session}` } } }))
  own.gate = new Promise(resolve => { open = resolve })
  const relay = askingRelay(own)
  const { stand, win } = await openedAs(relay, 'local:writer')
  const respond = (id: number, session: string) => JSON.stringify({ jsonrpc: '2.0', id, method: 'approval.respond', params: { session_id: session, request_id: 'r', choice: 'once' } })

  for (let id = 1; id <= 6; id++) {win.send(respond(id, `inbox-${id}`))}
  await until(() => own.stand.sockets.length === 4)
  await new Promise(resolve => setTimeout(resolve, 100))
  assert.deepEqual([own.stand.sockets.length, toldOf(win).length], [4, 0], 'two wait, none is refused')
  open()
  await until(() => stand.received.length === 6)
  assert.deepEqual(sentIds(stand).sort((x, y) => x - y), [1, 2, 3, 4, 5, 6])
  assert.equal(toldOf(win).length, 0)

  // An engine that never answers, and twelve yeses: four asks give up at the limit ("still setting up") and free their
  // place for four that waited, which give up too. The four left waiting are refused at their limit, in words, unasked.
  const quiet = await ownEngine(() => null)
  const slow = askingRelay(quiet, { askLimitMs: 300 })
  const second = await openedAs(slow, 'local:writer')

  for (let id = 1; id <= 12; id++) {second.win.send(respond(id, `inbox-${id}`))}
  await second.win.until(() => toldOf(second.win).length === 12, 5000)
  const words = toldOf(second.win).map(m => m.error?.message)
  assert.deepEqual([words.filter(said => said === SETTING_UP_WORDS).length, words.filter(said => said === BUSY_WORDS).length], [8, 4])
  assert.equal(quiet.stand.sockets.length, 8)
  assert.equal(second.stand.received.length, 0)
})

// Send-back 2, S2 (review 299). A yes that joins an ask already in flight is judged by a list the engine took before its
// card existed. On a miss, main asks once more, once only; the card then found goes. A card still missing is refused in
// words of its own.
test('a yes whose card is missing from a list taken before it asks once more, and goes; still missing, it reads its own words', async () => {
  const waiting = ['card-1']

  let release: () => void = () => {}
  let first = true

  const own = await ownEngine((session, method) => {
    if (method !== 'approval.pending') {return { result: { session_id: session, info: { cwd: `/w/${session}` } } }}

    if (first) {
      // The first list is taken now, and held back: the card that comes next is not in it.
      first = false
      own.gate = new Promise(resolve => { release = resolve })
    }

    return { result: { approvals: waiting.map(id => ({ request_id: id })) } }
  })

  const relay = askingRelay(own)
  const { stand, win } = await openedAs(relay, 'local:writer')
  const respond = (id: number, card: string) => JSON.stringify({ jsonrpc: '2.0', id, method: 'approval.respond', params: { session_id: 'a', request_id: card, choice: 'once' } })
  const listed = () => own.asked.filter(frame => frame.method === 'approval.pending').length

  win.send(respond(1, 'card-1'))
  await until(() => listed() === 1)
  waiting.push('card-2')
  win.send(respond(2, 'card-2'))
  await new Promise(resolve => setTimeout(resolve, 50))
  own.gate = undefined
  release()
  await until(() => stand.received.length === 2)
  assert.deepEqual(sentIds(stand).sort(), [1, 2])
  assert.equal(listed(), 2, 'asked once more, for the card the first list missed')

  // A card that never waits there: asked once more, once only, then refused with its own words.
  win.send(respond(3, 'card-9'))
  await win.until(() => toldOf(win).some(told => told.id === 3))
  assert.equal(toldOf(win).find(told => told.id === 3)?.error?.message, CARD_GONE_WORDS)
  assert.equal(listed(), 4)
  assert.equal(stand.received.length, 2)
})

// Send-back 2, N2 (review 299). The wait behind a resume the engine never answers has a limit (ASK_LIMIT_MS): then what
// runs in that conversation is refused in words; a no still passes.
test('what waits behind a resume the engine never answers is refused in words at the limit; a no passes', async () => {
  const own = await ownEngine(session => ({ result: { session_id: session, info: { cwd: `/w/${session}` } } }))
  const relay = askingRelay(own, { askLimitMs: 200 })
  const { stand, win } = await openedAs(relay, 'local:writer')

  win.send(JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'session.resume', params: { session_id: 'r' } }))
  win.send(submit(2, 'r'))
  win.send(JSON.stringify({ jsonrpc: '2.0', id: 3, method: 'approval.respond', params: { session_id: 'r', request_id: 'r', choice: 'deny' } }))
  await win.until(() => toldOf(win).some(told => told.id === 2), 3000)
  assert.equal(toldOf(win).find(told => told.id === 2)?.error?.message, SETTING_UP_WORDS)
  assert.deepEqual(sentIds(stand).sort(), [1, 3])
  assert.equal(own.asked.length, 0, 'nothing asked: the resume is the engine\'s to answer')
})

// Send-back 1 of part B, F3: frames held for a judgement of their conversation are counted apart from those held for a
// file or a folder; at their cap they are refused in words, never the relay closed.
test('at the cap of frames waiting on a judgement of their conversation, one more is refused in words; the relay stays open', async () => {
  let open: () => void = () => {}
  const own = await ownEngine(session => ({ result: { session_id: session, info: { cwd: `/w/${session}` } } }))
  own.gate = new Promise(resolve => { open = resolve })
  const relay = askingRelay(own)
  const { stand, win } = await openedAs(relay, 'local:writer')

  for (let id = 1; id <= 65; id++) {win.send(submit(id, 'one'))}

  await win.until(() => toldOf(win).length === 1)
  assert.deepEqual(toldOf(win)[0], { jsonrpc: '2.0', id: 65, error: { code: -32003, message: BUSY_WORDS } })
  assert.equal(win.isClosed(), false)
  // Refused at the cap, another conversation's turn asks the engine nothing.
  win.send(submit(100, 'three'))
  await win.until(() => toldOf(win).length === 2)
  assert.equal(toldOf(win)[1].id, 100)
  await new Promise(resolve => setTimeout(resolve, 50))
  assert.equal(own.stand.sockets.length, 1, 'one ask, for conversation one')
  open()
  await until(() => stand.received.length === 64)

  // And by bytes: three messages of 7 MB pass the 16 MB main holds; the third is refused in words.
  const big = (id: number) => JSON.stringify({ jsonrpc: '2.0', id, method: 'prompt.submit', params: { session_id: 'two', text: 'x'.repeat(7 * 1024 * 1024), submission_id: `x${id}` } })

  let reopen: () => void = () => {}
  own.gate = new Promise(resolve => { reopen = resolve })
  win.send(big(66))
  win.send(big(67))
  win.send(big(68))
  await win.until(() => toldOf(win).length === 3, 5000)
  assert.deepEqual(toldOf(win)[2], { jsonrpc: '2.0', id: 68, error: { code: -32003, message: BUSY_WORDS } })
  assert.equal(win.isClosed(), false)
  reopen()
  await until(() => stand.received.length === 66, 5000)
})

test('folderWords: the sentence a person reads for each judgement, the relay\'s own', () => {
  assert.equal(folderWords(yes('/w')), null)
  assert.equal(folderWords({ verdict: 'setting-up' }), 'Joyfillia is still setting up. Try again in a moment.')
  assert.equal(folderWords({ verdict: 'no' }), FOLDER_WORDS)
  assert.equal(folderWords({ verdict: 'no', because: 'agent-folder' }), AGENT_FOLDER_MISSING)
  assert.equal(folderWords({ verdict: 'no', because: 'workspace-holds-own' }), "A Workspace cannot be a folder that holds Joyfillia's own files. Choose another folder.")
})

// Brief 275, step 4 (the orchestrator's ruling of 30 November 2026): a file name completed in a conversation whose
// recorded folder fails is refused like a turn; in one whose folder holds, it goes.
test('a file name completed in a conversation whose folder fails is refused like a turn', async () => {
  let there = true

  const relay = createSocketRelay({
    dial: (url, protocols) => new WebSocket(url, protocols),
    log: () => undefined,
    workFolders: { judge: async folder => yes(String(folder)), again: async folder => (there ? yes(folder.real) : { verdict: 'no' }) }
  })

  const { stand, win, engineSide } = await opened(relay)
  const complete = (id: number) => JSON.stringify({ jsonrpc: '2.0', id, method: 'complete.path', params: { word: '@src', session_id: 'f' } })

  win.send(create(1, '/w'))
  await until(() => stand.received.length === 1)
  engineSide.send(JSON.stringify({ jsonrpc: '2.0', id: 1, result: { session_id: 'f', stored_session_id: 'f', info: { cwd: '/w' } } }))
  await win.until(() => toldOf(win).length === 1)

  win.send(complete(2))
  await until(() => stand.received.length === 2)
  there = false
  win.send(complete(3))
  await win.until(() => toldOf(win).length === 2)
  assert.deepEqual(toldOf(win)[1], { jsonrpc: '2.0', id: 3, error: { code: -32003, message: FOLDER_WORDS } })
  assert.equal(stand.received.length, 2)
})

// Review 297 (F3b): a record replaced while main was making an Agent's folder again (a newer resume from another window)
// is never overwritten by the folder that make found.
test('a record replaced while an Agent\'s folder is being made again keeps the newer one', async () => {
  const againAsked: string[] = []

  let release: (judged: Judgement) => void = () => {}

  const relay = createSocketRelay({
    dial: (url, protocols) => new WebSocket(url, protocols),
    log: () => undefined,
    workFolders: {
      judge: async folder => yes(String(folder)),
      again: async folder => {
        againAsked.push(folder.real)

        return folder.real === '/w' ? yes('/w') : { verdict: 'no', because: 'agent-folder' }
      },
      remade: () => new Promise<Judgement>(resolve => { release = resolve })
    }
  })

  const first = await opened(relay)
  const second = await opened(relay)

  first.win.send(create(1, '/agents/frank'))
  await until(() => first.stand.received.length === 1)
  first.engineSide.send(JSON.stringify({ jsonrpc: '2.0', id: 1, result: { session_id: 'f', stored_session_id: 'f', revision: 1, info: { cwd: '/agents/frank' } } }))
  await first.win.until(() => toldOf(first.win).length === 1)

  first.win.send(submit(2, 'f'))
  await until(() => againAsked.length === 1)
  second.win.send(JSON.stringify({ jsonrpc: '2.0', id: 3, method: 'session.resume', params: { session_id: 'f' } }))
  await until(() => second.stand.received.length === 1)
  second.engineSide.send(JSON.stringify({ jsonrpc: '2.0', id: 3, result: { session_id: 'f', stored_session_id: 'f', revision: 5, info: { cwd: '/w' } } }))
  await second.win.until(() => toldOf(second.win).length === 1)

  release(yes('/agents/frank', 9n))
  await until(() => first.stand.received.length === 2)
  second.win.send(submit(4, 'f'))
  await until(() => second.stand.received.length === 2)
  assert.equal(againAsked.at(-1), '/w', 'the newer record, judged')
})

// Brief 275, step 4, part B, slice 1 (the orchestrator's go of 30 November 2026): a conversation opened again whose folder
// fails (one started in the home folder before Joyfillia judged folders) is recorded with that folder, so everything
// that runs there is refused with the folder's words; reading it, renaming it, archiving it and stopping it pass, and
// the resume itself is never refused. A reply with no folder is refused too: main cannot tell. An Agent's own folder
// still goes through `remade` (part A).
test('a conversation opened again in a folder that fails is recorded: what runs there is refused; reading, rename, archive and a stop pass', async () => {
  const remadeFor: string[] = []

  const relay = createSocketRelay({
    dial: (url, protocols) => new WebSocket(url, protocols),
    log: () => undefined,
    engineReadable: async () => true,
    workFolders: {
      judge: async folder => (folder === '/w' ? yes(folder) : folder === '/agents/frank' ? { verdict: 'no', because: 'agent-folder' } : { verdict: 'no' }),
      again: async folder => yes(folder.real),
      remade: async folder => {
        remadeFor.push(folder)

        return yes(folder, 9n)
      }
    }
  })

  const { stand, win, engineSide } = await opened(relay)
  const reply = (id: number, result: Record<string, unknown>) => engineSide.send(JSON.stringify({ jsonrpc: '2.0', id, result }))
  const send = (id: number, method: string, params: Record<string, unknown>) => win.send(JSON.stringify({ jsonrpc: '2.0', id, method, params }))
  const errors = () => toldOf(win).filter(told => told.error).map(told => [told.id, told.error.message])

  const reopened = [['home', { cwd: '/home/x' }], ['bare', {}], ['frank', { cwd: '/agents/frank' }], ['fine', { cwd: '/w' }]] as const

  for (const [index, [session, info]] of reopened.entries()) {
    send(index + 1, 'session.resume', { session_id: session })
    await until(() => stand.received.length === index + 1)
    reply(index + 1, { session_id: session, stored_session_id: session, revision: 1, info })
  }

  await win.until(() => toldOf(win).length === 4)
  assert.deepEqual(errors(), [], 'the resume itself is never refused')

  send(10, 'prompt.submit', { session_id: 'home', text: 'hi', submission_id: 'x10' })
  send(11, 'file.attach', { name: 'n', session_id: 'home', path: '/home/x/notes.md' })
  send(12, 'complete.path', { word: '@src', session_id: 'home' })
  send(13, 'slash.exec', { session_id: 'home', command: '/compress' })
  send(14, 'prompt.submit', { session_id: 'bare', text: 'hi', submission_id: 'x14' })
  await win.until(() => errors().length === 5)
  assert.deepEqual(errors().sort(), [[10, FOLDER_WORDS], [11, FOLDER_WORDS], [12, FOLDER_WORDS], [13, FOLDER_WORDS], [14, FOLDER_WORDS]])
  assert.equal(stand.received.length, 4)

  const mutate = (id: number, operation: string, payload: Record<string, unknown>) =>
    send(id, 'session.mutate', { session_id: 'home', request_id: `m${id}`, expected_revision: 1, operation, payload })

  mutate(20, 'rename', { title: 'Earlier conversation with Frank' })
  mutate(21, 'archive', { archived: true })
  send(22, 'session.events.since', { session_id: 'home', after: 0 })
  send(23, 'session.interrupt', { session_id: 'home' })
  send(24, 'process.list', { session_id: 'home' })
  await until(() => stand.received.length === 9)
  assert.deepEqual(sentIds(stand).slice(4).sort(), [20, 21, 22, 23, 24])

  // An Agent's own folder: made again and judged afresh (part A), then its turn goes; a Workspace's folder goes as before.
  send(30, 'prompt.submit', { session_id: 'frank', text: 'hi', submission_id: 'x30' })
  send(31, 'prompt.submit', { session_id: 'fine', text: 'hi', submission_id: 'x31' })
  await until(() => stand.received.length === 11)
  assert.deepEqual(remadeFor, ['/agents/frank'])
})

// Review 294, finding 1: a request with no id, or `id: null`, would run in the engine and its reply could never be
// recorded (the review's probe: a create of a copy with no id, the copy swapped, the next message reached the engine).
// The window's client always gives an id, so such a frame closes the relay and reaches nothing.
test('a create with no id, or with id null, closes the relay and never reaches the engine', async () => {
  for (const id of [undefined, null]) {
    const relay = createSocketRelay({
      dial: (url, protocols) => new WebSocket(url, protocols),
      log: () => undefined,
      workFolders: { judge: async folder => yes(folder), again: async folder => yes(folder.real) }
    })

    const { stand, win } = await opened(relay)
    const read = { jsonrpc: '2.0', ...(id === undefined ? {} : { id }), method: 'session.create', params: { request_id: 'r', source: 'gui', cwd: '/w/.worktrees/session-0123abcd' } }
    win.send(JSON.stringify(read))
    await win.until(() => win.isClosed())
    assert.deepEqual(win.posted.at(-1), { t: 'close', code: 1008, reason: 'a frame this app cannot read', wasClean: false })
    await new Promise(resolve => setTimeout(resolve, 50))
    assert.deepEqual(stand.received, [], String(id))
  }
})

// Review 294, finding 2: a reply is the engine's answer to one request, by its id and the id's kind. An engine request
// that carries an id equal to one in flight answers nothing (it has a method), and a reply to the string "1" is not the
// reply to the number 1 (the engine echoes the id as it was sent, tui_gateway/ws.py).
// Brief 275, slice 4 (the orchestrator's go of 30 November 2026): a create with no folder would work wherever the engine
// falls back to, the home folder. It never reaches the engine; the window reads words about a folder; the relay stays
// open, and a create in a folder still goes.
test('a create with no folder never reaches the engine, and the person reads why; the relay stays open', async () => {
  const relay = createSocketRelay({
    dial: (url, protocols) => new WebSocket(url, protocols),
    log: () => undefined,
    workFolders: { judge: async cwd => yes(String(cwd)), again: async folder => ({ verdict: 'yes', folder }) }
  })

  const { stand, win } = await opened(relay)

  const bare = (id: number, params: Record<string, unknown>) =>
    JSON.stringify({ jsonrpc: '2.0', id, method: 'session.create', params: { request_id: `r${id}`, source: 'gui', ...params } })

  win.send(create(1))
  win.send(bare(2, { cwd: '' }))
  win.send(bare(3, { profile: 'frank', title: 'Bot Chat', hidden: true, follow_profile_config: true }))
  await win.until(() => toldOf(win).length === 3)
  assert.deepEqual(toldOf(win).map(told => [told.id, told.error.message]), [[1, NO_FOLDER_WORDS], [2, NO_FOLDER_WORDS], [3, NO_FOLDER_WORDS]])
  assert.equal(stand.received.length, 0)

  win.send(create(4, '/w'))
  await until(() => stand.received.length === 1)
  assert.equal(JSON.parse(String(stand.received[0])).params.cwd, '/w')
  assert.equal(NO_FOLDER, NO_FOLDER_WORDS)
})

test('only the engine\'s reply to that very id, of that kind, settles a request', async () => {
  let stillThere = true

  const relay = createSocketRelay({
    dial: (url, protocols) => new WebSocket(url, protocols),
    log: () => undefined,
    workFolders: { judge: async folder => yes(folder), again: async folder => (stillThere ? yes(folder.real) : { verdict: 'no' }) }
  })

  const { stand, win, engineSide } = await opened(relay)
  const fromEngine = (frame: Record<string, unknown>) => engineSide.send(JSON.stringify({ jsonrpc: '2.0', ...frame }))

  win.send(create(1, '/w/.worktrees/session-0123abcd'))
  await until(() => stand.received.length === 1)

  // A string id that reads like the number in flight is another request: it goes.
  win.send(JSON.stringify({ jsonrpc: '2.0', id: '1', method: 'gateway.ping' }))
  await until(() => stand.received.length === 2)

  // Neither the engine's request with id 1, nor its reply to "1", settles the create: id 1 is still in flight...
  fromEngine({ id: 1, method: 'approval.request', params: {}, result: { session_id: 'x', stored_session_id: 'x', revision: 1, info: { cwd: '/w/x' } } })
  fromEngine({ id: '1', result: { session_id: 'x', stored_session_id: 'x', revision: 1, info: { cwd: '/w/x' } } })
  await win.until(() => win.posted.filter(m => m.t === 'message').length === 2)
  win.send(ping(1))
  await win.until(() => toldOf(win).some(m => m.id === 1 && m.error?.message === BUSY_WORDS))
  assert.equal(stand.received.length, 2)

  // ...and the create's own reply still records its folder: swapped, the next message is refused.
  fromEngine({ id: 1, result: { session_id: 'c', stored_session_id: 'c', revision: 1, info: { cwd: '/w/.worktrees/session-0123abcd' } } })
  await win.until(() => toldOf(win).some(m => m.result?.session_id === 'c'))
  stillThere = false
  win.send(submit(2, 'c'))
  await win.until(() => toldOf(win).some(m => m.id === 2))
  assert.equal(toldOf(win).find(m => m.id === 2).error.message, FOLDER_WORDS)
  assert.equal(stand.received.length, 2)
})

// Re-review 293, N3 (the orchestrator's ruling: nothing is forgotten into passing). No record is ever dropped: at the
// cap, a frame that would need a new record is refused, and every conversation main keeps is still judged.
test('at the cap of conversations recorded, a frame that needs a new record is refused, and none is forgotten', async () => {
  let stillThere = true

  const relay = createSocketRelay({
    dial: (url, protocols) => new WebSocket(url, protocols),
    log: () => undefined,
    mostRecorded: 2,
    workFolders: { judge: async folder => yes(folder), again: async folder => (stillThere ? yes(folder.real) : { verdict: 'no' }) }
  })

  const { stand, win, engineSide } = await opened(relay)
  const reply = (id: number, result: Record<string, unknown>) => engineSide.send(JSON.stringify({ jsonrpc: '2.0', id, result }))
  const resume = (id: number, session: string) => JSON.stringify({ jsonrpc: '2.0', id, method: 'session.resume', params: { session_id: session } })

  for (const [id, session] of [[1, 'a'], [2, 'b']] as const) {
    win.send(create(id, `/w/${session}`))
    await until(() => stand.received.length === id)
    reply(id, { session_id: session, stored_session_id: session, revision: 1, info: { cwd: `/w/${session}` } })
    await win.until(() => toldOf(win).length === id)
  }

  // Full: a new conversation in a folder, or a resume of one main does not keep, is refused with words to act on; a
  // resume of one it keeps goes. A create with no folder is refused before any cap (brief 275, slice 4): there is no
  // exemption left for it.
  win.send(create(3, '/w/c'))
  win.send(resume(4, 'other'))
  await win.until(() => toldOf(win).length === 4)
  assert.deepEqual(toldOf(win).slice(2).map(m => [m.id, m.error.message]), [[3, RESTART_WORDS], [4, RESTART_WORDS]])
  win.send(resume(5, 'a'))
  await until(() => stand.received.length === 3)
  // Its answer: a turn behind it waits for it (send-back 1 of part B, F2).
  reply(5, { session_id: 'a', stored_session_id: 'a', revision: 1, info: { cwd: '/w/a' } })
  await win.until(() => toldOf(win).length === 5)
  win.send(create(9))
  await win.until(() => toldOf(win).length === 6)
  assert.deepEqual(toldOf(win)[5], { jsonrpc: '2.0', id: 9, error: { code: -32003, message: NO_FOLDER_WORDS } })
  assert.equal(stand.received.length, 3, 'never sent')

  // The first conversation recorded is still judged: its swapped folder refuses its next message.
  stillThere = false
  win.send(submit(6, 'a'))
  await win.until(() => toldOf(win).length === 7)
  assert.equal(toldOf(win)[6].error.message, FOLDER_WORDS)
  assert.equal(stand.received.length, 3)
})

// Re-review 293, N6: every wait of a relay has a cap, and each fails closed. The 64 frames held while main checks them
// (the cap the review found untested), the bytes they hold, the replies awaited, the requests in flight, the id's size.
test('the caps on held frames, held bytes, awaited replies, requests in flight and an id each fail closed', async () => {
  const hung = () => createSocketRelay({
    dial: (url, protocols) => new WebSocket(url, protocols),
    log: () => undefined,
    engineReadable: () => new Promise(() => {}),
    workFolders: { judge: () => new Promise(() => {}), again: () => new Promise(() => {}) },
    checkLimitMs: 60_000
  })

  // A folder's project read waits for main's judge of the folder. Frames held for a judgement of their conversation are
  // counted apart, and refused in words at their cap (send-back 1 of part B, F3; its own test).
  const attach = (id: number, size = 0) =>
    JSON.stringify({ jsonrpc: '2.0', id, method: 'config.get', params: { key: 'project', cwd: `/w/${'x'.repeat(size)}` } })

  // 64 held frames stay open; the 65th closes the relay.
  {
    const { win } = await opened(hung())

    for (let id = 1; id <= 64; id++) {win.send(attach(id))}
    await new Promise(resolve => setTimeout(resolve, 50))
    assert.equal(win.isClosed(), false)
    win.send(attach(65))
    await win.until(() => win.isClosed())
    assert.deepEqual(win.posted.at(-1), { t: 'close', code: 1008, reason: 'too many frames waiting on a check', wasClean: false })
  }

  // Three held frames of 7 MB pass 16 MB together: the third closes the relay.
  {
    const { win } = await opened(hung())
    win.send(attach(1, 7 * 1024 * 1024))
    win.send(attach(2, 7 * 1024 * 1024))
    await new Promise(resolve => setTimeout(resolve, 50))
    assert.equal(win.isClosed(), false)
    win.send(attach(3, 7 * 1024 * 1024))
    await win.until(() => win.isClosed(), 5000)
  }

  // 256 replies awaited; the 257th request that would teach main is refused, and the relay stays open.
  {
    const { stand, win } = await opened(hung())

    for (let id = 1; id <= 257; id++) {win.send(JSON.stringify({ jsonrpc: '2.0', id, method: 'session.resume', params: { session_id: `s${id}` } }))}
    await win.until(() => toldOf(win).length === 1, 5000)
    await until(() => stand.received.length === 256, 5000)
    assert.deepEqual(toldOf(win)[0], { jsonrpc: '2.0', id: 257, error: { code: -32003, message: BUSY_WORDS } })
    assert.equal(win.isClosed(), false)
  }

  // 4096 requests in flight; the next is refused.
  {
    const { stand, win } = await opened(hung())

    for (let id = 1; id <= 4097; id++) {win.send(ping(id))}
    await win.until(() => toldOf(win).length === 1, 10_000)
    await until(() => stand.received.length === 4096, 10_000)
    assert.deepEqual(toldOf(win)[0], { jsonrpc: '2.0', id: 4097, error: { code: -32003, message: BUSY_WORDS } })
  }

  // An id of 128 characters goes; one of 129 closes the relay, as a frame the window's client never sends.
  {
    const { stand, win } = await opened(hung())
    win.send(JSON.stringify({ jsonrpc: '2.0', id: 'i'.repeat(128), method: 'gateway.ping' }))
    await until(() => stand.received.length === 1)
    win.send(JSON.stringify({ jsonrpc: '2.0', id: 'i'.repeat(129), method: 'gateway.ping' }))
    await win.until(() => win.isClosed())
    assert.equal(stand.received.length, 1)
  }
}, 60_000)

test('what is on the list is sent as the list read it, never as the text the window gave', async () => {
  const stand = await engine()
  const relay = relayWith()
  const win = windowPort()

  relay.open(nonceOf(relay.reserve(stand.base, TICKET, 7)), 7, win.port)
  const engineSide = await stand.next()
  await win.until(() => win.posted.some(m => m.t === 'open'))
  // The engine asks a card of the window, so its answer below has an open request to answer. A no: a yes in a
  // conversation main keeps no record of waits for main to ask the engine itself (part B, slice 5, tested on its own).
  engineSide.send(request('srq-0123456789ab', 'approval'))
  await win.until(() => win.posted.some(m => m.t === 'message'))
  win.send(' \n{"jsonrpc":"2.0","id":1,"method":"gateway.ping"}\r\n')
  win.send('{"jsonrpc":"2.0","id":2,"method":"shell.exec","method":"gateway.ping"}')
  win.send('{"jsonrpc":"2.0","id":3,"method":"gateway.p\\u0069ng"}')
  win.send('{"jsonrpc":"2.0","id":"srq-0123456789ab","result":{"choice":"deny"}}')
  await until(() => stand.received.length === 4)
  assert.deepEqual(stand.received, [
    '{"jsonrpc":"2.0","id":1,"method":"gateway.ping"}',
    '{"jsonrpc":"2.0","id":2,"method":"gateway.ping"}',
    '{"jsonrpc":"2.0","id":3,"method":"gateway.ping"}',
    '{"jsonrpc":"2.0","id":"srq-0123456789ab","result":{"choice":"deny"}}'
  ])
})

// Brief 275, slice 2 (the orchestrator's condition on answers): main learns the open requests from the engine's own
// frames on this relay (a request, a replay in `open_requests`, a `request.cancel`), never from the window's. An answer
// passes once, to an open request of this relay, in the shapes its kind's card sends.
test('an answer passes once, to a request the engine sent on this relay and still open, in its kind\'s shape', async () => {
  const stand = await engine()
  const relay = relayWith()
  const win = windowPort()
  const other = windowPort()

  relay.open(nonceOf(relay.reserve(stand.base, TICKET, 7)), 7, win.port)
  const engineSide = await stand.next()
  relay.open(nonceOf(relay.reserve(stand.base, TICKET, 7)), 7, other.port)
  const otherEngine = await stand.next()
  await win.until(() => win.posted.some(m => m.t === 'open'))
  await other.until(() => other.posted.some(m => m.t === 'open'))

  engineSide.send(request('srq-aaaaaaaaaaaa', 'approval', { command: 'rm -rf x' }))
  engineSide.send(request('srq-bbbbbbbbbbbb', 'sudo'))
  engineSide.send(request('srq-cccccccccccc', 'secret', { env_var: 'X_KEY' }))
  engineSide.send(JSON.stringify({ jsonrpc: '2.0', method: 'event', params: { type: 'request.cancel', session_id: 's', payload: { id: 'srq-cccccccccccc', method: 'secret', reason: 'expired' } } }))
  // A replay after a reconnect: the open requests ride in a result (session.events.since).
  engineSide.send(JSON.stringify({ jsonrpc: '2.0', id: 5, result: { events: [], open_requests: [{ id: 'srq-dddddddddddd', method: 'clarify', params: {} }] } }))
  otherEngine.send(request('srq-eeeeeeeeeeee', 'approval'))
  await win.until(() => win.posted.filter(m => m.t === 'message').length === 5)
  await other.until(() => other.posted.some(m => m.t === 'message'))

  // The card's answers here are noes: a yes in a conversation main keeps no record of waits for main to ask the engine
  // itself (part B, slice 5, tested on its own). What passes once, and to which request, is the same for both.
  const sent = [
    answer('srq-aaaaaaaaaaaa', { choice: 'deny' }), // passes
    answer('srq-aaaaaaaaaaaa', { choice: 'deny' }), // answered already
    answer('srq-bbbbbbbbbbbb', { choice: 'once' }), // a card's answer to a sudo request
    answer('srq-bbbbbbbbbbbb', { value: 'pw' }), // passes
    answer('srq-cccccccccccc', { value: 'k' }), // cancelled by the engine
    answer('srq-dddddddddddd', {}), // passes: replayed
    answer('srq-eeeeeeeeeeee', { choice: 'deny' }), // another relay's request
    answer('srq-ffffffffffff', { choice: 'deny' }), // made up
    // The window cannot open a request by sending one: only the engine's frames count.
    request('srq-999999999999', 'approval'),
    answer('srq-999999999999', { choice: 'once' }),
    ping(9)
  ]

  for (const text of sent) {win.send(text)}
  await until(() => stand.received.includes(ping(9)))
  assert.deepEqual(stand.received, [answer('srq-aaaaaaaaaaaa', { choice: 'deny' }), answer('srq-bbbbbbbbbbbb', { value: 'pw' }), answer('srq-dddddddddddd', {}), ping(9)])

  // On its own relay the other request is answered once.
  other.send(answer('srq-eeeeeeeeeeee', { choice: 'deny' }))
  other.send(answer('srq-eeeeeeeeeeee', { choice: 'deny' }))
  other.send(ping(10))
  await until(() => stand.received.includes(ping(10)))
  assert.deepEqual(stand.received.slice(4), [answer('srq-eeeeeeeeeeee', { choice: 'deny' }), ping(10)])
})

test('a refusal to answer passes for an open request, once', async () => {
  const stand = await engine()
  const relay = relayWith()
  const win = windowPort()

  relay.open(nonceOf(relay.reserve(stand.base, TICKET, 7)), 7, win.port)
  const engineSide = await stand.next()
  await win.until(() => win.posted.some(m => m.t === 'open'))
  engineSide.send(request('srq-aaaaaaaaaaaa', 'window.read'))
  await win.until(() => win.posted.some(m => m.t === 'message'))
  const declined = JSON.stringify({ jsonrpc: '2.0', id: 'srq-aaaaaaaaaaaa', error: { code: -32601, message: 'cannot answer' } })

  win.send(declined)
  win.send(declined)
  win.send(ping(2))
  await until(() => stand.received.includes(ping(2)))
  assert.deepEqual(stand.received, [declined, ping(2)])
})

test('a frame sent before the engine answered is judged as well: the first frame too', async () => {
  const stand = await engine()
  const relay = relayWith()
  const win = windowPort()

  relay.open(nonceOf(relay.reserve(stand.base, TICKET, 7)), 7, win.port)
  win.send(REFUSED[0][1])
  win.send(ping(2))
  await stand.next()
  await until(() => stand.received.length > 0)
  await win.until(() => win.posted.some(m => m.t === 'message'))
  assert.deepEqual(stand.received, [ping(2)])
  assert.equal(JSON.parse(String((win.posted.find(m => m.t === 'message') as { data: unknown }).data)).id, 11)
})

test('a frame the list cannot read closes the relay: bytes, not JSON, a batch, a method spelt another way', async () => {
  const stand = await engine()
  const lines: string[] = []
  const relay = relayWith(lines)

  for (const bad of [new Uint8Array([123, 125]).buffer, 'not json', '[{"jsonrpc":"2.0","id":1,"method":"ping"}]', '{"id":1,"method":"PING"}', '7', '{"id":1}']) {
    const win = windowPort()
    relay.open(nonceOf(relay.reserve(stand.base, TICKET, 7)), 7, win.port)
    await stand.next()
    await win.until(() => win.posted.some(m => m.t === 'open'))
    win.send(bad)
    await win.until(() => win.isClosed())
    assert.deepEqual(win.posted.at(-1), { t: 'close', code: 1008, reason: 'a frame this app cannot read', wasClean: false }, String(bad))
  }

  await until(() => stand.closes.length === 6)
  assert.deepEqual(stand.received, [])
})

test('a voice stream is not the main socket: its frames pass unread', async () => {
  const stand = await engine()
  const relay = relayWith()
  const win = windowPort()

  relay.open(nonceOf(relay.reserve(stand.base, TICKET, 7, '', '/api/audio/transcribe-stream')), 7, win.port)
  await stand.next()
  await win.until(() => win.posted.some(m => m.t === 'open'))
  win.send('{"sample_rate":16000}')
  win.send(new Uint8Array([1, 2]).buffer)
  win.send('{"eos":true}')
  await until(() => stand.received.length === 3)
  assert.deepEqual(stand.received, ['{"sample_rate":16000}', Buffer.from([1, 2]), '{"eos":true}'])
})

test('a long streamed answer arrives whole and in order, and a burst from the window reaches the engine whole', async () => {
  const stand = await engine()
  const relay = relayWith()
  const win = windowPort()

  relay.open(nonceOf(relay.reserve(stand.base, TICKET, 7)), 7, win.port)
  const engineSide = await stand.next()
  await win.until(() => win.posted.some(m => m.t === 'open'))

  const big = 'x'.repeat(1024 * 1024)

  for (let index = 0; index < 3000; index++) {
    engineSide.send(index % 500 === 0 ? `${index}:${big}` : `{"seq":${index}}`)
  }

  await win.until(() => win.posted.filter(m => m.t === 'message').length === 3000, 30_000)
  const got = win.posted.filter(m => m.t === 'message').map(m => String((m as { data: unknown }).data))
  got.forEach((text, index) => assert.ok(index % 500 === 0 ? text === `${index}:${big}` : text === `{"seq":${index}}`, `frame ${index}`))

  for (let index = 0; index < 2000; index++) {win.send(ping(index))}
  await until(() => stand.received.length === 2000, 30_000)
  stand.received.forEach((text, index) => assert.equal(text, ping(index)))
})

test('frames sent before the engine answered wait and go in order; too many close the relay', async () => {
  const stand = await engine()
  const relay = relayWith()
  const win = windowPort()

  relay.open(nonceOf(relay.reserve(stand.base, TICKET, 7)), 7, win.port)
  win.send(ping(1))
  win.send(ping(2))
  await stand.next()
  await until(() => stand.received.length === 2)
  assert.deepEqual(stand.received, [ping(1), ping(2)])

  const flood = windowPort()
  relay.open(nonceOf(relay.reserve(stand.base, TICKET, 7)), 7, flood.port)

  for (let index = 0; index < 20; index++) {flood.send(ping(index, 1024 * 1024))}
  await flood.until(() => flood.isClosed())
  assert.deepEqual(flood.posted.at(-1), { t: 'close', code: 1009, reason: 'too much sent before the engine answered', wasClean: false })
})

// Brief 275, slice 2, point 3 (review 285, findings 2 and 3): main's memory is bounded, and a close always closes.
test('a frame larger than the engine takes closes the relay; nothing of it reaches the engine', async () => {
  const stand = await engine()
  const relay = relayWith()

  for (const [path, frame] of [['/api/ws', ping(1, 8 * 1024 * 1024)], ['/api/audio/transcribe-stream', new Uint8Array(8 * 1024 * 1024 + 1).buffer]] as const) {
    const win = windowPort()
    relay.open(nonceOf(relay.reserve(stand.base, TICKET, 7, '', path)), 7, win.port)
    await stand.next()
    await win.until(() => win.posted.some(m => m.t === 'open'))
    win.send(frame)
    await win.until(() => win.isClosed())
    assert.deepEqual(win.posted.at(-1), { t: 'close', code: 1009, reason: 'a frame too large', wasClean: false }, path)
  }

  assert.deepEqual(stand.received, [])
})

test('an engine that stops reading closes the relay before main holds more than its cap', async () => {
  const stand = await engine()
  const relay = relayWith()
  const win = windowPort()

  relay.open(nonceOf(relay.reserve(stand.base, TICKET, 7)), 7, win.port)
  const engineSide = await stand.next()
  await win.until(() => win.posted.some(m => m.t === 'open'))
  // The engine stops reading its socket: what main sends waits in main.
  ;(engineSide as unknown as { _socket: { pause(): void } })._socket.pause()
  const before = process.memoryUsage().rss

  for (let index = 0; index < 400 && !win.isClosed(); index++) {
    win.send(ping(index, 1024 * 1024))
    await new Promise(resolve => setImmediate(resolve))
  }

  await win.until(() => win.isClosed(), 20_000)
  assert.deepEqual(win.posted.at(-1), { t: 'close', code: 1009, reason: 'the engine is not reading', wasClean: false })
  assert.ok(process.memoryUsage().rss - before < 200 * 1024 * 1024, 'main held far more than the cap')
})

test('a window has at most 64 relays open at once; one more is refused, and one closed makes room', () => {
  const sockets: { closed: boolean }[] = []
  const lines: string[] = []

  const relay = createSocketRelay({
    dial: () => {
      const socket = { binaryType: '', protocol: '', readyState: 0, closed: false, send() {}, close() { socket.closed = true }, addEventListener() {} }
      sockets.push(socket)

      return socket
    },
    log: line => lines.push(line)
  })

  const ports = Array.from({ length: 64 }, () => windowPort())

  for (const win of ports) {assert.equal(relay.open(nonceOf(relay.reserve('http://127.0.0.1:1', TICKET, 7)), 7, win.port), true)}
  assert.equal(relay.open(nonceOf(relay.reserve('http://127.0.0.1:1', TICKET, 7)), 7, windowPort().port), false)
  assert.ok(lines.includes('[socket-relay] refused a relay: this window has too many open'))
  // Another window is not held by this one's count.
  assert.equal(relay.open(nonceOf(relay.reserve('http://127.0.0.1:1', TICKET, 8)), 8, windowPort().port), true)
  ports[0].close()
  assert.equal(relay.open(nonceOf(relay.reserve('http://127.0.0.1:1', TICKET, 7)), 7, windowPort().port), true)
  assert.equal(sockets.length, 66)
})

test('a close with any reason closes the engine\'s socket; the reason is cut by bytes, not letters', async () => {
  const stand = await engine()
  const relay = relayWith()

  for (const reason of ['é'.repeat(62), '😀'.repeat(40), 'x'.repeat(200), 'fine']) {
    const win = windowPort()
    relay.open(nonceOf(relay.reserve(stand.base, TICKET, 7)), 7, win.port)
    await stand.next()
    await win.until(() => win.posted.some(m => m.t === 'open'))
    const count = stand.closes.length
    win.close(4000, reason)
    await until(() => stand.closes.length === count + 1)
    const sent = stand.closes.at(-1) as { code: number; reason: string }
    assert.equal(sent.code, 4000)
    assert.ok(Buffer.byteLength(sent.reason) <= 123, reason)
    assert.ok(reason.startsWith(sent.reason), reason)
    assert.ok(!sent.reason.includes('�'), reason)
  }
})

test('a socket that will not take a reason is closed without one', () => {
  const calls: unknown[][] = []

  const relay = createSocketRelay({
    dial: () => ({ binaryType: '', protocol: '', readyState: 1, send() {}, addEventListener() {},
      close(...args: unknown[]) {
        calls.push(args)

        if (args.length > 1) {throw new SyntaxError('reason too long')}
      } }),
    log: () => {}
  })

  const win = windowPort()
  relay.open(nonceOf(relay.reserve('http://127.0.0.1:1', TICKET, 7)), 7, win.port)
  win.close(4000, 'why')
  assert.deepEqual(calls, [[4000, 'why'], [4000]])
  assert.equal(win.isClosed(), true)
})

test('the engine closing closes the window\'s end, with its code and reason', async () => {
  const stand = await engine()
  const relay = relayWith()
  const win = windowPort()

  relay.open(nonceOf(relay.reserve(stand.base, TICKET, 7)), 7, win.port)
  const engineSide = await stand.next()
  await win.until(() => win.posted.some(m => m.t === 'open'))
  engineSide.close(4403, 'refused')
  await win.until(() => win.isClosed())
  assert.deepEqual(win.posted.at(-1), { t: 'close', code: 4403, reason: 'refused', wasClean: true })
})

test('the window closing closes the engine\'s socket; a code a client may not send becomes 1000', async () => {
  const stand = await engine()
  const relay = relayWith()

  for (const [code, expected] of [[4001, 4001], [1006, 1000], [undefined, 1000], [99999, 1000]] as const) {
    const win = windowPort()
    relay.open(nonceOf(relay.reserve(stand.base, TICKET, 7)), 7, win.port)
    await stand.next()
    await win.until(() => win.posted.some(m => m.t === 'open'))
    const before = stand.closes.length
    win.close(code, 'bye')
    await until(() => stand.closes.length > before)
    assert.equal(stand.closes.at(-1)?.code, expected, String(code))
    await win.until(() => win.isClosed())
  }
})

test('the window going away closes the engine\'s socket', async () => {
  const stand = await engine()
  const relay = relayWith()
  const win = windowPort()

  relay.open(nonceOf(relay.reserve(stand.base, TICKET, 7)), 7, win.port)
  await stand.next()
  await win.until(() => win.posted.some(m => m.t === 'open'))
  win.gone()
  await until(() => stand.closes.length === 1)
})

test('closing every relay of a window closes their engine sockets', async () => {
  const stand = await engine()
  const relay = relayWith()
  const first = windowPort()
  const other = windowPort()

  relay.open(nonceOf(relay.reserve(stand.base, TICKET, 7)), 7, first.port)
  await stand.next()
  relay.open(nonceOf(relay.reserve(stand.base, TICKET, 9)), 9, other.port)
  await stand.next()
  await first.until(() => first.posted.some(m => m.t === 'open'))
  relay.closeFor(7)
  await first.until(() => first.isClosed())
  await until(() => stand.closes.length === 1)
  assert.equal(other.isClosed(), false)
})

test('an engine that cannot be reached gives the window an error, then a close', async () => {
  const stand = await engine()
  const base = stand.base
  await new Promise(resolve => servers.splice(0)[0].close(resolve))
  const relay = relayWith()
  const win = windowPort()

  relay.open(nonceOf(relay.reserve(base, TICKET, 7)), 7, win.port)
  await win.until(() => win.isClosed())
  assert.deepEqual(win.posted.map(m => m.t), ['error', 'close'])
  assert.equal((win.posted[1] as { code: number }).code, 1006)
})

test('a reconnect is a new relay: the old one stays spent, the new one works', async () => {
  const stand = await engine()
  const relay = relayWith()
  const first = windowPort()
  const firstNonce = nonceOf(relay.reserve(stand.base, TICKET, 7))

  relay.open(firstNonce, 7, first.port)
  ;(await stand.next()).close(1012, 'restart')
  await first.until(() => first.isClosed())

  assert.equal(relay.open(firstNonce, 7, windowPort().port), false)
  const second = windowPort()
  relay.open(nonceOf(relay.reserve(stand.base, 'tkt-second', 7)), 7, second.port)
  await stand.next()
  await second.until(() => second.posted.some(m => m.t === 'open'))
  second.send(ping(9))
  await until(() => stand.received.includes(ping(9)))
  assert.equal(stand.dials[1].protocols, `${RELAY_PROTOCOL}, hermes-gateway-ticket.tkt-second`)
})

test('what the window posts that is not a send or a close is ignored, and never reaches the engine', async () => {
  const stand = await engine()
  const relay = relayWith()
  const win = windowPort()

  relay.open(nonceOf(relay.reserve(stand.base, TICKET, 7)), 7, win.port)
  await stand.next()
  await win.until(() => win.posted.some(m => m.t === 'open'))
  win.send(42)
  win.send({ method: 'shell.exec' })
  win.send(null)
  win.send(ping(1))
  await until(() => stand.received.length === 1)
  assert.deepEqual(stand.received, [ping(1)])
})

test('main logs a relay\'s life by its outcome only: never the ticket, a frame, or an address with a query', async () => {
  const stand = await engine()
  const lines: string[] = []
  const relay = relayWith(lines)
  const win = windowPort()

  relay.open(nonceOf(relay.reserve(stand.base, TICKET, 7)), 7, win.port)
  const engineSide = await stand.next()
  await win.until(() => win.posted.some(m => m.t === 'open'))
  win.send('{"id":1,"method":"shell.exec","params":{"command":"rm -rf /private/place"}}')
  win.send(ping(2, 10).replace('ppppp', 'privateplace'))
  await until(() => stand.received.length === 1)
  engineSide.close(4001, 'private reason')
  await win.until(() => win.isClosed())
  relay.open('missing', 7, windowPort().port)

  assert.ok(lines.length > 0)
  // A refusal names the method, as slice 0's record does: a plain name, never its params.
  assert.ok(lines.includes('[socket-relay] refused shell.exec (not on the list)'), lines.join('\n'))

  for (const line of lines) {
    assert.match(line, /^\[socket-relay\] /)
    assert.doesNotMatch(line.replace('refused shell.exec', ''), new RegExp(`${TICKET}|shell|private|place|rm -rf|\\?|native_dial|127\\.0\\.0\\.1|ws:`))
  }
})

// Every call of the bridge that names a socket, a connection or a ticket, and what it hands the window after this
// slice. A new such call fails this test until it is judged here.
const BRIDGE_CALLS: Record<string, string> = {
  getGatewayWsUrl: 'the local engine: a relay address, no ticket (socket-relay.ts); a remote engine: its own credential, as before',
  getGatewayWsUrlFor: 'the same, for a registry route',
  openGatewayRelay: 'asks main to open a relay; main answers with a port, never an address or a ticket',
  getAudioWsUrl: 'the local engine: a voice stream\'s relay address, no ticket (socket-relay.ts); a remote engine: its own credential, as before',
  getPluginWsUrl: 'a one-use plugin socket address; its grant rides in a header main adds to that one dial (local-gateway.ts)',
  getConnection: 'the local descriptor: `native_dial=unminted`, token empty (local-gateway.ts:258); a remote one its own',
  getConnectionFor: 'the same, for a registry route',
  revalidateConnection: 'whether the connection still answers',
  setActiveConnectionRoute: 'the window tells main which route it shows; nothing comes back',
  onConnectionApplied: 'main tells the window a connection changed: no address',
  getConnectionConfig: 'the saved remote settings, sanitized (main.ts, sanitizeDesktopConnectionConfig)',
  saveConnectionConfig: 'saves remote settings',
  applyConnectionConfig: 'applies remote settings',
  testConnectionConfig: 'whether a remote answers: reachable or not, and why',
  probeConnectionConfig: 'how a remote signs in',
  oauthLoginConnectionConfig: 'a remote sign-in',
  oauthLogoutConnectionConfig: 'a remote sign-out',
  connections: 'the registry of remote connections, sanitized (sanitizeConnectionsRegistry)',
  windowRelay: 'messages between the app\'s own windows; not the engine'
}

test('no call of the bridge hands the window the main socket\'s ticket: every such call is named here', () => {
  const preload = fs.readFileSync(path.join(__dirname, 'preload.ts'), 'utf8')
  const named = [...preload.matchAll(/^\s{2}(\w+): /gm)].map(match => match[1]).filter(name => /WsUrl|Socket|Ticket|Connection|Relay|^connections$/.test(name))

  assert.deepEqual([...new Set(named)].sort(), Object.keys(BRIDGE_CALLS).sort())

  const main = fs.readFileSync(path.join(__dirname, 'main.ts'), 'utf8')
  // The main socket's ticket is minted only into the relay: no dial of `/api/ws` is reserved for the window any more.
  assert.doesNotMatch(main, /localGatewayDials\.prepare\(/)
  assert.equal(main.match(/prepare: \(baseUrl, ticket\) => socketRelay\.reserve\(baseUrl, ticket, /g)?.length, 3)
  // No ticket of any kind reaches the window: voice is relayed too (no `prepareVoice`).
  assert.doesNotMatch(main, /prepareVoice/)
})

// Brief 275, slice 2, after review 289 (finding 5): the pending relays are capped per window, so one window cannot
// lock every other window out of new relays for their 25 seconds.
test('one window\'s pending relays do not stop another window reserving one', () => {
  const relay = relayWith()

  for (let i = 0; i < 32; i++) {relay.reserve('http://127.0.0.1:9', TICKET, 7)}
  assert.throws(() => relay.reserve('http://127.0.0.1:9', TICKET, 7), /Too many pending gateway relays/)
  assert.doesNotThrow(() => relay.reserve('http://127.0.0.1:9', TICKET, 8))
})

// Review 289, finding 6: a relay logs a bounded number of refusals, and a name that is not shaped like a method's is
// not written as one.
test('a relay logs a bounded number of refusals, and only names shaped like a method\'s', async () => {
  const stand = await engine()
  const lines: string[] = []
  const relay = relayWith(lines)
  const win = windowPort()

  relay.open(nonceOf(relay.reserve(stand.base, TICKET, 7)), 7, win.port)
  await stand.next()
  await win.until(() => win.posted.some(m => m.t === 'open'))
  win.send(JSON.stringify({ jsonrpc: '2.0', id: 1, method: `a.${'b'.repeat(100)}` }))

  for (let i = 0; i < 300; i++) {win.send(JSON.stringify({ jsonrpc: '2.0', id: i + 2, method: `made.up${i}` }))}
  win.send(ping(999))
  await until(() => stand.received.length === 1)

  const refused = lines.filter(line => line.includes('refused'))
  assert.ok(lines.includes('[socket-relay] refused a name that is not a method\'s (not on the list)'), lines.join('\n'))
  assert.ok(!lines.some(line => line.includes('bbbbbbbbbb')))
  assert.ok(refused.length <= 33, `${refused.length} lines`)
  assert.ok(lines.includes('[socket-relay] more refusals on this relay, not logged'), lines.join('\n'))
})

// JOYBOT: brief 282, slice 1. The approval door (approval-door.ts) learns that a card may wait from what the engine sends
// the window, never from what the window sends: a read-only look at the engine's text frames, with the relay's own label.
test('the engine\'s text frames are shown to the observer with the relay\'s label; the window\'s frames never are', async () => {
  const stand = await engine()
  const seen: [string, string][] = []
  const relay = createSocketRelay({ dial: (url, protocols) => new WebSocket(url, protocols), log: () => {}, observe: (label, text) => seen.push([label, text]), workFolders: PASSING })
  const win = windowPort()

  relay.open(nonceOf(relay.reserve(stand.base, TICKET, 7, 'route-a')), 7, win.port)
  const engineSide = await stand.next()
  await win.until(() => win.posted.some(m => m.t === 'open'))
  await known(relay, '/w', 'forged')

  // A frame the list passes (slice 2 refuses an unlisted one before it is sent), carrying the same look-alike card.
  win.send(JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'prompt.submit',
    params: { session_id: 'forged', submission_id: 'x', text: '{"type":"approval.request","session_id":"forged"}' } }))
  await until(() => stand.received.length === 1)
  engineSide.send('{"jsonrpc":"2.0","method":"event","params":{"type":"approval.request","session_id":"s1"}}')
  engineSide.send(Buffer.from([4, 5]))
  engineSide.send('after')
  await win.until(() => win.posted.filter(m => m.t === 'message').length === 3)

  assert.deepEqual(seen, [
    ['route-a', '{"jsonrpc":"2.0","method":"event","params":{"type":"approval.request","session_id":"s1"}}'],
    ['route-a', 'after']
  ])
})

test('an observer that throws changes nothing the window receives; a relay without a label is not observed', async () => {
  const stand = await engine()

  let calls = 0

  const relay = createSocketRelay({ dial: (url, protocols) => new WebSocket(url, protocols), log: () => {}, observe: () => {
    calls += 1

    throw new Error('observer failed')
  } })

  const labelled = windowPort()
  const plain = windowPort()

  relay.open(nonceOf(relay.reserve(stand.base, TICKET, 7, 'route-a')), 7, labelled.port)
  const first = await stand.next()
  relay.open(nonceOf(relay.reserve(stand.base, TICKET, 7)), 7, plain.port)
  const second = await stand.next()
  await labelled.until(() => labelled.posted.some(m => m.t === 'open'))
  await plain.until(() => plain.posted.some(m => m.t === 'open'))

  first.send('one')
  first.send('two')
  second.send('three')
  await labelled.until(() => labelled.posted.filter(m => m.t === 'message').length === 2)
  await plain.until(() => plain.posted.filter(m => m.t === 'message').length === 1)

  assert.deepEqual(labelled.posted.filter(m => m.t === 'message').map(m => (m as { data: unknown }).data), ['one', 'two'])
  assert.equal(calls, 2)
  assert.ok(!labelled.isClosed())
})
