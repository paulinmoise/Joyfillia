import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

// Home with every source faked, so only light mode's card is looked at (stage 7, phase 6b).
const hermes = vi.hoisted(() => ({
  useAgents: vi.fn(() => ({ agents: [], reach: 'ready' })),
  openAgentChat: vi.fn(),
  openHireAgent: vi.fn(),
  sendToChiefOfStaff: vi.fn(),
  goTo: vi.fn(),
  missionPath: (id: number) => `/mission?id=${id}`
}))

vi.mock('../hermes', () => hermes)
vi.mock('../books/useBooks', () => ({
  useApprovals: () => ({ waiting: [], decided: [], known: true, unreachable: false, refresh: vi.fn() }),
  useSpend: () => ({ spend: null, unreachable: false, refresh: vi.fn() })
}))
vi.mock('../missions/useMissions', () => ({
  useMissions: () => ({ lines: [], known: true, unreachable: false, board: true, refresh: vi.fn() })
}))
vi.mock('../brain/useBrain', () => ({ useWorkspaces: () => [] }))
vi.mock('../brain/useWaiting', () => ({ useBrainWaiting: () => ({ count: 0 }) }))
vi.mock('../staff/useCompany', () => ({ useCompany: () => null }))
vi.mock('../shell/place', () => ({ setPlace: vi.fn(), showPlace: vi.fn() }))
vi.mock('../settings/Light', () => ({ LightCard: () => <p>light mode card</p> }))

import { Home } from './Home'

afterEach(() => {
  cleanup()
})

describe('Home', () => {
  it('holds light mode card, which decides itself whether to show', () => {
    render(<Home />)

    expect(screen.getByText('light mode card')).toBeTruthy()
  })
})
