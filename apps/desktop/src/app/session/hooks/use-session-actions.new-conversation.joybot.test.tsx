// JOYBOT: brief 296, item 4. The engine sidebar's "New session" row (`selectSidebarItem`) asks
// plugins/joybot/newConversation.ts: on Home it opens the Chief of Staff's chat, in a Workspace it starts the engine's
// new session as before. (Joyfillia draws its own sidebar; this row is the engine's, kept in step so no entry is missed.)
import { act, cleanup, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const world = vi.hoisted(() => ({ chief: vi.fn(), noFolder: true }))

vi.mock('@/plugins/joybot/newConversation', () => ({
  startNewConversation: (startEngine: () => void) => (world.noFolder ? world.chief() : startEngine())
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
  world.noFolder = true
  setActiveSessionId('existing-runtime')
})

afterEach(() => {
  cleanup()
  setActiveSessionId(null)
})

describe('the engine sidebar\'s "New session" row', () => {
  it('on Home opens the Chief of Staff\'s chat and leaves the open conversation where it is', () => {
    const { navigate, result } = mountActions()

    act(() => result.current.selectSidebarItem(newSessionRow))

    expect(world.chief).toHaveBeenCalledTimes(1)
    expect(navigate).not.toHaveBeenCalled()
    expect($activeSessionId.get()).toBe('existing-runtime')
  })

  it('inside a Workspace starts the engine\'s fresh session, as before', () => {
    world.noFolder = false
    const { navigate, result } = mountActions()

    act(() => result.current.selectSidebarItem(newSessionRow))

    expect(world.chief).not.toHaveBeenCalled()
    expect(navigate).toHaveBeenCalled()
    expect($activeSessionId.get()).toBeNull()
  })
})
