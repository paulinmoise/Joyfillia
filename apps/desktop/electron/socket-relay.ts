// JOYBOT: brief 275, slice 1. Main owns the engine's main socket (`/api/ws`). Until now the window was handed a one-use
// ticket and dialled the socket itself, so main never saw a frame, and a command at Low that drives the window could
// run any of the socket's methods (docs/engineering/the-main-socket-methods.md). Now main keeps the ticket: the window
// is handed a relay address that names the engine and a one-use relay, never the ticket (`reserve`); it asks main to
// open it (preload `openGatewayRelay`) and gets a port. Main dials the engine with Node's own WebSocket (no Origin, the
// ticket in the subprotocol, as the window did) and passes frames both ways as they were sent. Nothing is refused or
// rewritten in this slice. Slice 2's check stands in `fromWindow`, before `send`: the frame is asked of the socket
// door's list (socket-door.ts) and what passes is sent as the door read it.

import crypto from 'node:crypto'

/** The engine's canonical protocol; the ticket rides beside it as `hermes-gateway-ticket.<ticket>`. */
export const RELAY_PROTOCOL = 'hermes-gateway-v1'
const TICKET_PROTOCOL = 'hermes-gateway-ticket.'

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
  send(data: Frame): void
  close(code?: number, reason?: string): void
  addEventListener(type: string, listener: (event: any) => void): void
}

interface Pending { baseUrl: string; ticket: string; webContentsId: number; expires: number; label: string }

const LIFETIME_MS = 25_000
const MOST_PENDING = 100
/** What may wait for the engine to answer the dial; more closes the relay (the engine's own frame limit is 8 MiB). */
const MOST_QUEUED_BYTES = 16 * 1024 * 1024
const OPEN = 1

/** Where and how main dials the engine's main socket with `ticket`: no Origin, the ticket in the subprotocol. The relay
 *  dials so for the window; the approval door (brief 282) dials its own connection the same way. */
export function engineDial(baseUrl: string, ticket: string): { url: string; protocols: string[] } {
  return { url: new URL('/api/ws', baseUrl.replace(/^http/, 'ws')).toString(), protocols: [RELAY_PROTOCOL, `${TICKET_PROTOCOL}${ticket}`] }
}

const sizeOf = (data: Frame) => (typeof data === 'string' ? data.length * 2 : data.byteLength)

/** A code a client may send when it closes (1000, or 3000 to 4999); anything else becomes 1000. */
const closeCode = (code: unknown) =>
  typeof code === 'number' && Number.isInteger(code) && (code === 1000 || (code >= 3000 && code <= 4999)) ? code : 1000

const closeReason = (reason: unknown) => (typeof reason === 'string' ? reason.slice(0, 120) : '')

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
  /** JOYBOT: brief 282, slice 1. A read-only look at each text frame the ENGINE sends the window, with the label the
   *  relay was reserved with (approval-door.ts learns there that a card may wait). Never the window's frames, never
   *  bytes; it cannot change what the window receives, and its failure is ignored. */
  observe?: (label: string, text: string) => void
}) {
  const now = deps.now ?? Date.now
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
    /** A relay for this window to the engine at `baseUrl`, with `ticket` kept here: the address the window is handed.
     *  `label` (brief 282): which engine and profile it reaches, for `observe`; '' is not observed. */
    reserve(baseUrl: string, ticket: string, webContentsId: number, label = ''): string {
      sweep()

      if (pending.size >= MOST_PENDING) {throw new Error('Too many pending gateway relays')}
      const nonce = crypto.randomUUID()
      pending.set(nonce, { baseUrl, ticket, webContentsId, expires: now() + LIFETIME_MS, label })
      const url = new URL('/api/ws', baseUrl.replace(/^http/, 'ws'))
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

      relay(entry, port, webContentsId)

      return true
    },

    /** Closes every open relay of a window (it reloaded or went away). */
    closeFor(webContentsId: number): void {
      for (const close of [...(live.get(webContentsId) ?? [])]) {close()}
    }
  }

  function relay(entry: Pending, port: RelayPort, webContentsId: number) {
    let ended = false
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

      try {
        // Node's WebSocket takes only 1000 or 3000 to 4999 from a client.
        socket?.close(closeCode(code), reason)
      } catch {
        // Already closed.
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

    /** A frame from the window, sent on as it is. Slice 2's check stands here, before `send`. */
    function fromWindow(frame: Frame) {
      if (socket && socket.readyState === OPEN) {
        socket.send(frame)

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

    const target = engineDial(entry.baseUrl, entry.ticket)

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

      for (const frame of queued) {socket?.send(frame)}
      queued = []
      queuedBytes = 0
    })

    socket.addEventListener('message', event => {
      if (ended) {return}
      const data = event.data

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
