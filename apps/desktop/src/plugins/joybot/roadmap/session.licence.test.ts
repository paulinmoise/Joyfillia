import { describe, expect, it, vi } from 'vitest'

vi.mock('../hermes', () => ({ sendToChiefOfStaff: vi.fn(), startSession: vi.fn() }))

import type { Card } from './api'
import { type HandDeps, handToSession } from './session'

const FULL = 'On Free, a Workspace has 5 open Sessions. Close one, or get Pro.'

const CARD = { id: 7, workspaceId: 1, title: 'Landing page', text: 'One page.', column: 'backlog', priority: 'must', area: 'site', agent: '', sessionId: '' } as Card

describe('handing a card to a new Session on Free', () => {
  it('stops with the add-on sentence when Free has no room: no words sent, the card not marked', async () => {
    const deps: HandDeps = {
      start: vi.fn().mockResolvedValue(FULL),
      send: vi.fn(),
      sessionId: vi.fn(),
      handed: vi.fn()
    }

    await expect(handToSession(CARD, 'frank', String.raw`C:\Bakery`, deps)).rejects.toThrow(FULL)

    expect(deps.send).not.toHaveBeenCalled()
    expect(deps.handed).not.toHaveBeenCalled()
  })
})
