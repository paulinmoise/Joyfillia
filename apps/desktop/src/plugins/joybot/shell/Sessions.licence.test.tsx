import { cleanup, fireEvent, render, screen } from '@testing-library/react'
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
const licence = vi.hoisted(() => ({ useLicenceFor: vi.fn() }))
const getPro = vi.hoisted(() => ({ openGetPro: vi.fn() }))

vi.mock('../hermes', () => hermes)
vi.mock('../draft', () => drafts)
vi.mock('../face', () => ({ AgentFace: ({ id }: { id: string }) => <span data-face={id} /> }))
vi.mock('../brain/api', async original => ({ ...(await original<typeof BrainApi>()), brainApi: { saveWorkspace: vi.fn(), saveSessionOrder: vi.fn() } }))
vi.mock('./workspaces', () => ({ noteSavedWorkspace: vi.fn() }))
vi.mock('../licence/useLicence', () => licence)
vi.mock('../licence/getPro', () => getPro)

import { toLicence } from '../licence/model'

import { Sessions } from './Sessions'

const CAKES = 'D:\\Work\\Kigali Cakes'
const FULL = 'On Free, a Workspace has 5 open Sessions. Close one, or get Pro.'

const answer = (used: number | null, limit: number | null, may = true, sentence: null | string = null) => ({ used, limit, may, sentence })

const sessionsLicence = (may: boolean) =>
  toLicence({
    pro: false,
    workspaces: answer(1, 3),
    agents: answer(1, 4),
    sessions: answer(may ? 4 : 5, 5, may, may ? null : FULL),
    workers: answer(null, 3)
  })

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

describe('a new Session on Free', () => {
  it('is told how many Sessions the Workspace has open, and starts when the add-on says there is room', () => {
    licence.useLicenceFor.mockReturnValue(sessionsLicence(true))
    show()
    fireEvent.click(screen.getByRole('button', { name: 'New Session' }))

    expect(licence.useLicenceFor).toHaveBeenCalledWith({ openSessions: 0 })
    expect(hermes.startSession).toHaveBeenCalledWith('frank', CAKES)
  })

  it("starts nothing when Free's five are open, and gives the add-on's sentence with Get Pro", () => {
    licence.useLicenceFor.mockReturnValue(sessionsLicence(false))
    show()
    fireEvent.click(screen.getByRole('button', { name: 'New Session' }))

    expect(hermes.startSession).not.toHaveBeenCalled()
    expect(screen.getByRole('status').textContent).toContain(FULL)
    fireEvent.click(screen.getByRole('button', { name: 'Get Pro' }))
    expect(getPro.openGetPro).toHaveBeenCalledWith(FULL)
  })

  it('does not stop a Session when the add-on has not answered: a check, not a wall', () => {
    licence.useLicenceFor.mockReturnValue(null)
    show()
    fireEvent.click(screen.getByRole('button', { name: 'New Session' }))

    expect(hermes.startSession).toHaveBeenCalledWith('frank', CAKES)
    expect(screen.queryByRole('status')).toBeNull()
  })
})
