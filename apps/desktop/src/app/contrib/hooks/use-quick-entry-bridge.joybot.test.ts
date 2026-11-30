// JOYBOT: brief 296, item 4. The quick entry's "new conversation" target asks plugins/joybot/newConversation.ts: with
// no folder (Home) the words go to the Chief of Staff's chat and no conversation is created; in a Workspace the
// engine's create runs as before.
import { act, createElement } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type * as QuickEntryModule from '@/store/quick-entry'

import { useQuickEntryBridge } from './use-quick-entry-bridge'

const world = vi.hoisted(() => ({
  chiefSend: vi.fn(async (_text: string) => undefined),
  noFolder: true,
  submit: null as ((payload: { correlationId: string; target: string; text: string }) => Promise<void>) | null
}))

vi.mock('@/plugins/joybot/newConversation', () => ({
  startNewConversationWith: async (text: string, startEngine: () => Promise<unknown>) => {
    if (world.noFolder) {
      await world.chiefSend(text)

      return null
    }

    return startEngine()
  }
}))

vi.mock('@/store/quick-entry', async importOriginal => {
  const actual = await importOriginal<typeof QuickEntryModule>()

  return {
    ...actual,
    setQuickEntrySubmitHandler(fn: never) {
      world.submit = fn
    }
  }
})

vi.mock('@/store/session-states', () => ({ sessionTileDelegate: vi.fn() }))

describe('the quick entry\'s new conversation', () => {
  let root: Root | null = null
  const ackSubmit = vi.fn()
  const original = window.hermesDesktop
  const createInEngine = vi.fn(async (_text: string, _owner?: string) => ({ runtimeSessionId: 'r-1', sessionId: 's-1' }))

  async function mount() {
    function Harness() {
      useQuickEntryBridge({ submitText: () => true, submitTextToNewSession: createInEngine })

      return null
    }

    const container = document.createElement('div')
    document.body.appendChild(container)
    root = createRoot(container)
    await act(async () => root?.render(createElement(Harness)))
  }

  beforeEach(() => {
    vi.clearAllMocks()
    world.noFolder = true
    window.hermesDesktop = { quickEntry: { ackSubmit, pushState: vi.fn() } } as unknown as typeof window.hermesDesktop
  })

  afterEach(() => {
    root?.unmount()
    root = null
    window.hermesDesktop = original
  })

  it('on Home sends the words to the Chief of Staff, creates nothing, and says it was taken', async () => {
    await mount()
    await act(async () => world.submit!({ correlationId: 'c-1', target: 'new', text: 'plan my week' }))

    expect(world.chiefSend).toHaveBeenCalledWith('plan my week')
    expect(createInEngine).not.toHaveBeenCalled()
    expect(ackSubmit).toHaveBeenCalledWith('c-1', { ok: true })
  })

  it('inside a Workspace creates the engine\'s conversation, as before', async () => {
    world.noFolder = false
    await mount()
    await act(async () => world.submit!({ correlationId: 'c-2', target: 'new', text: 'plan my week' }))

    expect(createInEngine).toHaveBeenCalledWith('plan my week', 'c-2')
    expect(world.chiefSend).not.toHaveBeenCalled()
    expect(ackSubmit).toHaveBeenCalledWith('c-2', { ok: true, runtimeSessionId: 'r-1', sessionId: 's-1' })
  })

  it('when the Chief of Staff\'s chat cannot take the words, the quick entry is told so', async () => {
    world.chiefSend.mockRejectedValueOnce(new Error('not sent'))
    await mount()
    await act(async () => world.submit!({ correlationId: 'c-3', target: 'new', text: 'plan my week' }))

    expect(ackSubmit).toHaveBeenCalledWith('c-3', expect.objectContaining({ ok: false, code: 'submit-failed' }))
  })
})
