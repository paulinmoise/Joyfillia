import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { JoyAgent } from '../agents'

const mocks = vi.hoisted(() => ({ make: vi.fn(), useAgents: vi.fn(), usePlans: vi.fn(), useLoops: vi.fn() }))

vi.mock('../loops/client', async importOriginal => ({
  ...(await importOriginal<Record<string, unknown>>()),
  loopsApi: { make: mocks.make },
  useLoops: mocks.useLoops
}))
vi.mock('../hermes', () => ({ useAgents: mocks.useAgents }))
vi.mock('../plans/usePlans', () => ({ usePlans: mocks.usePlans }))
vi.mock('../ui/mascots/Mascot', () => ({ Mascot: ({ name }: { name: string }) => <span data-mascot={name} /> }))

import { NewLoopDialog } from './NewLoopDialog'

const agent = (id: string, name: string, over: Partial<JoyAgent> = {}): JoyAgent => ({
  id,
  name,
  role: '',
  mascot: 'frank',
  workspace: null,
  status: '',
  state: 'idle',
  lastActive: '',
  chatSessionId: null,
  ...over
})

const STAFF = [agent('default', 'Stella', { mascot: 'stella' }), agent('mutoni', 'Mutoni'), agent('kagabo', 'Kagabo', { hiring: { workspaceId: 3 } })]
const PLANS = { agents: { default: { on: 'plan', model: '', provider: '' }, mutoni: { on: 'key', model: 'm', provider: 'p' } } }

const onClose = vi.fn()
const onMade = vi.fn()
const show = () => render(<NewLoopDialog onClose={onClose} onMade={onMade} />)
const field = (name: string) => screen.getByRole('textbox', { name }) as HTMLInputElement
const choice = (group: string, name: string) => within(screen.getByRole('group', { name: group })).getByRole('radio', { name }) as HTMLInputElement
const choices = (group: string) => (within(screen.getByRole('group', { name: group })).getAllByRole('radio') as HTMLInputElement[]).map(one => one.value)
const makeButton = () => within(screen.getByRole('dialog')).getAllByRole('button', { name: 'New Loop' }).at(-1) as HTMLButtonElement

function fill(sentence = 'Check the support inbox', when = '0 9 * * 1-5') {
  fireEvent.change(field('What should be done each time'), { target: { value: sentence } })
  fireEvent.change(field('When'), { target: { value: when } })
}

beforeEach(() => {
  vi.clearAllMocks()
  mocks.useAgents.mockReturnValue({ agents: STAFF })
  mocks.usePlans.mockReturnValue({ plans: PLANS })
  mocks.make.mockResolvedValue({})
  mocks.useLoops.mockReturnValue({ loops: [], defaultBudget: 0.5, unreachable: false, refresh: vi.fn() })
})

afterEach(cleanup)

describe('NewLoopDialog', () => {
  it('asks for a sentence, an Agent, then When, Thinks on, Budget per run and Tell me, with the defaults', () => {
    show()

    expect(field('What should be done each time').value).toBe('')
    // An Agent whose hiring is not finished cannot run a Loop.
    expect(choices('Agent')).toEqual(['default', 'mutoni'])
    expect(choice('Agent', 'Stella').checked).toBe(true)
    expect(field('When').value).toBe('')
    expect(choice('Thinks on', 'Thinks quickly on your plan').checked).toBe(true)
    expect(choice('Thinks on', 'Thinks carefully on your plan').checked).toBe(false)
    expect((screen.getByRole('spinbutton', { name: 'Budget per run' }) as HTMLInputElement).value).toBe('0.50')
    expect(choice('Tell me', 'Quietly, in For your info').checked).toBe(true)
    expect(makeButton().disabled).toBe(true)
  })

  it('starts the Budget per run at the default the door gives, and says no help line JF-21 does not have', () => {
    mocks.useLoops.mockReturnValue({ loops: [], defaultBudget: 0.75, unreachable: false, refresh: vi.fn() })
    show()

    expect((screen.getByRole('spinbutton', { name: 'Budget per run' }) as HTMLInputElement).value).toBe('0.75')
    expect(screen.queryByText(/As the engine takes it/)).toBeNull()
  })

  it('leaves the Budget per run empty until the door has said its default', () => {
    mocks.useLoops.mockReturnValue({ loops: null, defaultBudget: null, unreachable: false, refresh: vi.fn() })
    show()
    fill()

    expect((screen.getByRole('spinbutton', { name: 'Budget per run' }) as HTMLInputElement).value).toBe('')
    expect(makeButton().disabled).toBe(true)
  })

  it('says how the chosen Agent thinks: on your plan, or on a key', () => {
    show()

    fireEvent.click(choice('Agent', 'Mutoni'))

    expect(choice('Thinks on', 'Thinks quickly on a key')).toBeTruthy()
    expect(choice('Thinks on', 'Thinks carefully on a key')).toBeTruthy()
  })

  it('makes the Loop through the door with only what was chosen', async () => {
    show()
    fill()
    fireEvent.click(choice('Agent', 'Mutoni'))
    fireEvent.click(choice('Thinks on', 'Thinks carefully on a key'))
    fireEvent.change(screen.getByRole('spinbutton', { name: 'Budget per run' }), { target: { value: '1' } })
    fireEvent.click(makeButton())

    await waitFor(() => expect(onMade).toHaveBeenCalled())
    expect(mocks.make).toHaveBeenCalledWith({ agentId: 'mutoni', sentence: 'Check the support inbox', schedule: '0 9 * * 1-5', effort: 'high', budget: 1 })
  })

  it('when the door refuses, shows its words and keeps what was typed', async () => {
    mocks.make.mockRejectedValue(new Error('422: {"detail":"A Loop\'s Budget per run is at most $100.00."}'))
    show()
    fill()
    fireEvent.click(makeButton())

    expect((await screen.findByRole('alert')).textContent).toBe("A Loop's Budget per run is at most $100.00.")
    expect(field('What should be done each time').value).toBe('Check the support inbox')
    expect(onMade).not.toHaveBeenCalled()
  })

  it('a Budget that is not a number is not sent', () => {
    show()
    fill()
    fireEvent.change(screen.getByRole('spinbutton', { name: 'Budget per run' }), { target: { value: '' } })

    expect(makeButton().disabled).toBe(true)
  })

  it('Cancel closes without making anything', () => {
    show()
    fill()
    fireEvent.click(screen.getByRole('button', { name: 'Cancel' }))

    expect(onClose).toHaveBeenCalled()
    expect(mocks.make).not.toHaveBeenCalled()
  })
})
