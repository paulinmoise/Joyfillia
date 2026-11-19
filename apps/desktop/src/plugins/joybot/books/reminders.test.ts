import { beforeEach, describe, expect, it, type Mock, vi } from 'vitest'

import type { ApprovalRequest } from './api'
import { dueReminders, remind, type ReminderDeps } from './reminders'

const HOUR = 60 * 60 * 1000
const ASKED = new Date('2026-11-16T09:00:00Z').getTime()

const request = (callId: string, over: Partial<ApprovalRequest> = {}): ApprovalRequest => ({
  id: callId,
  callId,
  agentId: 'frank',
  sessionId: 's1',
  kind: 'email',
  summary: `Email for ${callId}`,
  to: '',
  subject: '',
  body: '',
  command: '',
  askedAt: '2026-11-16T09:00:00Z',
  outcome: null,
  decidedAt: null,
  ...over
})

describe('dueReminders', () => {
  it('a request is due three hours after it was asked', () => {
    expect(dueReminders([request('t1')], {}, ASKED + 3 * HOUR - 1)).toEqual([])
    expect(dueReminders([request('t1')], {}, ASKED + 3 * HOUR).map(r => r.callId)).toEqual(['t1'])
  })

  it('and again three hours after the last reminder, not before', () => {
    const reminded = { t1: ASKED + 3 * HOUR }

    expect(dueReminders([request('t1')], reminded, ASKED + 5 * HOUR)).toEqual([])
    expect(dueReminders([request('t1')], reminded, ASKED + 6 * HOUR).map(r => r.callId)).toEqual(['t1'])
  })

  it('a request that is no longer waiting is never due', () => {
    const answered = request('t1', { outcome: 'approved', decidedAt: '2026-11-16T09:30:00Z' })

    expect(dueReminders([answered], {}, ASKED + 9 * HOUR)).toEqual([])
    expect(dueReminders([], { t1: ASKED }, ASKED + 9 * HOUR)).toEqual([])
  })

  it('a request whose time cannot be read is not reminded about at once', () => {
    expect(dueReminders([request('t1', { askedAt: 'not a time' })], {}, ASKED + 9 * HOUR)).toEqual([])
  })
})

describe('remind', () => {
  let stored: Record<string, number>
  let deps: ReminderDeps & { toast: Mock<ReminderDeps['toast']>; system: Mock<ReminderDeps['system']> }

  beforeEach(() => {
    stored = {}
    deps = {
      read: () => stored,
      write: next => {
        stored = next
      },
      toast: vi.fn<ReminderDeps['toast']>(),
      system: vi.fn<ReminderDeps['system']>(),
      now: () => ASKED + 3 * HOUR
    }
  })

  it('reminds once per due request and remembers it across a reload', () => {
    const waiting = [request('t1'), request('t2', { agentId: 'teta' }), request('fresh', { askedAt: '2026-11-16T11:30:00Z' })]
    const names = { frank: 'Frank' }

    expect(remind(waiting, names, deps)).toBe(2)
    expect(deps.toast.mock.calls.map(call => call[0])).toEqual([
      { title: 'Frank is still waiting for your answer', message: 'Email for t1' },
      { title: 'teta is still waiting for your answer', message: 'Email for t2' }
    ])
    expect(deps.system).toHaveBeenCalledTimes(2)

    // The window is reloaded: nothing is kept but what was written down.
    expect(remind(waiting, names, deps)).toBe(0)
    expect(deps.toast).toHaveBeenCalledTimes(2)
  })

  it('forgets requests that no longer wait, so the list it keeps does not grow for ever', () => {
    remind([request('t1'), request('t2')], {}, deps)
    expect(Object.keys(stored).sort()).toEqual(['t1', 't2'])

    remind([request('t2')], {}, deps)

    expect(Object.keys(stored)).toEqual(['t2'])
  })

  it('does not fail when the system refuses notifications', () => {
    deps.system.mockImplementation(() => {
      throw new Error('notifications are blocked')
    })

    expect(remind([request('t1')], {}, deps)).toBe(1)
    expect(deps.toast).toHaveBeenCalledTimes(1)
    expect(stored.t1).toBe(ASKED + 3 * HOUR)
  })

  it('does not fail, and does not remind twice a minute, when nothing can be written down', () => {
    deps.write = () => {
      throw new Error('storage is full')
    }

    expect(() => remind([request('t1')], {}, deps)).not.toThrow()
    expect(remind([request('t1')], {}, deps)).toBe(0)
  })

  it('reads a damaged record as empty', () => {
    deps.read = () => {
      throw new Error('not JSON')
    }

    expect(remind([request('t1')], {}, deps)).toBe(1)
  })
})

describe('two requests whose tool calls share an id', () => {
  it('are each reminded on their own time', () => {
    const first = request('call_0', { id: '1' })
    const second = request('call_0', { id: '2', sessionId: 's2', askedAt: '2026-11-16T11:00:00Z' })

    // The first was reminded a moment ago; the second has now waited three hours.
    const due = dueReminders([first, second], { '1': ASKED + 5 * HOUR }, ASKED + 5 * HOUR)

    expect(due.map(r => r.id)).toEqual(['2'])
  })
})
