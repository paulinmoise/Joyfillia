import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { JoyAgent } from '../agents'
import type * as BrainApi from '../brain/api'
import type { ConversationRow } from '../sessions'

const hermes = vi.hoisted(() => ({
  closeSession: vi.fn(),
  renameSessionTo: vi.fn(),
  openSession: vi.fn(),
  startSession: vi.fn(),
  useConversationRows: vi.fn((): unknown[] => []),
  useLiveStatuses: vi.fn((): Record<string, string> => ({}))
}))

const drafts = vi.hoisted(() => ({ useDraftSession: vi.fn((): null | { agentId: string; folder: string } => null) }))
const api = vi.hoisted(() => ({ saveWorkspace: vi.fn() }))
const saved = vi.hoisted(() => ({ noteSavedWorkspace: vi.fn() }))

vi.mock('../hermes', () => hermes)
vi.mock('../draft', () => drafts)
vi.mock('../face', () => ({ AgentFace: ({ id }: { id: string }) => <span data-face={id} /> }))
vi.mock('../brain/api', async original => ({ ...(await original<typeof BrainApi>()), brainApi: api }))
vi.mock('./workspaces', () => saved)

import { Sessions } from './Sessions'

const CAKES = 'D:\\Work\\Kigali Cakes'

const agent = (id: string, over: Partial<JoyAgent> = {}): JoyAgent => ({
  id,
  name: id.charAt(0).toUpperCase() + id.slice(1),
  role: '',
  mascot: 'frank',
  workspace: null,
  status: '',
  state: 'idle',
  lastActive: '',
  chatSessionId: `standing-${id}`,
  ...over
})

const STAFF = [agent('default', { name: 'Stella', mascot: 'stella' }), agent('frank'), agent('teta', { mascot: 'teta' })]

const workspace = (over: Partial<BrainApi.Workspace> = {}): BrainApi.Workspace => ({
  id: 4,
  name: 'Kigali Cakes',
  memberIds: ['frank'],
  readerIds: [],
  memoryCount: 0,
  folder: CAKES,
  tint: null,
  ...over
})

const row = (id: string, over: Partial<ConversationRow> = {}): ConversationRow => ({ id, cwd: CAKES, profile: 'frank', title: id, last_active: 10, ...over })

const show = (over: { openId?: null | string; path?: string; ws?: BrainApi.Workspace } = {}) =>
  render(<Sessions openId={over.openId ?? null} path={over.path ?? '/home'} staff={STAFF} workspace={over.ws ?? workspace()} />)

beforeEach(() => {
  hermes.useConversationRows.mockReturnValue([])
  drafts.useDraftSession.mockReturnValue(null)
  hermes.useLiveStatuses.mockReturnValue({})
  hermes.openSession.mockResolvedValue(undefined)
  hermes.closeSession.mockResolvedValue(undefined)
  hermes.renameSessionTo.mockResolvedValue('x')
  api.saveWorkspace.mockResolvedValue(workspace({ memberIds: ['frank', 'teta'] }))
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe("a Workspace's Sessions", () => {
  it('says so when there are none yet', () => {
    show()

    expect(screen.getByText('No Sessions yet. Start one with the plus.')).toBeTruthy()
  })

  it("lists the conversations in the Workspace's folder, and not an Agent's standing one or one from elsewhere", () => {
    hermes.useConversationRows.mockReturnValue([
      row('Landing page', { last_active: 30 }),
      row('standing-frank'),
      row('Other work', { cwd: 'C:\\Users\\moses' })
    ])
    show()

    expect(screen.getAllByRole('listitem')).toHaveLength(1)
    expect(screen.getByRole('button', { name: 'Landing page, with Frank' })).toBeTruthy()
  })

  it('marks what each Session is doing', () => {
    hermes.useConversationRows.mockReturnValue([
      row('Working one', { last_active: 4 }),
      row('Asking one', { last_active: 3 }),
      row('Ready one', { last_active: 2, unread: true }),
      row('Quiet one', { last_active: 1 })
    ])
    hermes.useLiveStatuses.mockReturnValue({ 'Working one': 'working', 'Asking one': 'waiting' })
    show()

    expect(screen.getByRole('button', { name: 'Working one, with Frank, Working' })).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Asking one, with Frank, Needs you' }).className).toContain('bg-signal')
    expect(screen.getByRole('button', { name: 'Ready one, with Frank, Ready' }).textContent).toContain('Ready')
    expect(screen.getByRole('button', { name: 'Quiet one, with Frank' }).className).not.toContain('bg-signal')
  })

  it('opens a Session when its row is pressed, and marks the one on screen', () => {
    hermes.useConversationRows.mockReturnValue([row('a', { title: 'Landing page' }), row('b', { title: 'Price list', profile: 'teta' })])
    show({ openId: 'a', path: '/a' })

    expect(screen.getByRole('button', { name: 'Landing page, with Frank' }).getAttribute('aria-current')).toBe('true')
    fireEvent.click(screen.getByRole('button', { name: 'Price list, with Teta' }))

    expect(hermes.openSession).toHaveBeenCalledWith('b', 'teta')
  })

  it('says so on the row when a Session will not open', async () => {
    hermes.openSession.mockRejectedValue(new Error('no'))
    hermes.useConversationRows.mockReturnValue([row('a', { title: 'Landing page' })])
    show()
    fireEvent.click(screen.getByRole('button', { name: 'Landing page, with Frank' }))

    await waitFor(() => expect(screen.getByText("Couldn't open this conversation")).toBeTruthy())
  })

  it("starts a Session with the Workspace's one Member, in its folder", () => {
    show()
    fireEvent.click(screen.getByRole('button', { name: 'New Session' }))

    expect(hermes.startSession).toHaveBeenCalledWith('frank', CAKES)
    expect(api.saveWorkspace).not.toHaveBeenCalled()
  })

  it('asks which Agent when the Workspace has several Members', () => {
    show({ ws: workspace({ memberIds: ['frank', 'teta'] }) })
    fireEvent.click(screen.getByRole('button', { name: 'New Session' }))

    expect(hermes.startSession).not.toHaveBeenCalled()
    fireEvent.click(screen.getByRole('menuitem', { name: 'Teta' }))

    expect(hermes.startSession).toHaveBeenCalledWith('teta', CAKES)
    expect(screen.queryByRole('menu')).toBeNull()
  })

  it('offers every Agent for a Workspace nobody was added to, and makes the one that starts a Member', async () => {
    show({ ws: workspace({ memberIds: [] }) })
    fireEvent.click(screen.getByRole('button', { name: 'New Session' }))
    fireEvent.click(screen.getByRole('menuitem', { name: 'Teta' }))

    expect(hermes.startSession).toHaveBeenCalledWith('teta', CAKES)
    await waitFor(() => expect(api.saveWorkspace).toHaveBeenCalledWith(4, { memberIds: ['teta'] }))
    await waitFor(() => expect(saved.noteSavedWorkspace).toHaveBeenCalled())
  })

  it('does not make the Chief of Staff a Member: it belongs to the whole Company', () => {
    show({ ws: workspace({ memberIds: [] }) })
    fireEvent.click(screen.getByRole('button', { name: 'New Session' }))
    fireEvent.click(screen.getByRole('menuitem', { name: 'Stella' }))

    expect(hermes.startSession).toHaveBeenCalledWith('default', CAKES)
    expect(api.saveWorkspace).not.toHaveBeenCalled()
  })

  it('shows a Session that was just started, before its first message, as new', () => {
    drafts.useDraftSession.mockReturnValue({ agentId: 'frank', folder: CAKES })
    show({ path: '/' })

    expect(screen.getByText('New Session')).toBeTruthy()
    expect(screen.getByText('New')).toBeTruthy()
  })

  it('shows no new Session once another page is open, or for a Session started in another Workspace', () => {
    drafts.useDraftSession.mockReturnValue({ agentId: 'frank', folder: CAKES })
    show({ path: '/home' })
    expect(screen.queryByText('New')).toBeNull()

    cleanup()
    drafts.useDraftSession.mockReturnValue({ agentId: 'frank', folder: 'D:\\Other' })
    show({ path: '/' })
    expect(screen.queryByText('New')).toBeNull()
  })

  it('offers no Session for a Workspace that has no folder yet, and says why', () => {
    show({ ws: workspace({ folder: null }) })

    expect(screen.queryByRole('button', { name: 'New Session' })).toBeNull()
    expect(screen.getByText('Sessions start once this Workspace has its folder.')).toBeTruthy()
  })

  it('renames a Session from its small menu', async () => {
    hermes.useConversationRows.mockReturnValue([row('a', { title: 'Landing page' })])
    show()

    fireEvent.click(screen.getByRole('button', { name: 'More for Landing page' }))
    fireEvent.click(screen.getByRole('menuitem', { name: 'Rename' }))

    const box = screen.getByRole('textbox', { name: 'Name of the Session' }) as HTMLInputElement

    expect(box.value).toBe('Landing page')
    fireEvent.change(box, { target: { value: '  Cakes landing page ' } })
    fireEvent.click(screen.getByRole('button', { name: 'Save the name' }))

    await waitFor(() => expect(hermes.renameSessionTo).toHaveBeenCalledWith('a', 'frank', 'Cakes landing page'))
    expect(screen.queryByRole('textbox')).toBeNull()
    expect(hermes.openSession).not.toHaveBeenCalled()
  })

  it('renames nothing when the name is left as it was, emptied, or given up with Escape', () => {
    hermes.useConversationRows.mockReturnValue([row('a', { title: 'Landing page' })])
    show()

    const rename = () => {
      fireEvent.click(screen.getByRole('button', { name: 'More for Landing page' }))
      fireEvent.click(screen.getByRole('menuitem', { name: 'Rename' }))

      return screen.getByRole('textbox', { name: 'Name of the Session' })
    }

    fireEvent.click((rename(), screen.getByRole('button', { name: 'Save the name' })))

    fireEvent.change(rename(), { target: { value: '   ' } })
    fireEvent.click(screen.getByRole('button', { name: 'Save the name' }))

    fireEvent.keyDown(rename(), { key: 'Escape' })

    expect(screen.queryByRole('textbox')).toBeNull()
    expect(hermes.renameSessionTo).not.toHaveBeenCalled()
  })

  it('closes a Session: it leaves the list at once and the engine keeps it', async () => {
    hermes.useConversationRows.mockReturnValue([row('a', { title: 'Landing page' }), row('b', { title: 'Price list' })])
    show()

    fireEvent.click(screen.getByRole('button', { name: 'More for Landing page' }))
    fireEvent.click(screen.getByRole('menuitem', { name: 'Close' }))

    expect(screen.queryByText('Landing page')).toBeNull()
    expect(screen.getByText('Price list')).toBeTruthy()
    await waitFor(() => expect(hermes.closeSession).toHaveBeenCalledWith('a'))
  })

  it('brings a Session back and says so when it does not close', async () => {
    hermes.closeSession.mockRejectedValue(new Error('no'))
    hermes.useConversationRows.mockReturnValue([row('a', { title: 'Landing page' })])
    show()

    fireEvent.click(screen.getByRole('button', { name: 'More for Landing page' }))
    fireEvent.click(screen.getByRole('menuitem', { name: 'Close' }))

    await waitFor(() => expect(screen.getByRole('alert').textContent).toBe("That didn't work. Try again."))
    expect(screen.getByText('Landing page')).toBeTruthy()
  })

  it('says so when a new name is not kept', async () => {
    hermes.renameSessionTo.mockRejectedValue(new Error('no'))
    hermes.useConversationRows.mockReturnValue([row('a', { title: 'Landing page' })])
    show()

    fireEvent.click(screen.getByRole('button', { name: 'More for Landing page' }))
    fireEvent.click(screen.getByRole('menuitem', { name: 'Rename' }))
    fireEvent.change(screen.getByRole('textbox', { name: 'Name of the Session' }), { target: { value: 'New name' } })
    fireEvent.click(screen.getByRole('button', { name: 'Save the name' }))

    await waitFor(() => expect(screen.getByRole('alert').textContent).toBe("That didn't work. Try again."))
  })

  it('folds away and comes back', () => {
    hermes.useConversationRows.mockReturnValue([row('a', { title: 'Landing page' })])
    show()

    fireEvent.click(screen.getByRole('button', { name: 'Hide Sessions' }))
    expect(screen.queryByText('Landing page')).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Show Sessions' }))
    expect(screen.getByText('Landing page')).toBeTruthy()
  })
})
