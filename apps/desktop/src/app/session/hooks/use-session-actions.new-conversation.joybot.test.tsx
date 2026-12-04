// JOYBOT: brief 296, item 4. The engine sidebar's "New session" row (`selectSidebarItem`) asks
// plugins/joybot/newConversation.ts, which decides where it starts (the open Workspace, else the Chief of Staff's chat; proved in
// plugins/joybot/newConversation.test.ts and shell/Sidebar.test.tsx). With nothing bound, the engine's own start runs as before.
import { act, cleanup, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const world = vi.hoisted(() => ({ asked: vi.fn(), bound: true }))

vi.mock('@/plugins/joybot/newConversation', () => ({
  startNewConversation: (startEngine: () => void) => (world.bound ? world.asked() : startEngine())
}))

import { createClientSessionState } from '@/lib/chat-runtime'
import { $activeSessionId, setActiveSessionId } from '@/store/session'

import { useSessionActions } from './use-session-actions'

vi.mock('@/store/gateway', async original => ({
  ...(await original<Record<string, unknown>>()),
  requestGatewayForAgent: vi.fn(),
  retainGatewayForAgent: vi.fn(async () => () => undefined)
}))

function mountActions() {
  const ref = <T,>(current: T) => ({ current })
  const navigate = vi.fn()
  const state = createClientSessionState()

  const result = renderHook(() =>
    useSessionActions({
      activeSessionId: 'existing-runtime',
      activeSessionIdRef: ref<string | null>('existing-runtime'),
      busyRef: ref(false),
      creatingSessionRef: ref(false),
      ensureSessionState: () => state,
      getRouteToken: () => 'route',
      getRoutedStoredSessionId: () => null,
      navigate,
      requestGateway: vi.fn(async () => ({}) as never),
      resetViewSync: vi.fn(),
      routedSessionId: null,
      runtimeIdByStoredSessionIdRef: ref(new Map()),
      selectedStoredSessionId: null,
      selectedStoredSessionIdRef: ref<string | null>(null),
      sessionStateByRuntimeIdRef: ref(new Map()),
      syncSessionStateToView: vi.fn(),
      updateSessionState: () => state
    })
  )

  return { ...result, navigate }
}

const newSessionRow = { action: 'new-session', id: 'new-session', label: '' } as never

beforeEach(() => {
  vi.clearAllMocks()
  world.bound = true
  setActiveSessionId('existing-runtime')
})

afterEach(() => {
  cleanup()
  setActiveSessionId(null)
})

describe('the engine sidebar\'s "New session" row', () => {
  it('asks where a new conversation starts, and starts none of the engine\'s own', () => {
    const { navigate, result } = mountActions()

    act(() => result.current.selectSidebarItem(newSessionRow))

    expect(world.asked).toHaveBeenCalledTimes(1)
    expect(navigate).not.toHaveBeenCalled()
    expect($activeSessionId.get()).toBe('existing-runtime')
  })

  it('with nothing bound (the engine\'s own tests) runs the engine\'s own start, as before', () => {
    world.bound = false
    const { navigate, result } = mountActions()

    act(() => result.current.selectSidebarItem(newSessionRow))

    expect(world.asked).not.toHaveBeenCalled()
    expect(navigate).toHaveBeenCalled()
    expect($activeSessionId.get()).toBeNull()
  })
})
