// JOYBOT: `hermes:terminal:resize`, `:cwd` and `:dispose` act only on a session the asking window started, as `attach`
// and `write` check (brief 262, after brief 261). Another window cannot read where the Owner's shell is, change its
// size, or close it.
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
  const pty = { kill: vi.fn(), onData: vi.fn(), onExit: vi.fn(), pid: process.pid, resize: vi.fn(), write: vi.fn() }

  spawnMock.fn.mockReturnValueOnce(pty)

  const start = handles.map.get('hermes:terminal:start') as (
    event: { sender: Sender },
    payload: Record<string, unknown>
  ) => Promise<{ id: string }>

  const session = await start({ sender }, {})
  assert.ok(session?.id)

  return { id: session.id, pty }
}

const ask = (channel: string, sender: Sender, ...args: unknown[]) =>
  (handles.map.get(`hermes:terminal:${channel}`) as (event: { sender: Sender }, ...args: unknown[]) => unknown)(
    { sender },
    ...args
  )

registerTerminalIpc({
  // Brief 308 slice 4: a window that shows a conversation (main.ts decides which).
  mayStartTerminal: () => true,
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

test('the window that started a session may resize it, ask where it is, and close it', async () => {
  const owner = makeSender(7)
  const { id, pty } = await startSession(owner)

  assert.equal(ask('resize', owner, id, { cols: 100, rows: 30 }), true)
  assert.deepEqual(pty.resize.mock.calls, [[100, 30]])
  assert.equal(ask('dispose', owner, id), true)
  assert.equal(pty.kill.mock.calls.length >= 1, true)
})

test('another window may not resize, ask where it is, or close a session it did not start', async () => {
  const owner = makeSender(7)
  const other = makeSender(8)
  const { id, pty } = await startSession(owner)

  assert.equal(ask('resize', other, id, { cols: 100, rows: 30 }), false)
  assert.equal(pty.resize.mock.calls.length, 0)
  assert.equal(await ask('cwd', other, id), null)
  assert.equal(ask('dispose', other, id), false)
  assert.equal(pty.kill.mock.calls.length, 0)

  // Still the owner's. Where it is is read from this test's own process, on Linux.
  assert.equal(ask('resize', owner, id, { cols: 90, rows: 20 }), true)

  if (process.platform === 'linux') {
    assert.equal(await ask('cwd', owner, id), process.cwd())
  }
})
