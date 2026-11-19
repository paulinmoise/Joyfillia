import { describe, expect, it } from 'vitest'

import { type ConversationRow, inFolder, sessionsIn, workspaceOfFolder } from './sessions'

const CAKES = 'D:\\Work\\Kigali Cakes'
const row = (id: string, over: Partial<ConversationRow> = {}): ConversationRow => ({ id, cwd: CAKES, profile: 'frank', title: id, last_active: 100, ...over })
const nothing = { live: {}, standing: new Set<string>() }

describe('inFolder', () => {
  it('holds for the folder itself and anything inside it', () => {
    expect(inFolder(CAKES, CAKES)).toBe(true)
    expect(inFolder(`${CAKES}\\site\\img`, CAKES)).toBe(true)
  })

  it('does not take a folder whose name only starts the same', () => {
    expect(inFolder('D:\\Work\\Kigali Cakes 2', CAKES)).toBe(false)
    expect(inFolder('D:\\Work', CAKES)).toBe(false)
  })

  it('reads slashes either way, a slash at the end, and capitals the way Windows does', () => {
    expect(inFolder('d:/work/kigali cakes/site', `${CAKES}\\`)).toBe(true)
  })

  it('is false while either is not known', () => {
    expect(inFolder(null, CAKES)).toBe(false)
    expect(inFolder(CAKES, null)).toBe(false)
    expect(inFolder(CAKES, '  ')).toBe(false)
  })
})

describe('sessionsIn', () => {
  it("lists the conversations in the Workspace's folder, newest work first, each with its Agent", () => {
    const rows = [
      row('old', { last_active: 10 }),
      row('new', { last_active: 30, profile: 'teta' }),
      row('elsewhere', { cwd: 'C:\\Users\\moses' })
    ]

    expect(sessionsIn(CAKES, rows, nothing).map(session => [session.id, session.agentId, session.lastActive])).toEqual([
      ['new', 'teta', 30_000],
      ['old', 'frank', 10_000]
    ])
  })

  it("leaves out an Agent's standing conversation, and anything closed, hidden or made by the engine for itself", () => {
    const rows = [
      row('standing'),
      row('closed', { archived: true }),
      row('hidden', { hidden: 1 }),
      row('child', { is_internal_child: true }),
      row('loop', { scheduler_owned: true }),
      row('mine')
    ]

    expect(sessionsIn(CAKES, rows, { live: {}, standing: new Set(['standing']) }).map(session => session.id)).toEqual(['mine'])
  })

  it('says what each Session is doing: working, waiting for the Owner, ready to be read, or nothing new', () => {
    const rows = [row('a'), row('b', { session_key: 'agent:frank:b' }), row('c', { unread: true }), row('d'), row('e', { unread: 1 })]
    const live = { a: 'working', 'agent:frank:b': 'waiting', e: 'starting' }

    expect(Object.fromEntries(sessionsIn(CAKES, rows, { live, standing: new Set() }).map(session => [session.id, session.state]))).toEqual({
      a: 'working',
      b: 'needs-owner',
      c: 'ready',
      d: 'idle',
      // Work that is running wins over "there is something new to read".
      e: 'working'
    })
  })

  it('names a Session by its title, else by its first words, else not at all', () => {
    const rows = [row('a', { title: '  Landing page ' }), row('b', { title: '', preview: 'Make a price list' }), row('c', { title: null })]

    expect(sessionsIn(CAKES, rows, nothing).map(session => session.title)).toEqual(['Landing page', 'Make a price list', ''])
  })

  it("puts a conversation with no named Agent with the first Agent, as the engine does", () => {
    expect(sessionsIn(CAKES, [row('a', { profile: '' })], nothing)[0].agentId).toBe('default')
  })

  it('lists nothing for a Workspace that has no folder yet', () => {
    expect(sessionsIn(null, [row('a')], nothing)).toEqual([])
  })
})

describe('workspaceOfFolder', () => {
  const workspaces = [
    { id: 1, folder: 'D:\\Work' },
    { id: 2, folder: CAKES },
    { id: 3, folder: null }
  ]

  it('finds the Workspace a folder belongs to, the closest one when folders sit inside each other', () => {
    expect(workspaceOfFolder(`${CAKES}\\site`, workspaces)?.id).toBe(2)
    expect(workspaceOfFolder('D:\\Work\\Bread', workspaces)?.id).toBe(1)
  })

  it('finds none for a folder outside every Workspace', () => {
    expect(workspaceOfFolder('C:\\Users\\moses', workspaces)).toBeUndefined()
    expect(workspaceOfFolder(null, workspaces)).toBeUndefined()
  })
})
