// What the Roadmap page shows, worked out from the cards. No calls, so it is tested on its own.
import { type Card, type Column, COLUMNS, type Priority } from './api'

/** How many cards Done shows before "N more", as drawn. */
export const DONE_SHOWN = 4

export interface Filter {
  priority: 'any' | Priority
  query: string
}

export function matches(card: Card, filter: Filter): boolean {
  if (filter.priority !== 'any' && card.priority !== filter.priority) {
    return false
  }

  const words = filter.query.trim().toLowerCase()

  return !words || [card.title, card.text, card.area].some(field => field.toLowerCase().includes(words))
}

/** The cards of each column, in the order the engine gave them (the latest changed first). */
export function byColumn(cards: Card[], filter: Filter): Record<Column, Card[]> {
  const columns = Object.fromEntries(COLUMNS.map(column => [column, [] as Card[]])) as Record<Column, Card[]>

  for (const card of cards) {
    if (matches(card, filter)) {
      columns[card.column].push(card)
    }
  }

  return columns
}

/** Cards in Testing: each waits for the Owner to try it. */
export function needYou(cards: Card[]): number {
  return cards.filter(card => card.column === 'testing').length
}

export function inProgress(cards: Card[]): number {
  return cards.filter(card => card.column === 'progress').length
}
