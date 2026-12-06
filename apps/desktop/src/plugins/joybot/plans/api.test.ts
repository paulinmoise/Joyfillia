// JOYBOT: brief 304, slice 4. plans/api.ts is the one place that sends "plan" to main: an Agent onto the plan, new Agents
// on the plan, and a team's workers onto the plan are asked of main (loosen.ts); back on a key is written here.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const world = vi.hoisted(() => ({ call: vi.fn(), loosen: vi.fn() }))

vi.mock('../brain/api', () => ({ call: world.call, withQuery: (path: string) => path }))

import { plansApi } from './api'

beforeEach(() => {
  world.call.mockResolvedValue({})
  ;(window as unknown as { hermesDesktop?: unknown }).hermesDesktop = { askToLoosen: world.loosen }
})

afterEach(() => {
  vi.clearAllMocks()
  delete (window as unknown as { hermesDesktop?: unknown }).hermesDesktop
})

describe('onto the plan, through main', () => {
  it('asks main to put an Agent on the plan, and gives its answer; never writes it from the window', async () => {
    world.loosen.mockResolvedValue('kept')

    expect(await plansApi.setThinks('frank', 'plan')).toBe('kept')
    expect(world.loosen).toHaveBeenCalledWith({ kind: 'thinks', agentId: 'frank' })
    expect(world.call).not.toHaveBeenCalled()
  })

  it('asks main for new Agents on the plan, and for a team\'s workers in one ask', async () => {
    world.loosen.mockResolvedValue('changed')

    expect(await plansApi.setNewAgents('plan')).toBe('changed')
    expect(await plansApi.putTeamOnPlan('boss', ['w1', 'w2'])).toBe('changed')
    expect(world.loosen.mock.calls).toEqual([[{ kind: 'new-agents' }], [{ kind: 'team', lead: 'boss', agentIds: ['w1', 'w2'] }]])
    expect(world.call).not.toHaveBeenCalled()
  })

  it('rejects when main could not make the change, refused it, or there is no main to ask', async () => {
    world.loosen.mockResolvedValueOnce('failed').mockResolvedValueOnce('refused')

    await expect(plansApi.setThinks('frank', 'plan')).rejects.toThrow()
    await expect(plansApi.setNewAgents('plan')).rejects.toThrow()
    delete (window as unknown as { hermesDesktop?: unknown }).hermesDesktop
    await expect(plansApi.putTeamOnPlan('boss', ['w1'])).rejects.toThrow()
  })

  // Brief 304, send-back 1 (review 310, finding 4): a yes whose level moved meanwhile changed nothing.
  it('rejects when a level moved while the person answered, naming it so', async () => {
    world.loosen.mockResolvedValue('moved')

    await expect(plansApi.setThinks('frank', 'plan')).rejects.toMatchObject({ answer: 'moved' })
    await expect(plansApi.putTeamOnPlan('boss', ['w1'])).rejects.toMatchObject({ answer: 'moved' })
  })

  it('writes back on a key itself, as before', async () => {
    expect(await plansApi.setThinks('frank', 'key')).toBe('changed')
    expect(await plansApi.setNewAgents('key')).toBe('changed')
    expect(world.call.mock.calls).toEqual([
      ['/agents/frank/thinks', { method: 'PUT', body: { on: 'key' } }],
      ['/plans/new-agents', { method: 'PUT', body: { on: 'key' } }]
    ])
    expect(world.loosen).not.toHaveBeenCalled()
  })
})
