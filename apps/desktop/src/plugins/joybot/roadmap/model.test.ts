import { describe, expect, it } from 'vitest'

import type { Card } from './api'
import { byColumn, inProgress, matches, needYou } from './model'

const card = (title: string, over: Partial<Card> = {}): Card => ({
  id: 1,
  workspaceId: 1,
  title,
  text: '',
  column: 'idea',
  priority: 'considering',
  area: '',
  agent: '',
  sessionId: '',
  createdBy: 'owner',
  createdAt: '',
  updatedAt: '',
  ...over
})

const ANY = { priority: 'any' as const, query: '' }

describe('the Roadmap model', () => {
  it('puts each card in its column, and every column is there', () => {
    const columns = byColumn([card('A'), card('B', { column: 'done' })], ANY)

    expect(Object.keys(columns)).toEqual(['idea', 'backlog', 'progress', 'testing', 'done'])
    expect(columns.idea.map(c => c.title)).toEqual(['A'])
    expect(columns.done.map(c => c.title)).toEqual(['B'])
  })

  it('counts In progress and the cards in Testing that need the Owner', () => {
    const cards = [card('A', { column: 'progress' }), card('B', { column: 'testing' }), card('C', { column: 'testing' })]

    expect(inProgress(cards)).toBe(1)
    expect(needYou(cards)).toBe(2)
  })

  it('filters by priority and by words in the title, text or area', () => {
    expect(matches(card('Gift cards', { priority: 'must' }), { priority: 'nice', query: '' })).toBe(false)
    expect(matches(card('Gift cards', { area: 'sales' }), { priority: 'any', query: 'SALES' })).toBe(true)
    expect(matches(card('Gift cards'), { priority: 'any', query: 'map' })).toBe(false)
  })
})
