// JOYBOT: brief 304, slice 4. The AI accounts page while main asks the person, in Joyfillia's own window, before an Agent
// or new Agents go on the plan: the waiting line, then the answer.
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { Plans } from '../plans/api'

const world = vi.hoisted(() => ({ setThinks: vi.fn(), setNewAgents: vi.fn(), refresh: vi.fn(), plans: null as unknown }))

vi.mock('../plans/api', () => ({ plansApi: { setThinks: world.setThinks, setNewAgents: world.setNewAgents } }))
vi.mock('../plans/usePlans', () => ({ usePlans: () => ({ plans: world.plans, unreachable: false, refresh: world.refresh }) }))
vi.mock('../hermes', () => ({ useAgents: () => ({ agents: [{ id: 'frank', name: 'Frank', role: '', mascot: 'pip' }] }) }))
vi.mock('./AccountKeys', () => ({ KeysCard: () => null }))
vi.mock('./AccountCard', () => ({
  Card: ({ children, title }: { children: unknown; title: string }) => <section aria-label={title}>{children as never}</section>,
  CreditsCard: () => null,
  creditsApi: { prices: () => new Promise(() => {}) },
  creditsLine: () => ''
}))
vi.mock('../settings/keys', () => ({ keysApi: { providers: () => new Promise(() => {}), setModel: vi.fn() } }))
vi.mock('../ui/mascots/Mascot', () => ({ Mascot: () => null }))

import { AiAccounts } from './AiAccounts'

const PLANS: Plans = {
  chat: { installed: true, version: '1', signedIn: true, off: false, handoffsToday: 0, signingIn: 'none', agents: [], runsToday: 0, runsByAgent: {} },
  claude: { installed: false, version: '', signedIn: false, off: false, handoffsToday: 0 },
  agents: { frank: { on: 'key', model: 'm', provider: 'p' } },
  newAgents: 'key'
}

/** Main's answer, given when the test says. */
const later = (fn: typeof world.setThinks) => {
  let give: (answer: string) => void = () => {}

  fn.mockImplementation(() => new Promise(resolve => { give = resolve }))

  return (answer: string) => give(answer)
}

beforeEach(() => {
  world.plans = PLANS
  world.refresh.mockResolvedValue(undefined)
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('onto the plan from the AI accounts page', () => {
  it('says it waits for an answer in Joyfillia\'s window, then that it is done', async () => {
    const give = later(world.setThinks)

    render(<AiAccounts />)
    fireEvent.click(within(screen.getByRole('tablist', { name: 'How Frank thinks' })).getByRole('tab', { name: 'On your plan' }))

    expect(world.setThinks).toHaveBeenCalledWith('frank', 'plan')
    expect(screen.getByText("Answer in Joyfillia's window to change this.")).toBeTruthy()
    give('changed')
    expect(await screen.findByText('Done. Frank thinks that way from its next Session.')).toBeTruthy()
  })

  it('says nothing more when the person keeps it as it was', async () => {
    const give = later(world.setThinks)

    render(<AiAccounts />)
    fireEvent.click(within(screen.getByRole('tablist', { name: 'How Frank thinks' })).getByRole('tab', { name: 'On your plan' }))
    give('kept')

    await waitFor(() => expect(screen.queryByText("Answer in Joyfillia's window to change this.")).toBeNull())
    expect(screen.queryByText(/Done\./)).toBeNull()
  })

  it('waits the same way for new Agents on the plan', async () => {
    const give = later(world.setNewAgents)

    render(<AiAccounts />)
    fireEvent.change(screen.getByRole('combobox'), { target: { value: 'plan' } })

    expect(world.setNewAgents).toHaveBeenCalledWith('plan')
    expect(screen.getByText("Answer in Joyfillia's window to change this.")).toBeTruthy()
    give('changed')
    await waitFor(() => expect(screen.queryByText("Answer in Joyfillia's window to change this.")).toBeNull())
  })
})
