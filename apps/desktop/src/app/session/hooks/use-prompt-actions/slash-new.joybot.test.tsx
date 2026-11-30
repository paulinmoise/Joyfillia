// JOYBOT: brief 296, item 4. Typing /new asks plugins/joybot/newConversation.ts like every other way of starting a
// conversation: on Home it opens the Chief of Staff's chat, in a Workspace it starts the engine's fresh draft as before.
import { act, cleanup, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const world = vi.hoisted(() => ({ chief: vi.fn(), noFolder: true }))

vi.mock('@/plugins/joybot/newConversation', () => ({
  startNewConversation: (startEngine: () => void) => (world.noFolder ? world.chief() : startEngine())
}))

import { useSlashCommand } from './slash'

const startFreshSessionDraft = vi.fn()

function mountSlashCommand() {
  return renderHook(() =>
    useSlashCommand({
      activeSessionIdRef: { current: 'existing-runtime' },
      busyRef: { current: false },
      selectedStoredSessionIdRef: { current: null },
      startFreshSessionDraft,
      requestGateway: vi.fn(async () => ({})),
      copy: {},
      getRoutedStoredSessionId: () => null,
      getRuntimeIdForStoredSession: () => null
    } as never)
  )
}

beforeEach(() => {
  vi.clearAllMocks()
  world.noFolder = true
})

afterEach(cleanup)

describe('/new', () => {
  it('on Home opens the Chief of Staff\'s chat and starts no engine draft', async () => {
    const slash = mountSlashCommand()

    await act(() => slash.result.current('/new'))

    expect(world.chief).toHaveBeenCalledTimes(1)
    expect(startFreshSessionDraft).not.toHaveBeenCalled()
  })

  it('inside a Workspace starts the engine\'s fresh draft, as before', async () => {
    world.noFolder = false
    const slash = mountSlashCommand()

    await act(() => slash.result.current('/new'))

    expect(startFreshSessionDraft).toHaveBeenCalledTimes(1)
    expect(world.chief).not.toHaveBeenCalled()
  })
})
