import { describe, expect, it } from 'vitest'

import { offered, pinKey, priceLine, shownModels } from './models'

const providers = [
  { slug: 'openrouter', name: 'OpenRouter', authenticated: true, models: ['z-ai/glm-5.3-flash', 'anthropic/claude-sonnet-5.5'] },
  { slug: 'anthropic', name: 'Anthropic', authenticated: false, models: ['claude-sonnet-5-5'] },
  { slug: 'gemini', name: 'Gemini', models: ['gemini-3-flash'] },
  { slug: 'empty', name: 'Empty' }
]

describe('the models an Agent can be given', () => {
  const choices = offered(providers)

  it('lists every model of a provider the Company has a key for, and none of one it has not', () => {
    expect(choices.map(choice => choice.model)).toEqual(['z-ai/glm-5.3-flash', 'anthropic/claude-sonnet-5.5', 'gemini-3-flash'])
  })

  it('finds a model by any words of its name or its provider', () => {
    expect(shownModels(choices, 'sonnet', []).map(choice => choice.model)).toEqual(['anthropic/claude-sonnet-5.5'])
    expect(shownModels(choices, 'GEMINI flash', []).map(choice => choice.model)).toEqual(['gemini-3-flash'])
    expect(shownModels(choices, 'nothing-like-it', [])).toEqual([])
  })

  it('puts the pinned models first and keeps the order otherwise', () => {
    const pinned = [pinKey({ provider: 'gemini', model: 'gemini-3-flash' })]

    expect(shownModels(choices, '', pinned).map(choice => choice.model)).toEqual([
      'gemini-3-flash',
      'z-ai/glm-5.3-flash',
      'anthropic/claude-sonnet-5.5'
    ])
  })

  it('keeps a pin to its provider: the same name elsewhere is another model', () => {
    expect(shownModels(choices, '', ['other:gemini-3-flash'])[0]?.model).toBe('z-ai/glm-5.3-flash')
  })
})

describe('what a model costs', () => {
  it('is said for a million tokens in and out', () => {
    expect(priceLine({ in: 0.25, out: 1.5 })).toBe('$0.25 in · $1.50 out')
  })

  it('is not said at all when it is not known', () => {
    expect(priceLine(null)).toBeNull()
    expect(priceLine(undefined)).toBeNull()
  })
})
