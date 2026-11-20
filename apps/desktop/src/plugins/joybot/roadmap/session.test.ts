import { describe, expect, it, vi } from 'vitest'

vi.mock('../hermes', () => ({ sendToChiefOfStaff: vi.fn(), startSession: vi.fn() }))
vi.mock('@hermes/plugin-sdk', () => ({ host: {} }))

import type { Card } from './api'
import { type HandDeps, handToSession, tidy } from './session'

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
    sessionId: () => 's-42',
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
