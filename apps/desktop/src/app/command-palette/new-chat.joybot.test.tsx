// JOYBOT: brief 296, item 4. The palette's "New chat" asks plugins/joybot/newConversation.ts: on Home it opens the Chief
// of Staff's chat, in a Workspace it goes to the engine's new-chat route as before.
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const world = vi.hoisted(() => ({ chief: vi.fn(), noFolder: true, toRoute: vi.fn() }))

vi.mock('@/plugins/joybot/newConversation', () => ({
  startNewConversation: (startEngine: () => void) => (world.noFolder ? world.chief() : startEngine())
}))

vi.mock('../routes', async importOriginal => ({
  ...(await importOriginal<object>()),
  navigateToWorkspacePage: world.toRoute
}))

import { en } from '@/i18n/en'
import { $commandPaletteOpen } from '@/store/command-palette'

import { CommandPalette } from './index'

function open() {
  render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <MemoryRouter>
        <CommandPalette />
      </MemoryRouter>
    </QueryClientProvider>
  )
  act(() => $commandPaletteOpen.set(true))

  return screen.findByText(en.commandCenter.nav.newChat.title)
}

beforeEach(() => {
  vi.clearAllMocks()
  world.noFolder = true
})

afterEach(() => {
  $commandPaletteOpen.set(false)
  cleanup()
})

describe('the palette\'s "New chat"', () => {
  it('on Home opens the Chief of Staff\'s chat and does not go to the engine\'s new-chat screen', async () => {
    fireEvent.click(await open())

    expect(world.chief).toHaveBeenCalledTimes(1)
    expect(world.toRoute).not.toHaveBeenCalled()
  })

  it('inside a Workspace goes to the engine\'s new-chat route, as before', async () => {
    world.noFolder = false
    fireEvent.click(await open())

    expect(world.toRoute).toHaveBeenCalledTimes(1)
    expect(world.chief).not.toHaveBeenCalled()
  })
})
