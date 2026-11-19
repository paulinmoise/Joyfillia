import { describe, expect, it } from 'vitest'

import type { JoyAgent } from './agents'
import { greeting, liveNow, needsYou, summaryLine, todayLine, workspaceRows } from './missionControl'

const agent = (id: string, state: JoyAgent['state'] = 'idle', status = ''): JoyAgent => ({
  id,
  name: id,
  role: '',
  mascot: 'frank',
  workspace: null,
  status,
  state,
  lastActive: '',
  chatSessionId: null
})

describe('greeting', () => {
  it('follows the time of day', () => {
    expect(greeting(5, 'Moses')).toBe('Good morning, Moses.')
    expect(greeting(8, 'Moses')).toBe('Good morning, Moses.')
    expect(greeting(12, 'Moses')).toBe('Good afternoon, Moses.')
    expect(greeting(17, 'Moses')).toBe('Good afternoon, Moses.')
    expect(greeting(18, 'Moses')).toBe('Good evening, Moses.')
    expect(greeting(3, 'Moses')).toBe('Good evening, Moses.')
  })

  it('drops the name when it is not known', () => {
    expect(greeting(22, '')).toBe('Good evening.')
    expect(greeting(9, '   ')).toBe('Good morning.')
  })
})

describe('summaryLine', () => {
  it('points a new Company at its first step', () => {
    expect(summaryLine([])).toBe('Hire your first Agent to get started.')
  })

  it('counts what is waiting for the Owner', () => {
    expect(summaryLine([agent('a', 'needs-owner'), agent('b', 'needs-owner'), agent('c', 'working')])).toBe(
      'Two things need you. Everything else is moving.'
    )
    expect(summaryLine([agent('a', 'needs-owner'), agent('b')])).toBe('One thing needs you. Everything else is moving.')
    expect(summaryLine(Array.from({ length: 12 }, (_, i) => agent(`a${i}`, 'needs-owner')))).toBe(
      '12 things need you. Everything else is moving.'
    )
  })

  it('says who is working when nothing is waiting', () => {
    expect(summaryLine([agent('a', 'working'), agent('b', 'working'), agent('c', 'working')])).toBe(
      'Nothing needs you. 3 Agents are working.'
    )
    expect(summaryLine([agent('a', 'working'), agent('b')])).toBe('Nothing needs you. 1 Agent is working.')
    expect(summaryLine([agent('a'), agent('b')])).toBe('Nothing needs you. Your Agents are idle.')
  })
})

describe('needsYou and liveNow', () => {
  const staff = [agent('a', 'working', 'Reading'), agent('b', 'needs-owner'), agent('c'), agent('d', 'needs-owner')]

  it('picks the Agents waiting for the Owner, in the order given', () => {
    expect(needsYou(staff).map(a => a.id)).toEqual(['b', 'd'])
  })

  it('picks the Agents at work', () => {
    expect(liveNow(staff).map(a => a.id)).toEqual(['a'])
  })
})

describe('todayLine', () => {
  it('writes the date the way the design does', () => {
    expect(todayLine(new Date(2026, 10, 15))).toBe('Sunday 15 November')
    expect(todayLine(new Date(2026, 0, 1))).toBe('Thursday 1 January')
  })
})

describe('workspaceRows', () => {
  const staff = [agent('frank', 'working'), agent('teta', 'needs-owner'), agent('mutoni'), agent('shema', 'working')]

  const register = [
    { id: 1, name: 'MenyaAI', memberIds: ['frank', 'teta'] },
    { id: 2, name: 'Bakery', memberIds: ['mutoni'] },
    { id: 3, name: 'Empty', memberIds: [] }
  ]

  it('counts the Members, and tells of the one that waits before the one at work', () => {
    const [menya, bakery, empty] = workspaceRows(register, staff, null)

    expect(menya).toMatchObject({ id: 1, name: 'MenyaAI', members: 2, about: { name: 'teta', state: 'needs-owner' } })
    expect(bakery).toMatchObject({ members: 1, about: null })
    expect(empty).toMatchObject({ members: 0, about: null, tint: undefined })
  })

  it('tells of a Member at work when nobody waits', () => {
    const [row] = workspaceRows([{ id: 1, name: 'A', memberIds: ['frank', 'mutoni'] }], staff, null)

    expect(row.about).toEqual({ name: 'frank', state: 'working' })
  })

  it("adds up what a Workspace's Members spent today", () => {
    const rows = workspaceRows(register, staff, { frank: 1.5, teta: 0.34, mutoni: 0.26, shema: 9 })

    expect(rows.map(row => row.spent)).toEqual([1.84, 0.26, 0])
  })

  it('gives no amount while spending is not known', () => {
    expect(workspaceRows(register, staff, null).map(row => row.spent)).toEqual([null, null, null])
  })

  it('gives no amount for a Workspace that shares a Member with another, and still gives the others theirs', () => {
    const shared = [
      { id: 1, name: 'A', memberIds: ['frank', 'teta'] },
      { id: 2, name: 'B', memberIds: ['teta'] },
      { id: 3, name: 'C', memberIds: ['mutoni'] }
    ]

    expect(workspaceRows(shared, staff, { frank: 1, teta: 2, mutoni: 3 }).map(row => row.spent)).toEqual([null, null, 3])
  })

  it('does not count an Agent that is no longer on the staff as a Member', () => {
    const [row] = workspaceRows([{ id: 1, name: 'A', memberIds: ['gone', 'frank'] }], staff, null)

    expect(row.members).toBe(1)
  })
})

