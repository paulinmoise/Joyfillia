// Stage 6, phase 7 (brief 137): "Install from a link" and "Look for an update" on the Plugins page.
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { Plugin } from './api'
import type { Look } from './sheetApi'

const shelf = vi.hoisted(() => ({ usePlugins: vi.fn(), refresh: vi.fn() }))
const api = vi.hoisted(() => ({ setChoice: vi.fn(), copy: vi.fn(), remove: vi.fn(), install: vi.fn(), lookAtLink: vi.fn(), lookForUpdate: vi.fn() }))

vi.mock('./usePlugins', () => shelf)
vi.mock('./api', async original => ({
  ...(await original<Record<string, unknown>>()),
  pluginsApi: api,
  openPlugin: vi.fn(),
  pluginsPaused: () => false
}))
vi.mock('../shell/place', () => ({ usePlace: () => 'home' }))
vi.mock('../shell/workspaces', () => ({ useAllWorkspaces: () => [] }))

import { Shelf } from './Shelf'

const COMMIT = 'a1b2c3d4e5f6a7b8c9d0a1b2c3d4e5f6a7b8c9d0'

const plugin = (over: Partial<Plugin> = {}): Plugin => ({
  id: 'notepad',
  name: 'Notepad',
  description: '',
  version: '1.0.0',
  kind: 'simple',
  reach: { network: [], account: null, files: [], checkout: null },
  actions: [],
  maker: 'Joyfillia',
  cameFrom: 'first_set',
  link: '',
  commit: '',
  installedAt: '',
  updatedAt: '',
  ...over
})

const EGG_TIMER = plugin({ id: 'egg-timer', name: 'Egg timer', maker: 'git.example.org/ana/timer', cameFrom: 'link', link: 'https://git.example.org/ana/timer.git', commit: COMMIT })

const none = { network: [], account: [], files: [], checkout: [] }

const look = (over: Partial<Look> = {}): Look => ({
  staged: '0123456789abcdef0123456789abcdef',
  fingerprint: 'f'.repeat(64),
  name: 'Egg timer',
  version: '1.0.0',
  maker: 'git.example.org/ana/timer',
  cameFrom: 'link',
  commit: COMMIT.slice(0, 12),
  updateOf: null,
  reach: none,
  added: none,
  removed: none,
  actions: [],
  ...over
})

const row = (name: string) => screen.getByRole('listitem', { name })

beforeEach(() => {
  shelf.usePlugins.mockReturnValue({ shelf: { plugins: [plugin(), EGG_TIMER], unreadable: 0 }, unreachable: false, refresh: shelf.refresh })
})
afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

const openTheField = () => fireEvent.click(screen.getByRole('button', { name: 'Install from a link' }))

describe('Install from a link', () => {
  it('opens a field for the address and an optional folder, and Look at it waits for an address', () => {
    render(<Shelf />)
    openTheField()

    expect(screen.getByRole('textbox', { name: 'The https address of its git repository' })).toBeTruthy()
    expect(screen.getByRole('textbox', { name: 'Folder inside it, if any' })).toBeTruthy()
    expect((screen.getByRole('button', { name: 'Look at it' }) as HTMLButtonElement).disabled).toBe(true)
  })

  it('sends the address and the folder as typed, and shows the sheet with where it came from and its commit', async () => {
    api.lookAtLink.mockResolvedValue(look())
    render(<Shelf />)
    openTheField()
    fireEvent.change(screen.getByRole('textbox', { name: 'The https address of its git repository' }), { target: { value: ' https://git.example.org/ana/timer.git ' } })
    fireEvent.change(screen.getByRole('textbox', { name: 'Folder inside it, if any' }), { target: { value: 'plugins/timer' } })
    fireEvent.click(screen.getByRole('button', { name: 'Look at it' }))

    const sheet = await screen.findByRole('dialog')

    expect(api.lookAtLink).toHaveBeenCalledWith('https://git.example.org/ana/timer.git', 'plugins/timer')
    expect(within(sheet).getByText('from git.example.org/ana/timer')).toBeTruthy()
    expect(within(sheet).getByText(/a1b2c3d4e5f6/)).toBeTruthy()
  })

  it('installs the copy the sheet showed, with the fingerprint it showed, and says so', async () => {
    api.lookAtLink.mockResolvedValue(look())
    api.install.mockResolvedValue({ plugin: EGG_TIMER, new: none, removed: none })
    render(<Shelf />)
    openTheField()
    fireEvent.change(screen.getByRole('textbox', { name: 'The https address of its git repository' }), { target: { value: 'https://git.example.org/ana/timer.git' } })
    fireEvent.click(screen.getByRole('button', { name: 'Look at it' }))
    fireEvent.click(within(await screen.findByRole('dialog')).getByRole('button', { name: 'Install' }))

    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    expect(api.install).toHaveBeenCalledWith('0123456789abcdef0123456789abcdef', 'f'.repeat(64))
    expect(screen.getByText('Installed Egg timer.')).toBeTruthy()
    expect(shelf.refresh).toHaveBeenCalled()
  })

  it("shows the add-on's refusal as it said it, and opens no sheet", async () => {
    api.lookAtLink.mockRejectedValue(new Error('422: {"detail":"Joyfillia installs a plugin only from an https address."}'))
    render(<Shelf />)
    openTheField()
    fireEvent.change(screen.getByRole('textbox', { name: 'The https address of its git repository' }), { target: { value: 'ssh://git@git.example.org/a/b' } })
    fireEvent.click(screen.getByRole('button', { name: 'Look at it' }))

    expect(await screen.findByText('Joyfillia installs a plugin only from an https address.')).toBeTruthy()
    expect(screen.queryByRole('dialog')).toBeNull()
  })

  it('shows a sheet it cannot read with no Install', async () => {
    api.lookAtLink.mockResolvedValue(null)
    render(<Shelf />)
    openTheField()
    fireEvent.change(screen.getByRole('textbox', { name: 'The https address of its git repository' }), { target: { value: 'https://git.example.org/ana/timer.git' } })
    fireEvent.click(screen.getByRole('button', { name: 'Look at it' }))

    const sheet = await screen.findByRole('dialog')

    expect(within(sheet).queryByRole('button', { name: /Install/ })).toBeNull()
  })

  it('keeps a failed install on the sheet with its reason', async () => {
    api.lookAtLink.mockResolvedValue(look())
    api.install.mockRejectedValue(new Error('422: {"detail":"The plugin changed since you looked at it."}'))
    render(<Shelf />)
    openTheField()
    fireEvent.change(screen.getByRole('textbox', { name: 'The https address of its git repository' }), { target: { value: 'https://git.example.org/ana/timer.git' } })
    fireEvent.click(screen.getByRole('button', { name: 'Look at it' }))
    fireEvent.click(within(await screen.findByRole('dialog')).getByRole('button', { name: 'Install' }))

    expect(await within(screen.getByRole('dialog')).findByRole('alert')).toBeTruthy()
    expect(screen.getByText('The plugin changed since you looked at it.')).toBeTruthy()
  })
})

describe('Look for an update', () => {
  const menuOf = (name: string) => {
    fireEvent.click(within(row(name)).getByRole('button', { name: `More for ${name}` }))

    return within(row(name)).getByRole('menu')
  }

  it('is in the menu only of a plugin installed from a link', () => {
    render(<Shelf />)

    expect(within(menuOf('Egg timer')).getByRole('menuitem', { name: 'Look for an update' })).toBeTruthy()
    expect(within(menuOf('Notepad')).queryByRole('menuitem', { name: 'Look for an update' })).toBeNull()
  })

  it('says when the plugin is up to date, with its commit', async () => {
    api.lookForUpdate.mockResolvedValue({ upToDate: true, commit: COMMIT })
    render(<Shelf />)
    fireEvent.click(within(menuOf('Egg timer')).getByRole('menuitem', { name: 'Look for an update' }))

    expect(await screen.findByText('Egg timer is up to date (commit a1b2c3d4e5f6).')).toBeTruthy()
    expect(api.lookForUpdate).toHaveBeenCalledWith('egg-timer')
    expect(screen.queryByRole('dialog')).toBeNull()
  })

  it('shows the sheet of a newer commit, with the reach that is new marked', async () => {
    api.lookForUpdate.mockResolvedValue({
      upToDate: false,
      look: look({ version: '1.1.0', updateOf: '1.0.0', reach: { ...none, network: ['api.example.com'] }, added: { ...none, network: ['api.example.com'] } })
    })
    render(<Shelf />)
    fireEvent.click(within(menuOf('Egg timer')).getByRole('menuitem', { name: 'Look for an update' }))

    const sheet = await screen.findByRole('dialog')

    expect(within(sheet).getByText('New since the version you have')).toBeTruthy()
  })
})
