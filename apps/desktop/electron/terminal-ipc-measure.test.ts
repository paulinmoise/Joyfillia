// JOYBOT: brief 308, slice 0. The terminal's doors feed the development-only measure: the window that starts a session
// is watched, the shell's output and the window's writes are read, and the end is counted. Nothing is refused.
import assert from 'node:assert/strict'

import { test, vi } from 'vitest'

import type { TerminalMeasure } from './terminal-measure'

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

const calls: unknown[][] = []

const measure: TerminalMeasure = {
  watch: window => void calls.push(['watch', window.id]),
  started: (id, windowId, shell) => void calls.push(['started', id, windowId, shell]),
  write: (id, windowId, data) => void calls.push(['write', id, windowId, data]),
  output: (id, data) => void calls.push(['output', id, data]),
  ended: id => void calls.push(['ended', id])
}

registerTerminalIpc({
  isWindows: false,
  findOnPath: () => null,
  rememberLog: () => {},
  activeSshTerminalTarget: () => null,
  sshBinary: () => '/usr/bin/ssh',
  ensureBackend: async () => undefined,
  getSshConnectionState: () => undefined,
  gatewayTarget: () => 'local',
  ensureGatewayBackend: async () => undefined,
  measure
})

test('a session is measured from start to end, and its writes still reach the shell', async () => {
  let onData: (data: string) => void = () => {}
  const pty = { kill: vi.fn(), onData: (fn: typeof onData) => void (onData = fn), onExit: vi.fn(), pid: 1, resize: vi.fn(), write: vi.fn() }
  const sender = { id: 5, isDestroyed: () => false, on: vi.fn(), once: vi.fn(), send: vi.fn() }

  spawnMock.fn.mockReturnValueOnce(pty)

  const start = handles.map.get('hermes:terminal:start') as (event: unknown, payload: unknown) => Promise<{ id: string; shell: string }>
  const { id, shell } = await start({ sender }, {})

  onData('\x1b[6n')

  const write = handles.map.get('hermes:terminal:write') as (event: unknown, id: unknown, data: unknown) => boolean
  const dispose = handles.map.get('hermes:terminal:dispose') as (event: unknown, id: unknown) => boolean

  assert.equal(write({ sender }, id, '\x1b[1;1R'), true)
  assert.equal(write({ sender: { ...sender, id: 6 } }, id, 'whoami\r'), false)
  assert.equal(dispose({ sender }, id), true)

  assert.deepEqual(pty.write.mock.calls, [['\x1b[1;1R']])
  assert.deepEqual(calls, [
    ['watch', 5],
    ['started', id, 5, shell],
    ['output', id, '\x1b[6n'],
    ['write', id, 5, '\x1b[1;1R'],
    ['ended', id]
  ])
})
