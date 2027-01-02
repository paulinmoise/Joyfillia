import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { setSpeakers } from '../conversations'

import { OwnerHeading } from './OwnerHeading'
import { ReplyHeading } from './ReplyHeading'
import { ReplyWork } from './ReplyWork'
import { type MessagesSource, onTerminalAsked, replyWork, saidAt, setMessagesSource } from './thread'

const call = (toolName: string, args: unknown, result?: unknown, more: Record<string, unknown> = {}) => ({ type: 'tool-call', toolName, args, result, ...more })

const message = (id: string, parts: unknown[], more: Record<string, unknown> = {}) => ({ id, role: 'assistant', parts, completedAt: 5, ...more })

/** A stand-in for the app's live list of messages. */
function listOf(first: unknown[]): MessagesSource & { set: (next: unknown[]) => void } {
  let list = first
  const listeners = new Set<() => void>()

  return {
    get: () => list,
    listen: listener => {
      listeners.add(listener)

      return () => listeners.delete(listener)
    },
    set: next => {
      list = next
      listeners.forEach(listener => listener())
    }
  }
}

const DONE = [
  message('m1', [call('write_file', { path: 'a.txt' }, { files_modified: ['D:\\c\\a.txt'] }), call('terminal', { command: 'npm i' }, { output: '', exit_code: 0 })]),
  message('m2', [
    call('write_file', { path: 'a.txt' }, { files_modified: ['D:\\c\\a.txt'] }),
    call('patch', { path: 'b.txt' }, { resolved_path: 'D:\\c\\b.txt' }),
    call('read_file', { path: 'c.txt' }, { content: 'x' }),
    call('write_file', { path: 'no.txt' }, { error: 'BLOCKED: Action denied by user.' }),
    { type: 'text', text: 'Done.' }
  ])
]

describe('a running call on a file with a hidden sign', () => {
  it('names the file with the sign written out', () => {
    const running = message('m', [call('write_file', { path: 'invoice\u202egpj.txt' })], { completedAt: undefined })

    expect(replyWork([running], ['m']).now).toBe('write invoice[U+202E]gpj.txt')
  })
})

afterEach(() => {
  cleanup()
  setSpeakers({})
  setMessagesSource({ get: () => [], listen: () => () => {} })
})

describe('replyWork', () => {
  it('counts what a reply wrote, ran and used across its messages, each file once, and what did not work', () => {
    expect(replyWork(DONE, ['m1', 'm2'])).toEqual({ wrote: 2, ran: 1, used: 1, failed: 1, now: '' })
    expect(replyWork(DONE, ['m1'])).toEqual({ wrote: 1, ran: 1, used: 0, failed: 0, now: '' })
  })

  it('counts a command that ended badly as a step that did not work', () => {
    expect(replyWork([message('m1', [call('terminal', { command: 'npm test' }, { output: 'x', exit_code: 1 })])], ['m1'])).toMatchObject({ ran: 0, failed: 1 })
  })

  it('reads past a note the engine writes after an answer: a refused command did not run, a written file is counted', () => {
    const noted = (answer: unknown) => `${JSON.stringify(answer)}\n\n[This call was refused before.]`

    const did = replyWork(
      [
        message('m1', [
          call('terminal', { command: 'del a.txt' }, noted({ output: '', exit_code: -1, error: 'BLOCKED: Action denied by user.', status: 'blocked' })),
          call('write_file', { path: 'no.txt' }, noted({ error: 'BLOCKED: Action denied by user.' })),
          call('write_file', { path: 'a.txt' }, noted({ files_modified: ['D:\\c\\a.txt'] }))
        ])
      ],
      ['m1']
    )

    expect(did).toEqual({ wrote: 1, ran: 0, used: 0, failed: 2, now: '' })
  })

  it('says what a reply still being written is doing now', () => {
    const running = (toolName: string, args: unknown) => replyWork([message('m1', [call(toolName, args)], { completedAt: undefined })], ['m1']).now

    expect(running('terminal', { command: ' npm run build ' })).toBe('$ npm run build')
    expect(running('write_file', { path: 'site/index.html' })).toBe('write site/index.html')
    expect(running('read_file', { path: 'notes.md' })).toBe('read notes.md')
    expect(running('web_search', { query: 'cakes' })).toBe('web search')
  })

  it('does not take an old call that never got an answer for work under way', () => {
    const old = message('m1', [call('terminal', { command: 'npm i' })], { completedAt: undefined })

    expect(replyWork([old, message('m2', [])], ['m1']).now).toBe('')
    expect(replyWork([message('m1', [call('terminal', { command: 'npm i' })])], ['m1']).now).toBe('')
  })

  it('is nothing for a reply that used no tool, or that is not in the list', () => {
    expect(replyWork([message('m1', [{ type: 'text', text: 'Hello.' }])], ['m1'])).toEqual({ wrote: 0, ran: 0, used: 0, failed: 0, now: '' })
    expect(replyWork(DONE, ['gone'])).toEqual({ wrote: 0, ran: 0, used: 0, failed: 0, now: '' })
  })
})

describe('saidAt', () => {
  it("is the time on this computer's clock, and nothing when the message has none", () => {
    const at = new Date(2026, 10, 20, 14, 5).getTime() / 1000

    expect(saidAt([{ id: 'm1', timestamp: at }], 'm1')).toMatch(/0?2:05|14:05/)
    expect(saidAt([{ id: 'm1' }], 'm1')).toBe('')
    expect(saidAt([], 'm1')).toBe('')
  })
})

describe('the line under a reply', () => {
  it('says what the reply wrote and ran, with the tick only when every step worked', () => {
    setMessagesSource(listOf(DONE))
    const { container } = render(<ReplyWork ids={['m1']} />)

    expect(screen.getByText('Wrote 1 file · Ran 1 command')).toBeTruthy()
    expect(container.querySelector('svg')).not.toBeNull()
    cleanup()

    const both = render(<ReplyWork ids={['m1', 'm2']} />)

    expect(screen.getByText('Wrote 2 files · Ran 1 command · Used 1 other tool · 1 step did not work')).toBeTruthy()
    expect(both.container.querySelector('svg')).toBeNull()
  })

  it('is nothing for a reply that used no tool', () => {
    setMessagesSource(listOf([message('m1', [{ type: 'text', text: 'Hello.' }])]))
    const { container } = render(<ReplyWork ids={['m1']} />)

    expect(container.firstElementChild).toBeNull()
  })

  it("shows and hides the reply's steps, in every message the reply is made of", () => {
    setMessagesSource(listOf(DONE))
    render(
      <>
        <div data-message-id="m1" data-slot="aui_assistant-message-root" />
        <div data-message-id="m2" data-slot="aui_assistant-message-root" />
        <ReplyWork ids={['m1', 'm2']} />
      </>
    )

    const shown = () => ['m1', 'm2'].map(id => window.document.querySelector(`[data-message-id="${id}"]`)?.hasAttribute('data-joybot-steps'))

    expect(shown()).toEqual([false, false])
    fireEvent.click(screen.getByRole('button', { name: 'Show' }))
    expect(shown()).toEqual([true, true])
    fireEvent.click(screen.getByRole('button', { name: 'Hide' }))
    expect(shown()).toEqual([false, false])
  })

  it('is dark and says what the Agent is doing while it works, then sums up when it is done', () => {
    const live = listOf([message('m1', [call('terminal', { command: 'npm run build' })], { completedAt: undefined })])

    setMessagesSource(live)
    render(<ReplyWork ids={['m1']} />)

    expect(screen.getByRole('status').textContent).toContain('$ npm run build')

    act(() => live.set([message('m1', [call('terminal', { command: 'npm run build' }, { output: 'ok', exit_code: 0 })])]))
    expect(screen.queryByRole('status')).toBeNull()
    expect(screen.getByText('Ran 1 command')).toBeTruthy()
  })

  it('asks for the terminal from the line of what the Agent is doing', () => {
    const asked = vi.fn()
    const stop = onTerminalAsked(asked)

    setMessagesSource(listOf([message('m1', [call('terminal', { command: 'npm run build' })], { completedAt: undefined })]))
    render(<ReplyWork ids={['m1']} />)
    fireEvent.click(screen.getByRole('button', { name: 'Open the terminal' }))

    expect(asked).toHaveBeenCalledTimes(1)
    stop()
  })

  it('reads a list that is handed over after it was drawn', () => {
    render(<ReplyWork ids={['m1']} />)
    expect(screen.queryByText(/Wrote/)).toBeNull()

    act(() => setMessagesSource(listOf(DONE)))
    expect(screen.getByText('Wrote 1 file · Ran 1 command')).toBeTruthy()
  })
})

describe('the time beside a name', () => {
  const at = new Date(2026, 10, 20, 9, 30).getTime() / 1000

  it("is shown over an Agent's reply and over what the Owner said, when the message has one", () => {
    setSpeakers({ 'chat-frank': { id: 'frank', name: 'Frank' } })
    setMessagesSource(listOf([{ id: 'u1', timestamp: at }, { id: 'a1', timestamp: at }]))
    render(
      <>
        <OwnerHeading messageId="u1" />
        <ReplyHeading conversationId="chat-frank" messageId="a1" />
      </>
    )

    expect(window.document.querySelectorAll('time')).toHaveLength(2)
    expect(window.document.querySelector('time')?.textContent).toMatch(/9:30/)
  })

  it('is left out when it is not known', () => {
    render(<OwnerHeading messageId="u1" />)

    expect(window.document.querySelector('time')).toBeNull()
  })
})
