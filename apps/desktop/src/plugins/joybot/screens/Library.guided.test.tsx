import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { Workspace } from '../brain/api'
import type { LibraryItem } from '../library/api'

const h = vi.hoisted(() => ({
  startSession: vi.fn(),
  startGuided: vi.fn(async () => null),
  useLibrary: vi.fn()
}))

vi.mock('../hermes', () => ({ startSession: h.startSession, useAgents: () => ({ agents: [] }) }))
vi.mock('../chat/GuidedSession', () => ({ startGuided: h.startGuided }))
vi.mock('../library/useLibrary', () => ({ useLibrary: h.useLibrary }))
vi.mock('../library/api', async original => ({
  ...(await original<Record<string, unknown>>()),
  libraryApi: { add: vi.fn(), remove: vi.fn(), shelf: vi.fn() }
}))
vi.mock('../shell/place', () => ({ usePlace: () => 1 }))
vi.mock('../shell/workspaces', () => ({ useAllWorkspaces: () => [BAKERY] }))

import { Library } from './Library'

const BAKERY: Workspace = { id: 1, name: 'Bakery', memberIds: ['frank'], readerIds: [], memoryCount: 0, folder: 'C:\\Bakery' }

const guided = (id: string, name: string, instruction: null | string): LibraryItem => ({
  id,
  kind: 'guided',
  name,
  line: 'A few questions, then a plan.',
  adds: [],
  skills: [],
  prompts: [],
  steps: ['One.', 'Two.', 'Three.'],
  instruction
})

const LAUNCH = guided('launch', 'Plan a launch week', 'Ask one question at a time.')
const BROKEN = guided('broken', 'Broken guide', null)

beforeEach(() => {
  h.useLibrary.mockReturnValue({ shelf: { items: [LAUNCH, BROKEN], added: [], states: {} }, unreachable: false, refresh: vi.fn() })
})
afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

const startFrom = (name: string) => {
  render(<Library />)
  fireEvent.click(screen.getByText(name))
  fireEvent.click(screen.getByRole('button', { name: 'Start a Session with it' }))
}

describe('a guided Session started from the Library', () => {
  it('opens as a guided Session, with the Workspace’s first Agent in its folder', () => {
    startFrom('Plan a launch week')

    expect(h.startGuided).toHaveBeenCalledWith(LAUNCH, 'frank', 'C:\\Bakery')
    expect(h.startSession).not.toHaveBeenCalled()
  })

  it('opens as an ordinary Session when the item is not plainly a guided Session', () => {
    startFrom('Broken guide')

    expect(h.startGuided).not.toHaveBeenCalled()
    expect(h.startSession).toHaveBeenCalledWith('frank', 'C:\\Bakery', undefined)
  })
})
