import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { JoyAgent } from '../agents'
import type { Proposal } from '../team/proposal'

const plans = vi.hoisted(() => ({ plansApi: { plans: vi.fn(), setThinks: vi.fn() } }))
const history = vi.hoisted(() => ({ historyApi: { changes: vi.fn() } }))
const team = vi.hoisted(() => ({ teamApi: { start: vi.fn() } }))

vi.mock('../plans/api', () => plans)
vi.mock('../history', () => history)
vi.mock('../team/api', () => team)
vi.mock('../face', () => ({ AgentFace: ({ id }: { id: string }) => <span data-face={id} /> }))

import { SplitDialog } from './SplitDialog'

const agent = (id: string, name: string): JoyAgent => ({
  id,
  name,
  role: '',
  mascot: 'frank',
  workspace: null,
  status: '',
  state: 'idle',
  lastActive: '',
  chatSessionId: null
})

const STAFF = [agent('default', 'Stella'), agent('frank', 'Frank'), agent('shema', 'Shema'), agent('teta', 'Teta'), agent('zola', 'Zola')]
const WORKSPACE = { id: 3, name: 'Bakery', memberIds: ['default', 'frank', 'shema', 'teta'], readerIds: [], memoryCount: 0 }

const PROPOSAL: Proposal = {
  job: 'Launch week',
  workers: [
    { agent: 'frank', job: 'The pricing page', effort: 'through' },
    { agent: 'shema', job: 'The questions page', effort: 'quickly' },
    { agent: 'teta', job: 'The words for the page', effort: 'through' }
  ]
}

const PLANS = {
  chat: { installed: true, signedIn: true, off: false },
  agents: {
    frank: { on: 'plan', model: 'gpt', provider: 'openai' },
    shema: { on: 'key', model: 'some-model', provider: 'openrouter' },
    teta: { on: 'plan', model: 'gpt', provider: 'openai' }
  }
}

const onClose = vi.fn()
const onStarted = vi.fn()

const show = (proposal: Proposal = PROPOSAL) =>
  render(
    <SplitDialog
      boss={{ id: 'default', name: 'Stella' }}
      onClose={onClose}
      onStarted={onStarted}
      proposal={proposal}
      sessionId="boss-1"
      staff={STAFF}
      workspace={WORKSPACE}
    />
  )

const rows = () => screen.getAllByRole('listitem')
const row = (name: string) => rows().find(item => within(item).queryByText(name)) as HTMLElement
const startButton = () => screen.getByRole('button', { name: /^Start \d worker/ }) as HTMLButtonElement
const select = (name: string, label: string) => within(row(name)).getByRole('combobox', { name: label }) as HTMLSelectElement

beforeEach(() => {
  vi.clearAllMocks()
  plans.plansApi.plans.mockResolvedValue(PLANS)
  plans.plansApi.setThinks.mockResolvedValue(undefined)
  history.historyApi.changes.mockResolvedValue({ history: true, changes: [] })
  team.teamApi.start.mockResolvedValue({ missionId: 9, team: null })
})

afterEach(cleanup)

describe('SplitDialog, reports (brief 039)', () => {
  it('shows the switch on, as drawn, with its words, and the line of whom the workers report to', async () => {
    show()

    const acts = screen.getByRole('switch', { name: 'Stella acts on reports by itself' })
    expect(acts.getAttribute('aria-checked')).toBe('true')
    expect(screen.getByText('At most 6 times an hour. Off: each report waits for your click.')).toBeTruthy()
    expect(screen.getByText('Each one reports to Stella when it is done')).toBeTruthy()
    await waitFor(() => expect(select('Frank', 'How Frank thinks').value).toBe('plan'))
  })

  it('sends nothing for the switch left on, as the Budget left at $2.00', async () => {
    show()
    await waitFor(() => expect(select('Frank', 'How Frank thinks').value).toBe('plan'))
    fireEvent.click(startButton())

    await waitFor(() => expect(team.teamApi.start).toHaveBeenCalledTimes(1))
    expect('actsByItself' in team.teamApi.start.mock.calls[0][0]).toBe(false)
  })

  it('sends the switch off when the Owner turned it off', async () => {
    show()
    await waitFor(() => expect(select('Frank', 'How Frank thinks').value).toBe('plan'))
    fireEvent.click(screen.getByRole('switch', { name: 'Stella acts on reports by itself' }))
    fireEvent.click(startButton())

    await waitFor(() => expect(team.teamApi.start).toHaveBeenCalledTimes(1))
    expect(team.teamApi.start.mock.calls[0][0].actsByItself).toBe(false)
  })
})
