// JOYBOT: brief 296, item 4 (the Owner's answer 16 of 30 November 2026). Ctrl+N and Ctrl+T ask where a new conversation
// starts (the open Workspace, else the Chief of Staff's chat: shell/Sidebar.test.tsx). With nothing bound the engine's start runs as before. Each key asks
// plugins/joybot/newConversation.ts; the module itself is proved in plugins/joybot/newConversation.test.ts.
import { renderHook } from '@testing-library/react'
import { createElement, type ReactNode } from 'react'
import { MemoryRouter } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const world = vi.hoisted(() => ({ asked: vi.fn(), bound: true }))

vi.mock('@/plugins/joybot/newConversation', () => ({
  startNewConversation: (startEngine: () => void) => (world.bound ? world.asked() : startEngine()),
  startNewConversationWith: async (_text: string, startEngine: () => Promise<unknown>) => startEngine()
}))

// The engine's own "front an untouched draft instead of a twin" is not what is under test.
vi.mock('@/app/chat/reuse-draft-tab', () => ({ frontUntouchedDraftTab: () => false }))

vi.mock('@/themes/context', () => ({
  useTheme: () => ({ resolvedMode: 'dark' as const, setMode: () => undefined })
}))

import { openNewSessionTab } from '@/app/chat/new-session-tab'
import { useKeybinds } from '@/app/hooks/use-keybinds'
import { isMacPlatform } from '@/lib/platform'

const wrapper = ({ children }: { children: ReactNode }) => createElement(MemoryRouter, null, children)

const startFreshSession = vi.fn()
const openNewSessionTile = vi.fn(async () => undefined as never)

let unmount: (() => void) | undefined

function press(letter: string) {
  window.dispatchEvent(
    new KeyboardEvent('keydown', {
      bubbles: true,
      cancelable: true,
      code: `Key${letter.toUpperCase()}`,
      ctrlKey: !isMacPlatform(),
      key: letter,
      metaKey: isMacPlatform()
    })
  )
}

beforeEach(() => {
  vi.clearAllMocks()
  world.bound = true
  unmount = renderHook(
    () =>
      useKeybinds({
        archiveSelectedSession: () => undefined,
        // As the wiring builds it: the key and the tab strip's "+" share this one action.
        openNewSessionTab: () => openNewSessionTab(openNewSessionTile),
        requestGateway: <T>() => Promise.resolve(undefined as T),
        startFreshSession,
        toggleCommandCenter: () => undefined,
        toggleSelectedPin: () => undefined
      }),
    { wrapper }
  ).unmount
})

afterEach(() => unmount?.())

describe('Ctrl+N', () => {
  it('asks where a new conversation starts, and starts none of the engine\'s own', () => {
    press('n')

    expect(world.asked).toHaveBeenCalledTimes(1)
    expect(startFreshSession).not.toHaveBeenCalled()
  })

  it('with nothing bound (the engine\'s own tests) runs the engine\'s own start, as before', () => {
    world.bound = false
    press('n')

    expect(startFreshSession).toHaveBeenCalledTimes(1)
    expect(world.asked).not.toHaveBeenCalled()
  })
})

describe('Ctrl+T (and the tab strip\'s "+", which is the same action)', () => {
  it('asks where a new conversation starts, and starts none of the engine\'s own', () => {
    press('t')

    expect(world.asked).toHaveBeenCalledTimes(1)
    expect(openNewSessionTile).not.toHaveBeenCalled()
  })

  it('with nothing bound (the engine\'s own tests) runs the engine\'s own start, as before', () => {
    world.bound = false
    press('t')

    expect(openNewSessionTile).toHaveBeenCalledTimes(1)
    expect(world.asked).not.toHaveBeenCalled()
  })
})
