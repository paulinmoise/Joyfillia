// JOYBOT: `hermes:terminal:write` types only into a session the asking window started, as `attach` already checks
// (brief 261, from brief 259 part 5). Another window, a driven one included, cannot type into the Owner's shell.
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

function makeSender(id: number) {
  return { id, isDestroyed: () => false, once: vi.fn(), send: vi.fn() }
}

type Sender = ReturnType<typeof makeSender>

async function startSession(sender: Sender) {
  const pty = { kill: vi.fn(), onData: vi.fn(), onExit: vi.fn(), pid: 4242, resize: vi.fn(), write: vi.fn() }

  spawnMock.fn.mockReturnValueOnce(pty)

  const start = handles.map.get('hermes:terminal:start') as (
    event: { sender: Sender },
    payload: Record<string, unknown>
  ) => Promise<{ id: string }>

  const session = await start({ sender }, {})
  assert.ok(session?.id)

  return { id: session.id, pty }
}

const write = (sender: Sender, id: unknown, data: unknown) =>
  (handles.map.get('hermes:terminal:write') as (event: { sender: Sender }, id: unknown, data: unknown) => boolean)(
    { sender },
    id,
    data
  )

registerTerminalIpc({
  isWindows: false,
  findOnPath: () => null,
  rememberLog: () => {},
  activeSshTerminalTarget: () => null,
  sshBinary: () => '/usr/bin/ssh',
  ensureBackend: async () => undefined,
  getSshConnectionState: () => undefined,
  gatewayTarget: () => 'local',
  ensureGatewayBackend: async () => undefined
})

test('terminal write types into a session the asking window started', async () => {
  const owner = makeSender(7)
  const { id, pty } = await startSession(owner)

  assert.equal(write(owner, id, 'ls\r'), true)
  assert.deepEqual(pty.write.mock.calls, [['ls\r']])
})

test('terminal write refuses a session another window started, and types nothing', async () => {
  const owner = makeSender(7)
  const other = makeSender(8)
  const { id, pty } = await startSession(owner)

  assert.equal(write(other, id, 'calc.exe\r'), false)
  assert.equal(pty.write.mock.calls.length, 0)
})

test('terminal write refuses an unknown session', () => {
  assert.equal(write(makeSender(7), 'no-such-session', 'x'), false)
})
