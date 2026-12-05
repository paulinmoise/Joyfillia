// JOYBOT: brief 296, item 4. The shell menu's "New chat" asks plugins/joybot/newConversation.ts where a new conversation
// starts (the open Workspace, else the Chief of Staff's chat: shell/Sidebar.test.tsx). With nothing bound, the engine's route as before.
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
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

import type { MenuKit } from '@/components/ui/actions-menu'

import { ShellMenuItems } from './shell-menu-items'

const kit = {
  Item: ({ children, onSelect }: { children: React.ReactNode; onSelect?: () => void }) => (
    <button onClick={() => onSelect?.()} type="button">
      {children}
    </button>
  ),
  Separator: () => <hr />
} as unknown as MenuKit

function newChat() {
  render(
    <MemoryRouter>
      <ShellMenuItems kit={kit} primaryOnly />
    </MemoryRouter>
  )

  return screen.getAllByRole('button')[0]!
}

beforeEach(() => {
  vi.clearAllMocks()
  world.bound = true
})

afterEach(cleanup)

describe('the shell menu\'s "New chat"', () => {
  it('asks where a new conversation starts, and starts none of the engine\'s own', () => {
    fireEvent.click(newChat())

    expect(world.asked).toHaveBeenCalledTimes(1)
    expect(world.toRoute).not.toHaveBeenCalled()
  })

  it('with nothing bound (the engine\'s own tests) runs the engine\'s own start, as before', () => {
    world.bound = false
    fireEvent.click(newChat())

    expect(world.toRoute).toHaveBeenCalledTimes(1)
    expect(world.asked).not.toHaveBeenCalled()
  })
})
