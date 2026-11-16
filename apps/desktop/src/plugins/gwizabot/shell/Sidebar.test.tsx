import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { GwizaAgent } from '../agents'

const hermes = vi.hoisted(() => ({
  saveAgentLook: vi.fn(),
  useAgents: vi.fn(),
  openAgentChat: vi.fn(),
  openHireAgent: vi.fn(),
  closeHireAgent: vi.fn(),
  useHiring: vi.fn(() => false),
  hireAgent: vi.fn(),
  RosterKeeper: vi.fn(() => null),
  useCurrentPath: vi.fn(() => '/mission-control'),
  useOpenConversationId: vi.fn((): null | string => null),
  goTo: vi.fn()
}))

const brain = vi.hoisted(() => ({
  useWorkspaces: vi.fn((): { id: number; name: string; memberIds: string[]; readerIds: string[]; memoryCount: number }[] => [])
}))

const books = vi.hoisted(() => ({
  useApprovals: vi.fn(() => ({ waiting: [] as { callId: string }[], decided: [], known: true, unreachable: false, refresh: () => {} })),
  useApprovalReminders: vi.fn()
}))

const setup = vi.hoisted(() => ({ useSetupDone: vi.fn((): boolean | null => true) }))

vi.mock('../hermes', () => hermes)
vi.mock('../setup/useSetup', () => setup)
vi.mock('../hiring/HireDialog', () => ({
  HireDialog: ({ onClose }: { onClose: () => void }) => (
    <button data-testid="hire-dialog" onClick={onClose} type="button">
      hire dialog
    </button>
  )
}))
vi.mock('../brain/useBrain', () => brain)
vi.mock('../books/useBooks', () => ({ useApprovals: books.useApprovals }))
vi.mock('../books/reminders', () => ({ useApprovalReminders: books.useApprovalReminders }))

import GwizaSidebar from './Sidebar'

const agent = (over: Partial<GwizaAgent> & { id: string }): GwizaAgent => ({
  name: over.id,
  role: '',
  mascot: 'keza',
  workspace: null,
  status: '',
  state: 'idle',
  lastActive: '',
  chatSessionId: null,
  ...over
})

const STAFF: GwizaAgent[] = [
  agent({ id: 'keza', name: 'Keza', role: 'Researcher', state: 'working', status: 'Reading seller pages' }),
  agent({ id: 'teta', name: 'Teta', role: 'Writer', state: 'needs-owner', status: 'Waiting for your OK' }),
  agent({ id: 'mutoni', name: 'Mutoni', role: 'Support', lastActive: '2h' })
]

/** The Brain's register: who is a Member of which Workspace. */
const REGISTER = [
  { id: 1, name: 'MenyaAI', memberIds: ['keza', 'teta'], readerIds: [], memoryCount: 0 },
  { id: 2, name: 'GwizaLender', memberIds: ['mutoni'], readerIds: [], memoryCount: 0 }
]

beforeEach(() => {
  hermes.useAgents.mockReturnValue({ agents: STAFF, reach: 'ready' })
  hermes.useCurrentPath.mockReturnValue('/mission-control')
  hermes.useOpenConversationId.mockReturnValue(null)
  hermes.openAgentChat.mockResolvedValue(undefined)
  brain.useWorkspaces.mockReturnValue(REGISTER)
  setup.useSetupDone.mockReturnValue(true)
  books.useApprovals.mockReturnValue({ waiting: [], decided: [], known: true, unreachable: false, refresh: () => {} })
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('GwizaSidebar', () => {
  it("keeps Hermes's roster running out of sight", () => {
    render(<GwizaSidebar />)

    expect(hermes.RosterKeeper).toHaveBeenCalled()
  })

  it('lists every Agent under its Workspace', () => {
    render(<GwizaSidebar />)

    expect(screen.getByText('MenyaAI')).toBeTruthy()
    expect(screen.getByText('GwizaLender')).toBeTruthy()

    for (const name of ['Keza', 'Teta', 'Mutoni']) {
      expect(screen.getByText(name)).toBeTruthy()
    }

    expect(screen.getByText('Researcher')).toBeTruthy()
    expect(screen.getByText('Reading seller pages')).toBeTruthy()
    expect(screen.getByText('2h')).toBeTruthy()
  })

  it("groups Agents by the Brain's Workspaces, and leaves the rest with the Company", () => {
    brain.useWorkspaces.mockReturnValue([REGISTER[0]])
    render(<GwizaSidebar />)

    const groupOf = (name: string) => screen.getByText(name).closest('[data-workspace]')?.getAttribute('data-workspace')

    expect(groupOf('Keza')).toBe('MenyaAI')
    expect(groupOf('Teta')).toBe('MenyaAI')
    expect(groupOf('Mutoni')).toBe('')
    expect(screen.queryByText('GwizaLender')).toBeNull()
  })

  it('shows a Brain link that is marked when the Brain screen is open', () => {
    render(<GwizaSidebar />)

    const link = screen.getByRole('button', { name: 'Brain' })

    expect(link.getAttribute('aria-current')).toBeNull()
    fireEvent.click(link)
    expect(hermes.goTo).toHaveBeenCalledWith('/brain')

    cleanup()
    hermes.useCurrentPath.mockReturnValue('/brain')
    render(<GwizaSidebar />)

    expect(screen.getByRole('button', { name: 'Brain' }).getAttribute('aria-current')).toBe('page')
    expect(screen.getByRole('button', { name: 'Mission Control' }).getAttribute('aria-current')).toBeNull()
  })

  it('never calls an Agent a bot or a profile', () => {
    const { container } = render(<GwizaSidebar />)

    expect(container.textContent ?? '').not.toMatch(/\bbots?\b|\bprofiles?\b/i)
  })

  it('marks an Agent that is waiting for the Owner', () => {
    render(<GwizaSidebar />)

    expect(screen.getAllByLabelText('Needs you')).toHaveLength(1)
  })

  it('says the Agents are starting while the engine connects', () => {
    hermes.useAgents.mockReturnValue({ agents: [], reach: 'connecting' })
    render(<GwizaSidebar />)

    expect(screen.getByText('Starting your Agents…')).toBeTruthy()
    expect(screen.queryByText('No Agents yet')).toBeNull()
  })

  it('keeps the last known Agents, dimmed, when the engine cannot be reached', () => {
    hermes.useAgents.mockReturnValue({ agents: STAFF, reach: 'lost' })
    render(<GwizaSidebar />)

    expect(screen.getByText("Can't reach your Agents. Trying again…")).toBeTruthy()
    expect(screen.getByText('Keza')).toBeTruthy()
    expect(screen.getByRole('navigation', { name: 'Agents by Workspace' }).getAttribute('data-stale')).toBe('true')
  })

  it('dims the last known Agents while reconnecting too, so an old list never passes for a live one', () => {
    hermes.useAgents.mockReturnValue({ agents: STAFF, reach: 'connecting' })
    render(<GwizaSidebar />)

    expect(screen.getByRole('navigation', { name: 'Agents by Workspace' }).getAttribute('data-stale')).toBe('true')
  })

  it('does not dim the list while the engine is reachable', () => {
    render(<GwizaSidebar />)

    expect(screen.getByRole('navigation', { name: 'Agents by Workspace' }).getAttribute('data-stale')).toBe('false')
  })

  it('marks the Agent whose conversation is on screen', () => {
    hermes.useCurrentPath.mockReturnValue('/c-keza')
    hermes.useOpenConversationId.mockReturnValue('c-keza')
    hermes.useAgents.mockReturnValue({
      agents: [agent({ id: 'keza', name: 'Keza', chatSessionId: 'c-keza' }), agent({ id: 'teta', name: 'Teta', chatSessionId: 'c-teta' })],
      reach: 'ready'
    })
    render(<GwizaSidebar />)

    expect(screen.getByRole('button', { name: /^Keza/ }).getAttribute('aria-current')).toBe('true')
    expect(screen.getByRole('button', { name: /^Teta/ }).getAttribute('aria-current')).toBeNull()
  })

  it('marks no Agent while Mission Control is on screen, even if a conversation still holds focus behind it', () => {
    hermes.useOpenConversationId.mockReturnValue('c-keza')
    hermes.useAgents.mockReturnValue({ agents: [agent({ id: 'keza', name: 'Keza', chatSessionId: 'c-keza' })], reach: 'ready' })
    render(<GwizaSidebar />)

    expect(screen.getByRole('button', { name: /^Keza/ }).getAttribute('aria-current')).toBeNull()
  })

  it('paints its own paper, so it stays readable whatever skin the rest of the app is in', () => {
    const { container } = render(<GwizaSidebar />)

    expect((container.firstElementChild as HTMLElement).className).toContain('canvas-paper')
  })

  it('offers to hire the first Agent when there are none', () => {
    hermes.useAgents.mockReturnValue({ agents: [], reach: 'ready' })
    render(<GwizaSidebar />)

    expect(screen.getByText('No Agents yet')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Hire your first Agent' }))
    expect(hermes.openHireAgent).toHaveBeenCalledTimes(1)
  })

  it("opens an Agent's conversation when its row is clicked", () => {
    render(<GwizaSidebar />)

    fireEvent.click(screen.getByRole('button', { name: /^Keza/ }))
    expect(hermes.openAgentChat).toHaveBeenCalledWith('keza')
  })

  it('says so on the row when a conversation will not open, and does not crash', async () => {
    hermes.openAgentChat.mockRejectedValue(new Error('engine said no'))
    render(<GwizaSidebar />)

    fireEvent.click(screen.getByRole('button', { name: /^Mutoni/ }))

    await waitFor(() => expect(screen.getByText("Couldn't open this conversation")).toBeTruthy())
    expect(screen.getByText('Keza')).toBeTruthy()
  })

  it('cuts a very long name short and keeps its width', () => {
    const long = 'A'.repeat(60)

    hermes.useAgents.mockReturnValue({ agents: [agent({ id: 'long', name: long })], reach: 'ready' })
    render(<GwizaSidebar />)

    expect(screen.getByText(long).className).toContain('truncate')
  })

  it('goes to Mission Control from the logo and the menu', () => {
    render(<GwizaSidebar />)

    fireEvent.click(screen.getByRole('button', { name: 'Mission Control' }))
    expect(hermes.goTo).toHaveBeenCalledWith('/mission-control')
  })

  it('shows how many Approvals wait, and no number at zero', () => {
    const view = render(<GwizaSidebar />)
    const link = () => screen.getByRole('button', { name: /^Approvals/ })

    expect(link().textContent).toBe('Approvals')

    books.useApprovals.mockReturnValue({
      waiting: [{ callId: 't1' }, { callId: 't2' }],
      decided: [],
      known: true,
      unreachable: false,
      refresh: () => {}
    })
    view.rerender(<GwizaSidebar />)

    expect(link().textContent).toBe('Approvals2')
    expect(screen.getByLabelText('2 waiting for you')).toBeTruthy()
  })

  it('opens Approvals and Settings, and marks the one that is open', () => {
    hermes.useCurrentPath.mockReturnValue('/approvals')
    const view = render(<GwizaSidebar />)

    expect(screen.getByRole('button', { name: /^Approvals/ }).getAttribute('aria-current')).toBe('page')
    expect(screen.getByRole('button', { name: 'Settings' }).getAttribute('aria-current')).toBeNull()

    fireEvent.click(screen.getByRole('button', { name: 'Settings' }))
    expect(hermes.goTo).toHaveBeenCalledWith('/gwizabot-settings')

    fireEvent.click(screen.getByRole('button', { name: /^Approvals/ }))
    expect(hermes.goTo).toHaveBeenCalledWith('/approvals')

    hermes.useCurrentPath.mockReturnValue('/gwizabot-settings')
    view.rerender(<GwizaSidebar />)

    expect(screen.getByRole('button', { name: 'Settings' }).getAttribute('aria-current')).toBe('page')
  })

  it('marks no Agent while Approvals or Settings is on screen', () => {
    hermes.useOpenConversationId.mockReturnValue('c-keza')
    hermes.useAgents.mockReturnValue({ agents: [agent({ id: 'keza', name: 'Keza', chatSessionId: 'c-keza' })], reach: 'ready' })
    hermes.useCurrentPath.mockReturnValue('/approvals')

    render(<GwizaSidebar />)

    expect(screen.getByText('Keza').closest('button')?.getAttribute('aria-current')).toBeNull()
  })

  it('reminds the Owner of waiting requests whichever page is open', () => {
    render(<GwizaSidebar />)

    expect(books.useApprovalReminders).toHaveBeenCalled()
  })

  it('marks an Agent that has a request waiting, whatever the engine says about its conversation', () => {
    hermes.useAgents.mockReturnValue({
      agents: [agent({ id: 'keza', name: 'Keza', status: 'Please post the word hello' }), agent({ id: 'mutoni', name: 'Mutoni' })],
      reach: 'ready'
    })
    books.useApprovals.mockReturnValue({
      waiting: [{ callId: 't1', agentId: 'keza' }] as never,
      decided: [],
      known: true,
      unreachable: false,
      refresh: () => {}
    })

    render(<GwizaSidebar />)

    const row = screen.getByText('Keza').closest('button') as HTMLElement

    expect(row.textContent).toContain('Waiting for your Approval')
    expect(row.querySelector('[aria-label="Needs you"]')).toBeTruthy()
    expect((screen.getByText('Mutoni').closest('button') as HTMLElement).querySelector('[aria-label="Needs you"]')).toBeNull()
  })
})

describe('customising an Agent from the sidebar', () => {
  it('offers it on every Agent, by the name the Owner knows', () => {
    render(<GwizaSidebar />)

    expect(screen.getByRole('button', { name: 'Customise Keza' })).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Customise Mutoni' })).toBeTruthy()
  })

  it('opens the dialog for that Agent without opening its conversation', () => {
    render(<GwizaSidebar />)

    fireEvent.click(screen.getByRole('button', { name: 'Customise Keza' }))

    expect(screen.getByRole('dialog', { name: 'Customise Keza' })).toBeTruthy()
    expect(hermes.openAgentChat).not.toHaveBeenCalled()
  })
})

describe('hiring from the sidebar', () => {
  const HALF = agent({ id: 'ganza', name: 'Ganza', role: 'Writer', mascot: 'ganza', hiring: { workspaceId: 1 } })

  beforeEach(() => {
    hermes.hireAgent.mockReset()
    hermes.hireAgent.mockResolvedValue({ ok: true, greeted: true })
    hermes.useHiring.mockReturnValue(false)
  })

  it("shows GwizaBot's own dialog while an Agent is being hired, and closes it when asked", () => {
    hermes.useHiring.mockReturnValue(true)
    render(<GwizaSidebar />)

    fireEvent.click(screen.getByTestId('hire-dialog'))

    expect(hermes.closeHireAgent).toHaveBeenCalledTimes(1)
  })

  it('shows no dialog otherwise', () => {
    render(<GwizaSidebar />)

    expect(screen.queryByTestId('hire-dialog')).toBeNull()
  })

  it('shows a half-hired Agent as not finished, with one button to finish', async () => {
    hermes.useAgents.mockReturnValue({ agents: [...STAFF, HALF], reach: 'ready' })
    render(<GwizaSidebar />)

    expect(screen.getByRole('button', { name: /^Ganza/ }).textContent).toContain('Not finished')

    fireEvent.click(screen.getByRole('button', { name: 'Finish hiring Ganza' }))

    await waitFor(() =>
      expect(hermes.hireAgent).toHaveBeenCalledWith(
        { id: 'ganza', name: 'Ganza', role: 'Writer', mascot: 'ganza', workspaceId: 1 },
        { from: 'record' }
      )
    )
  })

  it('says so when finishing fails, and can be tried again', async () => {
    hermes.hireAgent.mockResolvedValue({ ok: false, reached: 'attach' })
    hermes.useAgents.mockReturnValue({ agents: [HALF], reach: 'ready' })
    render(<GwizaSidebar />)

    fireEvent.click(screen.getByRole('button', { name: 'Finish hiring Ganza' }))

    await waitFor(() => expect(screen.getByRole('button', { name: /^Ganza/ }).textContent).toContain("That didn't finish. Try again."))
    expect(screen.getByRole('button', { name: 'Finish hiring Ganza' })).toBeTruthy()
  })

  it('sends an Owner who has not been through the first run from Mission Control to the welcome', () => {
    setup.useSetupDone.mockReturnValue(false)
    render(<GwizaSidebar />)

    expect(hermes.goTo).toHaveBeenCalledWith('/welcome')
  })

  it('sends nobody to the welcome before the engine has said whether the first run is done', () => {
    setup.useSetupDone.mockReturnValue(null)
    render(<GwizaSidebar />)

    expect(hermes.goTo).not.toHaveBeenCalled()
  })

  it('leaves an Owner who has a Company on Mission Control', () => {
    render(<GwizaSidebar />)

    expect(hermes.goTo).not.toHaveBeenCalled()
  })

  it("lets a new Owner open the engine's key page and the other pages during the first run", () => {
    setup.useSetupDone.mockReturnValue(false)

    for (const path of ['/settings', '/brain', '/approvals', '/gwizabot-settings', '/welcome']) {
      hermes.useCurrentPath.mockReturnValue(path)
      render(<GwizaSidebar />)
      cleanup()
    }

    expect(hermes.goTo).not.toHaveBeenCalled()
  })

  it('marks no Agent as open while the welcome is the page', () => {
    hermes.useCurrentPath.mockReturnValue('/welcome')
    hermes.useOpenConversationId.mockReturnValue('c-keza')
    hermes.useAgents.mockReturnValue({ agents: [agent({ id: 'keza', name: 'Keza', chatSessionId: 'c-keza' })], reach: 'ready' })
    render(<GwizaSidebar />)

    expect(screen.getByRole('button', { name: /^Keza/ }).getAttribute('aria-current')).toBeNull()
  })

  it('offers no finishing for an Agent that is ready', () => {
    render(<GwizaSidebar />)

    expect(screen.queryByRole('button', { name: /^Finish hiring/ })).toBeNull()
  })
})
