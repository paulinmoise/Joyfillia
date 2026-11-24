import { cleanup, render, screen, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

// Settings with every card's own source faked, so only light mode's switch is looked at (stage 7, phase 6b).
const brain = vi.hoisted(() => ({
  call: vi.fn((path: string) =>
    path === '/light'
      ? Promise.resolve({ on: true, chosen: null, memory_gb: 7.8, tasks_at_once: 2, agents_at_once: 2 })
      : Promise.reject(new Error(path))
  ),
  refusal: () => null
}))

const hermes = vi.hoisted(() => ({
  useAgents: vi.fn(() => ({ agents: [], reach: 'ready' })),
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

afterEach(() => {
  cleanup()
})

describe('Settings', () => {
  it('shows the light mode switch, on for an 8 GB computer', async () => {
    render(<Settings />)

    const light = within(screen.getByRole('region', { name: 'Light mode' }))
    const box = (await light.findByRole('checkbox', { name: 'Light mode' })) as HTMLInputElement

    expect(box.checked).toBe(true)
  })
})
