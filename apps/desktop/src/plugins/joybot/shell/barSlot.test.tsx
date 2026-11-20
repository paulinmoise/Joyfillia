import { act, cleanup, render, screen } from '@testing-library/react'
import { createPortal } from 'react-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'

vi.mock('../hermes', () => ({ goTo: vi.fn() }))
vi.mock('../face', () => ({ AgentFace: () => null }))

import { Bar } from './Bar'
import { setBarSlot, useBarSlot } from './barSlot'

function PageControls() {
  const slot = useBarSlot()

  return slot ? createPortal(<button type="button">Tidy</button>, slot) : null
}

afterEach(() => {
  cleanup()
  act(() => setBarSlot(null))
})

describe('the Roadmap in the one bar', () => {
  it('names the Roadmap with its line, and holds the page controls beside them', () => {
    render(
      <>
        <Bar conversationId={null} path="/roadmap" waiting={0} />
        <PageControls />
      </>
    )

    expect(screen.getByRole('heading', { name: 'Roadmap' })).toBeTruthy()
    expect(screen.getByText('You and your Agents share this board.')).toBeTruthy()
    const bar = screen.getByRole('banner')
    expect(bar.contains(screen.getByRole('button', { name: 'Tidy' }))).toBe(true)
  })

  it('has no place for controls once the bar is gone', () => {
    const { unmount } = render(<Bar conversationId={null} path="/roadmap" waiting={0} />)
    unmount()

    let seen: HTMLElement | null | 'unread' = 'unread'

    function Read() {
      seen = useBarSlot()

      return null
    }

    render(<Read />)

    expect(seen).toBeNull()
  })
})
