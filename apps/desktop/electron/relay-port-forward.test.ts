// JOYBOT: brief 275, slice 2, point 4. The preload takes a relay's port from main to the page (relay-port-forward.ts).
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'

import { test } from 'vitest'

import { forwardRelayPorts, forwardRelayPortsToPage, RELAY_PAGE_MESSAGE, RELAY_PORT_CHANNEL } from './relay-port-forward'

function setUp() {
  const listeners: Record<string, (event: { ports?: readonly unknown[] }, message: unknown) => void> = {}
  const posted: { message: unknown; targetOrigin: string; transfer?: unknown[] }[] = []

  forwardRelayPorts({ on: (channel, listener) => { listeners[channel] = listener } }, {
    postMessage: (message, targetOrigin, transfer) => posted.push({ message, targetOrigin, transfer })
  })

  return { posted, fromMain: (event: { ports?: readonly unknown[] }, message: unknown) => listeners[RELAY_PORT_CHANNEL](event, message) }
}

test('main\'s port reaches the page with the relay\'s id, and only that', () => {
  const { posted, fromMain } = setUp()
  const port = { id: 'port' }

  fromMain({ ports: [port] }, { nonce: 'n-1', ticket: 'never-forwarded' })
  assert.deepEqual(posted, [{ message: { type: RELAY_PAGE_MESSAGE, nonce: 'n-1' }, targetOrigin: '*', transfer: [port] }])
})

test('main\'s no reaches the page as a message without a port; a strange answer carries no id', () => {
  const { posted, fromMain } = setUp()

  fromMain({ ports: [] }, { nonce: 'n-2' })
  fromMain({}, null)
  fromMain({}, { nonce: 7 })
  assert.deepEqual(posted, [
    { message: { type: RELAY_PAGE_MESSAGE, nonce: 'n-2' }, targetOrigin: '*', transfer: [] },
    { message: { type: RELAY_PAGE_MESSAGE, nonce: '' }, targetOrigin: '*', transfer: [] },
    { message: { type: RELAY_PAGE_MESSAGE, nonce: '' }, targetOrigin: '*', transfer: [] }
  ])
})

test('the preload forwards with this module, to its own window, and the page listens for the same message', () => {
  const preload = fs.readFileSync(path.join(__dirname, 'preload.ts'), 'utf8')
  const page = fs.readFileSync(path.join(__dirname, '../src/api/gateway-relay-socket.ts'), 'utf8')

  assert.match(preload, /^forwardRelayPortsToPage\(ipcRenderer, globalThis\)$/m)
  assert.doesNotMatch(preload, /hermes:gateway:relay-port/)
  assert.ok(page.includes(`'${RELAY_PAGE_MESSAGE}'`))
})

// Brief 308, send-back 1, point 7: the preload read `window` as it loaded, and a preload loaded with no page (five of
// the engine's own preload tests) threw "window is not defined". It forwards only when there is a page.
test('with a page, the preload forwards to that page', () => {
  const listeners: string[] = []
  const page = { postMessage: () => undefined }

  assert.equal(forwardRelayPortsToPage({ on: channel => void listeners.push(channel) }, { window: page }), true)
  assert.deepEqual(listeners, [RELAY_PORT_CHANNEL])
})

test('with no page, the preload loads, forwards nothing and throws nothing', () => {
  const listeners: string[] = []

  assert.equal(forwardRelayPortsToPage({ on: channel => void listeners.push(channel) }, {}), false)
  assert.deepEqual(listeners, [])
})
