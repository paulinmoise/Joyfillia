// JOYBOT: brief 296, item 4. The palette's "New chat" asks plugins/joybot/newConversation.ts where a new conversation starts
// (the open Workspace, else the Chief of Staff's chat: shell/Sidebar.test.tsx). With nothing bound, the engine's route as before.
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const world = vi.hoisted(() => ({ asked: vi.fn(), bound: true, toRoute: vi.fn() }))

vi.mock('@/plugins/joybot/newConversation', () => ({
  startNewConversation: (startEngine: () => void) => (world.bound ? world.asked() : startEngine())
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
  world.bound = true
})

afterEach(() => {
  $commandPaletteOpen.set(false)
  cleanup()
})

describe('the palette\'s "New chat"', () => {
  it('asks where a new conversation starts, and starts none of the engine\'s own', async () => {
    fireEvent.click(await open())

    expect(world.asked).toHaveBeenCalledTimes(1)
    expect(world.toRoute).not.toHaveBeenCalled()
  })

  it('with nothing bound (the engine\'s own tests) runs the engine\'s own start, as before', async () => {
    world.bound = false
    fireEvent.click(await open())

    expect(world.toRoute).toHaveBeenCalledTimes(1)
    expect(world.asked).not.toHaveBeenCalled()
  })
})
