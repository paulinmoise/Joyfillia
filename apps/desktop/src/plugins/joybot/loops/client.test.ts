import { beforeEach, describe, expect, it, vi } from 'vitest'

import { bindBrainApi, type Rest } from '../brain/api'

import { budgetOf, DEFAULT_BUDGET, effortOf, type Loop, loopsApi, runsOfWeek, runsToday, saidWhy, toLoop, useLoopsToday, weekStart } from './client'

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
  holds_more: false
}

const loop = (over: Partial<Loop> = {}): Loop => ({ ...toLoop(WIRE), ...over })

describe('a Loop as the door gives it', () => {
  it('keeps what the screen shows and nothing of the engine it does not', () => {
    expect(toLoop(WIRE)).toEqual({
      agentId: 'mutoni',
      jobId: 'a1b2',
      name: 'Check the support inbox',
      prompt: 'Read the support inbox and tell me what is new.',
      schedule: '0 9 * * 1-5',
      effort: 'low',
      paused: false,
      nextRunAt: '2026-11-25T09:00:00+00:00',
      lastRunAt: '2026-11-23T09:00:12+00:00',
      lastStatus: 'ok',
      budget: 0.5,
      result: 'quiet',
      holdsMore: false
    })
  })

  it('reads a job paused on the engine, or with no Loop row, as such', () => {
    expect(toLoop({ ...WIRE, enabled: false, state: 'paused' }).paused).toBe(true)
    expect(toLoop({ ...WIRE, state: 'paused' }).paused).toBe(true)
    const bare = toLoop({ ...WIRE, loop: null })

    expect(bare.budget).toBeNull()
    expect(bare.result).toBe('quiet')
  })

  it('takes a job with no name by its sentence', () => {
    expect(toLoop({ ...WIRE, name: '' }).name).toBe(WIRE.prompt)
  })
})

describe('the Budget per run and the effort, as shown', () => {
  it('a Loop with no Budget of its own runs at the default, $0.50', () => {
    expect(DEFAULT_BUDGET).toBe(0.5)
    expect(budgetOf(loop({ budget: null }))).toBe(0.5)
    expect(budgetOf(loop({ budget: 0.3 }))).toBe(0.3)
  })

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

  it('puts each Loop’s last run and next run in their days, by local time', () => {
    const last = new Date(2026, 10, 23, 8, 0).toISOString()
    const next = new Date(2026, 10, 27, 17, 0).toISOString()
    const days = runsOfWeek([loop({ lastRunAt: last, nextRunAt: next })], weekStart(NOW))

    expect(days).toHaveLength(7)
    expect(days[0].map(run => run.state)).toEqual(['done'])
    expect(days[4].map(run => run.state)).toEqual(['next'])
    expect(days[4][0].at).toEqual(new Date(2026, 10, 27, 17, 0))
    expect(days.flat()).toHaveLength(2)
  })

  it('says a run that failed or was stopped as it ended', () => {
    const last = new Date(2026, 10, 23, 9, 0).toISOString()
    const state = (lastStatus: string) => runsOfWeek([loop({ lastRunAt: last, lastStatus, nextRunAt: null })], weekStart(NOW))[0][0].state

    expect(state('error')).toBe('failed')
    expect(state('cancelled')).toBe('stopped')
    // A status the screen does not know is never read as done.
    expect(state('something new')).toBe('failed')
  })

  it('shows no next run for a paused Loop, and nothing outside the week', () => {
    const next = new Date(2026, 10, 25, 9, 0).toISOString()

    expect(runsOfWeek([loop({ paused: true, nextRunAt: next, lastRunAt: null })], weekStart(NOW)).flat()).toEqual([])
    expect(runsOfWeek([loop({ nextRunAt: new Date(2026, 11, 2, 9, 0).toISOString(), lastRunAt: null })], weekStart(NOW)).flat()).toEqual([])
  })

  it('reads a time it cannot read as no run', () => {
    expect(runsOfWeek([loop({ nextRunAt: 'soon', lastRunAt: '' })], weekStart(NOW)).flat()).toEqual([])
  })

  it('counts the Loops that run today, each once', () => {
    const today9 = new Date(2026, 10, 24, 9, 0).toISOString()
    const today17 = new Date(2026, 10, 24, 17, 0).toISOString()

    expect(
      runsToday(
        [
          loop({ jobId: 'a', lastRunAt: today9, nextRunAt: today17 }),
          loop({ jobId: 'b', lastRunAt: null, nextRunAt: new Date(2026, 10, 25, 9, 0).toISOString() }),
          loop({ jobId: 'c', paused: true, lastRunAt: null, nextRunAt: today17 })
        ],
        NOW
      )
    ).toBe(1)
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

    expect(await loopsApi.list()).toEqual([toLoop(WIRE)])
    expect(rest).toHaveBeenCalledWith('/loops?profile=default', undefined)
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
    const one = loop({ agentId: 'mutoni', jobId: 'a1b2' })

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

    await loopsApi.pause(loop({ agentId: 'a/b', jobId: '../x' }))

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

    today.setHours(23, 59, 0, 0)
    rest.mockResolvedValue({ loops: [{ ...WIRE, next_run_at: today.toISOString(), last_run_at: null }, { ...WIRE, id: 'x', next_run_at: null, last_run_at: null }] })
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
