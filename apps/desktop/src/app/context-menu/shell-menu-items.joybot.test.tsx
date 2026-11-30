// JOYBOT: brief 296, item 4. The shell menu's "New chat" asks plugins/joybot/newConversation.ts: on Home it opens the
// Chief of Staff's chat, in a Workspace it goes to the engine's new-chat route as before.
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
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
  world.noFolder = true
})

afterEach(cleanup)

describe('the shell menu\'s "New chat"', () => {
  it('on Home opens the Chief of Staff\'s chat and does not go to the engine\'s new-chat screen', () => {
    fireEvent.click(newChat())

    expect(world.chief).toHaveBeenCalledTimes(1)
    expect(world.toRoute).not.toHaveBeenCalled()
  })

  it('inside a Workspace goes to the engine\'s new-chat route, as before', () => {
    world.noFolder = false
    fireEvent.click(newChat())

    expect(world.toRoute).toHaveBeenCalledTimes(1)
    expect(world.chief).not.toHaveBeenCalled()
  })
})
