import { beforeEach, describe, expect, it, vi } from 'vitest'

import { bindBrainApi, type Rest } from '../brain/api'

import { teamApi, toTeam, type WireTeam } from './api'

const WIRE_TEAM: WireTeam = {
  boss_session: 'boss-1',
  workers: [
    { position: 1, agent: 'frank', title: 'The pricing page', copy: 'mission-4-1', copy_ended: 'merged', status: 'done', failed_reason: null },
    { position: 2, agent: 'shema', title: 'The questions page', copy: 'mission-4-2', copy_ended: null, status: 'running', failed_reason: null }
  ]
}

const TEAM = {
  bossSession: 'boss-1',
  workers: [
    { position: 1, agent: 'frank', title: 'The pricing page', copy: 'mission-4-1', copyEnded: 'merged', status: 'done', failedReason: null },
    { position: 2, agent: 'shema', title: 'The questions page', copy: 'mission-4-2', copyEnded: null, status: 'running', failedReason: null }
  ]
}

let rest: ReturnType<typeof vi.fn>

beforeEach(() => {
  rest = vi.fn()
  bindBrainApi(rest as unknown as Rest)
})

describe('toTeam', () => {
  it('turns the engine’s shape into the screens’ shape, and a planned Mission into none', () => {
    expect(toTeam(WIRE_TEAM)).toEqual(TEAM)
    expect(toTeam(null)).toBeNull()
    expect(toTeam(undefined)).toBeNull()
  })
})

describe('teamApi.start', () => {
  it('sends the Owner’s workers, the Session and the Boss, and the line only when there are unsaved changes', async () => {
    rest.mockResolvedValue({ mission: { id: 4 }, team: WIRE_TEAM })

    const workers = [{ agent: 'frank', job: 'The pricing page', effort: 'through' as const }]
    const answer = await teamApi.start({ workspaceId: 1, sessionId: 'boss-1', lead: 'teta', sentence: 'Launch week', workers })

    expect(answer).toEqual({ missionId: 4, team: TEAM })
    expect(rest).toHaveBeenCalledWith('/teams?profile=default', {
      method: 'POST',
      body: { workspace_id: 1, session_id: 'boss-1', lead: 'teta', sentence: 'Launch week', workers }
    })

    await teamApi.start({ workspaceId: 1, sessionId: 'boss-1', lead: 'teta', sentence: 'Launch week', workers, line: 'Saved before the workers started' })
    expect(rest.mock.calls[1][1].body.line).toBe('Saved before the workers started')
  })
})

describe('teamApi.merge', () => {
  it('asks the team’s own door and hands back what was merged and the clash', async () => {
    const answer = { merged: [1], clash: null, notes: [] }
    rest.mockResolvedValue(answer)

    expect(await teamApi.merge(4)).toEqual(answer)
    expect(rest).toHaveBeenCalledWith('/teams/4/merge?profile=default', { method: 'POST' })
  })
})

describe('teamApi.keepFolders', () => {
  it('names the worker by its number and the files the clash named', async () => {
    rest.mockResolvedValue({ kept: ['prices.md'] })

    expect(await teamApi.keepFolders(4, 2, ['prices.md'])).toEqual({ kept: ['prices.md'] })
    expect(rest).toHaveBeenCalledWith('/teams/4/keep-folders?profile=default', { method: 'POST', body: { position: 2, paths: ['prices.md'] } })
  })
})

describe('teamApi.throwAway', () => {
  it('always carries the Owner’s yes, as true itself', async () => {
    rest.mockResolvedValue({ thrown_away: 2 })

    await teamApi.throwAway(4, 2)
    expect(rest).toHaveBeenCalledWith('/teams/4/throw-away?profile=default', { method: 'POST', body: { position: 2, yes: true } })
  })
})

describe('toTeam, a merged copy kept for files its history leaves out', () => {
  it('names those files, and only for that worker', () => {
    const kept: WireTeam = {
      ...WIRE_TEAM,
      workers: [{ ...WIRE_TEAM.workers[0], kept_files: ['.env', 'node_modules/'] }, WIRE_TEAM.workers[1]]
    }

    const team = toTeam(kept)

    expect(team?.workers[0].keptFiles).toEqual(['.env', 'node_modules/'])
    expect(team?.workers[1].keptFiles).toBeUndefined()
  })
})
