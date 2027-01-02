import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { JoyAgent } from '../agents'

const hermes = vi.hoisted(() => ({
  saveAgentLook: vi.fn(),
  showFolder: vi.fn(async () => true),
  useAgents: vi.fn(),
  openAgentChat: vi.fn(),
  openHireAgent: vi.fn(),
  closeHireAgent: vi.fn(),
  useHiring: vi.fn(() => false),
  hireAgent: vi.fn(),
  RosterKeeper: vi.fn(() => null),
  useCurrentPath: vi.fn(() => '/home'),
  useOpenConversationId: vi.fn((): null | string => null),
  useRunningConversationId: vi.fn((): null | string => null),
  useLiveStatuses: vi.fn((): Record<string, string> => ({})),
  openSession: vi.fn(async () => undefined),
  startSession: vi.fn(),
  useToolPanel: vi.fn(() => ({ open: false, previews: 0 })),
  useAgentWork: vi.fn((): { changed: string[]; commands: unknown[] } => ({ changed: [], commands: [] })),
  openAsPage: vi.fn(async () => true),
  useWorkspaceFiles: vi.fn((): { path: string; size: number; changedAt: string }[] => []),
  showToolPanel: vi.fn(),
  waitYourTurn: vi.fn(async () => false),
  useConversationRows: vi.fn((): { id: string; title?: string; profile?: string; cwd?: string }[] => []),
  useStoredConversation: vi.fn((): null | { id: string; profile?: string; cwd?: string } => null),
  goTo: vi.fn()
}))

const brain = vi.hoisted(() => ({
  useHomeFolder: vi.fn((): null | string => null),
  useWorkspaces: vi.fn(
    (): { id: number; name: string; memberIds: string[]; readerIds: string[]; memoryCount: number; folder?: null | string; tint?: null | string }[] => []
  )
}))

const books = vi.hoisted(() => ({
  useApprovals: vi.fn(() => ({ waiting: [] as { callId: string; id?: string; agentId?: string; sessionId?: string }[], decided: [], known: true, unreachable: false, refresh: () => {} })),
  useApprovalReminders: vi.fn(),
  useSpend: vi.fn((): { spend: null | Record<string, unknown>; unreachable: boolean; refresh: () => void } => ({
    spend: null,
    unreachable: false,
    refresh: () => {}
  }))
}))

const inbox = vi.hoisted(() => ({
  useInbox: vi.fn((): { inbox: null | { needsYou: { count: number; items: unknown[] } }; unreachable: boolean; refresh: () => void } => ({
    inbox: null,
    unreachable: false,
    refresh: () => {}
  }))
}))

const staffNames = vi.hoisted(() => ({
  useCompany: vi.fn((): null | { name: string; owner: string; ownerEmail: string } => null)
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
vi.mock('../books/useBooks', () => ({ useApprovals: books.useApprovals, useSpend: books.useSpend }))
vi.mock('../books/inbox', () => ({ useInbox: inbox.useInbox }))
vi.mock('../staff/useCompany', () => staffNames)
vi.mock('../screens/NewWorkspaceDialog', () => ({
  NewWorkspaceDialog: ({
    onClose,
    onSaved,
    workspace
  }: {
    onClose: () => void
    onSaved: (saved: { id: number; name: string; memberIds: string[]; readerIds: string[]; memoryCount: number; folder: string }) => void
    workspace?: { id: number; name: string }
  }) => (
    <div data-testid="workspace-dialog">
      {workspace ? `folder for ${workspace.name}` : 'new workspace'}
      <button
        onClick={() => {
          onSaved({ id: workspace?.id ?? 9, name: workspace?.name ?? 'Kigali Cakes', memberIds: [], readerIds: [], memoryCount: 0, folder: 'D:\\cakes' })
          onClose()
        }}
        type="button"
      >
        dialog: save
      </button>
    </div>
  )
}))
const size = vi.hoisted(() => ({ useNarrow: vi.fn(() => false) }))
const savedPrompts = vi.hoisted(() => ({ usePromptActions: vi.fn((_speaking?: null | string) => []) }))

vi.mock('../prompts/usePromptActions', () => savedPrompts)

vi.mock('./narrow', () => size)
/** What the end of "Save, merge and close all" is told is on screen (review 375, 364 S1). */
const closing = vi.hoisted(() => ({ onScreen: vi.fn() }))
vi.mock('../team/CloseAllKeeper', () => ({ CloseAllKeeper: ({ onScreen }: { onScreen: null | string }) => (closing.onScreen(onScreen), null) }))
// Sessions have their own tests; here only where they are shown.
vi.mock('./Sessions', () => ({
  Sessions: ({ workspace }: { workspace: { name: string } }) => <div data-testid="sessions">{`sessions of ${workspace.name}`}</div>
}))
// The bar has its own tests; here it only shows what the sidebar hands it.
vi.mock('./Bar', () => ({
  Bar: ({
    conversationId,
    knows,
    note,
    onList,
    onSearch,
    path,
    session,
    tools,
    waiting
  }: {
    conversationId: null | string
    knows?: string
    note?: string
    onList?: () => void
    onSearch?: () => void
    path: string
    session?: { title: string; agentId: string; note?: string }
    tools?: { shown: null | string; previews: number; files: boolean; onShow: (tool: 'files' | 'preview' | 'terminal') => void }
    waiting: number
  }) => (
    <div>
      {tools && (
        <div data-testid="bar-tools">
          {`${tools.shown} ${tools.previews} ${tools.files}`}
          <button onClick={() => tools.onShow('files')} type="button">
            bar: files
          </button>
          <button onClick={() => tools.onShow('terminal')} type="button">
            bar: terminal
          </button>
        </div>
      )}
      <div data-testid="bar">{`${path} ${conversationId ?? 'none'} ${waiting}`}</div>
      <button onClick={onSearch} type="button">
        bar: search
      </button>
      {session && <div data-testid="bar-session">{`${session.title} | ${session.agentId} | ${session.note}`}</div>}
      {note && <div data-testid="bar-note">{note}</div>}
      {knows && <div data-testid="bar-knows">{knows}</div>}
      {onList && (
        <button onClick={onList} type="button">
          bar: list
        </button>
      )}
    </div>
  )
}))
vi.mock('./ToolPanel', () => ({
  ToolPanel: ({
    agent,
    file,
    filled,
    onClose,
    onFill,
    onSize,
    onTool,
    size,
    tool,
    workspace
  }: {
    agent: { name: string; working: boolean }
    file?: null | string
    filled: boolean
    onClose: () => void
    onFill: (filled: boolean) => void
    onSize: (size: 'desktop' | 'phone' | 'tablet') => void
    onTool: (tool: 'files' | 'preview' | 'terminal') => void
    size: string
    tool: string
    workspace?: { name: string }
  }) => (
    <div data-testid="panel">
      {`${tool} | ${agent.name} | ${workspace?.name ?? 'no Workspace'} | ${size} | ${filled ? 'filled' : 'beside'} | ${file ?? 'no file'}`}
      <button onClick={onClose} type="button">
        panel: close
      </button>
      <button onClick={() => onFill(!filled)} type="button">
        panel: fill
      </button>
      <button onClick={() => onSize('phone')} type="button">
        panel: phone
      </button>
      <button onClick={() => onTool('preview')} type="button">
        panel: preview
      </button>
    </div>
  )
}))
vi.mock('../books/reminders', () => ({ useApprovalReminders: books.useApprovalReminders }))

import { forgetGuided, startGuided } from '../chat/GuidedSession'
import { setDraftSession } from '../draft'
import { bindChiefChat, startNewConversation } from '../newConversation'
import { $readOnlyConversation, setReadOnlyConversation } from '../readOnly'

import { askForFile } from './filesDoor'
import { askNewWorkspace, setPlace, showPlace } from './place'
import JoySidebar from './Sidebar'
import { forgetSavedWorkspaces } from './workspaces'

const agent = (over: Partial<JoyAgent> & { id: string }): JoyAgent => ({
  name: over.id,
  role: '',
  mascot: 'frank',
  workspace: null,
  status: '',
  state: 'idle',
  lastActive: '',
  chatSessionId: null,
  ...over
})

const STAFF: JoyAgent[] = [
  agent({ id: 'frank', name: 'Frank', role: 'Researcher', state: 'working', status: 'Reading seller pages' }),
  agent({ id: 'teta', name: 'Teta', role: 'Writer', state: 'needs-owner', status: 'Waiting for your OK' }),
  agent({ id: 'mutoni', name: 'Mutoni', role: 'Support', lastActive: '2h' })
]

/** The Brain's register: who is a Member of which Workspace. */
const REGISTER = [
  { id: 1, name: 'MenyaAI', memberIds: ['frank', 'teta'], readerIds: [], memoryCount: 0, folder: 'D:\\menya', tint: null },
  { id: 2, name: 'JoyLender', memberIds: ['mutoni'], readerIds: [], memoryCount: 0, folder: 'D:\\lender', tint: null }
]

beforeEach(() => {
  setPlace('home')
  forgetSavedWorkspaces()
  size.useNarrow.mockReturnValue(false)
  hermes.useAgents.mockReturnValue({ agents: STAFF, reach: 'ready' })
  hermes.useCurrentPath.mockReturnValue('/home')
  hermes.useOpenConversationId.mockReturnValue(null)
  hermes.useRunningConversationId.mockReturnValue(null)
  hermes.useToolPanel.mockReturnValue({ open: false, previews: 0 })
  hermes.useAgentWork.mockReturnValue({ changed: [], commands: [] })
  hermes.useWorkspaceFiles.mockReturnValue([])
  hermes.waitYourTurn.mockResolvedValue(false)
  hermes.useConversationRows.mockReturnValue([])
  setDraftSession(null)
  hermes.openAgentChat.mockResolvedValue(undefined)
  brain.useWorkspaces.mockReturnValue(REGISTER)
  brain.useHomeFolder.mockReturnValue(null)
  setReadOnlyConversation(null)
  staffNames.useCompany.mockReturnValue(null)
  books.useSpend.mockReturnValue({ spend: null, unreachable: false, refresh: () => {} })
  setup.useSetupDone.mockReturnValue(true)
  books.useApprovals.mockReturnValue({ waiting: [], decided: [], known: true, unreachable: false, refresh: () => {} })
  inbox.useInbox.mockReturnValue({ inbox: null, unreachable: false, refresh: () => {} })
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('JoySidebar', () => {
  // Brief 372: the bar says "What MenyaAI knows" on the Brain (JF-13).
  it('tells the bar whose knowledge the Brain shows: the Workspace on screen, else the Company', () => {
    staffNames.useCompany.mockReturnValue({ name: 'Moses & Co.', owner: 'Moses', ownerEmail: '' })
    render(<JoySidebar />)

    expect(screen.getByTestId('bar-knows').textContent).toBe('Moses & Co.')

    fireEvent.click(screen.getByRole('button', { name: 'MenyaAI' }))

    expect(screen.getByTestId('bar-knows').textContent).toBe('MenyaAI')
  })

  it("keeps Hermes's roster running out of sight", () => {
    render(<JoySidebar />)

    expect(hermes.RosterKeeper).toHaveBeenCalled()
  })

  it('shows a tile for every Workspace on the rail, and the whole staff in Home', () => {
    render(<JoySidebar />)

    expect(screen.getByRole('button', { name: 'MenyaAI' }).textContent).toContain('M')
    expect(screen.getByRole('button', { name: 'JoyLender' }).textContent).toBe('J')

    for (const name of ['Frank', 'Teta', 'Mutoni']) {
      expect(screen.getByText(name)).toBeTruthy()
    }

    expect(screen.getByText('Researcher')).toBeTruthy()
    expect(screen.getByText('Reading seller pages')).toBeTruthy()
    expect(screen.getByText('2h')).toBeTruthy()
  })

  it("shows only a Workspace's Members when its tile is chosen, and everyone again in Home", () => {
    render(<JoySidebar />)

    const home = screen.getByRole('button', { name: 'Home, your whole Company' })
    const tile = screen.getByRole('button', { name: 'MenyaAI' })

    expect(home.getAttribute('aria-current')).toBe('true')
    fireEvent.click(tile)

    expect(tile.getAttribute('aria-current')).toBe('true')
    expect(home.getAttribute('aria-current')).toBeNull()
    expect(screen.getByRole('heading', { name: 'MenyaAI' })).toBeTruthy()
    expect(screen.getByText('Frank')).toBeTruthy()
    expect(screen.getByText('Teta')).toBeTruthy()
    expect(screen.queryByText('Mutoni')).toBeNull()
    // Approvals are the Company's: the row belongs to Home.
    expect(screen.queryByRole('button', { name: /^Inbox/ })).toBeNull()
    // Choosing a Workspace changes the list, not the page that is open.
    expect(hermes.goTo).not.toHaveBeenCalled()

    fireEvent.click(home)

    expect(screen.getByText('Mutoni')).toBeTruthy()
    expect(hermes.goTo).toHaveBeenCalledWith('/home')
  })

  it('falls back to Home when the chosen Workspace is gone', () => {
    setPlace(99)
    render(<JoySidebar />)

    expect(screen.getByRole('button', { name: 'Home, your whole Company' }).getAttribute('aria-current')).toBe('true')
    expect(screen.getByText('Mutoni')).toBeTruthy()
  })

  it('marks a Workspace where something needs the Owner, and one where an Agent is at work', () => {
    render(<JoySidebar />)

    expect(screen.getByRole('img', { name: 'MenyaAI: something needs you' })).toBeTruthy()
    expect(screen.getByRole('img', { name: 'MenyaAI: an Agent is at work' })).toBeTruthy()
    expect(screen.queryByRole('img', { name: /^JoyLender/ })).toBeNull()
  })

  // Brief 140: an Approval waited in "Zz check", and a "!" also showed on another Workspace its Agent is in.
  it('marks only the Workspace whose Session the waiting request is in, when its Agent is in two', () => {
    hermes.useAgents.mockReturnValue({ agents: [agent({ id: 'shema', name: 'Shema' })], reach: 'ready' })
    brain.useWorkspaces.mockReturnValue([
      { id: 1, name: 'Bakery', memberIds: ['shema'], readerIds: [], memoryCount: 0, folder: 'D:\\bakery', tint: null },
      { id: 2, name: 'Zz check', memberIds: ['shema'], readerIds: [], memoryCount: 0, folder: 'D:\\zz-check', tint: null }
    ])
    hermes.useConversationRows.mockReturnValue([
      { id: 's-bakery', title: 'Bread', profile: 'shema', cwd: 'D:\\bakery' },
      { id: 's-zz', title: 'Notes', profile: 'shema', cwd: 'D:\\zz-check' }
    ])
    books.useApprovals.mockReturnValue({
      waiting: [{ callId: 't1', id: '42', agentId: 'shema', sessionId: 's-zz' }],
      decided: [],
      known: true,
      unreachable: false,
      refresh: () => {}
    })
    render(<JoySidebar />)

    expect(screen.getByRole('img', { name: 'Zz check: something needs you' })).toBeTruthy()
    expect(screen.queryByRole('img', { name: 'Bakery: something needs you' })).toBeNull()
  })

  it("marks every Workspace of the asking Agent when the request's Session cannot be placed", () => {
    hermes.useAgents.mockReturnValue({ agents: [agent({ id: 'shema', name: 'Shema' })], reach: 'ready' })
    brain.useWorkspaces.mockReturnValue([
      { id: 1, name: 'Bakery', memberIds: ['shema'], readerIds: [], memoryCount: 0, folder: 'D:\\bakery', tint: null },
      { id: 2, name: 'Zz check', memberIds: ['shema'], readerIds: [], memoryCount: 0, folder: 'D:\\zz-check', tint: null }
    ])
    books.useApprovals.mockReturnValue({
      waiting: [{ callId: 't1', id: '42', agentId: 'shema', sessionId: 'not-listed' }],
      decided: [],
      known: true,
      unreachable: false,
      refresh: () => {}
    })
    render(<JoySidebar />)

    expect(screen.getByRole('img', { name: 'Zz check: something needs you' })).toBeTruthy()
    expect(screen.getByRole('img', { name: 'Bakery: something needs you' })).toBeTruthy()
  })

  it("heads the list with the Company's name, and shows the Owner at the foot", () => {
    staffNames.useCompany.mockReturnValue({ name: 'Moses & Co.', owner: 'Moses', ownerEmail: '' })
    render(<JoySidebar />)

    expect(screen.getByRole('heading', { name: 'Moses & Co.' })).toBeTruthy()
    expect(screen.getByText('Moses')).toBeTruthy()
  })

  it("heads the list with the app's name while the Company has none", () => {
    staffNames.useCompany.mockReturnValue({ name: '', owner: '', ownerEmail: '' })
    render(<JoySidebar />)

    expect(screen.getByRole('heading', { name: 'Joyfillia' })).toBeTruthy()
    expect(screen.getByText('You')).toBeTruthy()
  })

  it('shows what the Company spent today against its Budget, and nothing before it is known', () => {
    const view = render(<JoySidebar />)

    expect(screen.queryByText('Spent today')).toBeNull()

    books.useSpend.mockReturnValue({
      spend: { company: 1.84, unpricedCalls: 0, onPlanCalls: 0, budgets: { companyPerDay: 5 } },
      unreachable: false,
      refresh: () => {}
    })
    view.rerender(<JoySidebar />)

    expect(screen.getByText('Spent today')).toBeTruthy()
    expect(screen.getByText('$1.84')).toBeTruthy()
    expect(screen.getByText(/of \$5\.00/)).toBeTruthy()
  })

  it('draws the bar over the work, and tells it the page, the open conversation and how much waits', () => {
    render(<JoySidebar />)

    expect(screen.getByTestId('bar').textContent).toBe('/home none 0')

    cleanup()
    hermes.useCurrentPath.mockReturnValue('/c-frank')
    hermes.useOpenConversationId.mockReturnValue('c-frank')
    books.useApprovals.mockReturnValue({
      waiting: [{ callId: 'a' }, { callId: 'b' }],
      decided: [],
      known: true,
      unreachable: false,
      refresh: () => {}
    })
    render(<JoySidebar />)

    expect(screen.getByTestId('bar').textContent).toBe('/c-frank c-frank 2')
  })

  // Brief 140: a window 1300 wide is narrow, and there the round picture led to Settings: no way to Your
  // account on any screen. D1 opens Your account from the Owner's round picture (JF-09 draws the narrow foot).
  it('keeps only the rail in a narrow window, with the Owner as a round picture that opens Your account', () => {
    size.useNarrow.mockReturnValue(true)
    staffNames.useCompany.mockReturnValue({ name: 'Moses & Co.', owner: 'Moses', ownerEmail: '' })
    render(<JoySidebar />)

    expect(screen.getByRole('button', { name: 'Home, your whole Company' })).toBeTruthy()
    expect(screen.getByRole('button', { name: 'MenyaAI' })).toBeTruthy()
    expect(screen.queryByText('Frank')).toBeNull()
    expect(screen.queryByRole('button', { name: 'Brain' })).toBeNull()

    const owner = screen.getByRole('button', { name: 'Your account' })

    expect(owner.textContent).toBe('M')
    fireEvent.click(owner)
    expect(hermes.goTo).toHaveBeenCalledWith('/account')
  })

  it('lays the list over the work from the bar in a narrow window, and takes it away again', () => {
    size.useNarrow.mockReturnValue(true)
    render(<JoySidebar />)

    fireEvent.click(screen.getByRole('button', { name: 'bar: list' }))
    expect(screen.getByText('Frank')).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Brain' })).toBeTruthy()

    fireEvent.click(screen.getByRole('button', { name: 'Close the list' }))
    expect(screen.queryByText('Frank')).toBeNull()
  })

  it('brings the list out in a narrow window when a Workspace is chosen, on the rail or from Home', () => {
    size.useNarrow.mockReturnValue(true)
    render(<JoySidebar />)

    fireEvent.click(screen.getByRole('button', { name: 'MenyaAI' }))
    expect(screen.getByRole('button', { name: 'Brain' })).toBeTruthy()

    fireEvent.click(screen.getByRole('button', { name: 'Close the list' }))
    expect(screen.queryByRole('button', { name: 'Brain' })).toBeNull()

    // Home's row for the Workspace that is already the place.
    act(() => showPlace(1))
    expect(screen.getByRole('button', { name: 'Brain' })).toBeTruthy()
  })

  it('offers no list button in the bar while the window is wide', () => {
    render(<JoySidebar />)

    expect(screen.queryByRole('button', { name: 'bar: list' })).toBeNull()
    expect(screen.getByText('Frank')).toBeTruthy()
  })

  // Brief 275, part B, slice 4: "New Session" in a Workspace's Session started in the home folder opens this dialog.
  it('opens the New Workspace dialog when asked from elsewhere, and only then', () => {
    render(<JoySidebar />)

    expect(screen.queryByTestId('workspace-dialog')).toBeNull()
    act(() => askNewWorkspace())
    expect(screen.getByTestId('workspace-dialog').textContent).toContain('new workspace')
  })

  it('makes a new Workspace from the rail, shows it at once and goes to it', () => {
    render(<JoySidebar />)

    expect(screen.queryByTestId('workspace-dialog')).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'New Workspace' }))
    expect(screen.getByTestId('workspace-dialog').textContent).toContain('new workspace')

    fireEvent.click(screen.getByRole('button', { name: 'dialog: save' }))

    expect(screen.queryByTestId('workspace-dialog')).toBeNull()
    expect(screen.getByRole('button', { name: 'Kigali Cakes' }).getAttribute('aria-current')).toBe('true')
    expect(screen.getByRole('heading', { name: 'Kigali Cakes' })).toBeTruthy()
  })

  it('asks a Workspace from before folders for its folder when it is opened, and says so in its list', () => {
    brain.useWorkspaces.mockReturnValue([{ ...REGISTER[0], folder: null }, REGISTER[1]])
    render(<JoySidebar />)

    fireEvent.click(screen.getByRole('button', { name: 'MenyaAI' }))
    expect(screen.getByTestId('workspace-dialog').textContent).toContain('folder for MenyaAI')
    expect(screen.getByText('This Workspace has no folder yet. Its Agents need one to work in.')).toBeTruthy()

    fireEvent.click(screen.getByRole('button', { name: 'dialog: save' }))

    expect(screen.queryByText('This Workspace has no folder yet. Its Agents need one to work in.')).toBeNull()
  })

  it('asks nothing of a Workspace that has its folder', () => {
    render(<JoySidebar />)

    fireEvent.click(screen.getByRole('button', { name: 'MenyaAI' }))

    expect(screen.queryByTestId('workspace-dialog')).toBeNull()
    expect(screen.queryByRole('button', { name: 'Choose its folder' })).toBeNull()
  })

  it("paints a tile in the colour the Owner picked for it", () => {
    brain.useWorkspaces.mockReturnValue([{ ...REGISTER[0], tint: 'kagabo' }])
    render(<JoySidebar />)

    expect(screen.getByRole('button', { name: 'MenyaAI' }).innerHTML).toContain('bg-agent-kagabo')
  })

  it("shows a Workspace's Sessions in its list, and none in Home", () => {
    render(<JoySidebar />)

    expect(screen.queryByTestId('sessions')).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'MenyaAI' }))

    expect(screen.getByTestId('sessions').textContent).toBe('sessions of MenyaAI')
  })

  it('tells the bar which Session is on screen, by its name and its Agent', () => {
    hermes.useCurrentPath.mockReturnValue('/s-1')
    hermes.useOpenConversationId.mockReturnValue('s-1')
    hermes.useConversationRows.mockReturnValue([{ id: 's-1', title: 'Landing page', profile: 'frank', cwd: 'D:\\menya' }])
    render(<JoySidebar />)

    expect(screen.getByTestId('bar-session').textContent).toBe('Landing page | frank | With Frank')
  })

  // Brief 275, part B, slice 3 (JF-32): a conversation started in the home folder can only be read. The bar says so
  // beside its name, and the composer is told which conversation gets the box in place of its message box.
  it('marks a Session started in the home folder as one to read: the bar says so, and the composer is told', () => {
    brain.useHomeFolder.mockReturnValue('C:\\Users\\WD')
    hermes.useCurrentPath.mockReturnValue('/s-1')
    hermes.useOpenConversationId.mockReturnValue('s-1')
    hermes.useConversationRows.mockReturnValue([{ id: 's-1', title: 'Landing page', profile: 'frank', cwd: 'C:\\Users\\WD\\' }])
    render(<JoySidebar />)

    expect(screen.getByTestId('bar-session').textContent).toBe('Landing page | frank | Started in your home folder · read only')
    expect($readOnlyConversation.get()).toBe('s-1')
    // In the list, so the engine's record is not read (onScreen.ts).
    expect(hermes.useStoredConversation).toHaveBeenLastCalledWith('s-1', null, false)
  })

  it("marks an Agent's own chat started in the home folder beside the Agent's name", () => {
    brain.useHomeFolder.mockReturnValue('C:\\Users\\WD')
    hermes.useCurrentPath.mockReturnValue('/c-frank')
    hermes.useOpenConversationId.mockReturnValue('c-frank')
    hermes.useConversationRows.mockReturnValue([{ id: 'c-frank', title: 'Bot Chat', profile: 'frank', cwd: 'c:/users/wd' }])
    hermes.useAgents.mockReturnValue({ agents: [agent({ id: 'frank', name: 'Frank', chatSessionId: 'c-frank' })], reach: 'ready' })
    render(<JoySidebar />)

    expect(screen.queryByTestId('bar-session')).toBeNull()
    expect(screen.getByTestId('bar-note').textContent).toBe('Started in your home folder · read only')
    expect($readOnlyConversation.get()).toBe('c-frank')
  })

  // Part B by hand (the orchestrator, 5 December 2026): an Agent's own chat is hidden, so it is never in the list of
  // Sessions. Its folder is the engine's own record of it, read by its stored id in the Agent's profile.
  it("marks an Agent's own chat started in the home folder as on the app, absent from the Sessions: by the engine's record", () => {
    brain.useHomeFolder.mockReturnValue('C:\\Users\\WD')
    hermes.useCurrentPath.mockReturnValue('/local-5a922a')
    hermes.useOpenConversationId.mockReturnValue('local-5a922a')
    hermes.useConversationRows.mockReturnValue([{ id: 's-1', title: 'Landing page', profile: 'frank', cwd: 'C:\\Users\\WD\\site' }])
    hermes.useAgents.mockReturnValue({ agents: [agent({ id: 'frank', name: 'Frank', chatSessionId: 'local-5a922a' })], reach: 'ready' })
    hermes.useStoredConversation.mockImplementation(((id: null | string) =>
      id === 'local-5a922a' ? { id, profile: 'frank', cwd: 'C:\\Users\\WD' } : null) as never)
    render(<JoySidebar />)

    expect(hermes.useStoredConversation).toHaveBeenCalledWith('local-5a922a', 'frank', true)
    expect(screen.getByTestId('bar-note').textContent).toBe('Started in your home folder · read only')
    expect($readOnlyConversation.get()).toBe('local-5a922a')
  })

  it("keeps the message box for an Agent's own chat in its own folder, and while its record is not read yet", () => {
    brain.useHomeFolder.mockReturnValue('C:\\Users\\WD')
    hermes.useCurrentPath.mockReturnValue('/local-5a922a')
    hermes.useOpenConversationId.mockReturnValue('local-5a922a')
    hermes.useAgents.mockReturnValue({ agents: [agent({ id: 'frank', name: 'Frank', chatSessionId: 'local-5a922a' })], reach: 'ready' })
    hermes.useStoredConversation.mockReturnValue({ id: 'local-5a922a', profile: 'frank', cwd: 'C:\\Users\\WD\\Joyfillia\\Agents\\frank' })
    const { unmount } = render(<JoySidebar />)
    expect($readOnlyConversation.get()).toBeNull()
    unmount()

    hermes.useStoredConversation.mockReturnValue(null)
    render(<JoySidebar />)
    expect([screen.queryByTestId('bar-note')?.textContent ?? '', $readOnlyConversation.get()]).toEqual(['', null])
  })

  it('keeps the message box for a conversation in any other folder, while the home folder is not known, and on a page', () => {
    hermes.useCurrentPath.mockReturnValue('/s-1')
    hermes.useOpenConversationId.mockReturnValue('s-1')
    hermes.useConversationRows.mockReturnValue([{ id: 's-1', title: 'Landing page', profile: 'frank', cwd: 'C:\\Users\\WD' }])
    const { unmount } = render(<JoySidebar />)
    expect([screen.getByTestId('bar-session').textContent, $readOnlyConversation.get()]).toEqual(['Landing page | frank | With Frank', null])
    unmount()

    brain.useHomeFolder.mockReturnValue('C:\\Users\\WD')
    hermes.useConversationRows.mockReturnValue([{ id: 's-1', title: 'Landing page', profile: 'frank', cwd: 'C:\\Users\\WD\\site' }])
    const second = render(<JoySidebar />)
    expect([screen.getByTestId('bar-session').textContent, $readOnlyConversation.get()]).toEqual(['Landing page | frank | With Frank', null])
    second.unmount()

    hermes.useConversationRows.mockReturnValue([{ id: 's-1', title: 'Landing page', profile: 'frank', cwd: 'C:\\Users\\WD' }])
    const third = render(<JoySidebar />)
    expect($readOnlyConversation.get()).toBe('s-1')
    act(() => hermes.useCurrentPath.mockReturnValue('/home'))
    third.rerender(<JoySidebar />)
    expect([screen.queryByTestId('bar-note'), $readOnlyConversation.get()]).toEqual([null, null])
  })

  it("leaves an Agent's standing conversation to be named by the Agent", () => {
    hermes.useCurrentPath.mockReturnValue('/c-frank')
    hermes.useOpenConversationId.mockReturnValue('c-frank')
    hermes.useConversationRows.mockReturnValue([{ id: 'c-frank', title: 'Chat', profile: 'frank' }])
    hermes.useAgents.mockReturnValue({ agents: [agent({ id: 'frank', name: 'Frank', chatSessionId: 'c-frank' })], reach: 'ready' })
    render(<JoySidebar />)

    expect(screen.queryByTestId('bar-session')).toBeNull()
  })

  it('tells the bar of a Session that was just started, and where its Agent is ready', () => {
    hermes.useCurrentPath.mockReturnValue('/')
    setDraftSession({ agentId: 'frank', folder: 'D:\\menya\\site' })
    render(<JoySidebar />)

    expect(screen.getByTestId('bar-session').textContent).toBe('New Session | frank | Frank is ready in the MenyaAI folder')
  })

  // Brief 372 (JF-16): a guided one goes by its own title in the bar.
  it('tells the bar a guided Session’s own title before its first message', async () => {
    await startGuided(
      { id: 'plan', kind: 'guided', name: 'Plan a launch week', line: '', adds: [], skills: [], prompts: [], steps: ['One.'], instruction: 'Guide me.' },
      'frank',
      'D:\\menya\\site'
    )
    hermes.useCurrentPath.mockReturnValue('/')
    setDraftSession({ agentId: 'frank', folder: 'D:\\menya\\site' })
    render(<JoySidebar />)

    expect(screen.getByTestId('bar-session').textContent).toBe('Plan a launch week | frank | Frank is ready in the MenyaAI folder')
    act(() => forgetGuided())
  })

  it('forgets a Session that was just started once another page is open', () => {
    setDraftSession({ agentId: 'frank', folder: 'D:\\menya' })
    hermes.useCurrentPath.mockReturnValue('/brain')
    const view = render(<JoySidebar />)

    hermes.useCurrentPath.mockReturnValue('/')
    view.rerender(<JoySidebar />)

    expect(screen.queryByTestId('bar-session')).toBeNull()
  })

  it('puts the name of the Agent a message goes to in the empty message box', () => {
    const words = () => window.document.documentElement.style.getPropertyValue('--joy-box-words')

    hermes.useCurrentPath.mockReturnValue('/c-teta')
    hermes.useOpenConversationId.mockReturnValue('c-teta')
    hermes.useAgents.mockReturnValue({
      agents: [agent({ id: 'teta', name: 'Teta', chatSessionId: 'c-teta' }), agent({ id: 'frank', name: 'Frank', state: 'working' })],
      reach: 'ready'
    })
    const view = render(<JoySidebar />)

    expect(words()).toBe('"Tell Teta what you need…"')

    // A Session whose Agent is at work somewhere else: this Session is free, so the message goes at once.
    hermes.useCurrentPath.mockReturnValue('/s-1')
    hermes.useOpenConversationId.mockReturnValue('s-1')
    hermes.useConversationRows.mockReturnValue([{ id: 's-1', title: 'Landing page', profile: 'frank' }])
    view.rerender(<JoySidebar />)

    expect(words()).toBe('"Tell Frank what you need…"')

    // The Session itself is at work: the message waits its turn.
    hermes.useLiveStatuses.mockReturnValue({ 's-1': 'working' })
    view.rerender(<JoySidebar />)

    expect(words()).toBe('"Message Frank. It waits its turn…"')
    hermes.useLiveStatuses.mockReturnValue({})

    // On a page of JoyBot's own there is no box to name.
    hermes.useCurrentPath.mockReturnValue('/brain')
    view.rerender(<JoySidebar />)

    expect(words()).toBe('')
  })

  it('puts each conversation that comes on screen on waiting its turn, once', () => {
    const view = render(<JoySidebar />)

    expect(hermes.waitYourTurn).not.toHaveBeenCalled()

    hermes.useRunningConversationId.mockReturnValue('run-1')
    view.rerender(<JoySidebar />)
    view.rerender(<JoySidebar />)

    expect(hermes.waitYourTurn).toHaveBeenCalledTimes(1)
    expect(hermes.waitYourTurn).toHaveBeenCalledWith('run-1')

    hermes.useRunningConversationId.mockReturnValue('run-2')
    view.rerender(<JoySidebar />)

    expect(hermes.waitYourTurn).toHaveBeenLastCalledWith('run-2')
  })

  describe('the tools beside a conversation', () => {
    const inFranksConversation = () => {
      hermes.useCurrentPath.mockReturnValue('/c-frank')
      hermes.useOpenConversationId.mockReturnValue('c-frank')
      hermes.useAgents.mockReturnValue({ agents: [agent({ id: 'frank', name: 'Frank', chatSessionId: 'c-frank' })], reach: 'ready' })
    }

    /** A Session of MenyaAI with Frank is the page. */
    const inASession = () => {
      hermes.useCurrentPath.mockReturnValue('/s-1')
      hermes.useOpenConversationId.mockReturnValue('s-1')
      hermes.useConversationRows.mockReturnValue([{ id: 's-1', title: 'Landing page', profile: 'frank', cwd: 'D:\\menya\\site' }])
    }

    const root = () => window.document.documentElement

    it("are offered while a conversation is the page, and not on JoyBot's own pages", () => {
      const view = render(<JoySidebar />)

      expect(screen.queryByTestId('bar-tools')).toBeNull()

      inFranksConversation()
      view.rerender(<JoySidebar />)

      expect(screen.getByTestId('bar-tools').textContent).toContain('null 0 false')
      expect(screen.queryByTestId('panel')).toBeNull()
    })

    it('offer the files of the Workspace a Session works in', () => {
      inASession()
      render(<JoySidebar />)

      expect(screen.getByTestId('bar-tools').textContent).toContain('null 0 true')
      fireEvent.click(screen.getByRole('button', { name: 'bar: files' }))
      expect(screen.getByTestId('panel').textContent).toContain('files | Frank | MenyaAI | desktop | beside')
    })

    it('show one tool at a time in the panel, and fold it away when that tool is pressed again', () => {
      inFranksConversation()
      render(<JoySidebar />)

      fireEvent.click(screen.getByRole('button', { name: 'bar: terminal' }))
      expect(screen.getByTestId('panel').textContent).toContain('terminal | Frank | no Workspace')
      expect(screen.getByTestId('bar-tools').textContent).toContain('terminal 0')
      expect(root().style.getPropertyValue('--joy-right')).not.toBe('')

      fireEvent.click(screen.getByRole('button', { name: 'bar: terminal' }))
      expect(screen.queryByTestId('panel')).toBeNull()
      expect(root().style.getPropertyValue('--joy-right')).toBe('')
    })

    it('fold away from the panel itself', () => {
      inFranksConversation()
      render(<JoySidebar />)
      fireEvent.click(screen.getByRole('button', { name: 'bar: terminal' }))
      fireEvent.click(screen.getByRole('button', { name: 'panel: close' }))

      expect(screen.queryByTestId('panel')).toBeNull()
    })

    it('show no files for a conversation that is in no Workspace', () => {
      inFranksConversation()
      render(<JoySidebar />)
      fireEvent.click(screen.getByRole('button', { name: 'bar: files' }))

      expect(screen.queryByTestId('panel')).toBeNull()
    })

    it('open the preview by themselves when the Agent first makes a page, and not again for the same page', () => {
      inFranksConversation()
      const view = render(<JoySidebar />)

      expect(screen.queryByTestId('panel')).toBeNull()

      hermes.useToolPanel.mockReturnValue({ open: false, previews: 1 })
      view.rerender(<JoySidebar />)
      expect(screen.getByTestId('panel').textContent).toContain('preview | Frank')

      fireEvent.click(screen.getByRole('button', { name: 'panel: close' }))
      view.rerender(<JoySidebar />)
      expect(screen.queryByTestId('panel')).toBeNull()
    })

    describe('a page the Agent writes', () => {
      const wrote = (...changed: string[]) => hermes.useAgentWork.mockReturnValue({ changed, commands: [] })
      const PAGE = 'D:\\menya\\site\\index.html'
      let now = 1_000_000

      beforeEach(() => {
        now = 1_000_000
        vi.spyOn(Date, 'now').mockImplementation(() => now)
      })

      afterEach(() => vi.restoreAllMocks())

      it('is opened to preview by itself while its conversation is on screen', () => {
        inASession()
        const view = render(<JoySidebar />)

        now += 30_000
        wrote(PAGE)
        view.rerender(<JoySidebar />)

        expect(hermes.openAsPage).toHaveBeenCalledTimes(1)
        expect(hermes.openAsPage).toHaveBeenCalledWith(PAGE, 'D:\\menya')

        // The same page is not opened again each time the conversation is drawn.
        view.rerender(<JoySidebar />)
        expect(hermes.openAsPage).toHaveBeenCalledTimes(1)
      })

      it('opens the front page when several were written, and no file that is not a page', () => {
        inASession()
        const view = render(<JoySidebar />)

        now += 30_000
        wrote('D:\\menya\\site\\style.css', PAGE, 'D:\\menya\\site\\about.html')
        view.rerender(<JoySidebar />)

        expect(hermes.openAsPage).toHaveBeenCalledTimes(1)
        expect(hermes.openAsPage).toHaveBeenCalledWith(PAGE, 'D:\\menya')

        wrote('D:\\menya\\site\\style.css', PAGE, 'D:\\menya\\site\\about.html', 'D:\\menya\\notes.md')
        view.rerender(<JoySidebar />)
        expect(hermes.openAsPage).toHaveBeenCalledTimes(1)
      })

      it('is not opened again for a conversation that held it when it came on screen', () => {
        wrote(PAGE)
        inASession()
        const view = render(<JoySidebar />)

        // Its messages arrive a moment after it is on screen: still what it held, not something new.
        now += 1_000
        wrote(PAGE, 'D:\\menya\\site\\about.html')
        view.rerender(<JoySidebar />)

        expect(hermes.openAsPage).not.toHaveBeenCalled()
      })
    })

    it('fold the preview away in a conversation that has no page to show', () => {
      inFranksConversation()
      hermes.useToolPanel.mockReturnValue({ open: false, previews: 1 })
      const view = render(<JoySidebar />)

      expect(screen.getByTestId('panel').textContent).toContain('preview | Frank')

      // Another conversation comes on screen, and it has made no page.
      hermes.useToolPanel.mockReturnValue({ open: false, previews: 0 })
      view.rerender(<JoySidebar />)

      expect(screen.queryByTestId('panel')).toBeNull()
    })

    it('are folded away for a Session that was just started: it begins with the conversation alone', () => {
      inFranksConversation()
      const view = render(<JoySidebar />)

      fireEvent.click(screen.getByRole('button', { name: 'bar: terminal' }))
      expect(screen.getByTestId('panel')).toBeTruthy()

      hermes.useCurrentPath.mockReturnValue('/')
      hermes.useOpenConversationId.mockReturnValue(null)
      setDraftSession({ agentId: 'frank', folder: 'D:\\menya' })
      view.rerender(<JoySidebar />)

      expect(screen.queryByTestId('panel')).toBeNull()
    })

    it("keep the side the engine's app has for its own tools folded", () => {
      hermes.useToolPanel.mockReturnValue({ open: true, previews: 0 })
      render(<JoySidebar />)

      expect(hermes.showToolPanel).toHaveBeenCalledWith(false)
    })

    it('fill the place of the work and come back, hiding the conversation meanwhile', () => {
      inFranksConversation()
      render(<JoySidebar />)
      fireEvent.click(screen.getByRole('button', { name: 'bar: terminal' }))
      fireEvent.click(screen.getByRole('button', { name: 'panel: fill' }))

      expect(screen.getByTestId('panel').textContent).toContain('filled')
      expect(root().hasAttribute('data-joy-filled')).toBe(true)

      fireEvent.click(screen.getByRole('button', { name: 'panel: fill' }))
      expect(root().hasAttribute('data-joy-filled')).toBe(false)
    })

    it('set how wide the preview shows the page', () => {
      const width = () => root().style.getPropertyValue('--joy-preview-width')

      inFranksConversation()
      render(<JoySidebar />)
      fireEvent.click(screen.getByRole('button', { name: 'bar: terminal' }))
      expect(width()).toBe('')

      fireEvent.click(screen.getByRole('button', { name: 'panel: phone' }))
      expect(width()).toBe('390px')
      expect(screen.getByTestId('panel').textContent).toContain('phone')
    })
  })

  describe('quick actions', () => {
    it('offers a file by its name with the hidden signs written out', () => {
      hermes.useCurrentPath.mockReturnValue('/s-1')
      hermes.useOpenConversationId.mockReturnValue('s-1')
      hermes.useConversationRows.mockReturnValue([{ id: 's-1', title: 'Landing page', profile: 'frank', cwd: 'D:\\menya' }])
      hermes.useWorkspaceFiles.mockReturnValue([{ path: 'invoice\u202egpj.txt', size: 1, changedAt: '2027-01-02T00:00:00Z' }])
      render(<JoySidebar />)
      fireEvent.keyDown(window, { key: 'k', ctrlKey: true })
      fireEvent.change(screen.getByRole('textbox', { name: 'What do you want to do?' }), { target: { value: 'invoice' } })

      expect(screen.getByRole('option', { name: /invoice\[U\+202E\]gpj\.txt/ })).toBeTruthy()
    })

    it("is told the Agent of the Session on screen, for the saved prompts", () => {
      hermes.useCurrentPath.mockReturnValue('/s-1')
      hermes.useOpenConversationId.mockReturnValue('s-1')
      hermes.useConversationRows.mockReturnValue([{ id: 's-1', title: 'Landing page', profile: 'shema', cwd: 'D:\\menya' }])
      render(<JoySidebar />)
      fireEvent.keyDown(window, { key: 'k', ctrlKey: true })

      expect(savedPrompts.usePromptActions).toHaveBeenLastCalledWith('shema')
    })

    const rowNames = () => screen.getAllByRole('option').map(row => row.textContent)

    it('open from the bar and with Ctrl K, and close with the same keys', () => {
      render(<JoySidebar />)

      expect(screen.queryByRole('dialog', { name: 'Quick actions' })).toBeNull()
      fireEvent.click(screen.getByRole('button', { name: 'bar: search' }))
      expect(screen.getByRole('dialog', { name: 'Quick actions' })).toBeTruthy()

      fireEvent.keyDown(window, { key: 'k', ctrlKey: true })
      expect(screen.queryByRole('dialog', { name: 'Quick actions' })).toBeNull()

      fireEvent.keyDown(window, { key: 'K', ctrlKey: true })
      expect(screen.getByRole('dialog', { name: 'Quick actions' })).toBeTruthy()
    })

    it('offer what can be done here and every place to go', () => {
      hermes.useConversationRows.mockReturnValue([{ id: 's-1', title: 'Landing page', profile: 'frank', cwd: 'D:\\menya\\site' }])
      render(<JoySidebar />)
      fireEvent.click(screen.getByRole('button', { name: 'bar: search' }))

      const rows = rowNames()

      expect(rows).toContain('New Sessionwith Frank, in MenyaAI')
      expect(rows).toContain('New Workspacea folder on this computer')
      expect(rows).toContain('Hire an Agentfor the JoyBot staff')
      expect(rows).toContain('Landing pageSession · Frank')
      expect(rows).toContain('FrankAgent · Researcher')
      expect(rows).toContain('Homenothing needs you')
      // No terminal to open on a page that is no conversation.
      expect(rows.some(row => row?.startsWith('Open the terminal'))).toBe(false)
    })

    it('start a Session in the Workspace the list shows, with one of its Members', () => {
      render(<JoySidebar />)
      fireEvent.click(screen.getByRole('button', { name: 'JoyLender' }))
      fireEvent.click(screen.getByRole('button', { name: 'bar: search' }))
      fireEvent.click(screen.getByRole('option', { name: /New Session/ }))

      expect(hermes.startSession).toHaveBeenCalledWith('mutoni', 'D:\\lender')
      expect(screen.queryByRole('dialog', { name: 'Quick actions' })).toBeNull()
    })

    it('go to a Session, and show its Workspace in the list', () => {
      hermes.useConversationRows.mockReturnValue([{ id: 's-1', title: 'Landing page', profile: 'frank', cwd: 'D:\\menya' }])
      render(<JoySidebar />)
      fireEvent.click(screen.getByRole('button', { name: 'bar: search' }))
      fireEvent.click(screen.getByRole('option', { name: /Landing page/ }))

      expect(hermes.openSession).toHaveBeenCalledWith('s-1', 'frank')
      expect(screen.getByRole('button', { name: 'MenyaAI' }).getAttribute('aria-current')).toBe('true')
    })

    // Stage 5, phase 9 (brief 159): the Vault, reached like AI accounts.
    it('go to the Vault', () => {
      render(<JoySidebar />)
      fireEvent.click(screen.getByRole('button', { name: 'bar: search' }))

      expect(rowNames()).toContain('The VaultKeys, passwords and saved logins')
      fireEvent.click(screen.getByRole('option', { name: /The Vault/ }))

      expect(hermes.goTo).toHaveBeenCalledWith('/vault')
    })

    it('offer no new Session while no Workspace has a folder', () => {
      brain.useWorkspaces.mockReturnValue([{ ...REGISTER[0], folder: null }])
      render(<JoySidebar />)
      fireEvent.click(screen.getByRole('button', { name: 'bar: search' }))

      expect(rowNames().some(row => row?.startsWith('New Session'))).toBe(false)
    })

    describe('files', () => {
      const FILES = [
        { path: 'site/index.html', size: 10, changedAt: '2026-11-20T08:00:00Z' },
        { path: 'notes/prices.md', size: 10, changedAt: '2026-11-20T08:00:00Z' }
      ]

      const find = (typed: string) => {
        fireEvent.click(screen.getByRole('button', { name: 'bar: search' }))
        fireEvent.change(screen.getByRole('textbox', { name: 'What do you want to do?' }), { target: { value: typed } })
      }

      beforeEach(() => {
        hermes.useWorkspaceFiles.mockReturnValue(FILES)
        hermes.useConversationRows.mockReturnValue([{ id: 's-1', title: 'Landing page', profile: 'frank', cwd: 'D:\\menya' }])
      })

      it("are those of the Workspace the conversation on screen works in, and show in the Files tool", () => {
        hermes.useCurrentPath.mockReturnValue('/s-1')
        hermes.useOpenConversationId.mockReturnValue('s-1')
        render(<JoySidebar />)
        find('prices')
        fireEvent.click(screen.getByRole('option', { name: /notes\/prices\.md/ }))

        expect(screen.getByTestId('panel').textContent).toContain('files | Frank | MenyaAI | desktop | beside | notes/prices.md')
        expect(hermes.openSession).not.toHaveBeenCalled()
      })

      it("open the Workspace's first Session when none of its conversations is on screen, then show the file", () => {
        const view = render(<JoySidebar />)

        fireEvent.click(screen.getByRole('button', { name: 'MenyaAI' }))
        find('index')
        expect(screen.getByRole('option', { name: /site\/index\.html/ }).textContent).toContain('File · MenyaAI')
        fireEvent.click(screen.getByRole('option', { name: /site\/index\.html/ }))

        expect(hermes.openSession).toHaveBeenCalledWith('s-1', 'frank')
        expect(screen.queryByTestId('panel')).toBeNull()

        hermes.useCurrentPath.mockReturnValue('/s-1')
        hermes.useOpenConversationId.mockReturnValue('s-1')
        view.rerender(<JoySidebar />)
        expect(screen.getByTestId('panel').textContent).toContain('files | Frank | MenyaAI | desktop | beside | site/index.html')
      })

      it('are shown in the Files tool when a screen asks the door: beside the conversation on screen', () => {
        hermes.useCurrentPath.mockReturnValue('/s-1')
        hermes.useOpenConversationId.mockReturnValue('s-1')
        render(<JoySidebar />)

        let taken = false

        act(() => {
          taken = askForFile(1, 'brain/Prices.md')
        })

        expect(taken).toBe(true)
        expect(screen.getByTestId('panel').textContent).toContain('files | Frank | MenyaAI | desktop | beside | brain/Prices.md')
        expect(hermes.openSession).not.toHaveBeenCalled()
      })

      it("go through the Workspace's first Session when the door is asked from another screen", () => {
        const view = render(<JoySidebar />)

        let taken = false

        act(() => {
          taken = askForFile(1, 'brain/Prices.md')
        })

        expect(taken).toBe(true)
        expect(hermes.openSession).toHaveBeenCalledWith('s-1', 'frank')

        hermes.useCurrentPath.mockReturnValue('/s-1')
        hermes.useOpenConversationId.mockReturnValue('s-1')
        view.rerender(<JoySidebar />)
        expect(screen.getByTestId('panel').textContent).toContain('brain/Prices.md')
      })

      it('say no at the door, and start no Session, when the Workspace has none', () => {
        hermes.useConversationRows.mockReturnValue([])
        render(<JoySidebar />)

        let taken = true

        act(() => {
          taken = askForFile(1, 'brain/Prices.md')
        })

        expect(taken).toBe(false)
        expect(hermes.openSession).not.toHaveBeenCalled()
        expect(hermes.startSession).not.toHaveBeenCalled()
      })

      it('say no at the door for a Workspace with no folder', () => {
        brain.useWorkspaces.mockReturnValue([{ ...REGISTER[0], folder: null }, REGISTER[1]])
        render(<JoySidebar />)

        let taken = true

        act(() => {
          taken = askForFile(1, 'brain/Prices.md')
        })

        expect(taken).toBe(false)
      })

      it('are asked for only while quick actions are open', () => {
        render(<JoySidebar />)
        fireEvent.click(screen.getByRole('button', { name: 'MenyaAI' }))
        expect((hermes.useWorkspaceFiles.mock.lastCall as unknown[] | undefined)?.[1]).toBe(false)

        fireEvent.click(screen.getByRole('button', { name: 'bar: search' }))
        expect((hermes.useWorkspaceFiles.mock.lastCall as unknown[] | undefined)?.[1]).toBe(true)
      })

      it('are not offered for a Workspace that has no Session to show them beside', () => {
        hermes.useConversationRows.mockReturnValue([])
        render(<JoySidebar />)
        fireEvent.click(screen.getByRole('button', { name: 'MenyaAI' }))
        find('index')

        expect(screen.queryByRole('option', { name: /site\/index\.html/ })).toBeNull()
      })
    })

    it('open the terminal beside a conversation, hire, and go to a page', () => {
      hermes.useCurrentPath.mockReturnValue('/c-frank')
      hermes.useOpenConversationId.mockReturnValue('c-frank')
      hermes.useAgents.mockReturnValue({ agents: [agent({ id: 'frank', name: 'Frank', chatSessionId: 'c-frank' })], reach: 'ready' })
      render(<JoySidebar />)

      fireEvent.click(screen.getByRole('button', { name: 'bar: search' }))
      fireEvent.click(screen.getByRole('option', { name: /Open the terminal/ }))
      expect(screen.getByTestId('panel').textContent).toContain('terminal | Frank')

      fireEvent.click(screen.getByRole('button', { name: 'bar: search' }))
      fireEvent.click(screen.getByRole('option', { name: /Hire an Agent/ }))
      expect(hermes.openHireAgent).toHaveBeenCalled()

      fireEvent.click(screen.getByRole('button', { name: 'bar: search' }))
      fireEvent.click(screen.getByRole('option', { name: /^Brain/ }))
      expect(hermes.goTo).toHaveBeenLastCalledWith('/brain')
    })
  })

  it('folds the staff away and brings it back', () => {
    render(<JoySidebar />)

    fireEvent.click(screen.getByRole('button', { name: 'Hide JoyBot staff' }))
    expect(screen.queryByText('Frank')).toBeNull()

    fireEvent.click(screen.getByRole('button', { name: 'Show JoyBot staff' }))
    expect(screen.getByText('Frank')).toBeTruthy()
  })

  it('shows a Brain link that is marked when the Brain screen is open', () => {
    render(<JoySidebar />)

    const link = screen.getByRole('button', { name: 'Brain' })

    expect(link.getAttribute('aria-current')).toBeNull()
    fireEvent.click(link)
    expect(hermes.goTo).toHaveBeenCalledWith('/brain')

    cleanup()
    hermes.useCurrentPath.mockReturnValue('/brain')
    render(<JoySidebar />)

    expect(screen.getByRole('button', { name: 'Brain' }).getAttribute('aria-current')).toBe('page')
    expect(screen.getByRole('button', { name: 'Home' }).getAttribute('aria-current')).toBeNull()
  })

  it('never calls an Agent a bot or a profile', () => {
    const { container } = render(<JoySidebar />)

    expect(container.textContent ?? '').not.toMatch(/\bbots?\b|\bprofiles?\b/i)
  })

  it('marks an Agent that is waiting for the Owner', () => {
    render(<JoySidebar />)

    expect(screen.getAllByLabelText('Needs you')).toHaveLength(1)
  })

  it('says the Agents are starting while the engine connects', () => {
    hermes.useAgents.mockReturnValue({ agents: [], reach: 'connecting' })
    render(<JoySidebar />)

    expect(screen.getByText('Starting your Agents…')).toBeTruthy()
    expect(screen.queryByText('No Agents yet')).toBeNull()
  })

  it('keeps the last known Agents, dimmed, when the engine cannot be reached', () => {
    hermes.useAgents.mockReturnValue({ agents: STAFF, reach: 'lost' })
    render(<JoySidebar />)

    expect(screen.getByText("Can't reach your Agents. Trying again…")).toBeTruthy()
    expect(screen.getByText('Frank')).toBeTruthy()
    expect(screen.getByRole('navigation', { name: 'In Joyfillia' }).getAttribute('data-stale')).toBe('true')
  })

  it('dims the last known Agents while reconnecting too, so an old list never passes for a live one', () => {
    hermes.useAgents.mockReturnValue({ agents: STAFF, reach: 'connecting' })
    render(<JoySidebar />)

    expect(screen.getByRole('navigation', { name: 'In Joyfillia' }).getAttribute('data-stale')).toBe('true')
  })

  it('does not dim the list while the engine is reachable', () => {
    render(<JoySidebar />)

    expect(screen.getByRole('navigation', { name: 'In Joyfillia' }).getAttribute('data-stale')).toBe('false')
  })

  it('marks the Agent whose conversation is on screen', () => {
    hermes.useCurrentPath.mockReturnValue('/c-frank')
    hermes.useOpenConversationId.mockReturnValue('c-frank')
    hermes.useAgents.mockReturnValue({
      agents: [agent({ id: 'frank', name: 'Frank', chatSessionId: 'c-frank' }), agent({ id: 'teta', name: 'Teta', chatSessionId: 'c-teta' })],
      reach: 'ready'
    })
    render(<JoySidebar />)

    expect(screen.getByRole('button', { name: /^Frank/ }).getAttribute('aria-current')).toBe('true')
    expect(screen.getByRole('button', { name: /^Teta/ }).getAttribute('aria-current')).toBeNull()
  })

  it('marks no Agent while Home is on screen, even if a conversation still holds focus behind it', () => {
    hermes.useOpenConversationId.mockReturnValue('c-frank')
    hermes.useAgents.mockReturnValue({ agents: [agent({ id: 'frank', name: 'Frank', chatSessionId: 'c-frank' })], reach: 'ready' })
    render(<JoySidebar />)

    expect(screen.getByRole('button', { name: /^Frank/ }).getAttribute('aria-current')).toBeNull()
  })

  it('paints its own paper, so it stays readable whatever skin the rest of the app is in', () => {
    const { container } = render(<JoySidebar />)

    expect((container.firstElementChild as HTMLElement).className).toContain('canvas-paper')
  })

  it('offers to hire the first Agent when there are none', () => {
    hermes.useAgents.mockReturnValue({ agents: [], reach: 'ready' })
    render(<JoySidebar />)

    expect(screen.getByText('No Agents yet')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Hire your first Agent' }))
    expect(hermes.openHireAgent).toHaveBeenCalledTimes(1)
  })

  it("opens an Agent's conversation when its row is clicked", () => {
    render(<JoySidebar />)

    fireEvent.click(screen.getByRole('button', { name: /^Frank/ }))
    expect(hermes.openAgentChat).toHaveBeenCalledWith('frank')
  })

  it('says so on the row when a conversation will not open, and does not crash', async () => {
    hermes.openAgentChat.mockRejectedValue(new Error('engine said no'))
    render(<JoySidebar />)

    fireEvent.click(screen.getByRole('button', { name: /^Mutoni/ }))

    await waitFor(() => expect(screen.getByText("Couldn't open this conversation")).toBeTruthy())
    expect(screen.getByText('Frank')).toBeTruthy()
  })

  it('cuts a very long name short and keeps its width', () => {
    const long = 'A'.repeat(60)

    hermes.useAgents.mockReturnValue({ agents: [agent({ id: 'long', name: long })], reach: 'ready' })
    render(<JoySidebar />)

    expect(screen.getByText(long).className).toContain('truncate')
  })

  it('goes Home from the list', () => {
    render(<JoySidebar />)

    fireEvent.click(screen.getByRole('button', { name: 'Home' }))
    expect(hermes.goTo).toHaveBeenCalledWith('/home')
  })

  it('shows how many Approvals wait, and no number at zero', () => {
    const view = render(<JoySidebar />)
    const link = () => screen.getByRole('button', { name: /^Inbox/ })

    expect(link().textContent).toBe('Inbox')

    books.useApprovals.mockReturnValue({
      waiting: [{ callId: 't1' }, { callId: 't2' }],
      decided: [],
      known: true,
      unreachable: false,
      refresh: () => {}
    })
    view.rerender(<JoySidebar />)

    expect(link().textContent).toBe('Inbox2')
    expect(screen.getByLabelText('2 waiting for you')).toBeTruthy()
  })

  it('counts everything in Needs you once the Inbox is known, in the list and on the bar', () => {
    books.useApprovals.mockReturnValue({ waiting: [{ callId: 't1' }], decided: [], known: true, unreachable: false, refresh: () => {} })
    inbox.useInbox.mockReturnValue({ inbox: { needsYou: { count: 3, items: [] } }, unreachable: false, refresh: () => {} })
    render(<JoySidebar />)

    expect(screen.getByRole('button', { name: /^Inbox/, current: false }).textContent).toBe('Inbox3')
    expect(screen.getByLabelText('3 waiting for you')).toBeTruthy()
    // The bar is handed the same count (it has its own tests for how it shows it).
    expect(screen.getByTestId('bar').textContent).toBe('/home none 3')
  })

  it('opens Approvals and Settings, and marks the one that is open', () => {
    hermes.useCurrentPath.mockReturnValue('/approvals')
    const view = render(<JoySidebar />)

    expect(screen.getByRole('button', { name: /^Inbox/ }).getAttribute('aria-current')).toBe('page')
    expect(screen.getByRole('button', { name: 'Settings' }).getAttribute('aria-current')).toBeNull()

    fireEvent.click(screen.getByRole('button', { name: 'Settings' }))
    expect(hermes.goTo).toHaveBeenCalledWith('/joybot-settings')

    fireEvent.click(screen.getByRole('button', { name: /^Inbox/ }))
    expect(hermes.goTo).toHaveBeenCalledWith('/approvals')

    hermes.useCurrentPath.mockReturnValue('/joybot-settings')
    view.rerender(<JoySidebar />)

    expect(screen.getByRole('button', { name: 'Settings' }).getAttribute('aria-current')).toBe('page')
  })

  it('marks no Agent while Approvals or Settings is on screen', () => {
    hermes.useOpenConversationId.mockReturnValue('c-frank')
    hermes.useAgents.mockReturnValue({ agents: [agent({ id: 'frank', name: 'Frank', chatSessionId: 'c-frank' })], reach: 'ready' })
    hermes.useCurrentPath.mockReturnValue('/approvals')

    render(<JoySidebar />)

    expect(screen.getByText('Frank').closest('button')?.getAttribute('aria-current')).toBeNull()
  })

  it('reminds the Owner of waiting requests whichever page is open', () => {
    render(<JoySidebar />)

    expect(books.useApprovalReminders).toHaveBeenCalled()
  })

  it('marks an Agent that has a request waiting, whatever the engine says about its conversation', () => {
    hermes.useAgents.mockReturnValue({
      agents: [agent({ id: 'frank', name: 'Frank', status: 'Please post the word hello' }), agent({ id: 'mutoni', name: 'Mutoni' })],
      reach: 'ready'
    })
    books.useApprovals.mockReturnValue({
      waiting: [{ callId: 't1', agentId: 'frank' }] as never,
      decided: [],
      known: true,
      unreachable: false,
      refresh: () => {}
    })

    render(<JoySidebar />)

    const row = screen.getByText('Frank').closest('button') as HTMLElement

    expect(row.textContent).toContain('Waiting for your Approval')
    expect(row.querySelector('[aria-label="Needs you"]')).toBeTruthy()
    expect((screen.getByText('Mutoni').closest('button') as HTMLElement).querySelector('[aria-label="Needs you"]')).toBeNull()
  })
})

describe('customising an Agent from the sidebar', () => {
  it('offers it on every Agent, by the name the Owner knows', () => {
    render(<JoySidebar />)

    expect(screen.getByRole('button', { name: 'Customise Frank' })).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Customise Mutoni' })).toBeTruthy()
  })

  it('opens the dialog for that Agent without opening its conversation', () => {
    render(<JoySidebar />)

    fireEvent.click(screen.getByRole('button', { name: 'Customise Frank' }))

    expect(screen.getByRole('dialog', { name: 'Customise Frank' })).toBeTruthy()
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

  it("shows JoyBot's own dialog while an Agent is being hired, and closes it when asked", () => {
    hermes.useHiring.mockReturnValue(true)
    render(<JoySidebar />)

    fireEvent.click(screen.getByTestId('hire-dialog'))

    expect(hermes.closeHireAgent).toHaveBeenCalledTimes(1)
  })

  it('shows no dialog otherwise', () => {
    render(<JoySidebar />)

    expect(screen.queryByTestId('hire-dialog')).toBeNull()
  })

  it('shows a half-hired Agent as not finished, with one button to finish', async () => {
    hermes.useAgents.mockReturnValue({ agents: [...STAFF, HALF], reach: 'ready' })
    render(<JoySidebar />)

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
    render(<JoySidebar />)

    fireEvent.click(screen.getByRole('button', { name: 'Finish hiring Ganza' }))

    await waitFor(() => expect(screen.getByRole('button', { name: /^Ganza/ }).textContent).toContain("That didn't finish. Try again."))
    expect(screen.getByRole('button', { name: 'Finish hiring Ganza' })).toBeTruthy()
  })

  it('sends an Owner who has not been through the first run from Home to the welcome', () => {
    setup.useSetupDone.mockReturnValue(false)
    render(<JoySidebar />)

    expect(hermes.goTo).toHaveBeenCalledWith('/welcome')
  })

  it('sends nobody to the welcome before the engine has said whether the first run is done', () => {
    setup.useSetupDone.mockReturnValue(null)
    render(<JoySidebar />)

    expect(hermes.goTo).not.toHaveBeenCalled()
  })

  it('leaves an Owner who has a Company on Home', () => {
    render(<JoySidebar />)

    expect(hermes.goTo).not.toHaveBeenCalled()
  })

  it("lets a new Owner open the engine's key page and the other pages during the first run", () => {
    setup.useSetupDone.mockReturnValue(false)

    for (const path of ['/settings', '/brain', '/approvals', '/joybot-settings', '/welcome']) {
      hermes.useCurrentPath.mockReturnValue(path)
      render(<JoySidebar />)
      cleanup()
    }

    expect(hermes.goTo).not.toHaveBeenCalled()
  })

  it('marks no Agent as open while the welcome is the page', () => {
    hermes.useCurrentPath.mockReturnValue('/welcome')
    hermes.useOpenConversationId.mockReturnValue('c-frank')
    hermes.useAgents.mockReturnValue({ agents: [agent({ id: 'frank', name: 'Frank', chatSessionId: 'c-frank' })], reach: 'ready' })
    render(<JoySidebar />)

    expect(screen.getByRole('button', { name: /^Frank/ }).getAttribute('aria-current')).toBeNull()
  })

  it('offers no finishing for an Agent that is ready', () => {
    render(<JoySidebar />)

    expect(screen.queryByRole('button', { name: /^Finish hiring/ })).toBeNull()
  })

  it('does not mark an Agent as waiting for a card about what appeared in a folder history', () => {
    hermes.useAgents.mockReturnValue({
      agents: [agent({ id: 'frank', name: 'Frank', status: 'Working on the quote' })],
      reach: 'ready'
    })
    books.useApprovals.mockReturnValue({
      waiting: [{ callId: 't1', agentId: 'frank', hold: true }] as never,
      decided: [],
      known: true,
      unreachable: false,
      refresh: () => {}
    })

    render(<JoySidebar />)

    const row = screen.getByText('Frank').closest('button') as HTMLElement

    expect(row.textContent).not.toContain('Waiting for your Approval')
    expect(row.querySelector('[aria-label="Needs you"]')).toBeNull()
  })

  it('has the Library as a book in the foot of the list, marked while the Library is open', () => {
    const view = render(<JoySidebar />)

    expect(screen.getByRole('button', { name: 'Library' }).getAttribute('aria-current')).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Library' }))
    expect(hermes.goTo).toHaveBeenCalledWith('/library')

    hermes.useCurrentPath.mockReturnValue('/library')
    view.rerender(<JoySidebar />)

    expect(screen.getByRole('button', { name: 'Library' }).getAttribute('aria-current')).toBe('page')
  })

  // Stage 7, phase 9 (brief 098, send back 1): Your account.
  it("opens Your account from the Owner's round picture at the foot, and marks it while it is open", () => {
    staffNames.useCompany.mockReturnValue({ name: 'Moses & Co.', owner: 'Moses', ownerEmail: '' })
    const view = render(<JoySidebar />)

    const owner = screen.getByRole('button', { name: 'Your account' })

    expect(owner.textContent).toContain('M')
    expect(owner.textContent).toContain('Moses')
    expect(owner.getAttribute('aria-current')).toBeNull()
    fireEvent.click(owner)
    expect(hermes.goTo).toHaveBeenCalledWith('/account')

    hermes.useCurrentPath.mockReturnValue('/account')
    view.rerender(<JoySidebar />)
    expect(screen.getByRole('button', { name: 'Your account' }).getAttribute('aria-current')).toBe('page')
  })

  it('marks no Agent while Your account is on screen', () => {
    hermes.useOpenConversationId.mockReturnValue('c-frank')
    hermes.useAgents.mockReturnValue({ agents: [agent({ id: 'frank', name: 'Frank', chatSessionId: 'c-frank' })], reach: 'ready' })
    hermes.useCurrentPath.mockReturnValue('/account')

    render(<JoySidebar />)

    expect(screen.getByText('Frank').closest('button')?.getAttribute('aria-current')).toBeNull()
  })
})

// Brief 296, send-back 1. Where a new conversation starts is Joyfillia's own answer: is a Workspace with a folder the
// one the list shows? The engine's own "folder for a new chat" is empty inside every Workspace, so it must not decide.
describe('a new conversation (Ctrl+N and every other entry) follows the Workspace the list shows', () => {
  const entry = {
    open: vi.fn(async () => undefined),
    send: vi.fn(async () => undefined),
    startIn: vi.fn()
  }

  const engine = vi.fn()

  beforeEach(() => {
    bindChiefChat(entry)
  })

  afterEach(() => bindChiefChat(null))

  it('with Workspace "MenyaAI" shown, starts a new Session there with its first Member, and not the Chief of Staff\'s chat', () => {
    setPlace(1)
    render(<JoySidebar />)

    startNewConversation(engine)

    expect(entry.startIn).toHaveBeenCalledWith('D:\\menya', 'frank')
    expect(entry.open).not.toHaveBeenCalled()
    expect(engine).not.toHaveBeenCalled()
  })

  it('also when the pane shows an Agent\'s own chat while the list is on the Workspace', () => {
    setPlace(1)
    hermes.useCurrentPath.mockReturnValue('/local-8f6772')
    hermes.useOpenConversationId.mockReturnValue('c-teta')
    hermes.useAgents.mockReturnValue({ agents: [...STAFF.slice(0, 1), agent({ id: 'teta', name: 'Teta', chatSessionId: 'c-teta' })], reach: 'ready' })
    render(<JoySidebar />)

    startNewConversation(engine)

    expect(entry.startIn).toHaveBeenCalledWith('D:\\menya', 'frank')
    expect(entry.open).not.toHaveBeenCalled()
  })

  it('on Home opens the Chief of Staff\'s chat', () => {
    render(<JoySidebar />)

    startNewConversation(engine)

    expect(entry.open).toHaveBeenCalledTimes(1)
    expect(entry.startIn).not.toHaveBeenCalled()
  })

  it('follows the list when it goes back to Home, and when the Sidebar is gone', () => {
    setPlace(1)
    const view = render(<JoySidebar />)

    act(() => setPlace('home'))
    startNewConversation(engine)
    expect(entry.open).toHaveBeenCalledTimes(1)

    act(() => setPlace(1))
    startNewConversation(engine)
    expect(entry.startIn).toHaveBeenCalledTimes(1)

    view.unmount()
    startNewConversation(engine)
    expect(entry.open).toHaveBeenCalledTimes(2)
  })

  it('a Workspace with no folder is no place to start a Session: the Chief of Staff\'s chat opens', () => {
    brain.useWorkspaces.mockReturnValue([{ id: 1, name: 'Old', memberIds: ['frank'], readerIds: [], memoryCount: 0, folder: null, tint: null }])
    setPlace(1)
    render(<JoySidebar />)

    startNewConversation(engine)

    expect(entry.open).toHaveBeenCalledTimes(1)
    expect(entry.startIn).not.toHaveBeenCalled()
  })

  it('with no Member in the Workspace, the first Agent starts it, as the quick action does', () => {
    brain.useWorkspaces.mockReturnValue([{ id: 1, name: 'Empty', memberIds: [], readerIds: [], memoryCount: 0, folder: 'D:\\empty', tint: null }])
    setPlace(1)
    render(<JoySidebar />)

    startNewConversation(engine)

    expect(entry.startIn).toHaveBeenCalledWith('D:\\empty', 'frank')
  })
})

describe('what the end of a team is told is on screen', () => {
  it.each([
    ['/c-frank', 'c-frank'],
    ['/home', null],
    ['/brain', null]
  ])('at %s it is %s, though the conversation keeps its focus behind a page', (path, told) => {
    hermes.useCurrentPath.mockReturnValue(path)
    hermes.useOpenConversationId.mockReturnValue('c-frank')
    render(<JoySidebar />)

    expect(closing.onScreen.mock.lastCall).toEqual([told])
  })
})
