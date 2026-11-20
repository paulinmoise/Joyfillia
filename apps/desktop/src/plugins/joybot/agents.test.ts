import { describe, expect, it } from 'vitest'

import {
  asChiefOfStaff,
  assignFaces,
  CHIEF_OF_STAFF_ID,
  faceOf,
  groupByWorkspace,
  type JoyAgent,
  mascotFor,
  placeInWorkspaces,
  type ProfileRow,
  relativeAge,
  setFaces,
  toAgent,
  WORKING_WINDOW_MS,
  wornBy
} from './agents'
import { MASCOT_NAMES } from './ui/mascots/names'

const NOW = 1_800_000_000_000
const ctx = (waiting: string[] = []) => ({ now: NOW, waiting: new Set(waiting) })
const agent = (row: ProfileRow, waiting: string[] = []): JoyAgent => toAgent(row, ctx(waiting))

describe('toAgent', () => {
  it('uses the display name when there is one', () => {
    expect(agent({ name: 'frank', display_name: 'Frank' }).name).toBe('Frank')
  })

  it('goes by its id, written as a name, when nobody named it', () => {
    expect(agent({ name: 'frank' }).name).toBe('Frank')
    expect(agent({ name: 'frank', display_name: null }).name).toBe('Frank')
    expect(agent({ name: 'frank', display_name: '  ' }).name).toBe('Frank')
  })

  it('keeps the profile name as the id', () => {
    expect(agent({ name: 'frank', display_name: 'Frank' }).id).toBe('frank')
  })

  it('reads the role from the roster title', () => {
    expect(agent({ name: 'frank', ui_meta: { 'hermes-bots': { title: 'Researcher' } } }).role).toBe('Researcher')
  })

  it('has an empty role when nothing usable is stored', () => {
    expect(agent({ name: 'frank' }).role).toBe('')
    expect(agent({ name: 'frank', ui_meta: null }).role).toBe('')
    expect(agent({ name: 'frank', ui_meta: { 'hermes-bots': { title: 7 } } }).role).toBe('')
    expect(agent({ name: 'frank', ui_meta: { 'hermes-bots': 'broken' } }).role).toBe('')
  })

  it('uses the saved mascot when it is a real one', () => {
    expect(agent({ name: 'frank', ui_meta: { joybot: { mascot: 'teta' } } }).mascot).toBe('teta')
  })

  it('picks a mascot from the id when the saved one is missing or unknown', () => {
    const fallback = mascotFor('frank')

    expect(agent({ name: 'frank' }).mascot).toBe(fallback)
    expect(agent({ name: 'frank', ui_meta: { joybot: { mascot: 'dragon' } } }).mascot).toBe(fallback)
    expect(agent({ name: 'frank', ui_meta: { joybot: { mascot: 42 } } }).mascot).toBe(fallback)
  })

  it('ignores a Workspace saved in ui_meta: the Brain\'s register is the one record of who is where', () => {
    const row: ProfileRow = {
      name: 'frank',
      ui_meta: { joybot: { workspace: 'MenyaAI' }, 'hermes-bots': { sectionName: 'Old folder' } }
    }

    expect(agent(row).workspace).toBeNull()
    expect(agent({ name: 'frank' }).workspace).toBeNull()
  })

  it('is working while a worker reported in just inside the window, and idle just outside it', () => {
    expect(WORKING_WINDOW_MS).toBe(150_000)
    expect(agent({ name: 'frank', workerActiveAt: NOW - 149_000 }).state).toBe('working')
    expect(agent({ name: 'frank', workerActiveAt: NOW - 151_000 }).state).toBe('idle')
    expect(agent({ name: 'frank', workerActiveAt: null }).state).toBe('idle')
    expect(agent({ name: 'frank' }).state).toBe('idle')
  })

  it('is working while a conversation of its own is mid-reply', () => {
    expect(agent({ name: 'frank', busy: true }).state).toBe('working')
    expect(agent({ name: 'frank', busy: false }).state).toBe('idle')
  })

  it('is not working just because it spoke recently', () => {
    // A reply that finished 100 s ago is over; only `busy` or a live worker means work is going on.
    const row: ProfileRow = { name: 'frank', lastActiveAt: NOW - 100_000 }

    expect(agent(row).state).toBe('idle')
    expect(agent(row).lastActive).toBe('1m')
  })

  it('needs the Owner when it is waiting, even while working', () => {
    expect(agent({ name: 'frank', busy: true }, ['frank']).state).toBe('needs-owner')
    expect(agent({ name: 'frank', workerActiveAt: NOW - 1_000 }, ['frank']).state).toBe('needs-owner')
    expect(agent({ name: 'frank' }, ['frank']).state).toBe('needs-owner')
    expect(agent({ name: 'frank' }, ['shema']).state).toBe('idle')
  })

  it('shows the first line of the last message as the status', () => {
    expect(agent({ name: 'frank', lastMessagePreview: 'Reading seller pages\nand more' }).status).toBe('Reading seller pages')
    expect(agent({ name: 'frank', lastMessagePreview: '  Comparing prices  ' }).status).toBe('Comparing prices')
    expect(agent({ name: 'frank', lastMessagePreview: null }).status).toBe('')
    expect(agent({ name: 'frank' }).status).toBe('')
  })

  it('carries the conversation id through', () => {
    expect(agent({ name: 'frank', chatSessionId: 'abc' }).chatSessionId).toBe('abc')
    expect(agent({ name: 'frank' }).chatSessionId).toBeNull()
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
    expect(mascotFor('frank')).toBe(mascotFor('frank'))
  })

  it('never gives the Chief of Staff or the Helper drawing', () => {
    const picks = 'abcdefghijklmnopqrstuvwxyz'.split('').map(mascotFor)

    expect(picks).not.toContain('stella')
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
    expect(faceOf(CHIEF_OF_STAFF_ID)).toBe('stella')
    expect(faceOf(CHIEF_OF_STAFF_ID, 'teta')).toBe('teta')
  })

  it('uses the saved mascot when it is one of ours, else the stable default', () => {
    expect(faceOf('frank', 'shema')).toBe('shema')
    expect(faceOf('frank', 'unicorn')).toBe(mascotFor('frank'))
    expect(faceOf('frank')).toBe(mascotFor('frank'))
  })

  it('is the mascot the sidebar shows for that Agent', () => {
    for (const id of ['frank', 'teta', 'a-very-long-agent-name', 'x']) {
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
  const make = (id: string, workspace: string | null, state: JoyAgent['state'] = 'idle'): JoyAgent => ({
    id,
    name: id,
    role: '',
    mascot: 'frank',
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
  const staff = (id: string, workspace: null | string = null): JoyAgent => ({
    id,
    name: id,
    role: '',
    mascot: 'frank',
    workspace,
    status: '',
    state: 'idle',
    lastActive: '',
    chatSessionId: null
  })

  const BAKERY = { name: 'Bakery', memberIds: ['frank', 'shema'] }
  const LENDING = { name: 'Lending', memberIds: ['frank', 'mutoni'] }

  it('puts each Agent under the first Workspace that lists it', () => {
    const placed = placeInWorkspaces([staff('frank'), staff('shema'), staff('mutoni')], [BAKERY, LENDING])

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
    const frank = { ...staff('frank'), name: 'Frank', role: 'Researcher', state: 'working' as const }

    expect(placeInWorkspaces([frank], [BAKERY])[0]).toEqual({ ...frank, workspace: 'Bakery' })
  })
})

describe('asChiefOfStaff', () => {
  const base: JoyAgent = {
    id: 'default',
    name: 'default',
    role: '',
    mascot: 'frank',
    workspace: 'MenyaAI',
    status: 'Hello',
    state: 'working',
    lastActive: 'now',
    chatSessionId: 'c1'
  }

  const labels = { name: 'Stella', role: 'Chief of Staff' }

  it("gives the Company's first Agent its name, role and mascot, in no Workspace", () => {
    expect(asChiefOfStaff({ ...base, mascot: 'stella' }, labels)).toEqual({
      ...base,
      name: 'Stella',
      role: 'Chief of Staff',
      mascot: 'stella',
      workspace: null
    })
  })

  it('keeps a name and role the Owner has chosen', () => {
    const renamed = asChiefOfStaff({ ...base, name: 'Imena', role: 'Right hand' }, labels)

    expect(renamed.name).toBe('Imena')
    expect(renamed.role).toBe('Right hand')
    // The mascot is whatever `faceOf` gave: Stella by default, or the Owner's pick.
    expect(renamed.mascot).toBe('frank')
  })
})

describe('an Agent whose hiring broke off', () => {
  it('is marked as half-hired, with the Workspace it was meant for', () => {
    expect(agent({ name: 'ganza', ui_meta: { joybot: { finished: false, hiring: { workspaceId: 3 } } } }).hiring).toEqual({ workspaceId: 3 })
    expect(agent({ name: 'ganza', ui_meta: { joybot: { finished: false } } }).hiring).toEqual({ workspaceId: null })
    expect(agent({ name: 'ganza', ui_meta: { joybot: { finished: false, hiring: { workspaceId: 'x' } } } }).hiring).toEqual({ workspaceId: null })
  })

  it('is not marked on any other Agent', () => {
    expect('hiring' in agent({ name: 'frank' })).toBe(false)
    expect('hiring' in agent({ name: 'frank', ui_meta: { joybot: { finished: true, hiring: { workspaceId: 3 } } } })).toBe(false)
  })
})

describe('a character for each Agent', () => {
  const faces = (agents: { id: string; saved?: unknown }[]) => assignFaces(agents)

  it('gives an Agent named like a character that character', () => {
    expect(faces([{ id: 'shema' }, { id: 'teta' }, { id: 'default' }])).toEqual({ default: 'stella', shema: 'shema', teta: 'teta' })
  })

  it('gives no two Agents the same character while there are characters left', () => {
    const given = faces(['a', 'b', 'c', 'd', 'e', 'f', 'default'].map(id => ({ id })))

    expect(new Set(Object.values(given)).size).toBe(7)
  })

  it('keeps what the Owner chose, and lets nobody else wear it', () => {
    const given = faces([{ id: 'keza', saved: 'shema' }, { id: 'shema' }, { id: 'teta' }])

    expect(given.keza).toBe('shema')
    expect(given.teta).toBe('teta')
    expect(given.shema).not.toBe('shema')
    expect(new Set(Object.values(given)).size).toBe(3)
  })

  it('lets the first by id keep a character two Agents were both given', () => {
    const given = faces([{ id: 'zed', saved: 'frank' }, { id: 'amy', saved: 'frank' }])

    expect(given.amy).toBe('frank')
    expect(given.zed).not.toBe('frank')
  })

  it('shares characters only when there are more Agents than characters', () => {
    const many = Array.from({ length: 10 }, (_, n) => ({ id: `agent${n}` }))

    expect(new Set(Object.values(faces(many))).size).toBe(8)
  })

  it('is the one every screen asks, once the Agents are known', () => {
    setFaces({ teta: 'kagabo' })
    expect(faceOf('teta')).toBe('kagabo')
    expect(faceOf('teta', 'frank')).toBe('kagabo')

    setFaces({})
    expect(faceOf('teta')).toBe('teta')
    expect(faceOf('teta', 'frank')).toBe('frank')
  })

  it('tells the picker who wears what, but for the Agent being changed', () => {
    const agents = [
      { id: 'keza', name: 'Frank', mascot: 'frank' as const },
      { id: 'shema', name: 'Shema', mascot: 'shema' as const }
    ]

    expect(wornBy(agents)).toEqual({ frank: 'Frank', shema: 'Shema' })
    expect(wornBy(agents, 'keza')).toEqual({ shema: 'Shema' })
  })
})
