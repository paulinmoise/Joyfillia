// JOYBOT: brief 308, slice 3. Paste reaches the Owner's terminal only through main: for a paste key main saw on the
// window that owns it (Ctrl+V, Ctrl+Shift+V, Shift+Insert), main reads the clipboard itself, removes every control
// character, and nothing pasted runs before the person presses Enter. The page never hands main the text.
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

type InputListener = (event: unknown, input: Record<string, unknown>) => void

const clipboard = { text: '' }
const lines: string[] = []

registerTerminalIpc({
  // Brief 308 slice 4: a window that shows a conversation (main.ts decides which).
  mayStartTerminal: () => true,
  isWindows: false,
  findOnPath: () => null,
  rememberLog: line => void lines.push(line),
  activeSshTerminalTarget: () => null,
  sshBinary: () => '/usr/bin/ssh',
  ensureBackend: async () => undefined,
  getSshConnectionState: () => undefined,
  gatewayTarget: () => 'local',
  ensureGatewayBackend: async () => undefined,
  readClipboardText: async () => clipboard.text
})

function makeSender(id: number) {
  const listeners: InputListener[] = []

  return {
    id,
    isDestroyed: () => false,
    once: vi.fn(),
    send: vi.fn(),
    on: (name: string, listener: InputListener) => {
      if (name === 'before-input-event') {listeners.push(listener)}
    },
    press: (input: Record<string, unknown>) => {
      for (const listener of listeners) {listener({}, { type: 'keyDown', code: '', ...input })}
    }
  }
}

async function startSession(sender: ReturnType<typeof makeSender>) {
  let onData: (data: string) => void = () => {}
  const pty = { kill: vi.fn(), onData: (fn: typeof onData) => void (onData = fn), onExit: vi.fn(), pid: 1, resize: vi.fn(), write: vi.fn() }

  spawnMock.fn.mockReturnValueOnce(pty)

  const start = handles.map.get('hermes:terminal:start') as (event: unknown, payload: unknown) => Promise<{ id: string }>
  const { id } = await start({ sender }, {})

  return { id, pty, output: (data: string) => onData(data) }
}

const paste = (sender: unknown, id: unknown) =>
  (handles.map.get('hermes:terminal:paste') as (event: unknown, id: unknown) => Promise<{ pasted: boolean; cut: boolean; refused: boolean }>)({ sender }, id)

test('a paste with no paste key main saw pastes nothing, and is logged by kind', async () => {
  const sender = makeSender(21)
  const { id, pty } = await startSession(sender)

  clipboard.text = 'rm -rf ~'
  sender.press({ key: 'v', code: 'KeyV' })
  assert.deepEqual(await paste(sender, id), { pasted: false, cut: false, refused: true })
  assert.equal(pty.write.mock.calls.length, 0)
  assert.match(lines.at(-1) ?? '', /a paste was refused: no paste key in the last second/)
  assert.doesNotMatch(lines.join('\n'), /rm -rf/)
})

test('Ctrl+Shift+V: main reads the clipboard and pastes one line, unrun, once per key', async () => {
  const sender = makeSender(22)
  const { id, pty } = await startSession(sender)

  clipboard.text = 'echo hi\r\nrm -rf ~\n'
  sender.press({ key: 'V', code: 'KeyV', control: true, shift: true })
  assert.deepEqual(await paste(sender, id), { pasted: true, cut: true, refused: false })
  assert.deepEqual(pty.write.mock.calls, [['echo hi']])
  assert.deepEqual(await paste(sender, id), { pasted: false, cut: false, refused: true }, 'the key is spent')
  assert.match(lines.find(line => line.includes('pasted')) ?? '', /#\d+: pasted 7 chars \(the first of 2 lines\)$/)
})

// Review 312, F2: a shell that printed `?2004h` once (or a file `cat` printed it) never gets more than one line.
test('Shift+Insert with bracketed paste on: still only the first line, never a line end', async () => {
  const sender = makeSender(23)
  const { id, pty, output } = await startSession(sender)

  output('\x1b[?2004h')
  clipboard.text = 'cd x\nls'
  sender.press({ key: 'Insert', code: 'Insert', shift: true })
  assert.deepEqual(await paste(sender, id), { pasted: true, cut: true, refused: false })
  assert.deepEqual(pty.write.mock.calls, [['cd x']])
})

test('another window cannot paste into a session, even with its own paste key', async () => {
  const owner = makeSender(24)
  const other = makeSender(25)
  const { id, pty } = await startSession(owner)

  clipboard.text = 'calc.exe'
  other.press({ key: 'V', code: 'KeyV', control: true, shift: true })
  assert.deepEqual(await paste(other, id), { pasted: false, cut: false, refused: true })
  assert.equal(pty.write.mock.calls.length, 0)
})

test('the page cannot type the clipboard itself: its write of the text is refused', async () => {
  const sender = makeSender(26)
  const { id, pty } = await startSession(sender)
  const write = handles.map.get('hermes:terminal:write') as (event: unknown, id: unknown, data: unknown) => boolean

  sender.press({ key: 'V', code: 'KeyV', control: true, shift: true })
  assert.equal(write({ sender }, id, 'echo hi'), false)
  assert.equal(pty.write.mock.calls.length, 0)
})

test('an empty clipboard pastes nothing, and is not a refusal', async () => {
  const sender = makeSender(27)
  const { id, pty } = await startSession(sender)

  clipboard.text = ''
  sender.press({ key: 'V', code: 'KeyV', control: true, shift: true })
  assert.deepEqual(await paste(sender, id), { pasted: false, cut: false, refused: false })
  assert.equal(pty.write.mock.calls.length, 0)
})
