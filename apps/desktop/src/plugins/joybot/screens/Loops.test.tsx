import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { JoyAgent } from '../agents'
import type { Card, Loop, LoopWeek, Week } from '../loops/client'

// Monday 23 November 2026, 10:00 local time.
const NOW = new Date(2026, 10, 23, 10, 0).getTime()

const mocks = vi.hoisted(() => ({
  useLoops: vi.fn(),
  useWeek: vi.fn(),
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
  useWeek: mocks.useWeek,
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
  scheduleWords: 'Every weekday at 09:00',
  effort: 'low',
  paused: false,
  nextRunAt: null,
  lastRunAt: null,
  lastStatus: null,
  budgetPerRun: 0.5,
  usesApps: true,
  result: 'quiet',
  holdsMore: false,
  ...over
})

const SUPPORT = loop({})
const SALES = loop({ agentId: 'ganza', jobId: 'j2', name: 'Monday sales summary', scheduleWords: 'Every Monday at 08:00', budgetPerRun: 0.3, usesApps: false })
const PRICES = loop({ agentId: 'shema', jobId: 'j3', name: 'Prices at other shops', scheduleWords: 'Every Sunday at 20:00', budgetPerRun: 0.4, paused: true })

const card = (day: number, hour: number, state: Card['state']): Card => ({ at: new Date(2026, 10, day, hour, 0), state })

/** A Loop's week: cards by day index (0 = Monday). */
function weekOf(cards: Record<number, Card[]>, more: number[] = [0, 0, 0, 0, 0, 0, 0]): LoopWeek {
  return { days: [0, 1, 2, 3, 4, 5, 6].map(day => cards[day] ?? []), more, cut: false }
}

function weekIs(week: Week) {
  mocks.useWeek.mockReturnValue({ week, unreachable: false })
}

const PLANS = { agents: { mutoni: { on: 'key', model: 'm', provider: 'p' }, ganza: { on: 'plan', model: '', provider: '' }, shema: { on: 'key', model: 'm', provider: 'p' } } }

function shows(loops: Loop[] | null, unreachable = false) {
  mocks.useLoops.mockReturnValue({ loops, defaultBudget: 0.5, unreachable, refresh: mocks.refresh })
}

beforeEach(() => {
  vi.clearAllMocks()
  mocks.useAgents.mockReturnValue({ agents: STAFF })
  mocks.usePlans.mockReturnValue({ plans: PLANS })
  weekIs({})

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

  it('moves a week back and forward with ‹ and ›, and asks the doors for the week shown', () => {
    shows([])
    render(<Loops />)

    expect(mocks.useWeek).toHaveBeenLastCalledWith(new Date(2026, 10, 23))
    fireEvent.click(screen.getByRole('button', { name: 'The week after' }))
    expect(screen.getByRole('heading', { name: '30 November – 6 December' })).toBeTruthy()
    expect(screen.queryByText('· today', { exact: false })).toBeNull()
    expect(mocks.useWeek).toHaveBeenLastCalledWith(new Date(2026, 10, 30))
    fireEvent.click(screen.getByRole('button', { name: 'The week before' }))
    fireEvent.click(screen.getByRole('button', { name: 'The week before' }))
    expect(screen.getByRole('heading', { name: '16 – 22 November' })).toBeTruthy()
  })

  it('draws each run the doors give on its day, with the time and its soft state as JF-21 does', () => {
    shows([SUPPORT, SALES])
    weekIs({
      'ganza/j2': weekOf({ 0: [card(23, 8, 'done')] }),
      'mutoni/j1': weekOf({ 0: [card(23, 9, 'nothing_new')], 1: [card(24, 9, 'next')], 2: [card(25, 9, 'planned')] })
    })
    render(<Loops />)

    const monday = screen.getByRole('region', { name: 'Mon 23' })

    expect(within(monday).getByText('Monday sales summary')).toBeTruthy()
    expect(monday.textContent).toContain('08:00 · done')
    expect(monday.textContent).toContain('09:00 · quiet · nothing new')
    expect(screen.getByRole('region', { name: 'Tue 24' }).textContent).toContain('09:00 · next')
    expect(screen.getByRole('region', { name: 'Wed 25' }).textContent).toContain('09:00 · planned')
  })

  it('says a run that failed, one that was stopped and one over its Budget', () => {
    shows([SUPPORT])
    weekIs({ 'mutoni/j1': weekOf({ 0: [card(23, 9, 'failed')], 1: [card(24, 9, 'stopped')], 2: [card(25, 9, 'over_budget')] }) })
    render(<Loops />)

    expect(screen.getByRole('region', { name: 'Mon 23' }).textContent).toContain('09:00 · failed')
    expect(screen.getByRole('region', { name: 'Tue 24' }).textContent).toContain('09:00 · stopped')
    expect(screen.getByRole('region', { name: 'Wed 25' }).textContent).toContain('09:00 · over its Budget')
  })

  it('a Loop that runs more often than a day shows says how many more', () => {
    shows([SUPPORT])
    weekIs({ 'mutoni/j1': weekOf({ 0: [card(23, 9, 'done'), card(23, 10, 'done'), card(23, 11, 'next')] }, [285, 0, 0, 0, 0, 0, 0]) })
    render(<Loops />)

    expect(screen.getByRole('region', { name: 'Mon 23' }).textContent).toContain('285 more')
    expect(screen.getByRole('region', { name: 'Tue 24' }).textContent).toBe('Tue 24')
  })

  it('says in one line when the week is not shown whole', () => {
    shows([SUPPORT, SALES])
    weekIs({ 'mutoni/j1': { ...weekOf({}), cut: true }, 'ganza/j2': weekOf({}) })
    render(<Loops />)

    expect(screen.getAllByText('Not every run of this week could be shown.')).toHaveLength(1)
  })

  it('says nothing of it when the week is whole', () => {
    shows([SUPPORT])
    weekIs({ 'mutoni/j1': weekOf({ 0: [card(23, 9, 'done')] }) })
    render(<Loops />)

    expect(screen.queryByText('Not every run of this week could be shown.')).toBeNull()
  })

  it('says the week is not whole when only the runs door fails: no week, or a week as it last was', () => {
    shows([SUPPORT])
    mocks.useWeek.mockReturnValue({ week: null, unreachable: true })
    render(<Loops />)

    expect(screen.getAllByText('Not every run of this week could be shown.')).toHaveLength(1)
    cleanup()

    mocks.useWeek.mockReturnValue({ week: { 'mutoni/j1': weekOf({ 0: [card(23, 9, 'done')] }) }, unreachable: true })
    render(<Loops />)

    expect(screen.getAllByText('Not every run of this week could be shown.')).toHaveLength(1)
  })

  it('says the week is not whole once, when the week is cut and its door fails too', () => {
    shows([SUPPORT])
    mocks.useWeek.mockReturnValue({ week: { 'mutoni/j1': { ...weekOf({}), cut: true } }, unreachable: true })
    render(<Loops />)

    expect(screen.getAllByText('Not every run of this week could be shown.')).toHaveLength(1)
  })

  it('says nothing of it while the first answer for the week is still to come', () => {
    shows([SUPPORT])
    mocks.useWeek.mockReturnValue({ week: null, unreachable: false })
    render(<Loops />)

    expect(screen.queryByText('Not every run of this week could be shown.')).toBeNull()
  })

  it('shows no card of a Loop the week does not name', () => {
    shows([SUPPORT])
    weekIs({ 'someone/else': weekOf({ 0: [card(23, 9, 'done')] }) })
    render(<Loops />)

    expect(screen.getByRole('region', { name: 'Mon 23' }).textContent).toBe('Mon 23 · today')
  })

  it('one row per Loop: name, and the plain schedule · who · how it thinks · the Budget per run the door gives', () => {
    shows([SUPPORT, SALES])
    render(<Loops />)

    const support = screen.getByRole('group', { name: 'Check the support inbox' })
    const sales = screen.getByRole('group', { name: 'Monday sales summary' })

    expect(support.textContent).toContain('Every weekday at 09:00 · Mutoni · Thinks quickly on a key · up to $0.50 a run')
    expect(sales.textContent).toContain('Every Monday at 08:00 · Ganza · Thinks quickly on your plan · up to $0.30 a run')
    expect(within(support).getByRole('button', { name: 'Pause' })).toBeTruthy()
  })

  it('has no "⋯" menu: Run now and Remove are not on the approved drawing', () => {
    shows([SUPPORT])
    render(<Loops />)

    expect(screen.queryByRole('button', { name: /More for/ })).toBeNull()
    expect(screen.queryByText('Run now')).toBeNull()
    expect(screen.queryByText('Remove')).toBeNull()
  })

  it('a paused Loop reads "Paused", shows no next run, and offers "Go on" through the door', async () => {
    shows([PRICES])
    render(<Loops />)

    const row = screen.getByRole('group', { name: 'Prices at other shops' })

    expect(within(row).getByText('Paused')).toBeTruthy()
    expect(within(row).queryByRole('button', { name: 'Pause' })).toBeNull()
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

  it('keeps what it last read on screen, marked, when the engine stops answering', () => {
    shows([SUPPORT], true)
    render(<Loops />)

    expect(screen.getByRole('status').textContent).toBe('The engine is not answering. What you see is how things last were.')
    expect(screen.getByRole('group', { name: 'Check the support inbox' })).toBeTruthy()
  })
})
