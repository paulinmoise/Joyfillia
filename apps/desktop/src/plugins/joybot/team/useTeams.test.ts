import { describe, expect, it } from 'vitest'

import type { MissionLine } from '../missions/api'

import type { CopyEnded } from './api'
import { teamsOf } from './useTeams'

function line(state: string, ended: (CopyEnded | null)[]): MissionLine {
  return {
    mission: { id: 18, workspaceId: 12, lead: 'shema', sentence: 'Three files', state },
    team: {
      bossSession: 'boss-1',
      workers: ended.map((copyEnded, at) => ({
        position: at + 1,
        agent: `agent-${at}`,
        title: 'A file',
        copy: `mission-18-${at + 1}`,
        copyEnded,
        status: 'stopped',
        failedReason: null
      }))
    }
  } as unknown as MissionLine
}

describe('teamsOf', () => {
  it('keeps a stopped team on screen while a worker’s copy is still there, so it can be thrown away', () => {
    expect(teamsOf([line('stopped', [null, 'thrown_away'])]).map(found => found.missionId)).toEqual([18])
  })

  it('lets a finished team go once every copy is merged or thrown away', () => {
    expect(teamsOf([line('stopped', ['merged', 'thrown_away'])])).toEqual([])
    expect(teamsOf([line('accepted', ['merged', 'merged'])])).toEqual([])
  })

  it('keeps a finished team while a merged worker’s copy is still there for files its history leaves out', () => {
    const kept = line('accepted', ['merged', 'merged'])
    kept.team!.workers[1].keptFiles = ['.env']

    expect(teamsOf([kept])).toHaveLength(1)
  })

  it('keeps a finished team that was asked to close, so its Session can still be closed from it', () => {
    const asked = line('accepted', ['merged', 'thrown_away'])
    asked.team!.merge = { run: 'r', going: false, result: { merged: [], clash: null, notes: [], saved: false, ready: false, stopped: 'x' }, refused: null, failed: false }

    expect(teamsOf([asked])).toHaveLength(1)
  })

  it('shows a team at work', () => {
    expect(teamsOf([line('running', [null, null])])).toHaveLength(1)
  })
})
