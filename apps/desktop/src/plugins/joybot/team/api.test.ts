import { beforeEach, describe, expect, it, vi } from 'vitest'

import { bindBrainApi, type Rest } from '../brain/api'

import { teamApi, toTeam, type WireTeam } from './api'
import table from './worker-calls.cases.json'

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
      body: { workspace_id: 1, session_id: 'boss-1', lead: 'teta', sentence: 'Launch week', workers },
      timeoutMs: 180_000
    })

    await teamApi.start({ workspaceId: 1, sessionId: 'boss-1', lead: 'teta', sentence: 'Launch week', workers, line: 'Saved before the workers started' })
    expect(rest.mock.calls[1][1].body.line).toBe('Saved before the workers started')
    expect(rest.mock.calls[1][1].body).not.toHaveProperty('first_save')

    await teamApi.start({ workspaceId: 1, sessionId: 'boss-1', lead: 'teta', sentence: 'Launch week', workers, firstSave: true })
    expect(rest.mock.calls[2][1].body.first_save).toBe(true)
  })
})

describe('teamApi.close', () => {
  it('asks the team’s own door with the line the person saw, or none, and hands back the run it started', async () => {
    rest.mockResolvedValue({ run: 'run-1', going: true })

    expect(await teamApi.close(4, 'June prices')).toBe('run-1')
    expect(rest).toHaveBeenCalledWith('/teams/4/close?profile=default', { method: 'POST', body: { line: 'June prices' } })

    await teamApi.close(4, null)
    expect(rest.mock.calls[1][1].body).toEqual({ line: null })
  })

  it('never reads an answer without a run as started', async () => {
    rest.mockResolvedValue({ going: true })

    await expect(teamApi.close(4, null)).rejects.toThrow()
  })
})

describe('the end of a Save, merge and close all, in the team’s state', () => {
  const end = (result: unknown) => toTeam({ ...WIRE_TEAM, merge: { run: 'r', going: false, result, refused: null, failed: false } })?.merge?.result

  it('is read with what was saved, whether all of it is in, and why it stopped', () => {
    expect(end({ saved: true, merged: [1], clash: null, notes: [], ready: false, stopped: 'Teta did not finish its work.' })).toEqual({
      merged: [1],
      clash: null,
      notes: [],
      saved: true,
      ready: false,
      stopped: 'Teta did not finish its work.'
    })
  })

  it('is never read as ready unless the add-on says so in so many words', () => {
    expect(end({ saved: 'yes', merged: [], clash: null, notes: [], ready: false, stopped: 3 })).toEqual({ merged: [], clash: null, notes: [], saved: false, ready: false, stopped: null })
    expect(end({ merged: [], clash: null, notes: [], ready: 'true' })).toEqual({ merged: [], clash: null, notes: [] })
  })
})

describe('teamApi.merge', () => {
  it('asks the team’s own door to start, and hands back the run it started', async () => {
    rest.mockResolvedValue({ run: 'run-1', going: true })

    expect(await teamApi.merge(4)).toBe('run-1')
    expect(rest).toHaveBeenCalledWith('/teams/4/merge?profile=default', { method: 'POST' })
  })

  it('does not take an answer with no run for a start', async () => {
    rest.mockResolvedValue({ merged: [1], clash: null, notes: [] })

    await expect(teamApi.merge(4)).rejects.toThrow()
  })
})

describe('toTeam, the team’s last Merge what is done (brief 330)', () => {
  it('reads it going, then what it gave', () => {
    const going = { run: 'run-1', going: true, result: null, refused: null, failed: false }
    const ended = { run: 'run-1', going: false, result: { merged: [1], clash: null, notes: ['Merged.'] }, refused: null, failed: false }

    expect(toTeam({ ...WIRE_TEAM, merge: going })?.merge).toEqual(going)
    expect(toTeam({ ...WIRE_TEAM, merge: ended })?.merge).toEqual(ended)
    expect(toTeam({ ...WIRE_TEAM, merge: null })?.merge).toBeNull()
  })

  it('reads a refusal in its words, and a merge it cannot read as none', () => {
    const refused = { run: 'run-2', going: false, result: null, refused: 'This folder has unsaved changes.', failed: false }

    expect(toTeam({ ...WIRE_TEAM, merge: refused })?.merge).toEqual(refused)
    expect(toTeam({ ...WIRE_TEAM, merge: 'going' as never })?.merge).toBeNull()
    expect(toTeam({ ...WIRE_TEAM, merge: { run: 7, going: 'yes' } as never })?.merge).toBeNull()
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

  it('passes on why, in the words of the history', () => {
    const why = '1 of its saves is not in the folder'
    const team = toTeam({ ...WIRE_TEAM, workers: [{ ...WIRE_TEAM.workers[0], kept_files: [], kept_why: why }] })

    expect(team?.workers[0]).toMatchObject({ keptFiles: [], keptWhy: why })
  })
})

describe('teamApi.commands', () => {
  it.each(table.cases)('draws $name as the commands a person reads', async ({ calls, commands }) => {
    rest.mockResolvedValue({ readable: true, on_plan: false, calls })

    expect(await teamApi.commands(4, 2)).toEqual({ onPlan: false, commands })
    expect(rest.mock.calls[0][0]).toBe('/teams/4/workers/2/commands?profile=default')
  })

  it('says whether the worker is on the plan', async () => {
    rest.mockResolvedValue({ readable: true, on_plan: true, calls: [] })

    expect(await teamApi.commands(4, 2)).toEqual({ onPlan: true, commands: [] })
  })

  it.each([{ readable: false, on_plan: false, calls: [] }, { readable: true, calls: 'no' }, null, 'x', {}])('knows nothing from %j', async answer => {
    rest.mockResolvedValue(answer)

    expect(await teamApi.commands(4, 2)).toBeNull()
  })

  it('reads past a call that is not one', async () => {
    rest.mockResolvedValue({ readable: true, on_plan: false, calls: [null, 7, { id: 'a' }, { id: 'b', tool: 'read_file', command: 'x', result: {} }] })

    expect(await teamApi.commands(4, 2)).toEqual({ onPlan: false, commands: [] })
  })
})
