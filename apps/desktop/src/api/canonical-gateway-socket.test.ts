import { afterEach, describe, expect, it, vi } from 'vitest'

import { resetSocketDoorRecord } from '../../electron/socket-door'

import { openGatewaySocket } from './canonical-protocol'

// Chat and the voice sockets beside it (RT-71, RT-80) share one dial rule: a local gateway's
// ticket rides only in the gateway subprotocol; a remote route keeps its own query credential.
describe('openGatewaySocket', () => {
  const dials: unknown[][] = []

  afterEach(() => {
    dials.length = 0
    vi.unstubAllGlobals()
  })

  const open = (url: string) => {
    vi.stubGlobal('WebSocket', function (...args: unknown[]) {
      dials.push(args)
    })
    openGatewaySocket(url)

    return dials[0]
  }

  it('moves a local dial ticket out of the URL into the gateway subprotocol', () => {
    expect(open('ws://127.0.0.1:5151/api/audio/speak-stream?native_dial=n1&ticket=t1&profile=beta')).toEqual([
      'ws://127.0.0.1:5151/api/audio/speak-stream?native_dial=n1&profile=beta',
      ['hermes-gateway-v1', 'hermes-gateway-ticket.t1']
    ])
  })

  it('refuses a local dial without a ticket', () => {
    expect(() => open('ws://127.0.0.1:5151/api/audio/transcribe-stream?native_dial=n1')).toThrow(/fresh private ticket/)
    expect(dials).toEqual([])
  })

  it('leaves a remote credential where the remote gateway reads it', () => {
    expect(open('wss://gateway.example/api/audio/transcribe-stream?ticket=fresh')).toEqual([
      'wss://gateway.example/api/audio/transcribe-stream?ticket=fresh'
    ])
  })
})

// JOYBOT: brief 275, slice 0. Every frame the window sends on the main socket is checked against the socket door's list
// and a method not on it is written to the app's log once, by name only. Nothing is refused: the frame goes out as it is.
describe('openGatewaySocket records what the socket door would refuse', () => {
  const sent: unknown[] = []
  const logged: string[] = []

  afterEach(() => {
    sent.length = 0
    logged.length = 0
    resetSocketDoorRecord()
    vi.unstubAllGlobals()
  })

  const dial = (url: string) => {
    vi.stubGlobal('WebSocket', function (this: { send: (data: unknown) => void }) {
      this.send = (data: unknown) => {
        sent.push(data)
      }
    })
    vi.stubGlobal('window', { hermesDesktop: { logLine: (line: string) => logged.push(line) } })

    return openGatewaySocket(url)
  }

  const frame = (method: string, params: unknown = {}) => JSON.stringify({ jsonrpc: '2.0', id: 1, method, params })

  it('logs a method not on the list once, by name, and still sends every frame as it was', () => {
    const socket = dial('ws://127.0.0.1:5151/api/ws?native_dial=n1&ticket=secret-ticket')

    const frames = [
      frame('shell.exec', { session_id: 's', command: 'rm -rf /private/place' }),
      frame('shell.exec', { session_id: 's', command: 'again' }),
      frame('session.create', { request_id: 'r', source: 'gui', cwd: '/w' }),
      frame('config.set', { key: 'yolo', value: 'on', session_id: 's' })
    ]

    for (const text of frames) {
      socket.send(text)
    }

    expect(sent).toEqual(frames)
    expect(logged).toEqual([
      '[socket-door] not on the list shell.exec',
      '[socket-door] not on the list config.set (arguments not on the list)'
    ])
    expect(logged.join('\n')).not.toMatch(/secret-ticket|private|place|yolo|127\.0\.0\.1|native_dial|\?/)
  })

  it('records the main socket of a remote route too, and never its address', () => {
    const socket = dial('wss://gateway.example/api/ws?ticket=fresh')

    socket.send(frame('cli.exec', { argv: ['config', 'set', 'approvals.mode', 'off'] }))
    expect(logged).toEqual(['[socket-door] not on the list cli.exec (arguments not on the list)'])
  })

  it('leaves the voice sockets beside it alone: they carry sound, not methods', () => {
    const socket = dial('ws://127.0.0.1:5151/api/audio/speak-stream?native_dial=n1&ticket=t1')
    const audio = new Uint8Array([1, 2, 3])

    socket.send(audio)
    socket.send(frame('shell.exec'))
    expect(sent).toEqual([audio, frame('shell.exec')])
    expect(logged).toEqual([])
  })

  it('sends the frame even when the app gives no log', () => {
    vi.stubGlobal('WebSocket', function (this: { send: (data: unknown) => void }) {
      this.send = (data: unknown) => {
        sent.push(data)
      }
    })
    vi.stubGlobal('window', {})
    const socket = openGatewaySocket('ws://127.0.0.1:5151/api/ws?native_dial=n1&ticket=t1')

    socket.send(frame('shell.exec'))
    expect(sent).toEqual([frame('shell.exec')])
  })
})

