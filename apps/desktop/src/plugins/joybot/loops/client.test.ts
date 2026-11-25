import { beforeEach, describe, expect, it, vi } from 'vitest'

import { bindBrainApi, type Rest } from '../brain/api'

import { effortOf, loopsApi, runsToday, saidWhy, toLoop, toWeek, useLoopsToday, weekDays, weekStart } from './client'

const WIRE = {
  id: 'a1b2',
  name: 'Check the support inbox',
  prompt: 'Read the support inbox and tell me what is new.',
  schedule: { kind: 'cron', expr: '0 9 * * 1-5', display: '0 9 * * 1-5' },
  schedule_display: '0 9 * * 1-5',
  timezone: null,
  model: null,
  reasoning_effort: 'low',
  catch_up: null,
  grace_minutes: null,
  deliver: 'local',
  enabled: true,
  state: 'scheduled',
  paused_at: null,
  next_run_at: '2026-11-25T09:00:00+00:00',
  last_run_at: '2026-11-23T09:00:12+00:00',
  last_status: 'ok',
  agent: 'mutoni',
  loop: { budget: 0.5, result: 'quiet', session_id: '' },
  holds_more: false,
  schedule_words: 'Every weekday at 09:00',
  budget_per_run: 0.5,
  uses_apps: true
}

describe('a Loop as the door gives it', () => {
  it('keeps what the screen shows and nothing of the engine it does not', () => {
    expect(toLoop(WIRE)).toEqual({
      agentId: 'mutoni',
      jobId: 'a1b2',
      name: 'Check the support inbox',
      prompt: 'Read the support inbox and tell me what is new.',
      schedule: '0 9 * * 1-5',
      scheduleWords: 'Every weekday at 09:00',
      effort: 'low',
      paused: false,
      nextRunAt: '2026-11-25T09:00:00+00:00',
      lastRunAt: '2026-11-23T09:00:12+00:00',
      lastStatus: 'ok',
      budgetPerRun: 0.5,
      usesApps: true,
      result: 'quiet',
      holdsMore: false
    })
  })

  it('reads a job paused on the engine, or with no Loop row, as such', () => {
    expect(toLoop({ ...WIRE, enabled: false, state: 'paused' }).paused).toBe(true)
    expect(toLoop({ ...WIRE, state: 'paused' }).paused).toBe(true)
    expect(toLoop({ ...WIRE, loop: null }).result).toBe('quiet')
  })

  it('takes a job with no name by its sentence', () => {
    expect(toLoop({ ...WIRE, name: '' }).name).toBe(WIRE.prompt)
  })
})

describe('the effort, as shown', () => {
  it('reads the lowest efforts as quickly, the higher as carefully, and none as nothing said', () => {
    expect(effortOf('low')).toBe('quickly')
    expect(effortOf('minimal')).toBe('quickly')
    expect(effortOf('high')).toBe('carefully')
    expect(effortOf('medium')).toBe('carefully')
    expect(effortOf(null)).toBeNull()
    expect(effortOf('')).toBeNull()
  })
})

describe('the week', () => {
  // Tuesday 24 November 2026, mid-morning, local time.
  const NOW = new Date(2026, 10, 24, 10, 30)

  it('starts on Monday at local midnight, also on a Sunday', () => {
    expect(weekStart(NOW)).toEqual(new Date(2026, 10, 23))
    expect(weekStart(new Date(2026, 10, 29, 23, 0))).toEqual(new Date(2026, 10, 23))
    expect(weekStart(new Date(2026, 10, 30, 0, 1))).toEqual(new Date(2026, 10, 30))
  })

  it('names the week to the doors as the start of each local day and the end of the last', () => {
    const days = weekDays(new Date(2026, 10, 23))

    expect(days).toHaveLength(8)
    expect(days[0]).toBe(new Date(2026, 10, 23).toISOString())
    expect(days[7]).toBe(new Date(2026, 10, 30).toISOString())
  })

  it('reads each Loop’s cards, keyed by its Agent and job, and drops a card it cannot read', () => {
    const week = toWeek({
      loops: [
        {
          agent: 'mutoni',
          id: 'j1',
          cut: true,
          more: [2, 0, 0, 0, 0, 0, 0],
          days: [[{ at: '2026-11-23T09:00:00+00:00', state: 'done' }, { at: 'soon', state: 'done' }, { at: '2026-11-23T10:00:00+00:00', state: 'odd' }], [], [], [], [], [], []]
        }
      ]
    })

    expect(Object.keys(week)).toEqual(['mutoni/j1'])
    expect(week['mutoni/j1'].days[0]).toEqual([{ at: new Date('2026-11-23T09:00:00Z'), state: 'done' }])
    expect(week['mutoni/j1'].more[0]).toBe(2)
    expect(week['mutoni/j1'].cut).toBe(true)
  })

  it('counts the Loops with a card today, each once', () => {
    const week = toWeek({
      loops: [
        { agent: 'a', id: '1', cut: false, more: [0, 0, 0, 0, 0, 0, 0], days: [[], [{ at: '2026-11-24T09:00:00+00:00', state: 'done' }, { at: '2026-11-24T17:00:00+00:00', state: 'next' }], [], [], [], [], []] },
        { agent: 'b', id: '2', cut: false, more: [0, 0, 0, 0, 0, 0, 0], days: [[], [], [{ at: '2026-11-25T09:00:00+00:00', state: 'planned' }], [], [], [], []] }
      ]
    })

    expect(runsToday(week, NOW)).toBe(1)
  })
})

describe('the doors', () => {
  const rest = vi.fn()

  beforeEach(() => {
    rest.mockReset()
    bindBrainApi(rest as unknown as Rest)
  })

  it('lists every Loop', async () => {
    rest.mockResolvedValue({ loops: [WIRE] })

    rest.mockResolvedValue({ loops: [WIRE], default_budget_per_run: 0.5 })

    expect(await loopsApi.list()).toEqual({ loops: [toLoop(WIRE)], defaultBudget: 0.5 })
    expect(rest).toHaveBeenCalledWith('/loops?profile=default', undefined)
  })

  it('asks the runs of the week shown, by its days', async () => {
    rest.mockResolvedValue({ loops: [] })
    const start = new Date(2026, 10, 23)

    await loopsApi.week(start)

    const query = weekDays(start).map(day => `day=${encodeURIComponent(day)}`).join('&')

    expect(rest).toHaveBeenCalledWith(`/loops/runs?${query}&profile=default`, undefined)
  })

  it('makes a Loop with only a sentence and its settings; the door keeps the result here', async () => {
    rest.mockResolvedValue({ loop: WIRE })

    await loopsApi.make({ agentId: 'mutoni', sentence: '  Check the support inbox  ', schedule: '0 9 * * 1-5', effort: 'low', budget: 0.5 })

    expect(rest).toHaveBeenCalledWith('/loops?profile=default', {
      method: 'POST',
      body: {
        agent: 'mutoni',
        name: 'Check the support inbox',
        prompt: 'Check the support inbox',
        schedule: '0 9 * * 1-5',
        reasoning_effort: 'low',
        budget: 0.5,
        result: 'quiet'
      }
    })
  })

  it('pauses, goes on, runs now and removes one Agent’s Loop by its address', async () => {
    rest.mockResolvedValue({ loop: WIRE })
    const one = toLoop(WIRE)

    await loopsApi.pause(one)
    await loopsApi.resume(one)
    await loopsApi.run(one)
    rest.mockResolvedValue({ ok: true })
    await loopsApi.remove(one)

    expect(rest.mock.calls).toEqual([
      ['/loops/mutoni/a1b2/pause?profile=default', { method: 'POST' }],
      ['/loops/mutoni/a1b2/resume?profile=default', { method: 'POST' }],
      ['/loops/mutoni/a1b2/run?profile=default', { method: 'POST' }],
      ['/loops/mutoni/a1b2?profile=default', { method: 'DELETE' }]
    ])
  })

  it('escapes an address part, so a name cannot reach another door', async () => {
    rest.mockResolvedValue({ loop: WIRE })

    await loopsApi.pause({ ...toLoop(WIRE), agentId: 'a/b', jobId: '../x' })

    expect(rest).toHaveBeenCalledWith('/loops/a%2Fb/..%2Fx/pause?profile=default', { method: 'POST' })
  })

  it('gives the door’s own words when it refuses, and nothing else', () => {
    expect(saidWhy(new Error('Request failed 422: {"detail":"JoyBot: a Loop is a sentence and its settings only."}'))).toBe(
      'JoyBot: a Loop is a sentence and its settings only.'
    )
    expect(saidWhy(new Error('400: {"detail":"Invalid schedule"}'))).toBe('Invalid schedule')
    expect(saidWhy(new Error('500: {"detail":"boom"}'))).toBeNull()
    expect(saidWhy(new Error('network down'))).toBeNull()
  })
})

describe('the count in the list', () => {
  const rest = vi.fn()

  beforeEach(() => {
    rest.mockReset()
    bindBrainApi(rest as unknown as Rest)
  })

  it('is how many Loops run today, and 0 while the engine does not answer', async () => {
    const { renderHook, waitFor } = await import('@testing-library/react')
    const today = new Date()
    const index = (today.getDay() + 6) % 7
    const days = [0, 1, 2, 3, 4, 5, 6].map(day => (day === index ? [{ at: today.toISOString(), state: 'next' }] : []))

    rest.mockResolvedValue({ loops: [{ agent: 'a', id: '1', cut: false, more: [0, 0, 0, 0, 0, 0, 0], days }, { agent: 'b', id: '2', cut: false, more: [0, 0, 0, 0, 0, 0, 0], days: [[], [], [], [], [], [], []] }] })
    const found = renderHook(() => useLoopsToday())

    await waitFor(() => expect(found.result.current).toBe(1))
    found.unmount()

    rest.mockRejectedValue(new Error('down'))
    const away = renderHook(() => useLoopsToday())

    await waitFor(() => expect(rest).toHaveBeenCalledTimes(2))
    expect(away.result.current).toBe(0)
    away.unmount()
  })
})
