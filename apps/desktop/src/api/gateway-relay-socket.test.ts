// JOYBOT: brief 275, slice 1. The window's end of the relay main owns (electron/socket-relay.ts): a socket-shaped
// object over the port main posts to the page, for the engine's main socket only. It opens, carries frames both ways,
// and closes as a WebSocket does; it never sees a ticket.
import { afterEach, describe, expect, it, vi } from 'vitest'

import { resetSocketDoorRecord } from '../../electron/socket-door'

import { openGatewaySocket } from './canonical-protocol'
import { GatewayRelaySocket, relayNonceOf } from './gateway-relay-socket'

class FakePort {
  posted: unknown[] = []
  closed = false
  started = false
  onmessage: ((event: { data: unknown }) => void) | null = null

  postMessage(message: unknown) {
    this.posted.push(message)
  }

  start() {
    this.started = true
  }

  close() {
    this.closed = true
  }

  /** What main posts. */
  emit(data: unknown) {
    this.onmessage?.({ data })
  }
}

const NONCE = '0b6f5c2e-6a35-4c1e-9d1c-2f3b4a5c6d7e'
const RELAY = `ws://127.0.0.1:5151/api/ws?native_dial=${NONCE}&relay=1`

describe('the window\'s end of the main socket\'s relay', () => {
  const opened: string[] = []
  const logged: string[] = []

  afterEach(() => {
    opened.length = 0
    logged.length = 0
    resetSocketDoorRecord()
    vi.unstubAllGlobals()
  })

  const start = () => {
    window.hermesDesktop = {
      ...(window.hermesDesktop ?? {}),
      openGatewayRelay: (nonce: string) => opened.push(nonce),
      logLine: (line: string) => logged.push(line)
    } as unknown as typeof window.hermesDesktop
    vi.stubGlobal('WebSocket', Object.assign(function () {
      throw new Error('the window must not dial the main socket itself')
    }, { CONNECTING: 0, OPEN: 1, CLOSING: 2, CLOSED: 3 }))

    return openGatewaySocket(RELAY)
  }

  /** Main's answer: a port, posted to the page by the preload. */
  const answer = (port: FakePort | null, nonce = NONCE, source: unknown = window) => {
    const event = Object.assign(new Event('message'), { data: { type: 'joyfillia:gateway-relay', nonce }, ports: port ? [port] : [], source })
    window.dispatchEvent(event)
  }

  it('asks main to open the relay by its id and dials nothing itself', () => {
    const socket = start()

    expect(opened).toEqual([NONCE])
    expect(socket.readyState).toBe(0)
    expect(socket.url).toBe(RELAY)
  })

  it('opens when main says the engine answered, and carries frames both ways in order, text and binary', () => {
    const socket = start()
    const port = new FakePort()
    const events: string[] = []
    const got: unknown[] = []

    socket.binaryType = 'arraybuffer'
    socket.addEventListener('open', () => events.push('open'))
    socket.onopen = () => events.push('onopen')
    socket.addEventListener('message', event => got.push((event as MessageEvent).data))
    answer(port)
    expect(port.started).toBe(true)
    port.emit({ t: 'open', protocol: 'hermes-gateway-v1' })

    expect(events).toEqual(['open', 'onopen'])
    expect(socket.readyState).toBe(1)
    expect(socket.protocol).toBe('hermes-gateway-v1')

    const bytes = new Uint8Array([1, 2, 3])
    socket.send('{"jsonrpc":"2.0","id":1,"method":"ping"}')
    socket.send(bytes)
    socket.send(bytes.buffer)
    expect(port.posted).toEqual([
      { t: 'send', data: '{"jsonrpc":"2.0","id":1,"method":"ping"}' },
      { t: 'send', data: bytes },
      { t: 'send', data: bytes.buffer }
    ])

    port.emit({ t: 'message', data: '{"method":"event"}' })
    port.emit({ t: 'message', data: new Uint8Array([7]).buffer })
    port.emit({ t: 'message', data: 'last' })
    expect(got[0]).toBe('{"method":"event"}')
    expect([...new Uint8Array(got[1] as ArrayBuffer)]).toEqual([7])
    expect(got[2]).toBe('last')
  })

  it('hands binary as a Blob when asked, as a WebSocket does by default', async () => {
    const socket = start()
    const port = new FakePort()
    const got: unknown[] = []

    socket.onmessage = event => got.push(event.data)
    answer(port)
    port.emit({ t: 'open', protocol: 'hermes-gateway-v1' })
    port.emit({ t: 'message', data: new Uint8Array([5, 6]).buffer })
    expect(got[0]).toBeInstanceOf(Blob)
    expect([...new Uint8Array(await (got[0] as Blob).arrayBuffer())]).toEqual([5, 6])
  })

  it('refuses to send before it is open, as a WebSocket does', () => {
    const socket = start()

    expect(() => socket.send('x')).toThrow()
    answer(new FakePort())
    expect(() => socket.send('x')).toThrow()
  })

  it('closes when main closes it, with the engine\'s code and reason', () => {
    const socket = start()
    const port = new FakePort()
    const closes: { code: number; reason: string; wasClean: boolean }[] = []

    socket.addEventListener('close', event => {
      const { code, reason, wasClean } = event as CloseEvent
      closes.push({ code, reason, wasClean })
    })
    answer(port)
    port.emit({ t: 'open', protocol: 'hermes-gateway-v1' })
    port.emit({ t: 'close', code: 4403, reason: 'refused', wasClean: true })

    expect(socket.readyState).toBe(3)
    expect(closes).toEqual([{ code: 4403, reason: 'refused', wasClean: true }])
    expect(port.closed).toBe(true)
    port.emit({ t: 'message', data: 'late' })
    port.emit({ t: 'close', code: 1000, reason: '', wasClean: true })
    expect(closes).toHaveLength(1)
  })

  it('an error from main, then its close, reach the socket in that order', () => {
    const socket = start()
    const port = new FakePort()
    const events: string[] = []

    socket.addEventListener('error', () => events.push('error'))
    socket.addEventListener('close', event => events.push(`close ${(event as CloseEvent).code}`))
    answer(port)
    port.emit({ t: 'error' })
    port.emit({ t: 'close', code: 1006, reason: '', wasClean: false })
    expect(events).toEqual(['error', 'close 1006'])
  })

  it('closing it tells main, and it is closed once main confirms', () => {
    const socket = start()
    const port = new FakePort()
    const closes: number[] = []

    socket.addEventListener('close', event => closes.push((event as CloseEvent).code))
    answer(port)
    port.emit({ t: 'open', protocol: 'hermes-gateway-v1' })
    socket.close(4001, 'bye')

    expect(port.posted).toEqual([{ t: 'close', code: 4001, reason: 'bye' }])
    expect(socket.readyState).toBe(2)
    socket.close()
    expect(port.posted).toHaveLength(1)
    port.emit({ t: 'close', code: 4001, reason: 'bye', wasClean: true })
    expect(socket.readyState).toBe(3)
    expect(closes).toEqual([4001])
  })

  it('closed before main answered, the port is closed when it comes and nothing opens', () => {
    const socket = start()
    const port = new FakePort()
    const events: string[] = []

    socket.addEventListener('close', () => events.push('close'))
    socket.addEventListener('open', () => events.push('open'))
    socket.close()
    expect(socket.readyState).toBe(3)
    answer(port)
    port.emit({ t: 'open', protocol: 'hermes-gateway-v1' })
    expect(port.closed).toBe(true)
    expect(events).toEqual(['close'])
  })

  it('main saying no gives an error and a close, as a refused dial does', () => {
    const socket = start()
    const events: string[] = []

    socket.addEventListener('error', () => events.push('error'))
    socket.addEventListener('close', event => events.push(`close ${(event as CloseEvent).code}`))
    answer(null)
    expect(events).toEqual(['error', 'close 1006'])
    expect(socket.readyState).toBe(3)
  })

  it('takes only its own answer: another relay\'s id, or a message from another frame, is left alone', () => {
    const socket = start()
    const stranger = new FakePort()
    const other = new FakePort()

    answer(stranger, NONCE, {})
    answer(other, 'another-relay')
    expect(stranger.started).toBe(false)
    expect(other.started).toBe(false)
    expect(socket.readyState).toBe(0)
    const mine = new FakePort()
    answer(mine)
    expect(mine.started).toBe(true)
  })

  it('an app without the relay call gives a closed socket, not a dial', () => {
    window.hermesDesktop = { ...(window.hermesDesktop ?? {}), openGatewayRelay: undefined } as unknown as typeof window.hermesDesktop
    vi.stubGlobal('WebSocket', function () {
      throw new Error('no dial')
    })
    const socket = openGatewaySocket(RELAY)
    const events: string[] = []

    socket.addEventListener('close', () => events.push('close'))
    expect(socket.readyState).toBe(0)

    return new Promise<void>(resolve => setTimeout(() => {
      expect(events).toEqual(['close'])
      expect(socket.readyState).toBe(3)
      resolve()
    }, 10))
  })

  it('the socket door\'s record still hears every frame sent on the relay, by name only', () => {
    const socket = start()
    const port = new FakePort()

    answer(port)
    port.emit({ t: 'open', protocol: 'hermes-gateway-v1' })
    socket.send(JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'shell.exec', params: { command: 'rm -rf /private' } }))
    expect(logged).toEqual(['[socket-door] not on the list shell.exec'])
    expect(port.posted).toHaveLength(1)
  })

  it('a voice stream\'s relay address opens a relay through main, as the main socket\'s does', () => {
    start()

    for (const stream of ['speak-stream', 'transcribe-stream']) {
      // The stand-in WebSocket throws if the window dials anything itself.
      expect(openGatewaySocket(`ws://127.0.0.1:5151/api/audio/${stream}?native_dial=v-${stream}&relay=1`)).toBeInstanceOf(GatewayRelaySocket)
    }

    expect(opened).toEqual([NONCE, 'v-speak-stream', 'v-transcribe-stream'])
  })

  it('only the main socket and the voice streams are relays', () => {
    const at = (address: string) => relayNonceOf(new URL(address))

    expect(at('ws://h/api/ws?native_dial=a&relay=1')).toBe('a')
    expect(at('ws://h/api/audio/speak-stream?native_dial=b&relay=1')).toBe('b')
    expect(at('ws://h/api/audio/transcribe-stream?native_dial=c&relay=1')).toBe('c')
    expect(at('ws://h/api/display/ws?native_dial=d&relay=1')).toBeNull()
    expect(at('ws://h/api/audio/speak-stream?native_dial=e')).toBeNull()
    expect(at('ws://h/x/api/ws?native_dial=f&relay=1')).toBeNull()
  })
})
