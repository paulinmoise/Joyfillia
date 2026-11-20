import { describe, expect, it, vi } from 'vitest'

vi.mock('../hermes', () => ({ sendToChiefOfStaff: vi.fn(), startSession: vi.fn() }))
vi.mock('@hermes/plugin-sdk', () => ({ host: {} }))

import type { Card } from './api'
import { type HandDeps, handToSession, newSessionSender, type SessionApp, tidy } from './session'

const CARD: Card = {
  id: 7,
  workspaceId: 1,
  title: 'Landing page',
  text: 'One page with the cakes and the order button.',
  column: 'backlog',
  priority: 'must',
  area: 'site',
  agent: '',
  sessionId: '',
  createdBy: 'owner',
  createdAt: '',
  updatedAt: ''
}

function deps(over: Partial<HandDeps> = {}): HandDeps & { order: string[] } {
  const order: string[] = []

  return {
    order,
    start: vi.fn((agentId: string, folder: string) => void order.push(`start ${agentId} ${folder}`)),
    send: vi.fn(async (text: string) => void order.push(`send ${text}`)),
    sessionId: async () => 's-42',
    handed: vi.fn(async (cardId: number, agentId: string, sessionId: string) => {
      order.push(`handed ${cardId} ${agentId} ${sessionId}`)

      return { ...CARD, column: 'progress' as const, agent: agentId, sessionId }
    }),
    ...over
  }
}

describe('handing a card to a Session', () => {
  it('starts a new Session in the folder, sends the title and text first, and marks the card In progress', async () => {
    const used = deps()
    const done = await handToSession(CARD, 'frank', 'C:\\Bakery', used)

    expect(used.order).toEqual([
      'start frank C:\\Bakery',
      'send Landing page\n\nOne page with the cakes and the order button.',
      'handed 7 frank s-42'
    ])
    expect(done).toEqual({ card: { ...CARD, column: 'progress', agent: 'frank', sessionId: 's-42' }, sent: true })
  })

  it('still marks the card when the words did not go, with no Session kept', async () => {
    const used = deps({ send: vi.fn().mockRejectedValue(new Error('the message box did not take the message in time')) })
    const done = await handToSession(CARD, 'shema', 'C:\\Bakery', used)

    expect(used.handed).toHaveBeenCalledWith(7, 'shema', '')
    expect(done.sent).toBe(false)
  })

  it('sends the title alone when the card has no text', async () => {
    const used = deps()
    await handToSession({ ...CARD, text: '  ' }, 'frank', 'C:\\Bakery', used)

    expect(used.send).toHaveBeenCalledWith('Landing page')
  })
})

describe('Tidy', () => {
  it('sends one message to the Chief of Staff naming the Workspace and asking what it moved', async () => {
    const send = vi.fn().mockResolvedValue(undefined)
    await tidy('Bakery', send)

    expect(send).toHaveBeenCalledTimes(1)
    const [message] = send.mock.calls[0]
    expect(message).toContain('"Bakery"')
    expect(message).toContain('roadmap tool')
    expect(message).toContain('what you moved')
  })
})

// ── the sender into a brand-new Session, against stand-ins for the app's state ──


function flag<T>(value: T) {
  const listeners = new Set<() => void>()

  return {
    get: () => value,
    listen: (listener: () => void) => {
      listeners.add(listener)

      return () => void listeners.delete(listener)
    },
    set: (next: T) => {
      value = next
      listeners.forEach(listener => listener())
    }
  }
}

/** The app as it is when a card is handed: the new Session is a draft with no id yet. */
function app(over: { takes?: boolean; idAfterSend?: null | string; busyOnSend?: boolean } = {}) {
  const focused = flag<null | string>(null)
  const busy = flag(false)
  const awaiting = flag(false)
  const box: string[] = []

  const used: SessionApp & { box: string[]; told: number; focused: typeof focused; busy: typeof busy } = {
    focused,
    busy,
    awaiting,
    box,
    told: 0,
    submit: text => {
      if (over.takes === false) {
        return false
      }

      // The message goes: the draft's own turn starts at once. The engine gives the Session its id
      // only later, after the sender has stopped waiting.
      if (over.busyOnSend !== false) {
        busy.set(true)
      }

      if (over.idAfterSend) {
        focused.set(over.idAfterSend)
      }

      void text

      return true
    },
    setDraft: text => void box.push(text),
    notify: () => void used.told++
  }

  return used
}

/** A clock that moves on at once, so waiting the sender's seconds takes none. */
function clock() {
  let at = 0

  return { now: () => at, sleep: async (ms: number) => void (at += ms) }
}

describe('sending the first message of a brand-new Session', () => {
  it('counts the send as gone when the draft starts its turn, though it has no id yet', async () => {
    const used = app()

    await expect(newSessionSender(used, clock())('Gift cards')).resolves.toBeUndefined()
    expect(used.told).toBe(0)
  })

  it('leaves the message box empty when the send went', async () => {
    const used = app()

    await newSessionSender(used, clock())('Gift cards')
    expect(used.box).toEqual([])
  })

  it('counts it as gone when the new Session already has its id', async () => {
    const used = app({ busyOnSend: true, idAfterSend: 's-new' })

    await expect(newSessionSender(used, clock())('Gift cards')).resolves.toBeUndefined()
  })

  it('keeps the words in the box and warns only when the send truly failed', async () => {
    const used = app({ takes: false })

    await expect(newSessionSender(used, clock())('Gift cards')).rejects.toThrow()
    expect(used.box).toEqual(['Gift cards'])
    expect(used.told).toBe(1)
  })

  it('does not count another Session already at work as this send', async () => {
    const used = app({ busyOnSend: false })
    used.focused.set('s-other')
    used.busy.set(true)

    await expect(newSessionSender(used, clock())('Gift cards')).rejects.toThrow()
  })
})
