// JOYBOT: brief 275, slice 2, point 4 (review 285: three breaks made by hand in main.ts passed every test). The doors of
// main's relay (socket-relay.ts) that the window knocks on, out of main.ts so each one is tested:
// - `hermes:gateway:relay-open`: the window opens a relay address it was handed. Main answers on a port, or without one
//   when the relay is not that window's (by the sender's own id), is spent or ran out. A relay closes with its port;
//   a destroyed window closes all of its relays.
// - `hermes:gateway:audio-ws-url`: a voice stream's address, for the two voice paths only (compared whole). Main builds
//   it (`voiceAddress`, in main.ts): for a local engine a relay address with no ticket.

import { RELAY_PORT_CHANNEL } from './relay-port-forward'
import type { RelayPort } from './socket-relay'

/** The voice streams the window may ask an address for. */
export const VOICE_STREAM_PATHS: ReadonlySet<string> = new Set(['/api/audio/speak-stream', '/api/audio/transcribe-stream'])

/** Electron's `MessagePortMain`, as far as the relay uses it. */
interface MainPort {
  postMessage(message: unknown): void
  on(event: 'message', listener: (message: { data: unknown }) => void): unknown
  on(event: 'close', listener: () => void): unknown
  start(): void
  close(): void
}

/** The window that asked: its id, a way to post to it, and its end. */
interface Sender {
  readonly id: number
  postMessage(channel: string, message: unknown, transfer?: unknown[]): void
  once(event: 'destroyed', listener: () => void): unknown
}

export interface SocketRelayIpcDeps {
  ipcMain: {
    on(channel: string, listener: (event: { sender: Sender }, ...args: any[]) => void): unknown
    handle(channel: string, listener: (event: { sender: Sender }, ...args: any[]) => unknown): unknown
  }
  /** A new pair of ports (Electron's `MessageChannelMain`). */
  newChannel: () => { port1: MainPort; port2: unknown }
  relay: { open(nonce: unknown, webContentsId: number, port: RelayPort): boolean; closeFor(webContentsId: number): void }
  /** A voice stream's address for this window, on the route it names. */
  voiceAddress: (ask: { streamPath: string; connectionId: string | null; profile: string | null; webContentsId: number }) => Promise<string>
}

const trimmed = (value: unknown) => (typeof value === 'string' && value.trim() ? value.trim() : null)

export function registerSocketRelayIpc(deps: SocketRelayIpcDeps): void {
  const watched = new Set<number>()

  deps.ipcMain.on('hermes:gateway:relay-open', (event, nonce: unknown) => {
    const sender = event.sender
    const { port1, port2 } = deps.newChannel()

    const port: RelayPort = {
      post: message => port1.postMessage(message),
      onMessage: listener => port1.on('message', message => listener(message.data)),
      onClose: listener => port1.on('close', listener),
      close: () => port1.close()
    }

    if (!deps.relay.open(nonce, sender.id, port)) {
      port1.close()
      ;(port2 as { close?: () => void }).close?.()
      sender.postMessage(RELAY_PORT_CHANNEL, { nonce: typeof nonce === 'string' ? nonce : '' })

      return
    }

    port1.start()

    if (!watched.has(sender.id)) {
      const id = sender.id
      watched.add(id)
      sender.once('destroyed', () => {
        watched.delete(id)
        deps.relay.closeFor(id)
      })
    }

    sender.postMessage(RELAY_PORT_CHANNEL, { nonce }, [port2])
  })

  deps.ipcMain.handle('hermes:gateway:audio-ws-url', async (event, payload: { path?: unknown; connectionId?: unknown; profile?: unknown } | undefined) => {
    const streamPath = payload?.path

    if (typeof streamPath !== 'string' || !VOICE_STREAM_PATHS.has(streamPath)) {
      throw new Error('Not a voice stream')
    }

    return deps.voiceAddress({ streamPath, connectionId: trimmed(payload?.connectionId), profile: trimmed(payload?.profile), webContentsId: event.sender.id })
  })
}
