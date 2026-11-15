import { describe, expect, it } from 'vitest'

import type { GwizaAgent } from './agents'
import { greeting, liveNow, needsYou, summaryLine, todayLine } from './missionControl'

const agent = (id: string, state: GwizaAgent['state'] = 'idle', status = ''): GwizaAgent => ({
  id,
  name: id,
  role: '',
  mascot: 'keza',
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
