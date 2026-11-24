import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { JoyAgent } from '../agents'
import type { Loop } from '../loops/client'

// Monday 23 November 2026, 10:00 local time.
const NOW = new Date(2026, 10, 23, 10, 0).getTime()

const mocks = vi.hoisted(() => ({
  useLoops: vi.fn(),
  usePlans: vi.fn(),
  useAgents: vi.fn(),
  pause: vi.fn(),
  resume: vi.fn(),
  run: vi.fn(),
  remove: vi.fn(),
  refresh: vi.fn()
}))

// The week, the Budget and the door's words are the real ones: only the calls and the hook are stood in for.
vi.mock('../loops/client', async importOriginal => ({
  ...(await importOriginal<Record<string, unknown>>()),
  useLoops: mocks.useLoops,
  loopsApi: { pause: mocks.pause, resume: mocks.resume, run: mocks.run, remove: mocks.remove, make: vi.fn() }
}))
vi.mock('../plans/usePlans', () => ({ usePlans: mocks.usePlans }))
vi.mock('../hermes', () => ({ useAgents: mocks.useAgents }))
vi.mock('../clock', () => ({ useNow: () => NOW }))

import { Loops } from './Loops'

const agent = (id: string, name: string, mascot: JoyAgent['mascot']): JoyAgent => ({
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

const STAFF = [agent('mutoni', 'Mutoni', 'mutoni'), agent('ganza', 'Ganza', 'ganza'), agent('shema', 'Shema', 'shema')]

const local = (day: number, hour: number) => new Date(2026, 10, day, hour, 0).toISOString()

const loop = (over: Partial<Loop>): Loop => ({
  agentId: 'mutoni',
  jobId: 'j1',
  name: 'Check the support inbox',
  prompt: 'Check the support inbox',
  schedule: '0 9 * * 1-5',
  effort: 'low',
  paused: false,
  nextRunAt: null,
  lastRunAt: null,
  lastStatus: null,
  budget: null,
  result: 'quiet',
  holdsMore: false,
  ...over
})

const SUPPORT = loop({ nextRunAt: local(24, 9) })
const SALES = loop({ agentId: 'ganza', jobId: 'j2', name: 'Monday sales summary', budget: 0.3, lastRunAt: local(23, 8), lastStatus: 'ok', nextRunAt: local(30, 8) })
const PRICES = loop({ agentId: 'shema', jobId: 'j3', name: 'Prices at other shops', budget: 0.4, paused: true, nextRunAt: local(29, 20) })

const PLANS = { agents: { mutoni: { on: 'key', model: 'm', provider: 'p' }, ganza: { on: 'plan', model: '', provider: '' }, shema: { on: 'key', model: 'm', provider: 'p' } } }

function shows(loops: Loop[] | null, unreachable = false) {
  mocks.useLoops.mockReturnValue({ loops, unreachable, refresh: mocks.refresh })
}

beforeEach(() => {
  vi.clearAllMocks()
  mocks.useAgents.mockReturnValue({ agents: STAFF })
  mocks.usePlans.mockReturnValue({ plans: PLANS })

  for (const door of [mocks.pause, mocks.resume, mocks.run, mocks.remove]) {
    door.mockResolvedValue(undefined)
  }
})

afterEach(cleanup)

describe('Loops', () => {
  it('says it is reading until the engine answered, never "no Loops"', () => {
    shows(null)
    render(<Loops />)

    expect(screen.getByRole('status').textContent).toBe('Reading the Loops…')
    expect(screen.queryByText('No Loops yet.')).toBeNull()
  })

  it('says the engine is not answering when it cannot be read', () => {
    shows(null, true)
    render(<Loops />)

    expect(screen.getByRole('status').textContent).toBe('The engine is not answering. Loops cannot be read right now.')
  })

  it('with no Loops yet, shows the empty week, the words and New Loop', () => {
    shows([])
    render(<Loops />)

    expect(screen.getByText('No Loops yet.')).toBeTruthy()
    expect(screen.getAllByRole('region')).toHaveLength(7)
    expect(screen.getByRole('button', { name: 'New Loop' })).toBeTruthy()
  })

  it('draws the week "23 – 29 November", Monday to Sunday, today in bold', () => {
    shows([])
    render(<Loops />)

    expect(screen.getByRole('heading', { name: '23 – 29 November' })).toBeTruthy()
    const days = screen.getAllByRole('region').map(day => day.getAttribute('aria-label'))

    expect(days).toEqual(['Mon 23', 'Tue 24', 'Wed 25', 'Thu 26', 'Fri 27', 'Sat 28', 'Sun 29'])
    const today = screen.getByRole('heading', { name: 'Mon 23 · today' })

    expect(today.className).toContain('font-bold')
  })

  it('moves a week back and forward with ‹ and ›', () => {
    shows([])
    render(<Loops />)

    fireEvent.click(screen.getByRole('button', { name: 'The week after' }))
    expect(screen.getByRole('heading', { name: '30 November – 6 December' })).toBeTruthy()
    expect(screen.queryByText('· today', { exact: false })).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'The week before' }))
    fireEvent.click(screen.getByRole('button', { name: 'The week before' }))
    expect(screen.getByRole('heading', { name: '16 – 22 November' })).toBeTruthy()
  })

  it('puts a run that was done and a next run on their days, with the time and a soft state', () => {
    shows([SUPPORT, SALES])
    render(<Loops />)

    const monday = screen.getByRole('region', { name: 'Mon 23' })
    const tuesday = screen.getByRole('region', { name: 'Tue 24' })

    expect(within(monday).getByText('Monday sales summary')).toBeTruthy()
    expect(monday.textContent).toContain('08:00 · done')
    expect(within(tuesday).getByText('Check the support inbox')).toBeTruthy()
    expect(tuesday.textContent).toContain('09:00 · next')
  })

  it('says a run that failed', () => {
    shows([loop({ lastRunAt: local(23, 9), lastStatus: 'error' })])
    render(<Loops />)

    expect(screen.getByRole('region', { name: 'Mon 23' }).textContent).toContain('09:00 · failed')
  })

  it('one row per Loop: name, and when · who · how it thinks · its Budget per run', () => {
    shows([SUPPORT, SALES])
    render(<Loops />)

    const support = screen.getByRole('group', { name: 'Check the support inbox' })
    const sales = screen.getByRole('group', { name: 'Monday sales summary' })

    expect(support.textContent).toContain('0 9 * * 1-5 · Mutoni · Thinks quickly on a key · up to $0.50 a run')
    expect(sales.textContent).toContain('Ganza · Thinks quickly on your plan · up to $0.30 a run')
    expect(within(support).getByRole('button', { name: 'Pause' })).toBeTruthy()
  })

  it('a paused Loop reads "Paused", shows no next run, and offers "Go on" through the door', async () => {
    shows([PRICES])
    render(<Loops />)

    const row = screen.getByRole('group', { name: 'Prices at other shops' })

    expect(within(row).getByText('Paused')).toBeTruthy()
    expect(within(row).queryByRole('button', { name: 'Pause' })).toBeNull()
    expect(screen.getByRole('region', { name: 'Sun 29' }).textContent).toBe('Sun 29')
    fireEvent.click(within(row).getByRole('button', { name: 'Go on' }))

    await waitFor(() => expect(mocks.refresh).toHaveBeenCalled())
    expect(mocks.resume).toHaveBeenCalledWith(PRICES)
    expect(mocks.pause).not.toHaveBeenCalled()
  })

  it('"Pause" goes through the door', async () => {
    shows([SUPPORT])
    render(<Loops />)

    fireEvent.click(screen.getByRole('button', { name: 'Pause' }))

    await waitFor(() => expect(mocks.refresh).toHaveBeenCalled())
    expect(mocks.pause).toHaveBeenCalledWith(SUPPORT)
  })

  it('when the door refuses, shows its own words and changes nothing', async () => {
    mocks.pause.mockRejectedValue(new Error('404: {"detail":"mutoni has no Loop j1."}'))
    shows([SUPPORT])
    render(<Loops />)

    fireEvent.click(screen.getByRole('button', { name: 'Pause' }))

    expect((await screen.findByRole('alert')).textContent).toBe('mutoni has no Loop j1.')
    expect(mocks.refresh).not.toHaveBeenCalled()
  })

  it('says a plain line when the door fails without words', async () => {
    mocks.pause.mockRejectedValue(new Error('network down'))
    shows([SUPPORT])
    render(<Loops />)

    fireEvent.click(screen.getByRole('button', { name: 'Pause' }))

    expect((await screen.findByRole('alert')).textContent).toBe("That didn't work. Try again.")
  })

  it('"⋯" runs a Loop now, and removes one only after a second yes', async () => {
    shows([SUPPORT])
    render(<Loops />)

    fireEvent.click(screen.getByRole('button', { name: 'More for Check the support inbox' }))
    fireEvent.click(screen.getByRole('menuitem', { name: 'Run now' }))
    await waitFor(() => expect(mocks.run).toHaveBeenCalledWith(SUPPORT))

    fireEvent.click(screen.getByRole('button', { name: 'More for Check the support inbox' }))
    fireEvent.click(screen.getByRole('menuitem', { name: 'Remove' }))
    expect(mocks.remove).not.toHaveBeenCalled()
    expect(screen.getByText('Remove this Loop? It stops running.')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Remove' }))
    await waitFor(() => expect(mocks.remove).toHaveBeenCalledWith(SUPPORT))
  })

  it('keeps what it last read on screen, marked, when the engine stops answering', () => {
    shows([SUPPORT], true)
    render(<Loops />)

    expect(screen.getByRole('status').textContent).toBe('The engine is not answering. What you see is how things last were.')
    expect(screen.getByRole('group', { name: 'Check the support inbox' })).toBeTruthy()
  })
})
