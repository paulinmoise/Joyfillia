// A team's own Budget and the workers that failed twice (brief 027), as the screens get them.
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { bindBrainApi, type Rest } from '../brain/api'

import { teamApi, toTeam, type WireTeam } from './api'
import { MISSION_BUDGETS, nextBudget } from './budget'

const WIRE_TEAM: WireTeam = {
  boss_session: 'boss-1',
  workers: [{ position: 1, agent: 'frank', title: 'The pricing page', copy: 'mission-4-1', copy_ended: null, status: 'failed', failed_reason: 'crashed' }],
  budget: { limit: 0.1, spent: 0.11, runs: 2, reached: true },
  problems: [{ position: 1, agent: 'frank', title: 'The pricing page', reason: 'crashed', owner_only: false }]
}

let rest: ReturnType<typeof vi.fn>

beforeEach(() => {
  rest = vi.fn()
  bindBrainApi(rest as unknown as Rest)
})

describe('a team’s Budget and problems', () => {
  it('come to the screens in their shape', () => {
    const team = toTeam(WIRE_TEAM)

    expect(team?.budget).toEqual({ limit: 0.1, spent: 0.11, runs: 2, reached: true })
    expect(team?.problems).toEqual([{ position: 1, agent: 'frank', title: 'The pricing page', reason: 'crashed', ownerOnly: false }])
  })

  it('are none for a team made before Budgets, and absent from an add-on that sends neither', () => {
    expect(toTeam({ ...WIRE_TEAM, budget: null, problems: [] })?.budget).toBeNull()
    const older = toTeam({ boss_session: 'b', workers: [] })

    expect(older && 'budget' in older).toBe(false)
    expect(older && 'problems' in older).toBe(false)
  })
})

describe('the choices of a Mission’s Budget', () => {
  it('are those of the dialog, $2.00 among them', () => {
    expect(MISSION_BUDGETS).toEqual([0.1, 0.25, 0.5, 1, 2, 5, 10, 20])
  })

  it('go up to the next choice, and past the last one by doubling', () => {
    expect(nextBudget(0.1)).toBe(0.25)
    expect(nextBudget(0.3)).toBe(0.5)
    expect(nextBudget(2)).toBe(5)
    expect(nextBudget(20)).toBe(40)
    expect(nextBudget(6000)).toBe(10000)
  })
})

describe('teamApi', () => {
  it('starts a team with the Budget chosen, and leaves it to the engine’s $2.00 when unchanged', async () => {
    rest.mockResolvedValue({ mission: { id: 4 }, team: WIRE_TEAM })
    const asked = { workspaceId: 1, sessionId: 'boss-1', lead: 'teta', sentence: 'Launch week', workers: [] }

    await teamApi.start({ ...asked, budget: 0.1 })
    await teamApi.start({ ...asked, budget: 2 })

    expect(rest.mock.calls[0][1].body.budget).toBe(0.1)
    expect('budget' in rest.mock.calls[1][1].body).toBe(false)
  })

  it('raises a Mission’s Budget at its own door', async () => {
    rest.mockResolvedValue({})

    await teamApi.setBudget(4, 0.25)

    expect(rest).toHaveBeenCalledWith('/missions/4/budget?profile=default', { method: 'PUT', body: { budget: 0.25 } })
  })
})
