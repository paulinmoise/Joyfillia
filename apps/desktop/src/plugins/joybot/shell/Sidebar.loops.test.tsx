import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const mocks = vi.hoisted(() => ({ useLoopsToday: vi.fn(), goTo: vi.fn() }))

vi.mock('../loops/client', async importOriginal => ({
  ...(await importOriginal<Record<string, unknown>>()),
  useLoopsToday: mocks.useLoopsToday
}))
vi.mock('../hermes', async importOriginal => ({ ...(await importOriginal<Record<string, unknown>>()), goTo: mocks.goTo }))

import { LoopsItem } from './Sidebar'

beforeEach(() => vi.clearAllMocks())
afterEach(cleanup)

describe('the Loops row in the list (stage 5, 12b)', () => {
  it('reads "Loops" with how many run today, and opens the page', () => {
    mocks.useLoopsToday.mockReturnValue(2)
    render(<LoopsItem active={false} />)

    const row = screen.getByRole('button', { name: /Loops/ })

    expect(row.textContent).toBe('Loops2 today')
    fireEvent.click(row)
    expect(mocks.goTo).toHaveBeenCalledWith('/loops')
  })

  it('says no count when none runs today, and marks the open page', () => {
    mocks.useLoopsToday.mockReturnValue(0)
    render(<LoopsItem active />)

    const row = screen.getByRole('button', { name: 'Loops' })

    expect(row.textContent).toBe('Loops')
    expect(row.getAttribute('aria-current')).toBe('page')
  })
})
