import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

vi.mock('../hermes', () => ({ goTo: vi.fn() }))
vi.mock('../face', () => ({ AgentFace: ({ id }: { id: string }) => <span data-testid="face">{id}</span> }))

import { Bar } from './Bar'

afterEach(cleanup)

describe('the bar over Loops (stage 5, 12b)', () => {
  it('names Loops with its line, as JF-21 draws it', () => {
    render(<Bar conversationId={null} path="/loops" waiting={0} />)

    expect(screen.getByRole('heading', { name: 'Loops' })).toBeTruthy()
    expect(screen.getByText('Work that repeats')).toBeTruthy()
  })
})
