// JOYBOT: brief 275, slice 2, point 4. The preload's part of main's relay (socket-relay.ts): main answers
// `openGatewayRelay` with a port to the engine, posted on RELAY_PORT_CHANNEL. A port cannot cross the bridge, so the
// preload posts it to this window's own page, which takes it by the relay's one-use id (src/api/gateway-relay-socket.ts).
// No port means main said no. Out of preload.ts so it is tested.

/** The channel main posts a relay's port on. */
export const RELAY_PORT_CHANNEL = 'hermes:gateway:relay-port'

/** What the page listens for (src/api/gateway-relay-socket.ts). */
export const RELAY_PAGE_MESSAGE = 'joyfillia:gateway-relay'

export function forwardRelayPorts(
  ipc: { on(channel: string, listener: (event: { ports?: readonly unknown[] }, message: unknown) => void): unknown },
  page: { postMessage(message: unknown, targetOrigin: string, transfer?: unknown[]): void }
): void {
  ipc.on(RELAY_PORT_CHANNEL, (event, message) => {
    const nonce = typeof (message as { nonce?: unknown } | null)?.nonce === 'string' ? (message as { nonce: string }).nonce : ''

    // The page's own window: a frame inside it gets nothing (the page checks `event.source`, gateway-relay-socket.ts).
    page.postMessage({ type: RELAY_PAGE_MESSAGE, nonce }, '*', [...(event.ports ?? [])])
  })
}

/** Brief 308, send-back 1, point 7. Forwards only when the preload has a page: a preload loaded with none (a test's
 *  stand-in) forwards nothing instead of throwing as it loads. The real window always has one, so it behaves as before. */
export function forwardRelayPortsToPage(
  ipc: Parameters<typeof forwardRelayPorts>[0],
  scope: { window?: unknown }
): boolean {
  const page = scope.window as Parameters<typeof forwardRelayPorts>[1] | undefined

  if (typeof page?.postMessage !== 'function') {
    return false
  }

  forwardRelayPorts(ipc, page)

  return true
}
