import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { Workspace } from '../brain/api'

import type { Plugin } from './api'

const shelf = vi.hoisted(() => ({ usePlugins: vi.fn(), refresh: vi.fn() }))
const api = vi.hoisted(() => ({ setChoice: vi.fn(), copy: vi.fn(), remove: vi.fn() }))
const host = vi.hoisted(() => ({ openPlugin: vi.fn(), paused: false }))
const where = vi.hoisted(() => ({ place: 1 as 'home' | number, workspaces: [] as Workspace[] }))

vi.mock('./usePlugins', () => shelf)
vi.mock('./api', async original => ({
  ...(await original<Record<string, unknown>>()),
  pluginsApi: api,
  openPlugin: host.openPlugin,
  pluginsPaused: () => host.paused
}))
vi.mock('../shell/place', () => ({ usePlace: () => where.place }))
vi.mock('../shell/workspaces', () => ({ useAllWorkspaces: () => where.workspaces }))

import { Shelf } from './Shelf'

const plugin = (over: Partial<Plugin> = {}): Plugin => ({
  id: 'notepad',
  name: 'Notepad',
  description: 'A place to write.',
  version: '1.0.0',
  kind: 'simple',
  reach: { network: [], account: null, files: [], checkout: null },
  actions: [
    { name: 'add', says: 'Add a note', changes: true, choice: 'asks_first' },
    { name: 'read', says: 'Read the notes', changes: false, choice: 'allowed' }
  ],
  maker: 'Joyfillia',
  cameFrom: 'first_set',
  link: '',
  commit: '',
  installedAt: '',
  updatedAt: '',
  ...over
})

const TIMER = plugin({
  id: 'timer',
  name: 'Timer',
  maker: 'Made in Bakery',
  cameFrom: 'workspace',
  reach: { network: ['api.example.com'], account: null, files: [], checkout: null },
  actions: [{ name: 'start', says: 'Start a timer', changes: true, choice: 'not_allowed' }]
})

const BAKERY: Workspace = { id: 1, name: 'Bakery', memberIds: [], readerIds: [], memoryCount: 0, folder: 'C:\\Bakery' }
const GARAGE: Workspace = { id: 2, name: 'Garage', memberIds: [], readerIds: [], memoryCount: 0, folder: 'C:\\Garage' }

function showing(plugins: Plugin[] | null, over: { unreachable?: boolean; unreadable?: number } = {}) {
  shelf.usePlugins.mockReturnValue({
    shelf: plugins === null ? null : { plugins, unreadable: over.unreadable ?? 0 },
    unreachable: over.unreachable ?? false,
    refresh: shelf.refresh
  })
}

const row = (name: string) => screen.getByRole('listitem', { name })

beforeEach(() => {
  where.place = 1
  where.workspaces = [BAKERY, GARAGE]
  host.paused = false
  showing([plugin(), TIMER])
})
afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('the Plugins page', () => {
  it('has one row per plugin, with its name, maker, version and description', () => {
    render(<Shelf />)

    expect(within(row('Notepad')).getByText('Joyfillia · version 1.0.0')).toBeTruthy()
    expect(within(row('Notepad')).getByText('A place to write.')).toBeTruthy()
    expect(within(row('Timer')).getByText('Made in Bakery · version 1.0.0')).toBeTruthy()
  })

  it('says a plugin that reaches nothing reaches nothing, and names the host of one that talks', () => {
    render(<Shelf />)

    expect(within(row('Notepad')).getByText('Reaches nothing outside its box')).toBeTruthy()
    expect(within(row('Timer')).getByText('Talks to api.example.com')).toBeTruthy()
  })

  it('counts the host of an account and of a checkout as a place it talks to, and shortens a long list', () => {
    showing([
      plugin({
        reach: { network: ['a.example.com', 'b.example.com', 'c.example.com'], account: { host: 'acct.example.com', key: 'k' }, files: [], checkout: 'pay.example.com' }
      })
    ])
    render(<Shelf />)

    expect(screen.getByText('Talks to a.example.com, b.example.com and 3 more')).toBeTruthy()
  })

  // Brief 195, fault 4: a plugin that asks for files reaches past its box, at the Owner's press; the chip says so, as
  // short as "Reaches nothing outside its box" (the install sheet's longer words did not fit on the real app).
  it('says what a plugin that asks for files does with them, never that it reaches nothing', () => {
    showing([
      plugin({ id: 'a', name: 'Opens', reach: { network: [], account: null, files: ['pick'], checkout: null } }),
      plugin({ id: 'b', name: 'Saves', reach: { network: [], account: null, files: ['save'], checkout: null } }),
      plugin({ id: 'c', name: 'Both', reach: { network: [], account: null, files: ['save', 'pick'], checkout: null } })
    ])
    render(<Shelf />)

    expect(within(row('Opens')).getByText('Opens a file you pick')).toBeTruthy()
    expect(within(row('Saves')).getByText('Saves a file where you choose')).toBeTruthy()
    expect(within(row('Both')).getByText('Opens and saves files you choose')).toBeTruthy()
    expect(screen.queryByText('Reaches nothing outside its box')).toBeNull()
  })

  it('names both the hosts and the files of a plugin that has both', () => {
    showing([plugin({ reach: { network: ['api.example.com'], account: null, files: ['pick'], checkout: null } })])
    render(<Shelf />)

    expect(screen.getByText('Talks to api.example.com · Opens a file you pick')).toBeTruthy()
  })

  it("shows a plugin's words as text, never as markup", () => {
    showing([plugin({ name: '<img src=x onerror=alert(1)>', description: '<script>alert(1)</script>', maker: '<b>me</b>' })])
    const { container } = render(<Shelf />)

    expect(container.querySelector('img, script, b')).toBeNull()
    expect(screen.getAllByText(/<img src=x onerror=alert\(1\)>/).length).toBeGreaterThan(0)
    expect(screen.getByText('<script>alert(1)</script>')).toBeTruthy()
  })

  it('says it is reading, and says when it cannot', () => {
    showing(null)
    const { unmount } = render(<Shelf />)

    expect(screen.getByText('Reading your plugins…')).toBeTruthy()
    unmount()

    showing(null, { unreachable: true })
    render(<Shelf />)

    expect(screen.getByText('Your plugins cannot be read right now.')).toBeTruthy()
  })

  it('keeps what it showed and says the engine is not answering', () => {
    showing([plugin()], { unreachable: true })
    render(<Shelf />)

    expect(screen.getByText('The engine is not answering. What you see is how things last were.')).toBeTruthy()
    expect(row('Notepad')).toBeTruthy()
  })

  it('says when nothing is installed', () => {
    showing([])
    render(<Shelf />)

    expect(screen.getByText('No plugins are installed.')).toBeTruthy()
  })

  it('says how many rows it could not read, and leaves them out', () => {
    showing([plugin()], { unreadable: 2 })
    render(<Shelf />)

    expect(screen.getByText('2 plugins could not be read, so they are not shown.')).toBeTruthy()
  })
})

describe('Open', () => {
  it('opens that plugin by its id', () => {
    render(<Shelf />)

    fireEvent.click(within(row('Timer')).getByRole('button', { name: 'Open' }))

    expect(host.openPlugin).toHaveBeenCalledWith('timer')
  })

  it('is off, with the reason said, while the app runs without its sandbox', () => {
    host.paused = true
    render(<Shelf />)

    expect(screen.getByText('Plugins are paused: Joyfillia is running without its safety sandbox on this computer.')).toBeTruthy()

    const open = within(row('Notepad')).getByRole('button', { name: 'Open' }) as HTMLButtonElement

    expect(open.disabled).toBe(true)
    fireEvent.click(open)
    expect(host.openPlugin).not.toHaveBeenCalled()
  })

  it('shows no pause line when the sandbox is there', () => {
    render(<Shelf />)

    expect(screen.queryByText(/Plugins are paused/)).toBeNull()
  })
})

describe('What Agents may do', () => {
  const unfold = (name: string) => fireEvent.click(within(row(name)).getByRole('button', { name: `What Agents may do with ${name}` }))

  it('is folded until the row is unfolded, then has one line per action with its three choices', () => {
    render(<Shelf />)

    expect(screen.queryByText('Add a note')).toBeNull()

    unfold('Notepad')

    expect(screen.getByText('Add a note')).toBeTruthy()
    expect(screen.getByText('Read the notes')).toBeTruthy()

    const add = screen.getByRole('radiogroup', { name: 'What Agents may do: Add a note' })
    const labels = within(add).getAllByRole('radio').map(radio => radio.textContent)

    expect(labels).toEqual(['Allowed', 'Asks first', 'Not allowed'])
  })

  it('shows each action with the choice it has, and marks one that changes things', () => {
    render(<Shelf />)
    unfold('Notepad')

    const checked = (action: string) => within(screen.getByRole('radiogroup', { name: `What Agents may do: ${action}` })).getByRole('radio', { checked: true }).textContent

    expect(checked('Add a note')).toBe('Asks first')
    expect(checked('Read the notes')).toBe('Allowed')
    expect(screen.getAllByText('Changes things')).toHaveLength(1)
  })

  it('saves a change under the plugin and the action, then reads the page again', async () => {
    api.setChoice.mockResolvedValue({ add: 'allowed', read: 'allowed' })
    render(<Shelf />)
    unfold('Notepad')

    fireEvent.click(within(screen.getByRole('radiogroup', { name: 'What Agents may do: Add a note' })).getByRole('radio', { name: 'Allowed' }))

    await waitFor(() => expect(api.setChoice).toHaveBeenCalledWith('notepad', 'add', 'allowed'))
    await waitFor(() => expect(shelf.refresh).toHaveBeenCalled())
  })

  it('does not save the choice it already has', () => {
    render(<Shelf />)
    unfold('Notepad')

    fireEvent.click(within(screen.getByRole('radiogroup', { name: 'What Agents may do: Add a note' })).getByRole('radio', { name: 'Asks first' }))

    expect(api.setChoice).not.toHaveBeenCalled()
  })

  it("shows the add-on's sentence and keeps the old choice when saving fails", async () => {
    api.setChoice.mockRejectedValue(new Error('422: {"detail":"The choice must be one of allowed."}'))
    render(<Shelf />)
    unfold('Notepad')

    fireEvent.click(within(screen.getByRole('radiogroup', { name: 'What Agents may do: Add a note' })).getByRole('radio', { name: 'Not allowed' }))

    expect(await screen.findByText('The choice must be one of allowed.')).toBeTruthy()
    expect(within(screen.getByRole('radiogroup', { name: 'What Agents may do: Add a note' })).getByRole('radio', { checked: true }).textContent).toBe('Asks first')
  })

  it('says it did not work when no sentence comes back', async () => {
    api.setChoice.mockRejectedValue(new Error('network'))
    render(<Shelf />)
    unfold('Notepad')

    fireEvent.click(within(screen.getByRole('radiogroup', { name: 'What Agents may do: Add a note' })).getByRole('radio', { name: 'Allowed' }))

    expect(await screen.findByText('That did not work. Try again.')).toBeTruthy()
  })

  it('says so when a plugin has no action', () => {
    showing([plugin({ actions: [] })])
    render(<Shelf />)
    unfold('Notepad')

    expect(screen.getByText('It has nothing for an Agent to do.')).toBeTruthy()
  })
})

describe('Copy to change it', () => {
  it("copies into the Workspace that is open and says where it went", async () => {
    api.copy.mockResolvedValue({ id: 'notepad-copy', path: 'plugins/notepad-copy' })
    render(<Shelf />)

    fireEvent.click(within(row('Notepad')).getByRole('button', { name: 'Copy to change it' }))

    await waitFor(() => expect(api.copy).toHaveBeenCalledWith('notepad', 1))
    expect(await screen.findByText(/Copied Notepad into Bakery, at plugins\/notepad-copy\./)).toBeTruthy()
  })

  it('writes out the hidden signs of where it went', async () => {
    api.copy.mockResolvedValue({ id: 'notepad-copy', path: 'plugins/a\u202eb' })
    render(<Shelf />)
    fireEvent.click(within(row('Notepad')).getByRole('button', { name: 'Copy to change it' }))

    expect(await screen.findByText(/at plugins\/a\[U\+202E\]b\./)).toBeTruthy()
  })

  it('asks which Workspace when none is open, and copies into the one picked', async () => {
    where.place = 'home'
    api.copy.mockResolvedValue({ id: 'notepad-copy', path: 'plugins/notepad-copy' })
    render(<Shelf />)

    const copy = within(row('Notepad')).getByRole('button', { name: 'Copy to change it' }) as HTMLButtonElement

    expect(copy.disabled).toBe(true)

    fireEvent.change(screen.getByLabelText('Copy into which Workspace?'), { target: { value: '2' } })
    fireEvent.click(copy)

    await waitFor(() => expect(api.copy).toHaveBeenCalledWith('notepad', 2))
  })

  it('says so, and copies nothing, when the Workspace has no folder', () => {
    where.workspaces = [{ ...BAKERY, folder: null }]
    render(<Shelf />)

    fireEvent.click(within(row('Notepad')).getByRole('button', { name: 'Copy to change it' }))

    expect(screen.getByText('This Workspace has no folder yet. Give it one, and a plugin can be copied into it.')).toBeTruthy()
    expect(api.copy).not.toHaveBeenCalled()
  })

  it("shows the add-on's sentence when it refuses", async () => {
    api.copy.mockRejectedValue(new Error('422: {"detail":"There is already a plugin at plugins/notepad-copy."}'))
    render(<Shelf />)

    fireEvent.click(within(row('Notepad')).getByRole('button', { name: 'Copy to change it' }))

    expect(await screen.findByText('There is already a plugin at plugins/notepad-copy.')).toBeTruthy()
  })
})

describe('Remove', () => {
  const ask = (name: string) => {
    fireEvent.click(within(row(name)).getByRole('button', { name: `More for ${name}` }))
    fireEvent.click(screen.getByRole('menuitem', { name: 'Remove' }))
  }

  it('is in the "…" menu and asks first, removing nothing yet', () => {
    render(<Shelf />)

    expect(screen.queryByRole('menuitem', { name: 'Remove' })).toBeNull()

    ask('Notepad')

    expect(screen.getByText('Remove Notepad?')).toBeTruthy()
    expect(api.remove).not.toHaveBeenCalled()
  })

  it('removes and keeps its data when asked to', async () => {
    api.remove.mockResolvedValue(undefined)
    render(<Shelf />)
    ask('Notepad')

    fireEvent.click(screen.getByRole('button', { name: 'Remove, keep its data' }))

    await waitFor(() => expect(api.remove).toHaveBeenCalledWith('notepad', true))
    await waitFor(() => expect(shelf.refresh).toHaveBeenCalled())
    expect(await screen.findByText('Removed Notepad.')).toBeTruthy()
  })

  it('removes with its data only on the second button', async () => {
    api.remove.mockResolvedValue(undefined)
    render(<Shelf />)
    ask('Timer')

    fireEvent.click(screen.getByRole('button', { name: 'Remove and delete its data' }))

    await waitFor(() => expect(api.remove).toHaveBeenCalledWith('timer', false))
  })

  it('removes nothing when the Owner keeps it', () => {
    render(<Shelf />)
    ask('Notepad')

    fireEvent.click(screen.getByRole('button', { name: 'Keep it' }))

    expect(api.remove).not.toHaveBeenCalled()
    expect(screen.queryByText('Remove Notepad?')).toBeNull()
  })

  it("shows the add-on's sentence when it cannot", async () => {
    api.remove.mockRejectedValue(new Error('404: {"detail":"Notepad is not installed."}'))
    render(<Shelf />)
    ask('Notepad')

    fireEvent.click(screen.getByRole('button', { name: 'Remove, keep its data' }))

    expect(await screen.findByText('Notepad is not installed.')).toBeTruthy()
  })
})
