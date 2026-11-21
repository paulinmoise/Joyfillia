import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { JoyAgent } from '../agents'
import type * as BrainApi from '../brain/api'
import type { ConversationRow } from '../sessions'
import type { TeamAtWork } from '../team/useTeams'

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

const drafts = vi.hoisted(() => ({ useDraftSession: vi.fn(() => null) }))
const api = vi.hoisted(() => ({ saveWorkspace: vi.fn(), saveSessionOrder: vi.fn() }))
const teams = vi.hoisted(() => ({ useTeams: vi.fn((): TeamAtWork[] => []) }))
const thread = vi.hoisted(() => ({ askForTerminal: vi.fn() }))

vi.mock('../hermes', () => hermes)
vi.mock('../draft', () => drafts)
vi.mock('../face', () => ({ AgentFace: ({ id }: { id: string }) => <span data-face={id} /> }))
vi.mock('../brain/api', async original => ({ ...(await original<typeof BrainApi>()), brainApi: api }))
vi.mock('./workspaces', () => ({ noteSavedWorkspace: vi.fn() }))
vi.mock('../chat/thread', () => thread)
vi.mock('../team/useTeams', async original => ({ ...(await original<object>()), useTeams: teams.useTeams }))

import { Sessions } from './Sessions'

const CAKES = 'D:\\Work\\Kigali Cakes'

const agent = (id: string, name: string): JoyAgent => ({
  id,
  name,
  role: '',
  mascot: 'frank',
  workspace: null,
  status: '',
  state: 'idle',
  lastActive: '',
  chatSessionId: `standing-${id}`
})

const STAFF = [agent('default', 'Stella'), agent('frank', 'Frank'), agent('shema', 'Shema'), agent('teta', 'Teta')]

const WORKSPACE: BrainApi.Workspace = { id: 4, name: 'Kigali Cakes', memberIds: ['frank', 'shema', 'teta'], readerIds: [], memoryCount: 0, folder: CAKES, tint: null }

const row = (id: string, over: Partial<ConversationRow> = {}): ConversationRow => ({ id, cwd: CAKES, profile: 'default', title: id, last_active: 10, ...over })

const worker = (position: number, agentId: string, title: string, over: Partial<TeamAtWork['team']['workers'][number]> = {}) => ({
  position,
  agent: agentId,
  title,
  copy: `mission-7-${position}`,
  copyEnded: null,
  status: 'running' as const,
  failedReason: null,
  ...over
})

const TEAM: TeamAtWork = {
  missionId: 7,
  workspaceId: 4,
  lead: 'default',
  sentence: 'Launch week',
  team: {
    bossSession: 'launch',
    workers: [
      worker(1, 'frank', 'Pricing page', { copyEnded: 'merged', status: 'done' }),
      worker(2, 'shema', 'Questions page'),
      worker(3, 'teta', 'Words for the page', { status: 'failed', failedReason: 'crashed' }),
      worker(4, 'frank', 'Photos', { status: 'done' })
    ]
  }
}

const show = () => render(<Sessions openId={null} path="/home" staff={STAFF} workspace={WORKSPACE} />)

beforeEach(() => {
  hermes.useConversationRows.mockReturnValue([row('launch', { title: 'Launch week', last_active: 20 }), row('ideas', { title: 'Ideas', profile: 'frank' })])
  hermes.openSession.mockResolvedValue(undefined)
  teams.useTeams.mockReturnValue([TEAM])
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('a Session that is a Boss', () => {
  it('is marked BOSS, and a Session that is not keeps no mark', () => {
    show()

    const boss = screen.getByRole('button', { name: /^Launch week/ })
    expect(within(boss).getByText('BOSS')).toBeTruthy()
    expect(within(screen.getByRole('button', { name: /^Ideas/ })).queryByText('BOSS')).toBeNull()
  })

  it('has its workers folded under it, each with its job and how far it is', () => {
    show()

    const workers = within(screen.getByRole('list', { name: 'Workers of Launch week' })).getAllByRole('button')
    expect(workers.map(button => button.getAttribute('aria-label'))).toEqual([
      'Frank: Pricing page, Merged',
      'Shema: Questions page, Working',
      'Teta: Words for the page, Needs you',
      'Frank: Photos, Done, not merged yet'
    ])
  })

  it('opens the Boss’s Session and its Terminal when a worker is pressed', async () => {
    show()

    fireEvent.click(screen.getByRole('button', { name: 'Shema: Questions page, Working' }))

    await waitFor(() => expect(thread.askForTerminal).toHaveBeenCalled())
    expect(hermes.openSession).toHaveBeenCalledWith('launch', 'default')
  })

  it('shows no workers when no team is at work', () => {
    teams.useTeams.mockReturnValue([])
    show()

    expect(screen.queryByText('BOSS')).toBeNull()
    expect(screen.queryByRole('list', { name: /Workers of/ })).toBeNull()
  })
})
