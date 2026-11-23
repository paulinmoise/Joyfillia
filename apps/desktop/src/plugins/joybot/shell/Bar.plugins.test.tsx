import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

vi.mock('../hermes', () => ({ goTo: vi.fn() }))
vi.mock('../face', () => ({ AgentFace: ({ id }: { id: string }) => <span data-testid="face">{id}</span> }))

import { Bar } from './Bar'

afterEach(cleanup)

describe('the bar over the Plugins page (stage 6, phase 5b)', () => {
  it('names the page, and does not take it for a conversation', () => {
    render(<Bar conversationId={null} path="/plugins" waiting={0} />)

    expect(screen.getByRole('heading', { name: 'Plugins' })).toBeTruthy()
    expect(screen.getByText('Small tools you can add to your work')).toBeTruthy()
    expect(screen.queryByTestId('face')).toBeNull()
  })
})
