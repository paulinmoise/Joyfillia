// JOYBOT: brief 308, slice 3. Where main judges the terminal (the desktop app), the page pastes only through main:
// the paste chord asks main, which reads the clipboard itself; a paste event from anywhere else asks main too, and the
// right-click menu's Paste and a drop only show a note. The notes are proposals awaiting the Owner's yes.
import type { Terminal } from '@xterm/xterm'
import { afterEach, expect, it, vi } from 'vitest'

import { terminalMenuHandleFor } from './terminal-context-menu'
import { bindTerminalDrop } from './terminal-drop'
import { bindTerminalClipboard } from './terminal-input-bindings'
import { showTypingNote, TYPING_NOTES } from './typing-notes'

type Result = { pasted: boolean; cut: boolean; refused: boolean }

function fakeTerm() {
  const attachCustomKeyEventHandler = vi.fn()

  const term = {
    attachCustomKeyEventHandler,
    focus: vi.fn(),
    getSelection: () => '',
    paste: vi.fn(),
    selectAll: vi.fn(),
    write: vi.fn()
  }

  return {
    term,
    asTerminal: term as unknown as Terminal,
    keyHandler: () => attachCustomKeyEventHandler.mock.calls[0]![0] as (event: KeyboardEvent) => boolean
  }
}

function bind(result: Result) {
  const host = document.createElement('div')
  host.setAttribute('data-terminal', '')
  document.body.append(host)

  const { term, asTerminal, keyHandler } = fakeTerm()
  const pasteFromMain = vi.fn(async () => result)
  const markActivity = vi.fn()
  const dispose = bindTerminalClipboard(asTerminal, host, markActivity, vi.fn(), () => true, pasteFromMain)

  return { dispose, host, keyHandler, markActivity, pasteFromMain, term }
}

const written = (term: { write: ReturnType<typeof vi.fn> }) => term.write.mock.calls.map(([text]) => String(text)).join('')

afterEach(() => {
  document.body.replaceChildren()
  vi.useRealTimers()
})

it('Ctrl+Shift+V asks main to paste; the page never types the clipboard itself', async () => {
  const { keyHandler, markActivity, pasteFromMain, term } = bind({ pasted: true, cut: false, refused: false })
  const event = new KeyboardEvent('keydown', { cancelable: true, ctrlKey: true, key: 'V', shiftKey: true })

  expect(keyHandler()(event)).toBe(false)
  await vi.waitFor(() => expect(markActivity).toHaveBeenCalledOnce())
  expect(pasteFromMain).toHaveBeenCalledOnce()
  expect(term.paste).not.toHaveBeenCalled()
  expect(written(term)).toBe('')
})

it('several lines without bracketed paste: main pasted the first, and the page says so', async () => {
  const { keyHandler, term } = bind({ pasted: true, cut: true, refused: false })

  keyHandler()(new KeyboardEvent('keydown', { cancelable: true, ctrlKey: true, key: 'V', shiftKey: true }))
  await vi.waitFor(() => expect(written(term)).toContain(TYPING_NOTES.firstLineOnly))
})

it('a paste event (Shift+Insert, the Edit menu) asks main, and is kept from xterm', async () => {
  const { host, pasteFromMain, term } = bind({ pasted: true, cut: false, refused: false })
  const textarea = document.createElement('textarea')
  host.append(textarea)

  const xtermSaw = vi.fn()
  textarea.addEventListener('paste', xtermSaw)

  const event = new Event('paste', { bubbles: true, cancelable: true })
  textarea.dispatchEvent(event)

  expect(event.defaultPrevented).toBe(true)
  expect(xtermSaw).not.toHaveBeenCalled()
  await vi.waitFor(() => expect(pasteFromMain).toHaveBeenCalledOnce())
  expect(term.paste).not.toHaveBeenCalled()
})

it('a paste main refused for want of a paste key shows how to paste', async () => {
  const { host, term } = bind({ pasted: false, cut: false, refused: true })

  host.dispatchEvent(new Event('paste', { bubbles: true, cancelable: true }))
  await vi.waitFor(() => expect(written(term)).toContain(TYPING_NOTES.pasteWithKeys))
})

it('the paste event that follows a chord the page already sent to main is not sent twice', async () => {
  const { host, keyHandler, pasteFromMain } = bind({ pasted: true, cut: false, refused: false })

  keyHandler()(new KeyboardEvent('keydown', { cancelable: true, ctrlKey: true, key: 'V', shiftKey: true }))
  host.dispatchEvent(new Event('paste', { bubbles: true, cancelable: true }))
  await vi.waitFor(() => expect(pasteFromMain).toHaveBeenCalledOnce())
})

it("the right-click menu's Paste pastes nothing and shows how to paste", () => {
  const { host, pasteFromMain, term } = bind({ pasted: true, cut: false, refused: false })

  terminalMenuHandleFor(host)!.paste!('rm -rf ~')
  expect(term.paste).not.toHaveBeenCalled()
  expect(pasteFromMain).not.toHaveBeenCalled()
  expect(written(term)).toContain(TYPING_NOTES.pasteWithKeys)
})

it('with no main to ask (the browser-hosted Desktop), paste works as before', async () => {
  const host = document.createElement('div')
  const { term, asTerminal, keyHandler } = fakeTerm()
  const desktop = window as unknown as { hermesDesktop?: { readClipboard: () => Promise<string> } }

  desktop.hermesDesktop = { readClipboard: async () => 'echo hi' }
  bindTerminalClipboard(asTerminal, host, vi.fn(), vi.fn(), () => true)
  keyHandler()(new KeyboardEvent('keydown', { cancelable: true, ctrlKey: true, key: 'V', shiftKey: true }))
  await vi.waitFor(() => expect(term.paste).toHaveBeenCalledWith('echo hi'))
  Reflect.deleteProperty(desktop, 'hermesDesktop')
})

it('a drop where main judges types nothing and shows that dropping is off', () => {
  const host = document.createElement('div')
  const { term, asTerminal } = fakeTerm()
  const refuse = vi.fn()

  bindTerminalDrop(host, { getSessionId: () => 'term-1', getShellName: () => 'bash', markActivity: vi.fn(), refuse, term: asTerminal })

  const event = new Event('drop', { bubbles: true, cancelable: true })
  Object.defineProperty(event, 'dataTransfer', {
    value: { files: [], getData: () => JSON.stringify([{ path: '/tmp/a' }]), items: [], types: ['application/x-hermes-paths'] }
  })
  host.dispatchEvent(event)

  expect(event.defaultPrevented).toBe(true)
  expect(refuse).toHaveBeenCalledOnce()
  expect(term.paste).not.toHaveBeenCalled()
})

it('a note is shown dimmed on its own line, at most once in 10 seconds per kind and terminal', () => {
  vi.useFakeTimers()

  const { term, asTerminal } = fakeTerm()

  showTypingNote(asTerminal, 'dropOff')
  showTypingNote(asTerminal, 'dropOff')
  showTypingNote(asTerminal, 'pasteWithKeys')
  expect(term.write.mock.calls.map(([text]) => text)).toEqual([
    `\r\n\x1b[2m${TYPING_NOTES.dropOff}\x1b[22m\r\n`,
    `\r\n\x1b[2m${TYPING_NOTES.pasteWithKeys}\x1b[22m\r\n`
  ])
  vi.advanceTimersByTime(10_001)
  showTypingNote(asTerminal, 'dropOff')
  expect(term.write).toHaveBeenCalledTimes(3)
})
