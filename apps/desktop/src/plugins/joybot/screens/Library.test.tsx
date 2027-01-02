import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { Workspace } from '../brain/api'
import type { ItemState, LibraryItem } from '../library/api'

const hermes = vi.hoisted(() => ({ startSession: vi.fn(), useAgents: () => ({ agents: [{ id: 'keza', name: 'Keza' }] }) }))
const guided = vi.hoisted(() => ({ startGuided: vi.fn() }))
const shelf = vi.hoisted(() => ({ useLibrary: vi.fn(), refresh: vi.fn() }))
const api = vi.hoisted(() => ({ add: vi.fn(), remove: vi.fn(), shelf: vi.fn() }))
const where = vi.hoisted(() => ({ place: 1 as 'home' | number, workspaces: [] as Workspace[] }))

vi.mock('../hermes', () => hermes)
vi.mock('../chat/GuidedSession', () => guided)
vi.mock('../library/useLibrary', () => shelf)
vi.mock('../library/api', async original => ({ ...(await original<Record<string, unknown>>()), libraryApi: api }))
vi.mock('../shell/place', () => ({ usePlace: () => where.place }))
vi.mock('../shell/workspaces', () => ({ useAllWorkspaces: () => where.workspaces }))

import { AsksToReplace } from '../library/api'

import { Library } from './Library'

const item = (id: string, kind: LibraryItem['kind'], name: string, line: string, over: Partial<LibraryItem> = {}): LibraryItem => ({
  id,
  kind,
  name,
  line,
  adds: [],
  skills: [],
  prompts: [],
  steps: [],
  instruction: null,
  ...over
})

const ITEMS = [
  item('plain', 'skill', 'Write in plain words', 'Short sentences, no jargon.', { adds: ['SKILL.md'] }),
  item('shop', 'starter-kit', 'A shop page', 'One page and an order button.', { adds: ['site/index.html', 'site/style.css'], skills: ['plain'] }),
  item('warm', 'design-pack', 'Warm and bright', 'Warm colours and round letters.'),
  item('launch', 'guided', 'Plan a launch week', 'A few questions, then a plan.', { steps: ['One.', 'Two.', 'Three.'], instruction: 'Ask one question.' }),
  item('shorter', 'prompt', 'Make it shorter', 'Cuts any text to half its length.', { prompts: [{ name: 'Make it shorter', words: 'Cut this to half.' }] })
]

const BAKERY: Workspace = { id: 1, name: 'Bakery', memberIds: ['frank'], readerIds: [], memoryCount: 0, folder: 'C:\\Bakery' }
const GARAGE: Workspace = { id: 2, name: 'Garage', memberIds: [], readerIds: [], memoryCount: 0, folder: 'C:\\Garage' }

const noTrust = { changed: [], failed: [] }

const added = (over: Record<string, unknown> = {}) => ({
  itemId: 'shop',
  copied: ['site/index.html'],
  skipped: [],
  skills: [],
  prompts: [],
  replaced: null,
  kept: [],
  yours: [],
  stuck: [],
  left: null,
  already: false,
  ...over
})

function showing(items: LibraryItem[] | null, ids: string[] = [], unreachable = false, states: Record<string, ItemState> = {}) {
  shelf.useLibrary.mockReturnValue({ shelf: items === null ? null : { items, added: ids, states }, unreachable, refresh: shelf.refresh })
}

const state = (over: Partial<ItemState> = {}): ItemState => ({
  usedBy: [],
  why: null,
  names: [],
  more: 0,
  skill: '.agents/skills/plain',
  seen: null,
  ...over
})

beforeEach(() => {
  where.place = 1
  where.workspaces = [BAKERY, GARAGE]
  showing(ITEMS, ['plain'])
})
afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe("the Library's page", () => {
  it('has a way back from an item to the list, for a page with no room for both', () => {
    render(<Library />)

    expect(screen.queryByRole('button', { name: 'Close' })).toBeNull()

    fireEvent.click(screen.getByText('A shop page'))
    fireEvent.click(screen.getByRole('button', { name: 'Close' }))

    expect(screen.queryByRole('button', { name: 'Close' })).toBeNull()
  })

  it('shows the shelf in sections, with Added on what the Workspace has', () => {
    render(<Library />)

    for (const heading of ['Skills', 'Starter kits', 'Design packs', 'Guided Sessions', 'Prompts']) {
      expect(screen.getAllByText(heading).length).toBeGreaterThan(0)
    }

    expect(screen.getByText('A shop page')).toBeTruthy()
    expect(screen.getAllByText('Added')).toHaveLength(1)
    expect(screen.getByText('Added to Bakery: 1')).toBeTruthy()
  })

  it('narrows to one kind on a chip and back on All', () => {
    render(<Library />)
    fireEvent.click(screen.getByRole('button', { name: 'Design packs' }))

    expect(screen.getByText('Warm and bright')).toBeTruthy()
    expect(screen.queryByText('A shop page')).toBeNull()

    fireEvent.click(screen.getByRole('button', { name: 'All' }))
    expect(screen.getByText('A shop page')).toBeTruthy()
  })

  it('says so when a search matches nothing, and finds by the line too', () => {
    render(<Library />)
    const box = screen.getByPlaceholderText('Search the Library')

    fireEvent.change(box, { target: { value: 'order button' } })
    expect(screen.getByText('A shop page')).toBeTruthy()
    expect(screen.queryByText('Warm and bright')).toBeNull()

    fireEvent.change(box, { target: { value: 'zebra' } })
    expect(screen.getByText('Nothing in the Library matches that.')).toBeTruthy()
  })

  it('shows what a chosen kit adds, the skill it also adds, and the plan line', () => {
    render(<Library />)
    fireEvent.click(screen.getByText('A shop page'))

    expect(screen.getByText('site/index.html')).toBeTruthy()
    expect(screen.getByText('Files you already have are never replaced.')).toBeTruthy()
    expect(screen.getByText('Write in plain words', { selector: 'strong' })).toBeTruthy()
    expect(screen.getByText(/Agents on your plan do not use skills yet/)).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Add to Bakery' })).toBeTruthy()
  })

  it('says the plan line on a skill and not on a design pack', () => {
    render(<Library />)
    fireEvent.click(screen.getByText('Write in plain words'))
    expect(screen.getByText(/Agents on your plan do not use skills yet/)).toBeTruthy()

    fireEvent.click(screen.getByText('Warm and bright'))
    expect(screen.queryByText(/Agents on your plan do not use skills yet/)).toBeNull()
  })

  it('shows "Added" and no way to add again on an item the Workspace has', () => {
    render(<Library />)
    fireEvent.click(screen.getByText('Write in plain words'))

    const added = screen.getAllByRole('button', { name: 'Added' })

    expect(added.length).toBeGreaterThan(0)
    expect(added.every(button => (button as HTMLButtonElement).disabled)).toBe(true)
  })

  it('adds an item and says what was left as it was and that a Member could not be updated', async () => {
    api.add.mockResolvedValue({
      added: added({ skipped: ['site/index.html'] }),
      trust: { changed: [], failed: [{ agent: 'frank', reason: 'OSError' }] }
    })
    render(<Library />)
    fireEvent.click(screen.getByRole('button', { name: 'Add A shop page' }))

    await waitFor(() => expect(screen.getByText('A shop page is added to Bakery.')).toBeTruthy())
    expect(api.add).toHaveBeenCalledWith(1, 'shop', false)
    expect(screen.getByText('Left as they were, because you already have them: site/index.html.')).toBeTruthy()
    expect(screen.getByText(/frank will not use it until/)).toBeTruthy()
    expect(shelf.refresh).toHaveBeenCalled()
  })

  it('asks before a second design pack replaces the first, and replaces only on yes', async () => {
    api.add.mockRejectedValueOnce(new AsksToReplace('This Workspace already has the design pack "Calm".'))
    render(<Library />)
    fireEvent.click(screen.getByRole('button', { name: 'Add Warm and bright' }))

    await waitFor(() => expect(screen.getByText('This Workspace already has the design pack "Calm".')).toBeTruthy())
    expect(api.add).toHaveBeenCalledTimes(1)

    api.add.mockResolvedValue({ added: added({ itemId: 'warm', replaced: 'calm', kept: ['design-pack/logo.png'] }), trust: noTrust })
    fireEvent.click(screen.getByRole('button', { name: 'Replace it' }))

    await waitFor(() => expect(api.add).toHaveBeenLastCalledWith(1, 'warm', true))
    await waitFor(() => expect(screen.getByText('Kept, because they were changed after they were added: design-pack/logo.png.')).toBeTruthy())
  })

  it("shows a refusal in the add-on's own sentence", async () => {
    api.add.mockRejectedValue(new Error('422: {"detail":"This Workspace already has 50 saved prompts and keeps at most 50."}'))
    render(<Library />)
    fireEvent.click(screen.getByRole('button', { name: 'Add Make it shorter' }))

    await waitFor(() => expect(screen.getByText('This Workspace already has 50 saved prompts and keeps at most 50.')).toBeTruthy())
  })

  it('does not add to a Workspace with no folder', () => {
    where.workspaces = [{ ...BAKERY, folder: null }]
    render(<Library />)
    fireEvent.click(screen.getByRole('button', { name: 'Add A shop page' }))

    expect(api.add).not.toHaveBeenCalled()
    expect(screen.getByText('This Workspace has no folder to add to.')).toBeTruthy()
  })

  it('starts a Session in the Workspace from the chosen item, once it is added', () => {
    showing(ITEMS, ['shop'])
    render(<Library />)
    fireEvent.click(screen.getByText('A shop page'))
    fireEvent.click(screen.getByRole('button', { name: 'Start a Session with it' }))

    expect(hermes.startSession).toHaveBeenCalledWith('frank', 'C:\\Bakery', undefined)
  })

  it('from Home asks which Workspace, and adds nothing until one is chosen', async () => {
    where.place = 'home'
    api.add.mockResolvedValue({ added: added(), trust: noTrust })
    render(<Library />)

    expect(screen.getByText('Add to which Workspace?')).toBeTruthy()
    expect((screen.getByRole('button', { name: 'Add A shop page' }) as HTMLButtonElement).disabled).toBe(true)

    fireEvent.change(within(screen.getByText('Add to which Workspace?').closest('label') as HTMLElement).getByRole('combobox'), {
      target: { value: '2' }
    })
    fireEvent.click(screen.getByRole('button', { name: 'Add A shop page' }))

    await waitFor(() => expect(api.add).toHaveBeenCalledWith(2, 'shop', false))
  })

  it('says it has no shelf to read and does not call the shelf empty when the engine is silent', () => {
    showing(null, [], true)
    render(<Library />)

    expect(screen.getByText('The Library cannot be read right now.')).toBeTruthy()
    expect(screen.queryByText('The Library has nothing on its shelf yet.')).toBeNull()
  })

  it('asks for a Workspace first when there is none', () => {
    where.workspaces = []
    render(<Library />)

    expect(screen.getByText('Make a Workspace first, and the Library can add things to it.')).toBeTruthy()
  })

  it('shows a skill no Agent uses as "Not used", never as added, on the shelf and on its page', () => {
    showing(ITEMS, ['plain'], false, { plain: state({ why: 'others', names: ['.agents/skills/menu-words'] }) })
    render(<Library />)

    expect(screen.queryByText('Added')).toBeNull()
    expect(screen.getByText('Not used')).toBeTruthy()
    expect(screen.getByText('No Agent uses it: other skills are in this folder too.')).toBeTruthy()

    fireEvent.click(screen.getByText('Write in plain words'))

    expect(screen.queryByText('Added')).toBeNull()
    expect(screen.getByTestId('not-used').textContent).toContain('.agents/skills/menu-words')
    expect(screen.queryByText(/from their next conversation. Agents on your plan/)).toBeNull()
    expect(screen.queryByRole('button', { name: 'Start a Session with it' })).toBeNull()
  })

  it('says it at once after adding one, in place of what is not so', async () => {
    api.add.mockResolvedValue({
      added: added({ itemId: 'plain' }),
      trust: { changed: [], failed: [{ agent: 'frank', reason: 'OSError' }] },
      state: state({ why: 'no-members' })
    })
    showing(ITEMS)
    render(<Library />)
    fireEvent.click(screen.getByRole('button', { name: 'Add Write in plain words' }))

    await waitFor(() => expect(screen.getByText('No Agent uses it yet: Bakery has no Agents.')).toBeTruthy())
    expect(screen.queryByText(/will not use it until/)).toBeNull()
  })

  it('says a skill beside it was changed or removed, for the Library cannot tell which, and what to do', () => {
    showing(ITEMS, ['plain'], false, { plain: state({ why: 'neighbour', names: ['Other'] }) })
    render(<Library />)

    expect(screen.getByText('No Agent uses it: another skill here was changed or removed.')).toBeTruthy()

    fireEvent.click(screen.getByText('Write in plain words'))

    expect(screen.getByTestId('not-used').textContent).toContain(
      'Other was changed or removed. Remove it on its own card, and add it again if you want.'
    )
  })

  it('says a saved prompt it added is not there any more, and "Add" adds it again in one press', async () => {
    api.add.mockResolvedValue({ added: added({ itemId: 'shorter' }), trust: noTrust, state: state({ skill: null }) })
    showing(ITEMS, [], false, { shorter: state({ why: 'prompt-gone', skill: null }) })
    render(<Library />)

    expect(screen.queryByText('Added')).toBeNull()
    expect(screen.getByText('Added to Bakery: 0')).toBeTruthy()
    expect(screen.getByText('Its saved prompt is not there any more.')).toBeTruthy()

    fireEvent.click(screen.getByText('Make it shorter'))

    expect(screen.getByText('Its saved prompt is not there any more. “Add to Bakery” saves it again.')).toBeTruthy()
    expect(screen.queryByText('Not used')).toBeNull()
    expect(screen.queryByRole('button', { name: 'Remove from Bakery' })).toBeNull()

    fireEvent.click(screen.getByRole('button', { name: 'Add to Bakery' }))

    await waitFor(() => expect(screen.getByText('Make it shorter is added to Bakery.')).toBeTruthy())
    expect(api.add).toHaveBeenCalledWith(1, 'shorter', false)
  })

  it('does not send a folder inside a larger history to a press that is refused', () => {
    showing(ITEMS, ['plain'], false, { plain: state({ why: 'inside-history' }) })
    render(<Library />)

    expect(screen.getByText('No Agent uses it: this folder is inside a larger one that has its own history.')).toBeTruthy()

    fireEvent.click(screen.getByText('Write in plain words'))

    const said = screen.getByTestId('not-used').textContent ?? ''

    expect(said).toContain('so Joyfillia cannot keep one for this folder, and no Agent uses the skill here.')
    expect(said).not.toContain('Start keeping')
  })

  it('shows a kit as added by its files, and says of the skill it brought that no Agent uses it', () => {
    showing(ITEMS, ['shop'], false, { shop: state({ why: 'changed', skill: null }) })
    render(<Library />)
    fireEvent.click(screen.getByText('A shop page'))

    expect(screen.getAllByText('Added').length).toBeGreaterThan(0)
    expect(screen.getByTestId('not-used').textContent).toContain('It was changed after it was added')
  })

  it('sends back what the question showed when the first pack’s skill was changed', async () => {
    api.add.mockRejectedValueOnce(new AsksToReplace('Its skill was changed, and the changes go too.', 'abc'))
    render(<Library />)
    fireEvent.click(screen.getByRole('button', { name: 'Add Warm and bright' }))
    await waitFor(() => expect(screen.getByText('Its skill was changed, and the changes go too.')).toBeTruthy())

    api.add.mockResolvedValue({ added: added({ itemId: 'warm' }), trust: noTrust })
    fireEvent.click(screen.getByRole('button', { name: 'Replace it' }))
    await waitFor(() => expect(api.add).toHaveBeenLastCalledWith(1, 'warm', 'abc'))
  })

  it('offers to take off an added item, and only an added one, and says when it is gone', async () => {
    api.remove.mockResolvedValue(noTrust)
    render(<Library />)
    fireEvent.click(screen.getByText('A shop page'))
    expect(screen.queryByRole('button', { name: 'Remove from Bakery' })).toBeNull()

    fireEvent.click(screen.getByText('Write in plain words', { selector: 'button *' }))
    fireEvent.click(screen.getByRole('button', { name: 'Remove from Bakery' }))
    fireEvent.click(screen.getByRole('button', { name: 'Yes, remove it' }))

    await waitFor(() => expect(screen.getByText('Write in plain words is removed from Bakery.')).toBeTruthy())
    expect(shelf.refresh).toHaveBeenCalled()
  })

  it('offers no Session with an item before it is added', () => {
    render(<Library />)
    fireEvent.click(screen.getByText('A shop page'))

    expect(screen.queryByRole('button', { name: 'Start a Session with it' })).toBeNull()
    expect(screen.getByRole('button', { name: 'Add to Bakery' })).toBeTruthy()
  })

  it("names the Agents whose list could not be written, only Members, and when they will use the skill", async () => {
    where.workspaces = [{ ...BAKERY, memberIds: ['keza'] }]
    api.add.mockResolvedValue({
      added: added(),
      trust: { changed: [], failed: [{ agent: 'keza', reason: 'OSError' }, { agent: 'stella', reason: 'OSError' }] }
    })
    render(<Library />)
    fireEvent.click(screen.getByRole('button', { name: 'Add A shop page' }))

    await waitFor(() =>
      expect(
        screen.getByText('The skill is in the folder, but Keza will not use it until the next conversation, when Joyfillia tries again. Nothing is lost.')
      ).toBeTruthy()
    )
  })

  it('says it with no name when the lists could not be written at all, and not of an item without a skill', async () => {
    api.add.mockResolvedValue({ added: added(), trust: { changed: [], failed: [{ agent: '', reason: 'TimeoutError' }] } })
    render(<Library />)
    fireEvent.click(screen.getByRole('button', { name: 'Add A shop page' }))
    await waitFor(() => expect(screen.getByText(/but Agents will not use it until the next conversation/)).toBeTruthy())

    fireEvent.click(screen.getByRole('button', { name: 'Add Make it shorter' }))
    await waitFor(() => expect(screen.getByText('Make it shorter is added to Bakery.')).toBeTruthy())
    expect(screen.queryByText(/will not use it until/)).toBeNull()
  })

  it('tells apart what was changed, what was there before, and what could not be deleted, each once', async () => {
    api.add.mockResolvedValue({
      added: added({
        itemId: 'warm',
        skipped: ['design-pack/a.md', 'design-pack/new.md'],
        kept: ['design-pack/a.md', 'design-pack/b.css', 'design-pack/c.css'],
        yours: ['design-pack/b.css'],
        stuck: ['design-pack/c.css'],
        left: '.agents/.x.removed-1'
      }),
      trust: noTrust
    })
    render(<Library />)
    fireEvent.click(screen.getByRole('button', { name: 'Add Warm and bright' }))

    await waitFor(() => expect(screen.getByText('Kept, because they were changed after they were added: design-pack/a.md.')).toBeTruthy())
    expect(screen.getByText('Kept, because they were there before the design pack: design-pack/b.css.')).toBeTruthy()
    expect(screen.getByText('Could not be taken away: design-pack/c.css.')).toBeTruthy()
    expect(screen.getByText('Left as they were, because you already have them: design-pack/new.md.')).toBeTruthy()
    expect(screen.getByText(/A part of its folder could not be deleted. It is in .agents\/.x.removed-1/)).toBeTruthy()
  })

  it("shows a prompt's words, every one, before it is added", () => {
    render(<Library />)
    fireEvent.click(screen.getByText('Make it shorter'))

    expect(screen.getByText('Cut this to half.')).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Add to Bakery' })).toBeTruthy()
  })

  it('starts a guided Session from its card and its page, and offers neither to add nor to remove one', () => {
    showing(ITEMS, ['plain', 'launch'])
    render(<Library />)

    expect(screen.queryByRole('button', { name: 'Add Plan a launch week' })).toBeNull()
    expect(screen.getAllByText('Added')).toHaveLength(1)
    expect(screen.getByText('Added to Bakery: 1')).toBeTruthy()

    fireEvent.click(screen.getByRole('button', { name: 'Start Plan a launch week' }))
    fireEvent.click(screen.getByText('Plan a launch week'))
    fireEvent.click(screen.getByRole('button', { name: 'Start a Session with it' }))

    expect(guided.startGuided).toHaveBeenCalledTimes(2)
    expect(guided.startGuided).toHaveBeenCalledWith(ITEMS[3], 'frank', 'C:\\Bakery')
    expect(screen.queryByRole('button', { name: 'Add to Bakery' })).toBeNull()
    expect(screen.queryByRole('button', { name: 'Remove from Bakery' })).toBeNull()
  })

  it('cannot start a guided Session where there is no folder', () => {
    where.workspaces = [{ ...BAKERY, folder: null }]
    render(<Library />)

    expect((screen.getByRole('button', { name: 'Start Plan a launch week' }) as HTMLButtonElement).disabled).toBe(true)
  })
})
