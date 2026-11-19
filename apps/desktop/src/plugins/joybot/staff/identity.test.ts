import { describe, expect, it, vi } from 'vitest'

import { type IdentityDeps, tellAgent, tellEveryAgent } from './identity'

const TEXT = '# Frank\n\nYou are Frank.'

function deps(over: Partial<IdentityDeps> = {}) {
  const order: string[] = []

  const made: IdentityDeps = {
    soul: vi.fn(async () => ({ text: TEXT, replace: true, current: false })),
    refresh: vi.fn(async (agentId: string) => {
      order.push(`refresh ${agentId}`)

      return true
    }),
    write: vi.fn(async (agentId: string) => {
      order.push(`write ${agentId}`)

      return true
    }),
    ...over
  }

  return { made, order }
}

describe('tellAgent', () => {
  it('asks the standing conversation to take up new instructions, then writes them', async () => {
    const { made, order } = deps()

    expect(await tellAgent('frank', made)).toBe('told')
    expect(made.write).toHaveBeenCalledWith('frank', TEXT)
    // In this order a failure at either step can simply be tried again.
    expect(order).toEqual(['refresh frank', 'write frank'])
  })

  it("leaves a text the Owner wrote alone, and touches nothing", async () => {
    const { made, order } = deps({ soul: async () => ({ text: TEXT, replace: false, current: false }) })

    expect(await tellAgent('frank', made)).toBe('owners-own')
    expect(order).toEqual([])
  })

  it('does nothing when the Agent already has that text', async () => {
    const { made, order } = deps({ soul: async () => ({ text: TEXT, replace: true, current: true }) })

    expect(await tellAgent('frank', made)).toBe('already')
    expect(order).toEqual([])
  })

  it('does not write a text the conversations could not be asked to take up', async () => {
    const { made, order } = deps({ refresh: async () => false })

    expect(await tellAgent('frank', made)).toBe('failed')
    expect(order).toEqual([])
  })

  it.each([
    ['the engine does not take the text', { write: async () => false }],
    ['the text cannot be fetched', { soul: async () => Promise.reject(new Error('offline')) }],
    ['the engine does not answer', { write: async () => Promise.reject(new Error('timeout')) }]
  ])('says it failed when %s, and never throws', async (_name, over) => {
    expect(await tellAgent('frank', deps(over as Partial<IdentityDeps>).made)).toBe('failed')
  })
})

describe('tellEveryAgent', () => {
  it('tells every Agent and reports each, one failing not stopping the rest', async () => {
    const { made } = deps({ write: vi.fn(async (agentId: string) => agentId !== 'shema') })

    expect(await tellEveryAgent(['default', 'shema', 'teta'], made)).toEqual({ default: 'told', shema: 'failed', teta: 'told' })
  })
})
