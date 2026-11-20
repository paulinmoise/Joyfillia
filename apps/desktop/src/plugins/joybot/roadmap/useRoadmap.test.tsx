import { cleanup, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

const api = vi.hoisted(() => ({ cards: vi.fn() }))

vi.mock('./api', async original => ({ ...(await original<Record<string, unknown>>()), roadmapApi: api }))

import { useInProgress } from './useRoadmap'

function Count({ id }: { id: number }) {
  return <span data-testid="count">{useInProgress(id)}</span>
}

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('the count beside "Roadmap" in the list', () => {
  it('is how many of that Workspace cards are In progress', async () => {
    api.cards.mockResolvedValue([{ column: 'progress' }, { column: 'progress' }, { column: 'testing' }])
    render(<Count id={3} />)

    await waitFor(() => expect(screen.getByTestId('count').textContent).toBe('2'))
    expect(api.cards).toHaveBeenCalledWith(3)
  })

  it('is 0, not an error, when the Roadmap cannot be read', async () => {
    api.cards.mockRejectedValue(new Error('unreachable'))
    render(<Count id={3} />)

    await waitFor(() => expect(api.cards).toHaveBeenCalled())
    expect(screen.getByTestId('count').textContent).toBe('0')
  })
})
