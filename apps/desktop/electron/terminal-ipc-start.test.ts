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
const conversationWindows = new Set<unknown>([chat])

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
  mayStartTerminal: event => conversationWindows.has((event as { sender?: unknown }).sender)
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

// Review 312, F3: PowerShell reads U+2018 to U+201B as quotes, and `psLiteral` (windows-remote-lifecycle.ts) doubles
// only `'`, so `x’;calc;’` would end the string and run on the Owner's remote host. Such a folder never gets used.
test('a folder holding a quote PowerShell reads, or a control character, is refused before it is used', async () => {
  for (const cwd of ['C:\\x’;calc;’', 'C:\\x‘', 'C:\\x‚', 'C:\\x‛', 'C:\\x\ny', 'C:\\x\x1b', 'C:\\x\x85']) {
    spawnMock.fn.mockClear()
    await assert.rejects(
      (handles.map.get('hermes:terminal:start') as (event: unknown, payload: unknown) => Promise<unknown>)({ sender: chat }, { cwd }),
      /cannot be opened in a terminal/,
      JSON.stringify(cwd)
    )
    assert.equal(spawnMock.fn.mock.calls.length, 0, JSON.stringify(cwd))
  }

  assert.match(lines.at(-1) ?? '', /a terminal start was refused: its folder holds a sign PowerShell reads as a quote, or a control character/)
  assert.doesNotMatch(lines.join('\n'), /calc/)
})

// Review 312, F5: the window's end ends its shells (`once('destroyed')`, terminal-ipc.ts).
test('when the window that started a shell goes, the shell ends with it', async () => {
  const pty = { kill: vi.fn(), onData: vi.fn(), onExit: vi.fn(), pid: 7, resize: vi.fn(), write: vi.fn() }
  const window = { id: 33, isDestroyed: () => false, on: vi.fn(), once: vi.fn(), send: vi.fn() }

  conversationWindows.add(window)

  spawnMock.fn.mockReturnValueOnce(pty)

  const startAs = handles.map.get('hermes:terminal:start') as (event: unknown, payload: unknown) => Promise<{ id: string }>
  const write = handles.map.get('hermes:terminal:write') as (event: unknown, id: unknown, data: unknown) => boolean

  const { id } = await startAs({ sender: window }, {})
  const destroyed = window.once.mock.calls.find(([name]) => name === 'destroyed')?.[1] as (() => void) | undefined

  assert.ok(destroyed, 'the start listens for the window going')
  destroyed()
  assert.ok(pty.kill.mock.calls.length >= 1)
  assert.equal(write({ sender: window }, id, 'a'), false)
})
