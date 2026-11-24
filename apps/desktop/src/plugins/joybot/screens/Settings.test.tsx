import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { JoyAgent } from '../agents'
import type { Spend } from '../books/api'

const books = vi.hoisted(() => ({ useSpend: vi.fn(), refresh: vi.fn(), setBudgets: vi.fn() }))
const keys = vi.hoisted(() => ({ agentMail: vi.fn(), setAgentMail: vi.fn(), removeAgentMail: vi.fn() }))

const hermes = vi.hoisted(() => ({
  useAgents: vi.fn(),
  goTo: vi.fn(),
  tellEveryAgent: vi.fn(),
  sendTestEmail: vi.fn(),
  useFinishSound: vi.fn(() => true),
  setFinishSound: vi.fn()
}))

const tools = vi.hoisted(() => ({ connected: vi.fn(), setConnected: vi.fn() }))
const staff = vi.hoisted(() => ({ company: vi.fn(), setCompany: vi.fn() }))

vi.mock('../books/useBooks', () => ({ useSpend: books.useSpend }))
vi.mock('../books/api', () => ({ booksApi: { setBudgets: books.setBudgets } }))
vi.mock('../brain/api', () => ({
  // The engine's sentence rides on the error in these tests.
  refusal: (error: unknown) => (error as { refusal?: string } | null)?.refusal ?? null
}))
vi.mock('../settings/keys', () => ({ keysApi: keys }))
vi.mock('../settings/email', () => ({ emailApi: tools }))
vi.mock('../hermes', () => hermes)
vi.mock('../staff/api', () => ({ staffApi: staff }))

import { Settings } from './Settings'

const agent = (id: string, name: string, mascot: JoyAgent['mascot'] = 'frank'): JoyAgent => ({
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

const STAFF = [agent('default', 'Stella', 'stella'), agent('frank', 'Frank'), agent('teta', 'Teta', 'teta')]

const spend = (over: Partial<Spend> = {}): Spend => ({
  company: 0.42,
  byAgent: { frank: 0.3, default: 0.12 },
  unpricedCalls: 0,
  unpricedModels: [],
  unpricedByAgent: {},
  onPlanCalls: 0,
  onPlanByAgent: {},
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
  keys.agentMail.mockImplementation(async (id: string) => id === 'frank')
  keys.setAgentMail.mockResolvedValue(undefined)
  keys.removeAgentMail.mockResolvedValue(undefined)
  // Every Agent that has a key already has its email tools, unless a test says otherwise.
  tools.connected.mockResolvedValue(['default', 'frank', 'teta'])
  tools.setConnected.mockResolvedValue(false)
  hermes.sendTestEmail.mockResolvedValue(undefined)
  books.setBudgets.mockResolvedValue({ companyPerDay: 2, agentPerDay: 1 })
  staff.company.mockResolvedValue({ name: 'Kigali Bakes', owner: 'Moses', ownerEmail: '' })
  staff.setCompany.mockImplementation(async (change: object) => ({ name: 'Kigali Bakes', owner: 'Moses', ownerEmail: '', ...change }))
  hermes.tellEveryAgent.mockResolvedValue({ default: 'told', frank: 'told', teta: 'told' })
})

const company = () => within(screen.getByRole('region', { name: 'Your Company' }))
const companyName = () => company().getByLabelText("Your Company's name") as HTMLInputElement
const ownerName = () => company().getByLabelText('Your name') as HTMLInputElement
const ownerEmail = () => company().getByLabelText('Where your Agents email you') as HTMLInputElement
const saveCompany = () => company().getByRole('button', { name: 'Save' }) as HTMLButtonElement

describe('Your Company', () => {
  it('shows the names the Company has', async () => {
    show()

    await waitFor(() => expect(companyName().value).toBe('Kigali Bakes'))
    expect(ownerName().value).toBe('Moses')
    expect(ownerEmail().value).toBe('')
  })

  it('saves what was typed, then tells every Agent', async () => {
    show()
    await waitFor(() => expect(companyName().value).toBe('Kigali Bakes'))

    fireEvent.change(companyName(), { target: { value: 'Kigali Bakes Ltd' } })
    fireEvent.change(ownerEmail(), { target: { value: 'moses@example.com' } })
    fireEvent.click(saveCompany())

    await waitFor(() => expect(company().getByRole('status').textContent).toBe('Saved'))
    expect(staff.setCompany).toHaveBeenCalledWith({ name: 'Kigali Bakes Ltd', owner: 'Moses', ownerEmail: 'moses@example.com' })
    expect(hermes.tellEveryAgent).toHaveBeenCalledWith(['default', 'frank', 'teta'])
  })

  it("shows the engine's reason for a refused address, and tells no Agent", async () => {
    staff.setCompany.mockRejectedValue({ refusal: 'That does not look like an email address.' })
    show()
    await waitFor(() => expect(companyName().value).toBe('Kigali Bakes'))

    fireEvent.change(ownerEmail(), { target: { value: 'moses' } })
    fireEvent.click(saveCompany())

    await waitFor(() => expect(company().getByRole('alert').textContent).toBe('That does not look like an email address.'))
    expect(hermes.tellEveryAgent).not.toHaveBeenCalled()
  })

  it('names the Agents that could not be told', async () => {
    hermes.tellEveryAgent.mockResolvedValue({ default: 'told', frank: 'failed', teta: 'owners-own' })
    show()
    await waitFor(() => expect(companyName().value).toBe('Kigali Bakes'))

    fireEvent.click(saveCompany())

    await waitFor(() =>
      expect(company().getByRole('status').textContent).toBe('Saved, but Frank could not be told yet. Save again to retry.')
    )
  })

  it('says so when the names cannot be read, and offers nothing to save', async () => {
    staff.company.mockRejectedValue(new Error('offline'))
    show()

    await waitFor(() => expect(company().getByRole('status').textContent).toBe("Your Company's names cannot be read right now."))
    expect(company().queryByRole('button', { name: 'Save' })).toBeNull()
  })

  it('does not save twice while a save is under way', async () => {
    staff.setCompany.mockReturnValue(new Promise(() => {}))
    show()
    await waitFor(() => expect(companyName().value).toBe('Kigali Bakes'))

    fireEvent.click(saveCompany())
    fireEvent.click(saveCompany())

    expect(staff.setCompany).toHaveBeenCalledTimes(1)
  })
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
    expect(within(budgets().getByRole('listitem', { name: 'Frank' })).getByText('$0.30 of $1.00')).toBeTruthy()
    expect(within(budgets().getByRole('listitem', { name: 'Stella' })).getByText('$0.12 of $1.00')).toBeTruthy()
    expect(within(budgets().getByRole('listitem', { name: 'Teta' })).getByText('$0.00 of $1.00')).toBeTruthy()
    expect(budgets().getByRole('progressbar', { name: 'Frank' }).getAttribute('aria-valuenow')).toBe('0.3')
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
    expect(within(budgets().getByRole('listitem', { name: 'Frank' })).getByText('$0.30 today')).toBeTruthy()
    expect(budgets().queryByRole('progressbar', { name: 'Frank' })).toBeNull()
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
    show(spend({ company: 0.3, byAgent: { frank: 0.3 }, unpricedCalls: 3, unpricedModels: ['x/unknown'], unpricedByAgent: { teta: 2, frank: 1 } }))

    expect(within(budgets().getByRole('listitem', { name: 'Teta' })).getByText('2 calls not priced of $1.00')).toBeTruthy()
    expect(within(budgets().getByRole('listitem', { name: 'Frank' })).getByText('$0.30 + 1 not priced of $1.00')).toBeTruthy()
    expect(within(budgets().getByRole('listitem', { name: 'Stella' })).getByText('$0.00 of $1.00')).toBeTruthy()
    expect(budgets().getByText('$0.30 + 3 not priced of $2.00')).toBeTruthy()
  })

  it('says which Budget is used up', () => {
    show(spend({ company: 2.03, reached: { which: 'company', budget: 2, spent: 2.03 }, pausedAgents: ['default', 'frank', 'teta'] }))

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

    expect(await row('Frank').findByText('Has a key')).toBeTruthy()
    expect(await row('Stella').findByText('No key yet')).toBeTruthy()
    expect(keys.agentMail.mock.calls.map(call => call[0]).sort()).toEqual(['default', 'frank', 'teta'])
    expect(keyField('Frank').value).toBe('')
    expect(keyField('Frank').type).toBe('password')
  })

  it('hands a typed key to the engine for that Agent only and empties the field', async () => {
    const { container } = show()
    await row('Stella').findByText('No key yet')

    fireEvent.change(keyField('Stella'), { target: { value: 'am_live_abc' } })
    fireEvent.click(row('Stella').getByRole('button', { name: 'Save' }))

    await waitFor(() => expect(keys.setAgentMail).toHaveBeenCalledWith('default', 'am_live_abc'))
    expect(keys.setAgentMail).toHaveBeenCalledTimes(1)
    await waitFor(() => expect(keyField('Stella').value).toBe(''))
    expect(await row('Stella').findByText('Has a key')).toBeTruthy()
    expect(container.textContent).not.toContain('am_live_abc')
  })

  it('refuses an empty key', async () => {
    show()
    await row('Stella').findByText('No key yet')

    fireEvent.submit(keyField('Stella').closest('form') as HTMLFormElement)

    expect(await row('Stella').findByText('Paste a key first.')).toBeTruthy()
    expect(keys.setAgentMail).not.toHaveBeenCalled()
  })

  it('says so when the engine refuses the key, and keeps the field', async () => {
    keys.setAgentMail.mockRejectedValue(new Error('the engine did not save the email key'))
    show()
    await row('Stella').findByText('No key yet')

    fireEvent.change(keyField('Stella'), { target: { value: 'am_live_abc' } })
    fireEvent.click(row('Stella').getByRole('button', { name: 'Save' }))

    expect(await row('Stella').findByText("The engine didn't take that key. Try again.")).toBeTruthy()
    expect(keyField('Stella').value).toBe('am_live_abc')
    expect(row('Stella').getByText('No key yet')).toBeTruthy()
  })

  it('removes a key', async () => {
    show()
    await row('Frank').findByText('Has a key')

    fireEvent.click(row('Frank').getByRole('button', { name: 'Remove' }))

    await waitFor(() => expect(keys.removeAgentMail).toHaveBeenCalledWith('frank'))
    expect(await row('Frank').findByText('No key yet')).toBeTruthy()
    expect(row('Frank').queryByRole('button', { name: 'Remove' })).toBeNull()
  })

  it('offers Remove only where there is a key', async () => {
    show()
    await row('Frank').findByText('Has a key')

    expect(row('Stella').queryByRole('button', { name: 'Remove' })).toBeNull()
    expect(row('Frank').getByRole('button', { name: 'Replace' })).toBeTruthy()
  })

  it("says it can't tell when the engine does not answer, instead of saying there is no key", async () => {
    keys.agentMail.mockRejectedValue(new Error('network'))
    show()

    expect(await row('Frank').findByText("Can't tell right now")).toBeTruthy()
    expect(row('Frank').queryByText('No key yet')).toBeNull()
  })
})

describe('Settings', () => {
  it('links to the model and key settings', () => {
    show()

    fireEvent.click(screen.getByRole('button', { name: 'Open engine settings' }))

    expect(hermes.goTo).toHaveBeenCalledWith('/settings?tab=providers&pview=keys')
  })
})

describe('calls on a plan', () => {
  it('says in one line that a Budget does not count plan calls', () => {
    show(spend({ onPlanCalls: 12, onPlanByAgent: { frank: 12 } }))

    expect(budgets().getByText('12 calls today were made on your plan. They are in no Budget: the plan has its own limits.')).toBeTruthy()
    expect(budgets().getByText('$0.30 + 12 on your plan of $1.00')).toBeTruthy()
  })

  it('says nothing about plans when no call was made on one', () => {
    show()

    expect(budgets().queryByText(/on your plan/)).toBeNull()
  })
})

describe("an Agent's email tools", () => {
  it('gives an Agent its email tools once its key is saved', async () => {
    const order: string[] = []

    keys.setAgentMail.mockImplementation(async () => void order.push('key'))
    tools.setConnected.mockImplementation(async () => (order.push('tools'), true))
    show()
    await row('Stella').findByText('No key yet')

    fireEvent.change(keyField('Stella'), { target: { value: 'am_live_abc' } })
    fireEvent.click(row('Stella').getByRole('button', { name: 'Save' }))

    await row('Stella').findByText('Has a key')
    expect(order).toEqual(['key', 'tools'])
    expect(tools.setConnected).toHaveBeenCalledWith('default', true)
  })

  it('says when the tools arrive, when they were only just given', async () => {
    tools.setConnected.mockResolvedValue(true)
    show()
    await row('Stella').findByText('No key yet')

    fireEvent.change(keyField('Stella'), { target: { value: 'am_live_abc' } })
    fireEvent.click(row('Stella').getByRole('button', { name: 'Save' }))

    expect((await row('Stella').findByRole('status')).textContent).toBe(
      'Saved. Stella can use email. If Stella is at work right now, its email tools arrive once it has rested.'
    )
  })

  it('says only Saved when the Agent had its tools already', async () => {
    show()
    await row('Frank').findByText('Has a key')

    fireEvent.change(keyField('Frank'), { target: { value: 'am_live_new' } })
    fireEvent.click(row('Frank').getByRole('button', { name: 'Replace' }))

    expect((await row('Frank').findByRole('status')).textContent).toBe('Saved')
  })

  it('says so when the key was saved and the email tools could not be given', async () => {
    tools.setConnected.mockRejectedValue(new Error('the settings could not be written'))
    show()
    await row('Stella').findByText('No key yet')

    fireEvent.change(keyField('Stella'), { target: { value: 'am_live_abc' } })
    fireEvent.click(row('Stella').getByRole('button', { name: 'Save' }))

    expect((await row('Stella').findByRole('alert')).textContent).toBe(
      "The key is saved, but Stella couldn't be given its email tools. Save the key again to retry."
    )
    // The key is with the engine all the same, and the field is empty.
    expect(await row('Stella').findByText('Has a key')).toBeTruthy()
    expect(keyField('Stella').value).toBe('')
  })

  it('takes the email tools away when the key is removed', async () => {
    show()
    await row('Frank').findByText('Has a key')

    fireEvent.click(row('Frank').getByRole('button', { name: 'Remove' }))

    await row('Frank').findByText('No key yet')
    expect(tools.setConnected).toHaveBeenCalledWith('frank', false)
  })

  it('gives the tools to an Agent that has a key and no tools yet, and to nobody else', async () => {
    keys.agentMail.mockImplementation(async (id: string) => id !== 'default')
    tools.connected.mockResolvedValue(['teta'])
    show()

    await waitFor(() => expect(tools.setConnected).toHaveBeenCalledWith('frank', true))
    expect(tools.setConnected).toHaveBeenCalledTimes(1)
  })

  it('gives no tools to an Agent whose hiring is not finished', async () => {
    hermes.useAgents.mockReturnValue({ agents: [...STAFF.slice(0, 2), { ...STAFF[2], hiring: { workspaceId: null } }], reach: 'ready' })
    keys.agentMail.mockResolvedValue(true)
    tools.connected.mockResolvedValue([])
    show()

    await waitFor(() => expect(tools.setConnected).toHaveBeenCalledTimes(2))
    expect(tools.setConnected.mock.calls.map(call => call[0]).sort()).toEqual(['default', 'frank'])
  })

  it('gives nobody tools while it cannot tell who has them', async () => {
    tools.connected.mockRejectedValue(new Error('the engine did not answer'))
    show()
    await row('Frank').findByText('Has a key')

    expect(tools.setConnected).not.toHaveBeenCalled()
  })

  it('asks an Agent to send a test email to its own inbox', async () => {
    show()
    await row('Frank').findByText('Has a key')

    fireEvent.click(row('Frank').getByRole('button', { name: 'Send a test email' }))

    await waitFor(() => expect(hermes.sendTestEmail).toHaveBeenCalledWith('frank'))
  })

  it('offers the test only where there is a key', async () => {
    show()
    await row('Stella').findByText('No key yet')

    expect(row('Stella').queryByRole('button', { name: 'Send a test email' })).toBeNull()
    expect(row('Frank').getByRole('button', { name: 'Send a test email' })).toBeTruthy()
  })
})

describe('When an Agent finishes', () => {
  it('shows whether a sound plays, and turns it off and on', () => {
    show()

    const box = screen.getByRole('checkbox', { name: 'Play a sound as well' }) as HTMLInputElement

    expect(box.checked).toBe(true)
    fireEvent.click(box)
    expect(hermes.setFinishSound).toHaveBeenCalledWith(false)
  })

  it('shows the sound as off when it is', () => {
    hermes.useFinishSound.mockReturnValue(false)
    show()

    expect((screen.getByRole('checkbox', { name: 'Play a sound as well' }) as HTMLInputElement).checked).toBe(false)
  })
})

// Stage 5, phase 9 (brief 159): the Vault is reached from a button beside AI accounts.
describe('The Vault', () => {
  it('opens the Vault from its own card, after AI accounts', () => {
    show()

    const regions = screen.getAllByRole('region').map(region => region.getAttribute('aria-labelledby') && region.querySelector('h2')?.textContent)
    const vault = within(screen.getByRole('region', { name: 'The Vault' }))

    expect(regions.indexOf('The Vault')).toBe(regions.indexOf('AI accounts') + 1)
    fireEvent.click(vault.getByRole('button', { name: 'Open the Vault' }))

    expect(hermes.goTo).toHaveBeenCalledWith('/vault')
  })
})
