import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { JoyAgent } from '../agents'
import type { Proposal } from '../team/proposal'

const plans = vi.hoisted(() => ({ plansApi: { plans: vi.fn(), setThinks: vi.fn() } }))
const history = vi.hoisted(() => ({ historyApi: { changes: vi.fn() } }))
const team = vi.hoisted(() => ({ teamApi: { start: vi.fn() } }))
const licence = vi.hoisted(() => ({ refusalBefore: vi.fn() }))
const getPro = vi.hoisted(() => ({ openGetPro: vi.fn() }))

vi.mock('../plans/api', () => plans)
vi.mock('../history', () => history)
vi.mock('../team/api', () => team)
vi.mock('../licence/useLicence', () => licence)
vi.mock('../licence/proDialog', () => getPro)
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

const STAFF = [agent('default', 'Stella'), agent('frank', 'Frank'), agent('shema', 'Shema'), agent('teta', 'Teta')]
const WORKSPACE = { id: 3, name: 'Bakery', memberIds: ['default', 'frank', 'shema', 'teta'], readerIds: [], memoryCount: 0 }
const FULL = 'On Free, a team is a Boss with 3 workers. Start fewer, or get Pro.'

const PROPOSAL: Proposal = {
  job: 'Launch week',
  workers: [
    { agent: 'frank', job: 'The pricing page', effort: 'through' },
    { agent: 'shema', job: 'The questions page', effort: 'quickly' },
    { agent: 'teta', job: 'The words for the page', effort: 'through' }
  ]
}

const show = () =>
  render(
    <SplitDialog
      boss={{ id: 'default', name: 'Stella' }}
      onClose={vi.fn()}
      onStarted={vi.fn()}
      proposal={PROPOSAL}
      sessionId="boss-1"
      staff={STAFF}
      workspace={WORKSPACE}
    />
  )

const startButton = () => screen.getByRole('button', { name: /^Start \d worker/ }) as HTMLButtonElement

beforeEach(() => {
  plans.plansApi.plans.mockResolvedValue({ chat: { installed: true, signedIn: true, off: false }, agents: {} })
  history.historyApi.changes.mockResolvedValue({ history: true, changes: [] })
  team.teamApi.start.mockResolvedValue({ missionId: 9, team: null })
  licence.refusalBefore.mockResolvedValue(null)
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('starting a team on Free', () => {
  it('asks about the workers on the dialog, and starts when there is room', async () => {
    show()
    fireEvent.click(startButton())

    await waitFor(() => expect(team.teamApi.start).toHaveBeenCalled())
    expect(licence.refusalBefore).toHaveBeenCalledWith('workers', { workers: 3 })
  })

  it("starts nothing and changes nothing when there is no room, and says so in the add-on's words", async () => {
    licence.refusalBefore.mockResolvedValue(FULL)
    show()
    fireEvent.click(startButton())

    await waitFor(() => expect(screen.getByRole('alert').textContent).toContain(FULL))
    expect(team.teamApi.start).not.toHaveBeenCalled()
    expect(plans.plansApi.setThinks).not.toHaveBeenCalled()

    fireEvent.click(screen.getByRole('button', { name: 'Get Pro' }))
    expect(getPro.openGetPro).toHaveBeenCalledWith(FULL)
    // The Owner can start fewer: the button is not left pressed.
    expect(startButton().disabled).toBe(false)
  })

  it("shows the add-on's sentence when its own door refuses after the check could not be had", async () => {
    team.teamApi.start.mockRejectedValue(new Error(`POST /teams 402: ${JSON.stringify({ detail: FULL })}`))
    show()
    fireEvent.click(startButton())

    await waitFor(() => expect(screen.getByRole('alert').textContent).toContain(FULL))
    expect(screen.getAllByRole('alert')).toHaveLength(1)
  })
})
