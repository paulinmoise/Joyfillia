import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { JoyAgent } from '../agents'
import type * as BrainApi from '../brain/api'

const hermes = vi.hoisted(() => ({
  closedConversations: vi.fn(async (): Promise<unknown[]> => []),
  reopenSession: vi.fn(),
  closeSession: vi.fn(),
  renameSessionTo: vi.fn(),
  openSession: vi.fn(),
  startSession: vi.fn(),
  useConversationRows: vi.fn((): unknown[] => []),
  useLiveStatuses: vi.fn((): Record<string, string> => ({}))
}))

const drafts = vi.hoisted(() => ({ useDraftSession: vi.fn((): null | { agentId: string; folder: string } => null) }))
const brain = vi.hoisted(() => ({ saveWorkspace: vi.fn(), saveSessionOrder: vi.fn() }))
const getPro = vi.hoisted(() => ({ openGetPro: vi.fn() }))

vi.mock('../hermes', () => hermes)
vi.mock('../draft', () => drafts)
vi.mock('../face', () => ({ AgentFace: ({ id }: { id: string }) => <span data-face={id} /> }))
vi.mock('../brain/api', async original => ({ ...(await original<typeof BrainApi>()), brainApi: brain }))
vi.mock('./workspaces', () => ({ noteSavedWorkspace: vi.fn() }))
vi.mock('../licence/proDialog', () => getPro)

import { Sessions } from './Sessions'

const CAKES = String.raw`D:\Work\Kigali Cakes`
const FULL = 'On Free, a Workspace has 5 open Sessions. Close one, or get Pro.'

const frank: JoyAgent = {
  id: 'frank',
  name: 'Frank',
  role: '',
  mascot: 'frank',
  workspace: null,
  status: '',
  state: 'idle',
  lastActive: '',
  chatSessionId: null
}

const show = () =>
  render(
    <Sessions
      openId={null}
      path="/home"
      staff={[frank]}
      workspace={{ id: 4, name: 'Kigali Cakes', memberIds: ['frank'], readerIds: [], memoryCount: 0, folder: CAKES }}
    />
  )

beforeEach(() => {
  hermes.closedConversations.mockResolvedValue([])
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('the "+" in the Sessions list on Free', () => {
  it('goes through startSession, the one door that checks the limit, and says nothing when it starts', async () => {
    hermes.startSession.mockResolvedValue(null)
    show()
    fireEvent.click(screen.getByRole('button', { name: 'New Session' }))

    expect(hermes.startSession).toHaveBeenCalledWith('frank', CAKES)
    await Promise.resolve()
    expect(screen.queryByRole('status')).toBeNull()
  })

  it("shows the sentence startSession gives back, with Get Pro, when Free's five are open", async () => {
    hermes.startSession.mockResolvedValue(FULL)
    show()
    fireEvent.click(screen.getByRole('button', { name: 'New Session' }))

    await waitFor(() => expect(screen.getByRole('status').textContent).toContain(FULL))
    fireEvent.click(screen.getByRole('button', { name: 'Get Pro' }))
    expect(getPro.openGetPro).toHaveBeenCalledWith(FULL)
  })

  it('does not make the Agent a Member of a Workspace it could not start a Session in', async () => {
    hermes.startSession.mockResolvedValue(FULL)
    show()
    fireEvent.click(screen.getByRole('button', { name: 'New Session' }))

    await waitFor(() => expect(screen.getByRole('status')).toBeTruthy())
    expect(brain.saveWorkspace).not.toHaveBeenCalled()
  })
})
