import { beforeEach, describe, expect, it, vi } from 'vitest'

import { bindBrainApi, type Rest } from '../brain/api'

import { inboxApi, isInsideLink } from './inbox'

const DAY = '2026-11-15T15:00:00Z'

const WIRE_ITEM = {
  id: 'request:7',
  kind: 'request',
  line: 'Email to anna@example.com: Quote',
  at: '2026-11-16T00:10:00Z',
  agent: 'frank',
  ref: '7',
  link: '',
  read: false,
  outcome: '',
  note: ''
}

const WIRE_NOTE = {
  ...WIRE_ITEM,
  id: 'note:3',
  kind: 'note',
  line: 'The Monday sales summary is ready',
  ref: '3',
  link: '/brain',
  note: 'loop_result'
}

let rest: ReturnType<typeof vi.fn>

beforeEach(() => {
  rest = vi.fn()
  bindBrainApi(rest as unknown as Rest)
})

describe('the Inbox from the engine', () => {
  it('asks for the three sections with the Agents that wait, and reads them in the screen’s shape', async () => {
    rest.mockResolvedValue({
      needs_you: { count: 1, items: [WIRE_ITEM] },
      for_your_info: { count: 4, items: [WIRE_NOTE] },
      done: { count: 0, items: [] },
      unreadable: ['budgets']
    })

    const inbox = await inboxApi.look(DAY, ['teta', 'ganza'])

    expect(rest).toHaveBeenCalledWith(
      '/inbox?today_from=2026-11-15T15%3A00%3A00Z&waiting_agent=teta&waiting_agent=ganza&profile=default',
      undefined
    )
    expect(inbox.needsYou).toEqual({
      count: 1,
      items: [
        {
          id: 'request:7',
          kind: 'request',
          line: 'Email to anna@example.com: Quote',
          at: '2026-11-16T00:10:00Z',
          agentId: 'frank',
          ref: '7',
          link: '',
          read: false,
          outcome: '',
          note: ''
        }
      ]
    })
    // The count is the whole section's, more than the cards listed.
    expect(inbox.forYourInfo.count).toBe(4)
    expect(inbox.forYourInfo.items[0]).toMatchObject({ id: 'note:3', link: '/brain', note: 'loop_result' })
    expect(inbox.done).toEqual({ count: 0, items: [] })
    expect(inbox.unreadable).toEqual(['budgets'])
  })

  it('marks a note read by its number', async () => {
    rest.mockResolvedValue({ note: { id: 3 } })

    await inboxApi.markRead('3')

    expect(rest).toHaveBeenCalledWith('/inbox/notes/3/read?profile=default', { method: 'POST' })
  })
})

describe('a note’s address', () => {
  it('is an address inside the app, by the add-on’s own rule', () => {
    expect(isInsideLink('/brain')).toBe(true)
    expect(isInsideLink('/mission?id=12#top')).toBe(true)
  })

  it.each([
    ['empty', ''],
    ['two slashes', '//evil.example/x'],
    ['a backslash', '/\\evil.example'],
    ['an outside address', 'https://evil.example'],
    ['no slash', 'brain'],
    ['a space', '/brain now'],
    ['too long', `/${'a'.repeat(200)}`]
  ])('refuses %s', (_, link) => {
    expect(isInsideLink(link)).toBe(false)
  })
})
