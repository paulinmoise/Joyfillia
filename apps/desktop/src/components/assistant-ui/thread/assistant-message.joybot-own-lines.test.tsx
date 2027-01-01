// JOYBOT: the lines Joyfillia reads at the end of an answer (plugins/joybot/chat/ownLines.ts), in the conversation as
// it is really drawn: every message goes through `toRuntimeMessage` (lib/chat-runtime.ts) and the engine's own Thread.
import { cleanup, fireEvent, render, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'

import type { ChatMessage } from '@/lib/chat-messages'
import { toRuntimeMessage } from '@/lib/chat-runtime'

import { stubThreadEnvironment, ThreadRuntime } from '../test-utils'

import { Thread } from '.'

const LINES = 'CHANGED: site/index.html | The order button is bigger and pink\nSAVE: A bigger pink order button'

const thread = (text: string, rest: Partial<ChatMessage> = {}) => {
  const messages: ChatMessage[] = [
    { id: 'u', role: 'user', parts: [{ type: 'text', text: 'Make the button pink' }] },
    { id: 'a', role: 'assistant', parts: [{ type: 'text', text }], ...rest }
  ]

  return (
    <ThreadRuntime messages={messages.map(toRuntimeMessage)}>
      <Thread />
    </ThreadRuntime>
  )
}

beforeEach(stubThreadEnvironment)
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

it('draws the answer without the lines, and Copy gives the words that were drawn', async () => {
  const writeText = vi.fn().mockResolvedValue(undefined)
  vi.stubGlobal('navigator', { ...navigator, clipboard: { writeText } })
  const { container } = render(thread(`The button is pink now.\n\n${LINES}`))

  await waitFor(() => expect(container.textContent).toContain('The button is pink now.'))
  expect(container.textContent).not.toMatch(/CHANGED|SAVE|site\/index/)

  const actions = container.querySelector('[data-slot="aui_msg-actions"] .aui-message-actions-desktop') as HTMLElement
  fireEvent.click(within(actions).getByRole('button', { name: /^copy$/i }))
  await waitFor(() => expect(writeText).toHaveBeenLastCalledWith('The button is pink now.'))
})

it('draws none of a line while it runs in', async () => {
  const { container } = render(thread('The button is pink now.\n\nCHANGED: site/in', { pending: true }))

  await waitFor(() => expect(container.textContent).toContain('The button is pink now.'))
  expect(container.textContent).not.toMatch(/CHANGED|site\/in/)
})

it('draws one plain sentence for an answer of only such lines', async () => {
  const { container } = render(thread(LINES))

  await waitFor(() => expect(container.textContent).toContain('Done. The changes are ready for you to save or merge.'))
  expect(container.textContent).not.toMatch(/CHANGED|SAVE:/)
})
