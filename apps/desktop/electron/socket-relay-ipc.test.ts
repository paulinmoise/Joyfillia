// JOYBOT: brief 275, slice 2, point 4. The relay's doors in main (socket-relay-ipc.ts), with main's real relay and
// stand-ins for Electron's ports and windows. Review 285 broke three things by hand in main.ts and every test still
// passed: no close of a destroyed window's relays, the voice path list removed, the sender's id ignored. Each fails here.
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'

import { test } from 'vitest'

import { createSocketRelay, type EngineSocket } from './socket-relay'
import { registerSocketRelayIpc, VOICE_STREAM_PATHS } from './socket-relay-ipc'

class FakeMainPort {
  started = false
  closed = false
  posted: unknown[] = []
  private listeners: Record<string, ((value: { data: unknown }) => void)[]> = {}

  postMessage(message: unknown) { this.posted.push(message) }
  on(event: string, listener: (value: { data: unknown }) => void) { (this.listeners[event] ??= []).push(listener) }
  start() { this.started = true }
  close() {
    if (this.closed) {return}
    this.closed = true

    for (const listener of this.listeners.close ?? []) {listener({ data: undefined })}
  }
  /** The window posting to main on its end. */
  fromWindow(data: unknown) {
    for (const listener of this.listeners.message ?? []) {listener({ data })}
  }
}

class FakeWindow {
  posted: { channel: string; message: unknown; transfer?: unknown[] }[] = []
  private destroyed: (() => void)[] = []

  constructor(readonly id: number) {}
  postMessage(channel: string, message: unknown, transfer?: unknown[]) { this.posted.push({ channel, message, transfer }) }
  once(_event: 'destroyed', listener: () => void) { this.destroyed.push(listener) }
  destroy() { this.destroyed.splice(0).forEach(listener => listener()) }
}

function setUp() {
  const on: Record<string, (event: { sender: FakeWindow }, ...args: unknown[]) => void> = {}
  const handle: Record<string, (event: { sender: FakeWindow }, ...args: unknown[]) => unknown> = {}
  const sockets: (EngineSocket & { closed: boolean; url: string })[] = []
  const voiceAsks: unknown[] = []
  const channels: { port1: FakeMainPort; port2: FakeMainPort }[] = []

  const relay = createSocketRelay({
    dial: url => {
      const socket = { url, binaryType: '', protocol: '', readyState: 0, closed: false, send() {}, close() { socket.closed = true }, addEventListener() {} }
      sockets.push(socket)

      return socket
    },
    log: () => {}
  })

  registerSocketRelayIpc({
    ipcMain: { on: (channel, listener) => { on[channel] = listener as never }, handle: (channel, listener) => { handle[channel] = listener as never } },
    newChannel: () => {
      const channel = { port1: new FakeMainPort(), port2: new FakeMainPort() }
      channels.push(channel)

      return channel
    },
    relay,
    voiceAddress: async ask => {
      voiceAsks.push(ask)

      return 'ws://voice'
    }
  })

  const open = (window: FakeWindow, nonce: unknown) => on['hermes:gateway:relay-open']({ sender: window }, nonce)

  return { relay, sockets, voiceAsks, channels, open, voice: (window: FakeWindow, payload: unknown) => handle['hermes:gateway:audio-ws-url']({ sender: window }, payload) }
}

const nonceOf = (address: string) => new URL(address).searchParams.get('native_dial') as string

test('a relay opens only for the window that reserved it, by the sender\'s own id', () => {
  const { relay, sockets, channels, open } = setUp()
  const mine = new FakeWindow(7)
  const other = new FakeWindow(8)
  const nonce = nonceOf(relay.reserve('http://127.0.0.1:1', 'tkt', 7))

  open(other, nonce)
  assert.deepEqual(other.posted, [{ channel: 'hermes:gateway:relay-port', message: { nonce }, transfer: undefined }])
  assert.equal(channels[0].port1.closed && channels[0].port2.closed, true)
  assert.equal(sockets.length, 0)

  // Spent by the wrong window's try: one use.
  open(mine, nonce)
  assert.equal(sockets.length, 0)

  const fresh = nonceOf(relay.reserve('http://127.0.0.1:1', 'tkt', 7))
  open(mine, fresh)
  assert.equal(sockets.length, 1)
  assert.equal(channels[2].port1.started, true)
  assert.deepEqual(mine.posted.at(-1), { channel: 'hermes:gateway:relay-port', message: { nonce: fresh }, transfer: [channels[2].port2] })
})

test('a destroyed window closes all of its relays, and only its own', () => {
  const { relay, sockets, open } = setUp()
  const going = new FakeWindow(7)
  const staying = new FakeWindow(8)

  open(going, nonceOf(relay.reserve('http://127.0.0.1:1', 'tkt', 7)))
  open(going, nonceOf(relay.reserve('http://127.0.0.1:1', 'tkt', 7, '', '/api/audio/speak-stream')))
  open(staying, nonceOf(relay.reserve('http://127.0.0.1:1', 'tkt', 8)))
  assert.equal(sockets.length, 3)

  going.destroy()
  assert.deepEqual(sockets.map(socket => socket.closed), [true, true, false])
})

test('a window\'s port closing (a reload, a crash, a navigation) closes that relay\'s engine socket', () => {
  const { relay, sockets, channels, open } = setUp()
  const window = new FakeWindow(7)

  open(window, nonceOf(relay.reserve('http://127.0.0.1:1', 'tkt', 7)))
  channels[0].port1.close()
  assert.equal(sockets[0].closed, true)
})

test('a voice address is asked for the two voice paths only, for the window that asked', async () => {
  const { voiceAsks, voice } = setUp()
  const window = new FakeWindow(7)

  for (const other of ['/api/ws', '/api/display/ws', '/api/audio/speak-stream/', '/API/AUDIO/SPEAK-STREAM', '/api/audio/../ws', '/api/audio/%73peak-stream', '', 7, null]) {
    await assert.rejects(async () => voice(window, { path: other }), /Not a voice stream/, String(other))
  }

  await assert.rejects(async () => voice(window, undefined), /Not a voice stream/)
  assert.deepEqual(voiceAsks, [])

  assert.equal(await voice(window, { path: '/api/audio/speak-stream', profile: ' writer ', connectionId: '' }), 'ws://voice')
  assert.equal(await voice(window, { path: '/api/audio/transcribe-stream', connectionId: 'c1' }), 'ws://voice')
  assert.deepEqual(voiceAsks, [
    { streamPath: '/api/audio/speak-stream', connectionId: null, profile: 'writer', webContentsId: 7 },
    { streamPath: '/api/audio/transcribe-stream', connectionId: 'c1', profile: null, webContentsId: 7 }
  ])
  assert.deepEqual([...VOICE_STREAM_PATHS].sort(), ['/api/audio/speak-stream', '/api/audio/transcribe-stream'])
})

test('main.ts wires these doors to its relay, and builds a local voice address as a relay', () => {
  const main = fs.readFileSync(path.join(__dirname, 'main.ts'), 'utf8')

  assert.equal(main.match(/registerSocketRelayIpc\(\{/g)?.length, 1)
  assert.doesNotMatch(main, /ipcMain\.(on|handle)\('hermes:gateway:(relay-open|audio-ws-url)'/)
  assert.match(main, /prepare: \(baseUrl, ticket\) => socketRelay\.reserve\(baseUrl, ticket, webContentsId, '', streamPath\)/)
})
