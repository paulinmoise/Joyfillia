import { describe, expect, it } from 'vitest'

import { closedIn, type ConversationRow, copyOf, inFolder, inOwnersOrder, moved, sessionsIn, startedInHome, workspaceOfFolder } from './sessions'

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

describe('closedIn', () => {
  it("lists the folder's closed Sessions, the last worked on first, and never an Agent's standing conversation", () => {
    const archived = [
      row('old', { archived: true, last_active: 5 }),
      row('new', { archived: true, last_active: 9 }),
      row('elsewhere', { archived: true, cwd: 'C:\\Users\\moses' }),
      row('standing', { archived: true }),
      row('inner', { archived: true, is_internal_child: true })
    ]

    expect(closedIn(CAKES, archived, new Set(['standing'])).map(session => session.id)).toEqual(['new', 'old'])
    expect(closedIn(null, archived, new Set())).toEqual([])
  })
})

describe("the Owner's order", () => {
  const sessions = ['a', 'b', 'c', 'd'].map(id => ({ id, title: id, agentId: 'frank', state: 'idle' as const, lastActive: 0 }))
  const ids = (found: { id: string }[]) => found.map(session => session.id)

  it('leaves Sessions as they come while the Owner has placed none', () => {
    expect(ids(inOwnersOrder(sessions, []))).toEqual(['a', 'b', 'c', 'd'])
  })

  it('puts the placed ones in his order, with any he has not placed yet above them', () => {
    expect(ids(inOwnersOrder(sessions, ['d', 'b', 'gone']))).toEqual(['a', 'c', 'd', 'b'])
  })

  it('moves one before another, or to the end, and changes nothing for a move that goes nowhere', () => {
    expect(moved(['a', 'b', 'c'], 'c', 'a')).toEqual(['c', 'a', 'b'])
    expect(moved(['a', 'b', 'c'], 'a', null)).toEqual(['b', 'c', 'a'])
    expect(moved(['a', 'b', 'c'], 'a', 'c')).toEqual(['b', 'a', 'c'])
    expect(moved(['a', 'b', 'c'], 'b', 'b')).toEqual(['a', 'b', 'c'])
    expect(moved(['a', 'b', 'c'], 'nobody', 'a')).toEqual(['a', 'b', 'c'])
  })
})

describe('a Session that finished while the Owner looked elsewhere', () => {
  it("is ready when the app says its turn ended unseen, before the engine's own list says so", () => {
    const [session] = sessionsIn(CAKES, [row('a', { unread: false })], { live: { a: 'unread' }, standing: new Set() })

    expect(session.state).toBe('ready')
  })
})

describe('copyOf (brief 040)', () => {
  it('names the copy a Session works on, from anywhere inside it', () => {
    expect(copyOf(`${CAKES}\\.worktrees\\session-0123abcd`, CAKES)).toBe('session-0123abcd')
    expect(copyOf(`${CAKES}/.worktrees/session-0123abcd/site`, CAKES)).toBe('session-0123abcd')
    expect(copyOf(`d:\\work\\kigali cakes\\.worktrees\\session-0123abcd\\`, CAKES)).toBe('session-0123abcd')
  })

  it('is nothing for the folder itself, a team worker’s copy, or a name that only looks like one', () => {
    expect(copyOf(CAKES, CAKES)).toBeNull()
    expect(copyOf(`${CAKES}\\.worktrees`, CAKES)).toBeNull()
    expect(copyOf(`${CAKES}\\.worktrees\\mission-1-1`, CAKES)).toBeNull()
    expect(copyOf(`${CAKES}\\.worktrees\\SESSION-0123ABCD`, CAKES)).toBeNull()
    expect(copyOf(`${CAKES}\\.worktrees\\session-0123abcd.`, CAKES)).toBeNull()
    expect(copyOf(`${CAKES}\\site\\.worktrees\\session-0123abcd`, CAKES)).toBeNull()
    expect(copyOf('D:\\Work\\Other\\.worktrees\\session-0123abcd', CAKES)).toBeNull()
    expect(copyOf(null, CAKES)).toBeNull()
  })
})

// Brief 275, step 4, part B, slice 2 (the orchestrator's go of 30 November 2026): a conversation started in the home
// folder itself can only be read (JF-32). Only the home folder: a conversation in another folder that main refuses keeps
// its message box, and a send reads main's sentence. Main is the one that refuses; this only says what to draw.
describe('startedInHome', () => {
  const home = 'C:\\Users\\Moses'

  it('is the home folder itself, however it is spelled', () => {
    for (const cwd of [home, 'C:\\Users\\Moses\\', 'c:/users/moses', 'C:/Users/Moses/']) {
      expect(startedInHome(cwd, home), cwd).toBe(true)
    }
  })

  it('is never a folder in it, beside it, or a conversation or home not known', () => {
    for (const [cwd, at] of [
      ['C:\\Users\\Moses\\Bakery', home],
      ['C:\\Users\\Moses\\Joyfillia\\Agents\\frank', home],
      ['C:\\Users\\Moses-old', home],
      ['C:\\Users', home],
      ['', home],
      [null, home],
      [undefined, home],
      [home, undefined],
      [home, ''],
      ['/', '/']
    ] as const) {
      expect(startedInHome(cwd, at), `${cwd} in ${at}`).toBe(false)
    }
  })
})
