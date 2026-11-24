import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

vi.mock('../hermes', () => ({ goTo: vi.fn() }))
vi.mock('../face', () => ({ AgentFace: ({ id }: { id: string }) => <span data-testid="face">{id}</span> }))

import { Bar } from './Bar'

afterEach(cleanup)

describe('the bar over the Vault (stage 5, phase 9)', () => {
  it('names the page and its line, as JF-20 has them, and does not take it for a conversation', () => {
    render(<Bar conversationId={null} path="/vault" waiting={0} />)

    expect(screen.getByRole('heading', { name: 'The Vault' })).toBeTruthy()
    expect(screen.getByText("Keys and passwords, kept by Windows. No Agent's program can read the Vault's files.")).toBeTruthy()
    expect(screen.queryByTestId('face')).toBeNull()
  })
})
