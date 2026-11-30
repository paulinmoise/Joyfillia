// JOYBOT: brief 275, slice 1. Main owns the engine's main socket: the window is handed a relay address that holds no
// ticket, asks main to open it, and talks to the engine through a port main relays, both ways, as it was sent. A
// stand-in engine (a `ws` server) records what reaches it; main dials it with Node's own WebSocket, as in the app.
import assert from 'node:assert/strict'
import fs from 'node:fs'
import type { IncomingMessage } from 'node:http'
import type { AddressInfo } from 'node:net'
import path from 'node:path'

import { afterEach, test } from 'vitest'
import { type WebSocket as EngineSocket, WebSocketServer } from 'ws'

import { createSocketRelay, RELAY_PROTOCOL, type RelayMessage, type RelayPort } from './socket-relay'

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

test('no more than 100 relays wait to be opened', () => {
  const relay = relayWith()

  for (let index = 0; index < 100; index++) {relay.reserve('http://127.0.0.1:5151', TICKET, 7)}
  assert.throws(() => relay.reserve('http://127.0.0.1:5151', TICKET, 7), /Too many/)
})

test('frames pass both ways in order, text and binary, as they were sent', async () => {
  const stand = await engine()
  const relay = relayWith()
  const win = windowPort()

  relay.open(nonceOf(relay.reserve(stand.base, TICKET, 7)), 7, win.port)
  const engineSide = await stand.next()
  await win.until(() => win.posted.some(m => m.t === 'open'))

  win.send('{"jsonrpc":"2.0","id":1,"method":"shell.exec","params":{"command":"x"}}')
  win.send(new Uint8Array([1, 2, 3]).buffer)
  win.send(new Uint8Array([9, 8, 7, 6]).subarray(1, 3))
  win.send('second')
  await until(() => stand.received.length === 4)
  assert.deepEqual(stand.received, [
    '{"jsonrpc":"2.0","id":1,"method":"shell.exec","params":{"command":"x"}}',
    Buffer.from([1, 2, 3]),
    Buffer.from([8, 7]),
    'second'
  ])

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

  for (let index = 0; index < 2000; index++) {win.send(`{"n":${index}}`)}
  await until(() => stand.received.length === 2000, 30_000)
  stand.received.forEach((text, index) => assert.equal(text, `{"n":${index}}`))
})

test('frames sent before the engine answered wait and go in order; too many close the relay', async () => {
  const stand = await engine()
  const relay = relayWith()
  const win = windowPort()

  relay.open(nonceOf(relay.reserve(stand.base, TICKET, 7)), 7, win.port)
  win.send('a')
  win.send('b')
  await stand.next()
  await until(() => stand.received.length === 2)
  assert.deepEqual(stand.received, ['a', 'b'])

  const flood = windowPort()
  relay.open(nonceOf(relay.reserve(stand.base, TICKET, 7)), 7, flood.port)
  const chunk = 'y'.repeat(1024 * 1024)

  for (let index = 0; index < 20; index++) {flood.send(chunk)}
  await flood.until(() => flood.isClosed())
  assert.deepEqual(flood.posted.at(-1), { t: 'close', code: 1009, reason: 'too much sent before the engine answered', wasClean: false })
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
  second.send('again')
  await until(() => stand.received.includes('again'))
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
  win.send('kept')
  await until(() => stand.received.length === 1)
  assert.deepEqual(stand.received, ['kept'])
})

test('main logs a relay\'s life by its outcome only: never the ticket, a frame, or an address with a query', async () => {
  const stand = await engine()
  const lines: string[] = []
  const relay = relayWith(lines)
  const win = windowPort()

  relay.open(nonceOf(relay.reserve(stand.base, TICKET, 7)), 7, win.port)
  const engineSide = await stand.next()
  await win.until(() => win.posted.some(m => m.t === 'open'))
  win.send('{"method":"shell.exec","params":{"command":"rm -rf /private/place"}}')
  await until(() => stand.received.length === 1)
  engineSide.close(4001, 'private reason')
  await win.until(() => win.isClosed())
  relay.open('missing', 7, windowPort().port)

  assert.ok(lines.length > 0)

  for (const line of lines) {
    assert.match(line, /^\[socket-relay\] /)
    assert.doesNotMatch(line, new RegExp(`${TICKET}|shell|private|place|\\?|native_dial|127\\.0\\.0\\.1|ws:`))
  }
})

// Every call of the bridge that names a socket, a connection or a ticket, and what it hands the window after this
// slice. A new such call fails this test until it is judged here.
const BRIDGE_CALLS: Record<string, string> = {
  getGatewayWsUrl: 'the local engine: a relay address, no ticket (socket-relay.ts); a remote engine: its own credential, as before',
  getGatewayWsUrlFor: 'the same, for a registry route',
  openGatewayRelay: 'asks main to open a relay; main answers with a port, never an address or a ticket',
  getAudioWsUrl: 'a voice stream\'s address WITH a one-use ticket, until slice 3',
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
  assert.equal(main.match(/prepare: \(baseUrl, ticket\) => socketRelay\.reserve\(baseUrl, ticket, /g)?.length, 2)
})

// JOYBOT: brief 282, slice 1. The approval door (approval-door.ts) learns that a card may wait from what the engine sends
// the window, never from what the window sends: a read-only look at the engine's text frames, with the relay's own label.
test('the engine\'s text frames are shown to the observer with the relay\'s label; the window\'s frames never are', async () => {
  const stand = await engine()
  const seen: [string, string][] = []
  const relay = createSocketRelay({ dial: (url, protocols) => new WebSocket(url, protocols), log: () => {}, observe: (label, text) => seen.push([label, text]) })
  const win = windowPort()

  relay.open(nonceOf(relay.reserve(stand.base, TICKET, 7, 'route-a')), 7, win.port)
  const engineSide = await stand.next()
  await win.until(() => win.posted.some(m => m.t === 'open'))

  win.send('{"jsonrpc":"2.0","method":"event","params":{"type":"approval.request","session_id":"forged"}}')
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
