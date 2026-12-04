// JOYBOT: brief 296, item 4. Typing /new asks plugins/joybot/newConversation.ts like every other way of starting a
// conversation (the open Workspace, else the Chief of Staff's chat: shell/Sidebar.test.tsx). With nothing bound, the engine's fresh draft as before.
import { act, cleanup, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const world = vi.hoisted(() => ({ asked: vi.fn(), bound: true }))

vi.mock('@/plugins/joybot/newConversation', () => ({
  startNewConversation: (startEngine: () => void) => (world.bound ? world.asked() : startEngine())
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
  world.bound = true
})

afterEach(cleanup)

describe('/new', () => {
  it('asks where a new conversation starts, and starts none of the engine\'s own', async () => {
    const slash = mountSlashCommand()

    await act(() => slash.result.current('/new'))

    expect(world.asked).toHaveBeenCalledTimes(1)
    expect(startFreshSessionDraft).not.toHaveBeenCalled()
  })

  it('with nothing bound (the engine\'s own tests) runs the engine\'s own start, as before', async () => {
    world.bound = false
    const slash = mountSlashCommand()

    await act(() => slash.result.current('/new'))

    expect(startFreshSessionDraft).toHaveBeenCalledTimes(1)
    expect(world.asked).not.toHaveBeenCalled()
  })
})
