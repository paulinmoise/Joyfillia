import { describe, expect, it } from 'vitest'

import type { Prompt } from './api'
import { MOST_STARTS, newest, quickHint, suggestedName, textOfMessage } from './model'

const prompt = (id: number, createdAt: string): Prompt => ({ id, workspaceId: 1, name: `P${id}`, words: 'w', createdAt, updatedAt: createdAt })

describe('the newest prompts, for the ways to start', () => {
  it('are the four last saved, the newest first, whatever order they arrive in', () => {
    const prompts = [
      prompt(1, '2026-11-01T08:00:00Z'),
      prompt(5, '2026-11-05T08:00:00Z'),
      prompt(3, '2026-11-03T08:00:00Z'),
      prompt(2, '2026-11-02T08:00:00Z'),
      prompt(4, '2026-11-04T08:00:00Z')
    ]

    expect(MOST_STARTS).toBe(4)
    expect(newest(prompts).map(found => found.id)).toEqual([5, 4, 3, 2])
  })

  it('tell two saved in the same second apart by their number', () => {
    expect(newest([prompt(7, '2026-11-05T08:00:00Z'), prompt(8, '2026-11-05T08:00:00Z')]).map(found => found.id)).toEqual([8, 7])
  })

  it('are fewer when fewer are saved, and none when none are', () => {
    expect(newest([prompt(1, '2026-11-01T08:00:00Z')])).toHaveLength(1)
    expect(newest([])).toEqual([])
  })
})

describe('the name offered when a message is saved as a prompt', () => {
  it('is the first line, in one piece of spacing', () => {
    expect(suggestedName('  Write   the weekly order\nfor the bakery')).toBe('Write the weekly order')
  })

  it('is cut at a word, with an ellipsis, when the line is long', () => {
    const name = suggestedName('Write the weekly order for the bakery and send it to every supplier in Kigali before noon')

    // "…for the bakery and" is 41 characters, one over the limit of 40, so the cut falls before "and".
    expect(name.length).toBeLessThanOrEqual(41)
    expect(name).toBe('Write the weekly order for the bakery…')
  })

  it('is a plain name when the message has no words to take one from', () => {
    expect(suggestedName('   \n ')).toBe('Saved prompt')
  })
})

describe('a prompt in quick actions', () => {
  it('shows its words on one line, cut when long', () => {
    expect(quickHint('Write\nthe   order')).toBe('Write the order')
    expect(quickHint('x'.repeat(100))).toHaveLength(61)
  })
})

describe("the words of the Owner's message", () => {
  it('are its text parts, joined, as the conversation holds them', () => {
    const list = [
      { id: 'a', role: 'user', parts: [{ type: 'text', text: 'First' }, { type: 'image', url: 'x' }, { type: 'text', text: 'Second' }] },
      { id: 'b', role: 'assistant', parts: [{ type: 'text', text: 'Reply' }] }
    ]

    expect(textOfMessage(list, 'a')).toBe('First\nSecond')
    expect(textOfMessage(list, 'b')).toBe('Reply')
  })

  it('are empty for a message that is not there or has no text', () => {
    expect(textOfMessage([], 'a')).toBe('')
    expect(textOfMessage([{ id: 'a', parts: [{ type: 'image' }] }], 'a')).toBe('')
    expect(textOfMessage([{ id: 'a' }], 'a')).toBe('')
  })
})
