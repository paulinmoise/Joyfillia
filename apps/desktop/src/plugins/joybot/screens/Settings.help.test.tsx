import { cleanup, render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { JoyAgent } from '../agents'

// Settings with every card's own source faked, so only the Help card is looked at.
const brain = vi.hoisted(() => ({ call: vi.fn(), refusal: () => null }))
const hermes = vi.hoisted(() => ({
  useAgents: vi.fn(),
  goTo: vi.fn(),
  tellEveryAgent: vi.fn(),
  sendTestEmail: vi.fn(),
  useFinishSound: vi.fn(() => true),
  setFinishSound: vi.fn()
}))

vi.mock('../books/useBooks', () => ({ useSpend: () => ({ spend: null, unreachable: true, refresh: vi.fn() }) }))
vi.mock('../books/api', () => ({ booksApi: { setBudgets: vi.fn() } }))
vi.mock('../brain/api', () => brain)
vi.mock('../settings/keys', () => ({ keysApi: { agentMail: vi.fn(async () => false) } }))
vi.mock('../settings/email', () => ({ emailApi: { connected: vi.fn(async () => []) } }))
vi.mock('../hermes', () => hermes)
vi.mock('../staff/api', () => ({ staffApi: { company: vi.fn(async () => ({ name: '', owner: '', ownerEmail: '' })) } }))

import { Settings } from './Settings'

const MB = 1024 * 1024
const stella = { id: 'default', name: 'Stella', role: '', mascot: 'stella', workspace: null, status: '', state: 'idle', lastActive: '', chatSessionId: null } as JoyAgent

beforeEach(() => {
  hermes.useAgents.mockReturnValue({ agents: [stella], reach: 'ready' })
  brain.call.mockImplementation((path: string) =>
    path === '/health/memory'
      ? Promise.resolve({ app: 820 * MB, engine: 410 * MB, agents: [{ id: 'default', bytes: 310 * MB }], in_use: 1540 * MB, total: 16 * 1024 * MB })
      : Promise.reject(new Error(path))
  )
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('Settings', () => {
  it('shows Help, with memory in use by Agent name and the button to copy a report', async () => {
    render(<Settings />)

    const help = within(screen.getByRole('region', { name: 'Help' }))

    expect(
      await help.findByText('Memory in use: Joyfillia 820 MB, the engine 410 MB, 1 Agent at work (Stella 310 MB). In all 1.5 GB of 16 GB.')
    ).toBeTruthy()
    expect(help.getByRole('button', { name: 'Copy a report' })).toBeTruthy()
  })
})
