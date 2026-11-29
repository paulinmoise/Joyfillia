// JOYBOT: brief 275, slices 1 and 2. The window's end of the relay main owns for the engine's main socket and its voice
// streams (electron/socket-relay.ts). Main hands the window a relay address with no ticket; this asks main to open it
// (`openGatewayRelay`), takes the port main posts to the page (electron/preload.ts), and behaves as the WebSocket the
// window used to dial: it opens, carries frames both ways, and closes with the engine's code. It never sees a ticket.

const PORT_MESSAGE = 'joyfillia:gateway-relay'

type Listener = (event: Event) => void

interface RelayPortLike {
  postMessage(message: unknown): void
  start(): void
  close(): void
  onmessage: ((event: { data: unknown }) => void) | null
}

export class GatewayRelaySocket extends EventTarget {
  static readonly CONNECTING = 0
  static readonly OPEN = 1
  static readonly CLOSING = 2
  static readonly CLOSED = 3
  readonly CONNECTING = 0
  readonly OPEN = 1
  readonly CLOSING = 2
  readonly CLOSED = 3

  readonly url: string
  readonly extensions = ''
  readonly bufferedAmount = 0
  binaryType: BinaryType = 'blob'
  protocol = ''
  readyState = 0
  onopen: Listener | null = null
  onmessage: ((event: MessageEvent) => void) | null = null
  onerror: Listener | null = null
  onclose: ((event: CloseEvent) => void) | null = null

  private port: RelayPortLike | null = null
  private readonly nonce: string
  private readonly answered = (event: Event) => this.takePort(event as MessageEvent)

  constructor(url: string, nonce: string) {
    super()
    this.url = url
    this.nonce = nonce
    const open = window.hermesDesktop?.openGatewayRelay

    if (typeof open !== 'function') {
      // An app without the relay: a closed socket, as a dial that failed. Asynchronous, as a WebSocket's failure is.
      setTimeout(() => this.fail(), 0)

      return
    }

    window.addEventListener('message', this.answered)
    open(nonce)
  }

  send(data: string | ArrayBuffer | ArrayBufferView): void {
    if (this.readyState === 0) {
      throw new DOMException('Still in CONNECTING state.', 'InvalidStateError')
    }

    if (this.readyState !== 1 || !this.port) {
      return
    }

    if (typeof data !== 'string' && !(data instanceof ArrayBuffer) && !ArrayBuffer.isView(data)) {
      throw new TypeError('The relay carries text and bytes only')
    }

    this.port.postMessage({ t: 'send', data })
  }

  close(code?: number, reason?: string): void {
    if (this.readyState >= 2) {
      return
    }

    if (!this.port) {
      // Closed before main answered: the port, when it comes, is closed unused.
      this.finish(1006, '', false)

      return
    }

    this.readyState = 2
    this.port.postMessage({ t: 'close', code, reason })
  }

  /** Main's answer, posted to the page by the preload: this relay's port, or none when main said no. */
  private takePort(event: MessageEvent): void {
    const data = event.data as { type?: unknown; nonce?: unknown } | null

    if (event.source !== window || !data || data.type !== PORT_MESSAGE || data.nonce !== this.nonce) {
      return
    }

    window.removeEventListener('message', this.answered)
    const port = (event.ports?.[0] ?? null) as RelayPortLike | null

    if (this.readyState === 3) {
      port?.close()

      return
    }

    if (!port) {
      this.fail()

      return
    }

    this.port = port
    port.onmessage = message => this.fromMain(message.data)
    port.start()
  }

  private fromMain(message: unknown): void {
    if (this.readyState === 3 || !message || typeof message !== 'object') {
      return
    }

    const { t } = message as { t?: unknown }

    if (t === 'open' && this.readyState === 0) {
      this.readyState = 1
      this.protocol = String((message as { protocol?: unknown }).protocol ?? '')
      this.emit(new Event('open'), this.onopen)
    } else if (t === 'message') {
      const data = (message as { data?: unknown }).data
      const delivered = data instanceof ArrayBuffer && this.binaryType === 'blob' ? new Blob([data]) : data
      this.emit(new MessageEvent('message', { data: delivered }), this.onmessage as Listener | null)
    } else if (t === 'error') {
      this.emit(new Event('error'), this.onerror)
    } else if (t === 'close') {
      const { code, reason, wasClean } = message as { code?: unknown; reason?: unknown; wasClean?: unknown }
      this.finish(typeof code === 'number' ? code : 1006, typeof reason === 'string' ? reason : '', wasClean === true)
    }
  }

  private fail(): void {
    if (this.readyState === 3) {
      return
    }

    this.emit(new Event('error'), this.onerror)
    this.finish(1006, '', false)
  }

  private finish(code: number, reason: string, wasClean: boolean): void {
    if (this.readyState === 3) {
      return
    }

    this.readyState = 3
    // The answer listener stays until main's answer comes (main always answers, with a port or without), so a port that
    // arrives after this is closed unused (`takePort`).
    this.port?.close()
    this.emit(new CloseEvent('close', { code, reason, wasClean }), this.onclose as Listener | null)
  }

  private emit(event: Event, handler: Listener | null): void {
    this.dispatchEvent(event)
    handler?.call(this, event)
  }
}

/** The sockets main relays (electron/socket-relay.ts `RELAYED_PATHS`): the main socket and the two voice streams. */
const RELAYED_PATHS = new Set(['/api/ws', '/api/audio/speak-stream', '/api/audio/transcribe-stream'])

/** A relay address main hands out: `…/api/ws?native_dial=<id>&relay=1`, or a voice stream's. Its id, or null. */
export function relayNonceOf(url: URL): string | null {
  return RELAYED_PATHS.has(url.pathname) && url.searchParams.get('relay') === '1' ? url.searchParams.get('native_dial') : null
}
