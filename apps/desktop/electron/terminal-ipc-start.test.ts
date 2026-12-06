// JOYBOT: brief 308, slice 4. Only a window that shows a conversation (the main, session and instance windows) may
// start the Owner's terminal; the pet, the HUD and the wake indicator load the same bridge and may not. Main decides
// which window that is (`mayStartTerminal`, main.ts), from the call's own sender and frame.
import assert from 'node:assert/strict'

import { test, vi } from 'vitest'

const handles = vi.hoisted(() => ({ map: new Map<string, (...args: never[]) => unknown>() }))
const spawnMock = vi.hoisted(() => ({ fn: vi.fn() }))

vi.mock('electron', () => ({
  app: { getPath: () => '/tmp', getVersion: () => '0.0.0-test' },
  ipcMain: {
    handle: (channel: string, listener: (...args: never[]) => unknown) => {
      handles.map.set(channel, listener)
    }
  }
}))
vi.mock('node-pty', () => ({ default: { spawn: (...args: unknown[]) => spawnMock.fn(...args) } }))

import { registerTerminalIpc } from './terminal-ipc'

const lines: string[] = []
const chat = { id: 31, isDestroyed: () => false, on: vi.fn(), once: vi.fn(), send: vi.fn() }
const pet = { id: 32, isDestroyed: () => false, on: vi.fn(), once: vi.fn(), send: vi.fn() }

registerTerminalIpc({
  isWindows: false,
  findOnPath: () => null,
  rememberLog: line => void lines.push(line),
  activeSshTerminalTarget: () => null,
  sshBinary: () => '/usr/bin/ssh',
  ensureBackend: async () => undefined,
  getSshConnectionState: () => undefined,
  gatewayTarget: () => 'local',
  ensureGatewayBackend: async () => undefined,
  mayStartTerminal: event => (event as { sender?: unknown }).sender === chat
})

const start = (sender: unknown) =>
  (handles.map.get('hermes:terminal:start') as (event: unknown, payload: unknown) => Promise<{ id: string }>)({ sender }, {})

test('a window that shows a conversation starts the terminal', async () => {
  spawnMock.fn.mockReturnValueOnce({ kill: vi.fn(), onData: vi.fn(), onExit: vi.fn(), pid: 1, resize: vi.fn(), write: vi.fn() })

  const { id } = await start(chat)

  assert.ok(id)
})

test('another window of the app cannot start a shell, and nothing is spawned', async () => {
  spawnMock.fn.mockClear()
  await assert.rejects(start(pet), /cannot open a terminal/)
  assert.equal(spawnMock.fn.mock.calls.length, 0)
  assert.match(lines.at(-1) ?? '', /\[terminal-typing\] a terminal start was refused: not a window that shows a conversation/)
})

test('main.ts lets only a conversation window, from its main frame, start the terminal', async () => {
  const fs = await import('node:fs')
  const path = await import('node:path')
  const main = fs.readFileSync(path.join(__dirname, 'main.ts'), 'utf8')

  assert.match(
    main,
    /mayStartTerminal: event =>\s+event\.senderFrame === event\.sender\.mainFrame &&\s+\[\.\.\.chatWindows\]\.some\(chat => !chat\.isDestroyed\(\) && chat\.webContents === event\.sender\)/
  )
})
