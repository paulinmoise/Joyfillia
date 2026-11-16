import { describe, expect, it } from 'vitest'

import {
  asChiefOfStaff,
  CHIEF_OF_STAFF_ID,
  faceOf,
  groupByWorkspace,
  type GwizaAgent,
  mascotFor,
  placeInWorkspaces,
  type ProfileRow,
  relativeAge,
  toAgent,
  WORKING_WINDOW_MS
} from './agents'
import { MASCOT_NAMES } from './ui/mascots/names'

const NOW = 1_800_000_000_000
const ctx = (waiting: string[] = []) => ({ now: NOW, waiting: new Set(waiting) })
const agent = (row: ProfileRow, waiting: string[] = []): GwizaAgent => toAgent(row, ctx(waiting))

describe('toAgent', () => {
  it('uses the display name when there is one', () => {
    expect(agent({ name: 'keza', display_name: 'Keza' }).name).toBe('Keza')
  })

  it('goes by its id, written as a name, when nobody named it', () => {
    expect(agent({ name: 'keza' }).name).toBe('Keza')
    expect(agent({ name: 'keza', display_name: null }).name).toBe('Keza')
    expect(agent({ name: 'keza', display_name: '  ' }).name).toBe('Keza')
  })

  it('keeps the profile name as the id', () => {
    expect(agent({ name: 'keza', display_name: 'Keza' }).id).toBe('keza')
  })

  it('reads the role from the roster title', () => {
    expect(agent({ name: 'keza', ui_meta: { 'hermes-bots': { title: 'Researcher' } } }).role).toBe('Researcher')
  })

  it('has an empty role when nothing usable is stored', () => {
    expect(agent({ name: 'keza' }).role).toBe('')
    expect(agent({ name: 'keza', ui_meta: null }).role).toBe('')
    expect(agent({ name: 'keza', ui_meta: { 'hermes-bots': { title: 7 } } }).role).toBe('')
    expect(agent({ name: 'keza', ui_meta: { 'hermes-bots': 'broken' } }).role).toBe('')
  })

  it('uses the saved mascot when it is a real one', () => {
    expect(agent({ name: 'keza', ui_meta: { gwizabot: { mascot: 'teta' } } }).mascot).toBe('teta')
  })

  it('picks a mascot from the id when the saved one is missing or unknown', () => {
    const fallback = mascotFor('keza')

    expect(agent({ name: 'keza' }).mascot).toBe(fallback)
    expect(agent({ name: 'keza', ui_meta: { gwizabot: { mascot: 'dragon' } } }).mascot).toBe(fallback)
    expect(agent({ name: 'keza', ui_meta: { gwizabot: { mascot: 42 } } }).mascot).toBe(fallback)
  })

  it('ignores a Workspace saved in ui_meta: the Brain\'s register is the one record of who is where', () => {
    const row: ProfileRow = {
      name: 'keza',
      ui_meta: { gwizabot: { workspace: 'MenyaAI' }, 'hermes-bots': { sectionName: 'Old folder' } }
    }

    expect(agent(row).workspace).toBeNull()
    expect(agent({ name: 'keza' }).workspace).toBeNull()
  })

  it('is working while a worker reported in just inside the window, and idle just outside it', () => {
    expect(WORKING_WINDOW_MS).toBe(150_000)
    expect(agent({ name: 'keza', workerActiveAt: NOW - 149_000 }).state).toBe('working')
    expect(agent({ name: 'keza', workerActiveAt: NOW - 151_000 }).state).toBe('idle')
    expect(agent({ name: 'keza', workerActiveAt: null }).state).toBe('idle')
    expect(agent({ name: 'keza' }).state).toBe('idle')
  })

  it('is working while a conversation of its own is mid-reply', () => {
    expect(agent({ name: 'keza', busy: true }).state).toBe('working')
    expect(agent({ name: 'keza', busy: false }).state).toBe('idle')
  })

  it('is not working just because it spoke recently', () => {
    // A reply that finished 100 s ago is over; only `busy` or a live worker means work is going on.
    const row: ProfileRow = { name: 'keza', lastActiveAt: NOW - 100_000 }

    expect(agent(row).state).toBe('idle')
    expect(agent(row).lastActive).toBe('1m')
  })

  it('needs the Owner when it is waiting, even while working', () => {
    expect(agent({ name: 'keza', busy: true }, ['keza']).state).toBe('needs-owner')
    expect(agent({ name: 'keza', workerActiveAt: NOW - 1_000 }, ['keza']).state).toBe('needs-owner')
    expect(agent({ name: 'keza' }, ['keza']).state).toBe('needs-owner')
    expect(agent({ name: 'keza' }, ['shema']).state).toBe('idle')
  })

  it('shows the first line of the last message as the status', () => {
    expect(agent({ name: 'keza', lastMessagePreview: 'Reading seller pages\nand more' }).status).toBe('Reading seller pages')
    expect(agent({ name: 'keza', lastMessagePreview: '  Comparing prices  ' }).status).toBe('Comparing prices')
    expect(agent({ name: 'keza', lastMessagePreview: null }).status).toBe('')
    expect(agent({ name: 'keza' }).status).toBe('')
  })

  it('carries the conversation id through', () => {
    expect(agent({ name: 'keza', chatSessionId: 'abc' }).chatSessionId).toBe('abc')
    expect(agent({ name: 'keza' }).chatSessionId).toBeNull()
  })

  it('returns a complete Agent from a row with only a name', () => {
    expect(agent({ name: 'x' })).toEqual({
      id: 'x',
      name: 'X',
      role: '',
      mascot: mascotFor('x'),
      workspace: null,
      status: '',
      state: 'idle',
      lastActive: '',
      chatSessionId: null
    })
  })

  it('maps one hundred rows without error', () => {
    const rows = Array.from({ length: 100 }, (_, i): ProfileRow => ({ name: `agent-${i}`, lastActiveAt: NOW - i * 10_000 }))

    expect(rows.map(row => agent(row))).toHaveLength(100)
  })
})

describe('mascotFor', () => {
  it('gives the same mascot for the same id every time', () => {
    expect(mascotFor('keza')).toBe(mascotFor('keza'))
  })

  it('never gives the Chief of Staff or the Helper drawing', () => {
    const picks = 'abcdefghijklmnopqrstuvwxyz'.split('').map(mascotFor)

    expect(picks).not.toContain('gwiza')
    expect(picks).not.toContain('helper')

    for (const pick of picks) {
      expect(MASCOT_NAMES).toContain(pick)
    }
  })

  it('spreads ids over several mascots', () => {
    expect(new Set('abcdefghijklmnopqrstuvwxyz'.split('').map(mascotFor)).size).toBeGreaterThanOrEqual(4)
  })
})

describe('faceOf', () => {
  it('gives the first Agent the Chief of Staff mascot until the Owner picks another', () => {
    expect(faceOf(CHIEF_OF_STAFF_ID)).toBe('gwiza')
    expect(faceOf(CHIEF_OF_STAFF_ID, 'teta')).toBe('teta')
  })

  it('uses the saved mascot when it is one of ours, else the stable default', () => {
    expect(faceOf('keza', 'shema')).toBe('shema')
    expect(faceOf('keza', 'unicorn')).toBe(mascotFor('keza'))
    expect(faceOf('keza')).toBe(mascotFor('keza'))
  })

  it('is the mascot the sidebar shows for that Agent', () => {
    for (const id of ['keza', 'teta', 'a-very-long-agent-name', 'x']) {
      expect(toAgent({ name: id }, { now: 0, waiting: new Set() }).mascot).toBe(faceOf(id))
    }
  })
})

describe('relativeAge', () => {
  it('says now under a minute', () => {
    expect(relativeAge(NOW - 59_000, NOW)).toBe('now')
    expect(relativeAge(NOW, NOW)).toBe('now')
  })

  it('counts minutes, hours and days', () => {
    expect(relativeAge(NOW - 52 * 60_000, NOW)).toBe('52m')
    expect(relativeAge(NOW - 2 * 3_600_000, NOW)).toBe('2h')
    expect(relativeAge(NOW - 3 * 86_400_000, NOW)).toBe('3d')
  })

  it('is empty when the time is unknown or in the future', () => {
    expect(relativeAge(null, NOW)).toBe('')
    expect(relativeAge(undefined, NOW)).toBe('')
    expect(relativeAge(NOW + 5_000, NOW)).toBe('')
  })
})

describe('groupByWorkspace', () => {
  const make = (id: string, workspace: string | null, state: GwizaAgent['state'] = 'idle'): GwizaAgent => ({
    id,
    name: id,
    role: '',
    mascot: 'keza',
    workspace,
    status: '',
    state,
    lastActive: '',
    chatSessionId: null
  })

  it('puts Agents with no Workspace in one group, first', () => {
    const groups = groupByWorkspace([make('a', 'Zeta'), make('b', null), make('c', null), make('d', 'Alpha')])

    expect(groups.map(group => group.workspace)).toEqual([null, 'Alpha', 'Zeta'])
    expect(groups[0].agents.map(a => a.id)).toEqual(['b', 'c'])
  })

  it('leaves out the no-Workspace group when every Agent has one', () => {
    expect(groupByWorkspace([make('a', 'Alpha')]).map(group => group.workspace)).toEqual(['Alpha'])
  })

  it('orders a group by who needs the Owner, then who is working, then by name', () => {
    const groups = groupByWorkspace([
      make('zed', 'Alpha'),
      make('amy', 'Alpha'),
      make('bob', 'Alpha', 'working'),
      make('cat', 'Alpha', 'needs-owner')
    ])

    expect(groups[0].agents.map(a => a.id)).toEqual(['cat', 'bob', 'amy', 'zed'])
  })

  it('returns no groups for no Agents', () => {
    expect(groupByWorkspace([])).toEqual([])
  })
})

describe('placeInWorkspaces', () => {
  const staff = (id: string, workspace: null | string = null): GwizaAgent => ({
    id,
    name: id,
    role: '',
    mascot: 'keza',
    workspace,
    status: '',
    state: 'idle',
    lastActive: '',
    chatSessionId: null
  })

  const BAKERY = { name: 'Bakery', memberIds: ['keza', 'shema'] }
  const LENDING = { name: 'Lending', memberIds: ['keza', 'mutoni'] }

  it('puts each Agent under the first Workspace that lists it', () => {
    const placed = placeInWorkspaces([staff('keza'), staff('shema'), staff('mutoni')], [BAKERY, LENDING])

    expect(placed.map(agent => agent.workspace)).toEqual(['Bakery', 'Bakery', 'Lending'])
  })

  it('leaves an Agent in no Workspace ungrouped', () => {
    expect(placeInWorkspaces([staff('teta', 'Stale')], [BAKERY])[0].workspace).toBeNull()
    expect(placeInWorkspaces([staff('teta')], [])[0].workspace).toBeNull()
  })

  it('never moves the Chief of Staff', () => {
    const placed = placeInWorkspaces([staff(CHIEF_OF_STAFF_ID)], [{ name: 'Bakery', memberIds: [CHIEF_OF_STAFF_ID] }])

    expect(placed[0].workspace).toBeNull()
  })

  it('changes nothing else about an Agent', () => {
    const keza = { ...staff('keza'), name: 'Keza', role: 'Researcher', state: 'working' as const }

    expect(placeInWorkspaces([keza], [BAKERY])[0]).toEqual({ ...keza, workspace: 'Bakery' })
  })
})

describe('asChiefOfStaff', () => {
  const base: GwizaAgent = {
    id: 'default',
    name: 'default',
    role: '',
    mascot: 'keza',
    workspace: 'MenyaAI',
    status: 'Hello',
    state: 'working',
    lastActive: 'now',
    chatSessionId: 'c1'
  }

  const labels = { name: 'Gwiza', role: 'Chief of Staff' }

  it("gives the Company's first Agent its name, role and mascot, in no Workspace", () => {
    expect(asChiefOfStaff({ ...base, mascot: 'gwiza' }, labels)).toEqual({
      ...base,
      name: 'Gwiza',
      role: 'Chief of Staff',
      mascot: 'gwiza',
      workspace: null
    })
  })

  it('keeps a name and role the Owner has chosen', () => {
    const renamed = asChiefOfStaff({ ...base, name: 'Imena', role: 'Right hand' }, labels)

    expect(renamed.name).toBe('Imena')
    expect(renamed.role).toBe('Right hand')
    // The mascot is whatever `faceOf` gave: Gwiza by default, or the Owner's pick.
    expect(renamed.mascot).toBe('keza')
  })
})

describe('an Agent whose hiring broke off', () => {
  it('is marked as half-hired, with the Workspace it was meant for', () => {
    expect(agent({ name: 'ganza', ui_meta: { gwizabot: { finished: false, hiring: { workspaceId: 3 } } } }).hiring).toEqual({ workspaceId: 3 })
    expect(agent({ name: 'ganza', ui_meta: { gwizabot: { finished: false } } }).hiring).toEqual({ workspaceId: null })
    expect(agent({ name: 'ganza', ui_meta: { gwizabot: { finished: false, hiring: { workspaceId: 'x' } } } }).hiring).toEqual({ workspaceId: null })
  })

  it('is not marked on any other Agent', () => {
    expect('hiring' in agent({ name: 'keza' })).toBe(false)
    expect('hiring' in agent({ name: 'keza', ui_meta: { gwizabot: { finished: true, hiring: { workspaceId: 3 } } } })).toBe(false)
  })
})
