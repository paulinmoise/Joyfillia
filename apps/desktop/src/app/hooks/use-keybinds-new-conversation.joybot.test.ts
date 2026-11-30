// JOYBOT: brief 296, item 4 (the Owner's answer 16 of 30 November 2026). Ctrl+N and Ctrl+T on Home open the Chief of
// Staff's chat; in a Workspace they start the engine's new session as before. Each key asks
// plugins/joybot/newConversation.ts; the module itself is proved in plugins/joybot/newConversation.test.ts.
import { renderHook } from '@testing-library/react'
import { createElement, type ReactNode } from 'react'
import { MemoryRouter } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const world = vi.hoisted(() => ({ chief: vi.fn(), noFolder: true }))

vi.mock('@/plugins/joybot/newConversation', () => ({
  startNewConversation: (startEngine: () => void) => (world.noFolder ? world.chief() : startEngine()),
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
  world.noFolder = true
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
  it('on Home opens the Chief of Staff\'s chat, not the engine\'s new-conversation screen', () => {
    press('n')

    expect(world.chief).toHaveBeenCalledTimes(1)
    expect(startFreshSession).not.toHaveBeenCalled()
  })

  it('inside a Workspace starts the engine\'s new session, as before', () => {
    world.noFolder = false
    press('n')

    expect(startFreshSession).toHaveBeenCalledTimes(1)
    expect(world.chief).not.toHaveBeenCalled()
  })
})

describe('Ctrl+T (and the tab strip\'s "+", which is the same action)', () => {
  it('on Home opens the Chief of Staff\'s chat and opens no tab', () => {
    press('t')

    expect(world.chief).toHaveBeenCalledTimes(1)
    expect(openNewSessionTile).not.toHaveBeenCalled()
  })

  it('inside a Workspace opens the engine\'s new session tab, as before', () => {
    world.noFolder = false
    press('t')

    expect(openNewSessionTile).toHaveBeenCalledTimes(1)
    expect(world.chief).not.toHaveBeenCalled()
  })
})
