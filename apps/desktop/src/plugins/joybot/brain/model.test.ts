import { describe, expect, it } from 'vitest'

import { t } from '../i18n'

import type { Memory, Workspace } from './api'
import { dayLabel, notConnected, problemToday, startOfToday, whereLabel, whoRecorded } from './model'

const text = t.brain

const memory = (over: Partial<Memory> = {}): Memory => ({
  id: 1,
  text: 'The oven supplier is Kigali Steel',
  layer: 'workspace',
  workspaceId: 2,
  recordedBy: 'frank',
  statedByOwner: false,
  sourceKind: 'conversation',
  recordedAt: '2026-11-16T05:02:00Z',
  editedAt: null,
  ownerReported: false,
  ...over
})

const BAKERY: Workspace = { id: 2, name: 'Bakery', memberIds: ['frank'], readerIds: [], memoryCount: 1 }

/** 16 November 2026, 14:30 on the PC's own clock. */
const NOW = new Date(2026, 10, 16, 14, 30)
const at = (day: number, hour: number, minute = 0) => new Date(2026, 10, day, hour, minute).toISOString()

describe('startOfToday', () => {
  it('starts today at local midnight, not UTC midnight', () => {
    const start = new Date(startOfToday(NOW))

    expect([start.getFullYear(), start.getMonth(), start.getDate()]).toEqual([2026, 10, 16])
    expect([start.getHours(), start.getMinutes(), start.getSeconds()]).toEqual([0, 0, 0])
    expect(startOfToday(NOW)).toMatch(/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$/)
  })
})

describe('whoRecorded', () => {
  const names = { frank: 'Frank', default: 'Stella' }

  it('names the Owner, or the Agent as the sidebar shows it', () => {
    expect(whoRecorded(memory({ recordedBy: 'owner' }), names)).toBe('You')
    expect(whoRecorded(memory(), names)).toBe('Frank')
    expect(whoRecorded(memory({ recordedBy: 'default' }), names)).toBe('Stella')
  })

  it('shows the raw id for an Agent that no longer exists', () => {
    expect(whoRecorded(memory({ recordedBy: 'old-intern' }), names)).toBe('old-intern')
  })
})

describe('whereLabel', () => {
  it('names the layer or the Workspace', () => {
    expect(whereLabel(memory({ layer: 'company', workspaceId: null }), [BAKERY])).toBe(text.layers.company)
    expect(whereLabel(memory(), [BAKERY])).toBe('Bakery')
  })

  it('still reads sensibly while the Workspace list is not known', () => {
    expect(whereLabel(memory(), [])).toBe(text.layers.workspaceFallback)
  })
})

describe('dayLabel', () => {
  it('gives the time for today, the word for yesterday, the date before that', () => {
    expect(dayLabel(at(16, 9, 5), NOW)).toBe(text.when.today('09:05'))
    expect(dayLabel(at(15, 23, 59), NOW)).toBe(text.when.yesterday)
    expect(dayLabel(at(12, 10), NOW)).toBe('12 Nov')
    expect(dayLabel(new Date(2025, 11, 31, 10).toISOString(), NOW)).toBe('31 Dec 2025')
  })

  it('never shows a broken date', () => {
    expect(dayLabel('not a date', NOW)).toBe('')
  })
})

describe('notConnected', () => {
  it('names the Agents that have never loaded the Brain', () => {
    const agents = [
      { id: 'default', name: 'Stella' },
      { id: 'frank', name: 'Frank' },
      { id: 'teta', name: 'Teta' }
    ]

    expect(notConnected(agents, { default: '2026-11-16T05:00:00Z', frank: '2026-11-16T05:00:00Z' })).toEqual(['Teta'])
    expect(notConnected(agents, { default: 'x', frank: 'x', teta: 'x', gone: 'x' })).toEqual([])
  })

  it('also names an Agent the last attempt to connect failed for', () => {
    const agents = [
      { id: 'frank', name: 'Frank' },
      { id: 'teta', name: 'Teta' }
    ]

    expect(notConnected(agents, { frank: 'x', teta: 'x' }, ['teta', 'someone-gone'])).toEqual(['Teta'])
    expect(notConnected(agents, { frank: 'x' }, ['teta'])).toEqual(['Teta'])
  })
})

describe('problemToday', () => {
  it('shows a problem from today with its local time and nothing else', () => {
    expect(problemToday({ at: at(16, 14, 2), agent: 'frank', operation: 'record' }, NOW)).toBe('14:02')
  })

  it('does not keep showing an old problem', () => {
    expect(problemToday({ at: at(15, 14, 2), agent: 'frank', operation: 'record' }, NOW)).toBeNull()
    expect(problemToday(null, NOW)).toBeNull()
  })
})
