import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { GwizaAgent } from '../agents'
import type { Spend } from '../books/api'

const books = vi.hoisted(() => ({ useSpend: vi.fn(), refresh: vi.fn(), setBudgets: vi.fn() }))
const keys = vi.hoisted(() => ({ agentMail: vi.fn(), setAgentMail: vi.fn(), removeAgentMail: vi.fn() }))
const hermes = vi.hoisted(() => ({ useAgents: vi.fn(), goTo: vi.fn() }))

vi.mock('../books/useBooks', () => ({ useSpend: books.useSpend }))
vi.mock('../books/api', () => ({ booksApi: { setBudgets: books.setBudgets } }))
vi.mock('../brain/api', () => ({
  // The engine's sentence rides on the error in these tests.
  refusal: (error: unknown) => (error as { refusal?: string } | null)?.refusal ?? null
}))
vi.mock('../settings/keys', () => ({ keysApi: keys }))
vi.mock('../hermes', () => hermes)

import { Settings } from './Settings'

const agent = (id: string, name: string, mascot: GwizaAgent['mascot'] = 'keza'): GwizaAgent => ({
  id,
  name,
  role: '',
  mascot,
  workspace: null,
  status: '',
  state: 'idle',
  lastActive: '',
  chatSessionId: null
})

const STAFF = [agent('default', 'Gwiza', 'gwiza'), agent('keza', 'Keza'), agent('teta', 'Teta', 'teta')]

const spend = (over: Partial<Spend> = {}): Spend => ({
  company: 0.42,
  byAgent: { keza: 0.3, default: 0.12 },
  unpricedCalls: 0,
  unpricedModels: [],
  unpricedByAgent: {},
  budgets: { companyPerDay: 2, agentPerDay: 1 },
  reached: null,
  pausedAgents: [],
  ...over
})

function show(current: null | Spend = spend(), unreachable = false) {
  books.useSpend.mockReturnValue({ spend: current, unreachable, refresh: books.refresh })

  return render(<Settings />)
}

const budgets = () => within(screen.getByRole('region', { name: 'Budgets' }))
const email = () => within(screen.getByRole('region', { name: 'Agent email' }))
const companyField = () => budgets().getByLabelText('Whole Company, per day') as HTMLInputElement
const agentField = () => budgets().getByLabelText('Each Agent, per day') as HTMLInputElement
const keyField = (name: string) => email().getByLabelText(`AgentMail key for ${name}`) as HTMLInputElement
const row = (name: string) => within(email().getByRole('listitem', { name }))

beforeEach(() => {
  vi.clearAllMocks()
  hermes.useAgents.mockReturnValue({ agents: STAFF, reach: 'ready' })
  keys.agentMail.mockImplementation(async (id: string) => id === 'keza')
  keys.setAgentMail.mockResolvedValue(undefined)
  keys.removeAgentMail.mockResolvedValue(undefined)
  books.setBudgets.mockResolvedValue({ companyPerDay: 2, agentPerDay: 1 })
})

afterEach(cleanup)

describe('Budgets', () => {
  it('shows the two Budgets as they are set', () => {
    show()

    expect(companyField().value).toBe('2.00')
    expect(agentField().value).toBe('1.00')
  })

  it("shows today's spending against each Budget, per Agent by name", () => {
    show()

    expect(budgets().getByText('Whole Company')).toBeTruthy()
    expect(budgets().getByText('$0.42 of $2.00')).toBeTruthy()
    expect(within(budgets().getByRole('listitem', { name: 'Keza' })).getByText('$0.30 of $1.00')).toBeTruthy()
    expect(within(budgets().getByRole('listitem', { name: 'Gwiza' })).getByText('$0.12 of $1.00')).toBeTruthy()
    expect(within(budgets().getByRole('listitem', { name: 'Teta' })).getByText('$0.00 of $1.00')).toBeTruthy()
    expect(budgets().getByRole('progressbar', { name: 'Keza' }).getAttribute('aria-valuenow')).toBe('0.3')
  })

  it('saves a changed Budget and shows the new amount', async () => {
    books.setBudgets.mockResolvedValue({ companyPerDay: 3.5, agentPerDay: 1 })
    show()

    fireEvent.change(companyField(), { target: { value: '3.5' } })
    fireEvent.click(budgets().getByRole('button', { name: 'Save Whole Company, per day' }))

    await waitFor(() => expect(books.setBudgets).toHaveBeenCalledWith({ companyPerDay: 3.5 }))
    await waitFor(() => expect(companyField().value).toBe('3.50'))
    expect(books.refresh).toHaveBeenCalled()
    expect(budgets().getByText('Saved')).toBeTruthy()
  })

  it('saves on Enter', async () => {
    show()

    fireEvent.change(agentField(), { target: { value: '0.25' } })
    fireEvent.submit(agentField().closest('form') as HTMLFormElement)

    await waitFor(() => expect(books.setBudgets).toHaveBeenCalledWith({ agentPerDay: 0.25 }))
  })

  it("shows the engine's sentence for an amount that makes no sense, and keeps what was typed", async () => {
    books.setBudgets.mockRejectedValue({ refusal: 'A Budget is an amount in dollars from $0.01 to $10,000, or empty for no limit.' })
    show()

    fireEvent.change(companyField(), { target: { value: 'lots' } })
    fireEvent.click(budgets().getByRole('button', { name: 'Save Whole Company, per day' }))

    expect(await budgets().findByText('A Budget is an amount in dollars from $0.01 to $10,000, or empty for no limit.')).toBeTruthy()
    expect(books.setBudgets).toHaveBeenCalledWith({ companyPerDay: 'lots' })
    expect(companyField().value).toBe('lots')
  })

  it('says a save failed when the engine could not be reached, and keeps what was typed', async () => {
    books.setBudgets.mockRejectedValue(new Error('network'))
    show()

    fireEvent.change(companyField(), { target: { value: '4' } })
    fireEvent.click(budgets().getByRole('button', { name: 'Save Whole Company, per day' }))

    expect(await budgets().findByText("That didn't save. Try again.")).toBeTruthy()
    expect(companyField().value).toBe('4')
  })

  it('removes a Budget with "No limit" and says there is none', async () => {
    books.setBudgets.mockResolvedValue({ companyPerDay: 2, agentPerDay: null })
    const view = show()

    fireEvent.click(budgets().getByRole('button', { name: 'No limit for Each Agent, per day' }))

    await waitFor(() => expect(books.setBudgets).toHaveBeenCalledWith({ agentPerDay: null }))

    books.useSpend.mockReturnValue({ spend: spend({ budgets: { companyPerDay: 2, agentPerDay: null } }), unreachable: false, refresh: books.refresh })
    view.rerender(<Settings />)

    expect(agentField().value).toBe('')
    expect(budgets().getByText('No limit is set.')).toBeTruthy()
    expect(within(budgets().getByRole('listitem', { name: 'Keza' })).getByText('$0.30 today')).toBeTruthy()
    expect(budgets().queryByRole('progressbar', { name: 'Keza' })).toBeNull()
  })

  it('does not take what the Owner is typing away when the amounts refresh', () => {
    const view = show()

    fireEvent.change(companyField(), { target: { value: '7' } })
    books.useSpend.mockReturnValue({ spend: spend({ company: 0.5 }), unreachable: false, refresh: books.refresh })
    view.rerender(<Settings />)

    expect(companyField().value).toBe('7')
    expect(budgets().getByText('$0.50 of $2.00')).toBeTruthy()
  })

  it('says how many calls could not be priced, and which models, instead of counting them as nothing', () => {
    show(spend({ unpricedCalls: 3, unpricedModels: ['x/unknown', 'y/new'] }))

    expect(budgets().getByText('3 calls today could not be priced (x/unknown, y/new). They are not counted.')).toBeTruthy()
  })

  it('never shows $0.00 for an Agent whose calls could not be priced', () => {
    show(spend({ company: 0.3, byAgent: { keza: 0.3 }, unpricedCalls: 3, unpricedModels: ['x/unknown'], unpricedByAgent: { teta: 2, keza: 1 } }))

    expect(within(budgets().getByRole('listitem', { name: 'Teta' })).getByText('2 calls not priced of $1.00')).toBeTruthy()
    expect(within(budgets().getByRole('listitem', { name: 'Keza' })).getByText('$0.30 + 1 not priced of $1.00')).toBeTruthy()
    expect(within(budgets().getByRole('listitem', { name: 'Gwiza' })).getByText('$0.00 of $1.00')).toBeTruthy()
    expect(budgets().getByText('$0.30 + 3 not priced of $2.00')).toBeTruthy()
  })

  it('says which Budget is used up', () => {
    show(spend({ company: 2.03, reached: { which: 'company', budget: 2, spent: 2.03 }, pausedAgents: ['default', 'keza', 'teta'] }))

    expect(budgets().getByText("Today's Company Budget is used up.")).toBeTruthy()
  })

  it('never shows a dollar figure while spending is not known', () => {
    const { container } = show(null)

    expect(budgets().getByText('Reading spending…')).toBeTruthy()
    expect(container.textContent).not.toContain('$')
    expect(budgets().queryByRole('textbox')).toBeNull()
  })

  it('says spending cannot be read instead of showing zero', () => {
    const { container } = show(null, true)

    expect(budgets().getByText('Spending cannot be read right now.')).toBeTruthy()
    expect(container.textContent).not.toContain('$')
  })

  it('says the amounts are estimates', () => {
    show()

    expect(budgets().getByText("Amounts are estimates from each model's list price, not your provider's bill.")).toBeTruthy()
  })
})

describe('Agent email', () => {
  it('says which Agents have an email key without ever showing one', async () => {
    show()

    expect(await row('Keza').findByText('Has a key')).toBeTruthy()
    expect(await row('Gwiza').findByText('No key yet')).toBeTruthy()
    expect(keys.agentMail.mock.calls.map(call => call[0]).sort()).toEqual(['default', 'keza', 'teta'])
    expect(keyField('Keza').value).toBe('')
    expect(keyField('Keza').type).toBe('password')
  })

  it('hands a typed key to the engine for that Agent only and empties the field', async () => {
    const { container } = show()
    await row('Gwiza').findByText('No key yet')

    fireEvent.change(keyField('Gwiza'), { target: { value: 'am_live_abc' } })
    fireEvent.click(row('Gwiza').getByRole('button', { name: 'Save' }))

    await waitFor(() => expect(keys.setAgentMail).toHaveBeenCalledWith('default', 'am_live_abc'))
    expect(keys.setAgentMail).toHaveBeenCalledTimes(1)
    await waitFor(() => expect(keyField('Gwiza').value).toBe(''))
    expect(await row('Gwiza').findByText('Has a key')).toBeTruthy()
    expect(container.textContent).not.toContain('am_live_abc')
  })

  it('refuses an empty key', async () => {
    show()
    await row('Gwiza').findByText('No key yet')

    fireEvent.submit(keyField('Gwiza').closest('form') as HTMLFormElement)

    expect(await row('Gwiza').findByText('Paste a key first.')).toBeTruthy()
    expect(keys.setAgentMail).not.toHaveBeenCalled()
  })

  it('says so when the engine refuses the key, and keeps the field', async () => {
    keys.setAgentMail.mockRejectedValue(new Error('the engine did not save the email key'))
    show()
    await row('Gwiza').findByText('No key yet')

    fireEvent.change(keyField('Gwiza'), { target: { value: 'am_live_abc' } })
    fireEvent.click(row('Gwiza').getByRole('button', { name: 'Save' }))

    expect(await row('Gwiza').findByText("The engine didn't take that key. Try again.")).toBeTruthy()
    expect(keyField('Gwiza').value).toBe('am_live_abc')
    expect(row('Gwiza').getByText('No key yet')).toBeTruthy()
  })

  it('removes a key', async () => {
    show()
    await row('Keza').findByText('Has a key')

    fireEvent.click(row('Keza').getByRole('button', { name: 'Remove' }))

    await waitFor(() => expect(keys.removeAgentMail).toHaveBeenCalledWith('keza'))
    expect(await row('Keza').findByText('No key yet')).toBeTruthy()
    expect(row('Keza').queryByRole('button', { name: 'Remove' })).toBeNull()
  })

  it('offers Remove only where there is a key', async () => {
    show()
    await row('Keza').findByText('Has a key')

    expect(row('Gwiza').queryByRole('button', { name: 'Remove' })).toBeNull()
    expect(row('Keza').getByRole('button', { name: 'Replace' })).toBeTruthy()
  })

  it("says it can't tell when the engine does not answer, instead of saying there is no key", async () => {
    keys.agentMail.mockRejectedValue(new Error('network'))
    show()

    expect(await row('Keza').findByText("Can't tell right now")).toBeTruthy()
    expect(row('Keza').queryByText('No key yet')).toBeNull()
  })
})

describe('Settings', () => {
  it('links to the model and key settings', () => {
    show()

    fireEvent.click(screen.getByRole('button', { name: 'Open engine settings' }))

    expect(hermes.goTo).toHaveBeenCalledWith('/settings?tab=keys')
  })
})
