import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { AppCall, ConnectedApp, OfferedTool } from '../apps/client'

const api = vi.hoisted(() => ({ save: vi.fn(), remove: vi.fn(), offered: vi.fn(), calls: vi.fn() }))

vi.mock('../apps/client', async importOriginal => ({ ...(await importOriginal<object>()), appsApi: api }))
vi.mock('../face', () => ({ AgentFace: () => null }))
vi.mock('../hermes', () => ({ useAgents: () => ({ agents: [], reach: {} }) }))

import { actionName, AppDialog, rowsOf } from './AppDialog'

const WORK: ConnectedApp = {
  entry: 'joybot_address_4',
  kind: 'address',
  name: 'Work mail',
  address: 'https://mail.example/mcp',
  level: 'write',
  askChanges: true,
  agents: ['mutoni', 'stella'],
  actions: [
    { tool: 'search_mail', shown: 'search_mail', readOnly: true, reads: true, spends: false, on: true, asks: true },
    { tool: 'draft_reply', shown: 'draft_reply', readOnly: false, reads: false, spends: false, on: true, asks: false },
    { tool: 'send', shown: 'send', readOnly: false, reads: false, spends: false, on: true, asks: true },
    { tool: 'delete_message', shown: 'delete_message', readOnly: false, reads: false, spends: false, on: false, asks: true }
  ],
  signedIn: { mutoni: true, stella: true },
  addedAt: '2026-11-23T08:00:00Z',
  savedAt: '2026-11-23T08:00:00Z'
}

const NAMES = { mutoni: 'Mutoni', stella: 'Stella', teta: 'Teta' }

const offered = (tool: string, over: Partial<OfferedTool> = {}): OfferedTool => ({
  tool,
  shown: tool,
  description: '',
  readOnly: false,
  reads: false,
  spends: false,
  on: false,
  ...over
})

const call = (agent: string, tool: string, minute: number, outcome = 'allowed'): AppCall => ({
  tool,
  shown: tool,
  agent,
  at: `2026-11-24T18:${String(minute).padStart(2, '0')}:00Z`,
  outcome
})

const actionRow = (tool: string) => document.querySelector(`[data-joy-action="${tool}"]`) as HTMLElement

function open(app = WORK) {
  const onDone = vi.fn()
  const onClose = vi.fn()

  render(<AppDialog app={app} names={NAMES} onClose={onClose} onDone={onDone} />)

  return { onDone, onClose }
}

beforeEach(() => {
  Object.values(api).forEach(fn => fn.mockReset())
  api.offered.mockResolvedValue(WORK.actions.map(one => offered(one.tool, { readOnly: one.readOnly, reads: one.reads, on: one.on })))
  api.calls.mockResolvedValue([call('mutoni', 'search_mail', 30), call('mutoni', 'search_mail', 31), call('stella', 'draft_reply', 40), call('stella', 'send', 41, 'asked')])
  api.save.mockResolvedValue(WORK)
  api.remove.mockResolvedValue(undefined)
})

afterEach(cleanup)

describe('the dialog of one app (JF-19)', () => {
  it('shows the level with its note, the switch, who may use it and the actions with their marks', async () => {
    open()
    const dialog = screen.getByRole('dialog', { name: 'Work mail' })

    expect(within(dialog).getByText('added 23 November')).toBeTruthy()
    expect(within(dialog).getByRole('tab', { name: 'Read and write' }).getAttribute('aria-selected')).toBe('true')
    expect(within(dialog).getByText('Your Agents may look, search and draft. Nothing leaves without you.')).toBeTruthy()
    expect(within(dialog).getByRole('switch', { name: 'Ask before it changes anything' }).getAttribute('aria-checked')).toBe('true')
    expect(within(dialog).getByRole('button', { name: 'Take Mutoni off' })).toBeTruthy()
    expect(within(dialog).getByRole('button', { name: 'Take Stella off' })).toBeTruthy()

    await waitFor(() => expect(api.offered).toHaveBeenCalledWith(WORK.entry, 'mutoni'))
    expect(within(actionRow('search_mail')).getByText('Search mail')).toBeTruthy()
    expect(within(actionRow('search_mail')).getByText('reads')).toBeTruthy()
    expect(within(actionRow('search_mail')).queryByText('asks')).toBeNull()
    expect(within(actionRow('send')).getByText('changes')).toBeTruthy()
    expect(within(actionRow('send')).getByRole('button', { name: 'Whether Send asks first' }).textContent).toBe('asks')
    expect(within(actionRow('draft_reply')).getByRole('button', { name: 'Whether Draft reply asks first' }).textContent).toBe('does not ask')
    expect(within(actionRow('delete_message')).getByRole('switch').getAttribute('aria-checked')).toBe('false')
  })

  it('saves the level, the switch, who may use it and every action, whole, through the door', async () => {
    const { onDone } = open()
    await waitFor(() => expect(api.offered).toHaveBeenCalled())

    fireEvent.click(screen.getByRole('tab', { name: 'Everything' }))
    expect(screen.getByText('Your Agents may also pay. Paying always asks.')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Take Stella off' }))
    fireEvent.click(screen.getByRole('button', { name: '+ Add' }))
    fireEvent.click(screen.getByRole('button', { name: 'Teta' }))
    fireEvent.click(within(actionRow('send')).getByRole('button', { name: 'Whether Send asks first' }))
    fireEvent.click(within(actionRow('delete_message')).getByRole('switch'))
    fireEvent.click(screen.getByRole('button', { name: 'Save' }))

    expect(api.save).toHaveBeenCalledWith(WORK, {
      level: 'everything',
      askChanges: true,
      agents: ['mutoni', 'teta'],
      actions: [
        { tool: 'search_mail', readOnly: true, on: true, asks: true },
        { tool: 'draft_reply', readOnly: false, on: true, asks: false },
        { tool: 'send', readOnly: false, on: true, asks: false },
        { tool: 'delete_message', readOnly: false, on: true, asks: true }
      ]
    })
    await waitFor(() => expect(onDone).toHaveBeenCalled())
  })

  it('never lets "asks" be taken off an action that spends', async () => {
    api.offered.mockResolvedValue([offered('buy_stamps', { spends: true })])
    open({ ...WORK, actions: [] })

    const asks = await waitFor(() => within(actionRow('buy_stamps')).getByRole('button', { name: 'Whether Buy stamps asks first' }))
    expect((asks as HTMLButtonElement).disabled).toBe(true)
    expect(asks.textContent).toBe('asks')
  })

  it('hides "asks" when the switch is off: a change then goes through, as the add-on rules', async () => {
    open()
    await waitFor(() => expect(api.offered).toHaveBeenCalled())
    fireEvent.click(screen.getByRole('switch', { name: 'Ask before it changes anything' }))

    expect(within(actionRow('send')).queryByRole('button', { name: 'Whether Send asks first' })).toBeNull()
  })

  it('brings in what the app offers now with the marks and the on of the door, a new action off', async () => {
    api.offered.mockResolvedValue([
      offered('search_mail', { readOnly: false, reads: false, on: false }), // re-marked by the server since the save
      offered('archive\u200bthread', { shown: 'archive[U+200B]thread' })
    ])
    open()

    await waitFor(() => expect(actionRow('archive\u200bthread')).toBeTruthy())
    expect(actionRow('archive\u200bthread').textContent).toContain('Archive[U+200B]thread')
    expect(within(actionRow('archive\u200bthread')).getByRole('switch').getAttribute('aria-checked')).toBe('false')
    expect(within(actionRow('search_mail')).getByText('changes')).toBeTruthy()
    expect(within(actionRow('search_mail')).getByRole('switch').getAttribute('aria-checked')).toBe('false')
  })

  it('shows the door’s words when the app cannot be reached, and keeps the saved list', async () => {
    api.offered.mockRejectedValue({ refusal: 'Joyfillia could not reach this app just now. Check that this Agent is signed in, then try again.' })
    open()

    expect(await screen.findByText(/could not reach this app just now/)).toBeTruthy()
    expect(actionRow('send')).toBeTruthy()
  })

  it('lists what was done, three first, then all, with who, which action, when and how it went', async () => {
    open()

    expect(await screen.findAllByText(/^Mutoni: Search mail · /)).toHaveLength(2)
    expect(screen.getAllByText(/^(Mutoni|Stella): /)).toHaveLength(3)
    fireEvent.click(screen.getByRole('button', { name: 'See all' }))
    expect(screen.getByText(/^Stella: Send · .* · asked you$/)).toBeTruthy()
  })

  it('removes the app only after the Owner says so again', async () => {
    const { onDone } = open()

    fireEvent.click(screen.getByRole('button', { name: 'Remove this app' }))
    expect(api.remove).not.toHaveBeenCalled()
    fireEvent.click(within(screen.getByRole('dialog', { name: 'Remove Work mail?' })).getByRole('button', { name: 'Remove' }))

    expect(api.remove).toHaveBeenCalledWith(WORK)
    await waitFor(() => expect(onDone).toHaveBeenCalled())
  })

  it('shows a refused save in the door’s own words and keeps the dialog', async () => {
    api.save.mockRejectedValue({ refusal: 'Each action has its tool, its read-only mark, on and asks, and nothing else.' })
    const { onDone } = open()

    fireEvent.click(screen.getByRole('button', { name: 'Save' }))

    expect((await screen.findByRole('alert')).textContent).toBe('Each action has its tool, its read-only mark, on and asks, and nothing else.')
    expect(onDone).not.toHaveBeenCalled()
  })

  it('reads no actions for Mail until it can connect (brief 186)', async () => {
    open({ ...WORK, kind: 'mail', name: 'work', address: null, actions: [], signedIn: { mutoni: null } })

    expect(screen.getByRole('dialog', { name: 'Mail (work)' })).toBeTruthy()
    expect(screen.getByText('The list of actions comes once an Agent is signed in.')).toBeTruthy()
    expect(api.offered).not.toHaveBeenCalled()
  })
})

describe('helpers', () => {
  it('names an action the way a person reads it', () => {
    expect(actionName('search_mail')).toBe('Search mail')
    expect(actionName('read-a-message')).toBe('Read a message')
  })

  it('keeps a saved action the app no longer offers as it was saved', () => {
    expect(rowsOf(WORK, [offered('search_mail', { readOnly: true, reads: true, on: true })]).map(row => row.tool)).toEqual([
      'search_mail',
      'draft_reply',
      'send',
      'delete_message'
    ])
  })
})
