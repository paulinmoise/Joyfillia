import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { AppCall, CatalogApp, ConnectedApp } from '../apps/client'

const api = vi.hoisted(() => ({
  list: vi.fn(),
  catalog: vi.fn(),
  add: vi.fn(),
  save: vi.fn(),
  remove: vi.fn(),
  offered: vi.fn(),
  calls: vi.fn(),
  signIn: vi.fn(),
  signInState: vi.fn(),
  cancelSignIn: vi.fn()
}))

const hermes = vi.hoisted(() => ({ useAgents: vi.fn() }))

vi.mock('../apps/client', async importOriginal => ({ ...(await importOriginal<object>()), appsApi: api }))
vi.mock('../hermes', () => hermes)
vi.mock('../face', () => ({ AgentFace: () => null }))

import { appLine, ConnectedApps, readToday } from './ConnectedApps'

export const app = (over: Partial<ConnectedApp>): ConnectedApp => ({
  entry: 'joybot_address_1',
  kind: 'address',
  name: 'Notes',
  address: 'https://notes.example/mcp',
  level: 'write',
  askChanges: true,
  agents: ['teta'],
  actions: [],
  signedIn: { teta: true },
  addedAt: '2026-11-23T08:00:00Z',
  savedAt: '2026-11-23T08:00:00Z',
  ...over
})

const WORK = app({
  entry: 'joybot_mail_1',
  kind: 'mail',
  name: 'work',
  address: null,
  level: 'read',
  agents: ['mutoni', 'stella'],
  signedIn: { mutoni: null, stella: null },
  actions: [{ tool: 'search_mail', shown: 'search_mail', readOnly: true, reads: true, spends: false, on: true, asks: true }]
})

const HOME = app({ entry: 'joybot_address_2', name: 'Home mail', agents: ['mutoni'], signedIn: { mutoni: false } })
const NOTES = app({})

const AGENTS = [
  { id: 'mutoni', name: 'Mutoni' },
  { id: 'stella', name: 'Stella' },
  { id: 'teta', name: 'Teta' }
]

const READY: CatalogApp[] = ['Calendar', 'Drive', 'Notes', 'Tasks', 'Sheets'].map(name => ({
  name,
  description: `${name}.`,
  address: `https://${name.toLowerCase()}.example/mcp`,
  signsIn: true
}))

const today = new Date()
const calledToday = (tool: string, outcome = 'allowed'): AppCall => ({ tool, shown: tool, agent: 'mutoni', at: today.toISOString(), outcome })

beforeEach(() => {
  Object.values(api).forEach(fn => fn.mockReset())
  hermes.useAgents.mockReturnValue({ agents: AGENTS, reach: {} })
  api.list.mockResolvedValue([WORK, HOME, NOTES])
  api.catalog.mockResolvedValue(READY)
  api.calls.mockImplementation(async (entry: string) => (entry === WORK.entry ? [calledToday('search_mail'), calledToday('search_mail', 'refused')] : []))
  api.offered.mockResolvedValue([])
  api.cancelSignIn.mockResolvedValue(undefined)
  Object.defineProperty(window, 'hermesDesktop', { configurable: true, value: { openExternal: vi.fn(async () => undefined) } })
})

afterEach(cleanup)

const row = (entry: string) => document.querySelector(`[data-joy-app="${entry}"]`) as HTMLElement

describe('Your apps', () => {
  it('draws each app with its chip, its line and its level, as JF-18 does', async () => {
    render(<ConnectedApps />)

    await waitFor(() => expect(row(WORK.entry)).toBeTruthy())
    await waitFor(() => expect(within(row(WORK.entry)).getByText('Mutoni and Stella may use it · 1 thing read today')).toBeTruthy())
    expect(within(row(WORK.entry)).getByText('Mail (work)')).toBeTruthy()
    expect(within(row(WORK.entry)).getByText('Read only', { selector: 'span' })).toBeTruthy()
    expect((within(row(WORK.entry)).getByRole('combobox') as HTMLSelectElement).value).toBe('read')

    expect(within(row(HOME.entry)).getByText('Signed out')).toBeTruthy()
    expect(within(row(HOME.entry)).getByText('Sign in again to use it')).toBeTruthy()
    expect(within(row(HOME.entry)).getByRole('button', { name: 'Sign in' })).toBeTruthy()

    expect(within(row(NOTES.entry)).getByText('Working')).toBeTruthy()
    expect(within(row(NOTES.entry)).getByText('Teta may use it · asks before it changes anything')).toBeTruthy()
    expect(screen.getByText('What “Read only” means')).toBeTruthy()
  })

  it('a level chosen on the row is the Owner’s save through the door', async () => {
    api.save.mockResolvedValue(NOTES)
    render(<ConnectedApps />)
    await waitFor(() => expect(row(NOTES.entry)).toBeTruthy())

    fireEvent.change(within(row(NOTES.entry)).getByRole('combobox'), { target: { value: 'everything' } })

    expect(api.save).toHaveBeenCalledWith(NOTES, { level: 'everything' })
    await waitFor(() => expect(api.list).toHaveBeenCalledTimes(2))
  })

  it('shows the door’s refusal of a level in its own words', async () => {
    api.save.mockRejectedValue({ refusal: "An app's level is Read only, Read and write or Everything." })
    render(<ConnectedApps />)
    await waitFor(() => expect(row(NOTES.entry)).toBeTruthy())
    fireEvent.change(within(row(NOTES.entry)).getByRole('combobox'), { target: { value: 'everything' } })

    expect((await screen.findByRole('alert')).textContent).toBe("An app's level is Read only, Read and write or Everything.")
  })

  it('says so when the apps cannot be read', async () => {
    api.list.mockRejectedValue(new Error('no'))
    render(<ConnectedApps />)

    expect(await screen.findByText('Connected apps cannot be read right now.')).toBeTruthy()
  })

  it('draws a name from outside as text, never as markup', async () => {
    api.list.mockResolvedValue([app({ name: '<img src=x onerror=alert(1)>' })])
    render(<ConnectedApps />)

    expect(await screen.findByText('<img src=x onerror=alert(1)>')).toBeTruthy()
    expect(document.querySelector('img')).toBeNull()
  })

  it('counts only today’s reads that went through', () => {
    const yesterday = new Date(today.getTime() - 86_400_000 * 2).toISOString()
    const calls = [calledToday('search_mail'), { ...calledToday('search_mail'), at: yesterday }, calledToday('send', 'allowed')]

    expect(readToday(WORK, calls, today)).toBe(1)
    expect(appLine(app({ agents: [] }), {}, 0)).toBe('No Agent may use it yet · asks before it changes anything')
  })
})

describe('Add an app', () => {
  it('lists three ready apps, then all of them', async () => {
    render(<ConnectedApps />)

    expect(await screen.findByText('Calendar')).toBeTruthy()
    expect(screen.queryByText('Tasks')).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'See all 5' }))
    expect(screen.getByText('Sheets')).toBeTruthy()
  })

  it('draws a ready app’s hidden signs as the door wrote them, by their code', async () => {
    api.catalog.mockResolvedValue([{ ...READY[0], name: 'Cal[U+202E]gnp.exe' }])
    render(<ConnectedApps />)

    expect(await screen.findByText('Cal[U+202E]gnp.exe')).toBeTruthy()
  })

  it('opens the add dialog for a ready app and for an address', async () => {
    render(<ConnectedApps />)

    fireEvent.click(await screen.findByRole('button', { name: 'Add Calendar' }))
    expect(screen.getByRole('dialog', { name: 'Add Calendar' })).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Cancel' }))

    fireEvent.click(screen.getByRole('button', { name: 'Add by address' }))
    expect(screen.getByRole('dialog', { name: 'Add by address' })).toBeTruthy()
  })
})

describe('The browser and this computer', () => {
  it('draws This computer off for everyone, and nothing there can be pressed', async () => {
    render(<ConnectedApps />)

    expect(await screen.findByText('Off for everyone')).toBeTruthy()
    expect((screen.getByRole('button', { name: 'Turn on for one Agent' }) as HTMLButtonElement).disabled).toBe(true)
    expect((screen.getByRole('button', { name: 'Rules' }) as HTMLButtonElement).disabled).toBe(true)
    expect(screen.getByText('Each step asks you first. Never in a Loop.')).toBeTruthy()
  })
})

describe('Sign in', () => {
  it('shows the host first, opens only what the engine gave, and goes on once the browser is done', async () => {
    api.signIn.mockResolvedValue({ flowId: 'f1', url: 'https://auth.home.example/authorize?s=1', host: 'auth.home.example' })
    api.signInState.mockResolvedValueOnce('waiting').mockResolvedValueOnce('done')
    render(<ConnectedApps />)
    await waitFor(() => expect(row(HOME.entry)).toBeTruthy())

    fireEvent.click(within(row(HOME.entry)).getByRole('button', { name: 'Sign in' }))

    const dialog = await screen.findByRole('dialog', { name: 'Sign in to Home mail' })
    expect(api.signIn).toHaveBeenCalledWith(HOME.entry, 'mutoni')
    expect(await within(dialog).findByText('Your browser opens auth.home.example.')).toBeTruthy()
    expect(window.hermesDesktop.openExternal).not.toHaveBeenCalled()

    fireEvent.click(within(dialog).getByRole('button', { name: 'Open' }))
    expect(window.hermesDesktop.openExternal).toHaveBeenCalledWith('https://auth.home.example/authorize?s=1')

    fireEvent.click(within(dialog).getByRole('button', { name: 'Done' }))
    expect(await within(dialog).findByText('The sign-in is not finished yet.')).toBeTruthy()
    fireEvent.click(within(dialog).getByRole('button', { name: 'Done' }))

    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    expect(api.list).toHaveBeenCalledTimes(2)
  })

  it('opens nothing when the sign-in could not start, and cancels a flow left open', async () => {
    api.signIn.mockRejectedValue(new Error('not https'))
    render(<ConnectedApps />)
    await waitFor(() => expect(row(HOME.entry)).toBeTruthy())
    fireEvent.click(within(row(HOME.entry)).getByRole('button', { name: 'Sign in' }))

    expect(await screen.findByText('The sign-in did not work. Try again.')).toBeTruthy()
    expect((screen.getByRole('button', { name: 'Open' }) as HTMLButtonElement).disabled).toBe(true)
    expect(window.hermesDesktop.openExternal).not.toHaveBeenCalled()
  })
})
