import { describe, expect, it, vi } from 'vitest'

import { hire, type HireDeps, type HireRequest } from './hire'

const GANZA: HireRequest = { id: 'ganza', name: 'Ganza', role: 'Writer for the bakery', mascot: 'ganza', workspaceId: 3 }
const FULL = 'On Free, you can have 4 Agents, the Chief of Staff included. Get Pro for more.'

function world(over: Partial<HireDeps> = {}) {
  const order: string[] = []
  const note = (name: string, answer: unknown) => async () => (order.push(name), answer)

  const deps = {
    soulFor: note('text', '# Ganza'),
    create: note('create', undefined),
    record: note('record', undefined),
    dropInheritedKey: note('key', undefined),
    attach: note('attach', []),
    joinWorkspace: note('workspace', undefined),
    canAnswer: note('check', true),
    hello: note('hello', true),
    ...over
  } as HireDeps

  return { deps, order }
}

describe('hiring on Free', () => {
  it("stops before the Agent is created, and gives the add-on's sentence, when Free has no room", async () => {
    const { deps, order } = world({ mayHire: async () => FULL })

    expect(await hire(GANZA, deps)).toEqual({ ok: false, reached: 'create', limit: FULL })
    expect(order).not.toContain('create')
    expect(order).not.toContain('record')
  })

  it('goes on when there is room', async () => {
    const { deps, order } = world({ mayHire: async () => null })

    expect(await hire(GANZA, deps)).toEqual({ ok: true, greeted: true })
    expect(order).toContain('create')
  })

  it('goes on when the add-on could not be asked: a check, not a wall', async () => {
    const { deps } = world({ mayHire: () => Promise.reject(new Error('the Brain was not started')) })

    expect(await hire(GANZA, deps)).toEqual({ ok: true, greeted: true })
  })

  it('does not ask again to finish a hire that broke off: that Agent exists and already counts', async () => {
    const mayHire = vi.fn(async () => FULL)
    const { deps } = world({ mayHire })

    expect(await hire(GANZA, deps, { from: 'record' })).toEqual({ ok: true, greeted: true })
    expect(mayHire).not.toHaveBeenCalled()
  })

  it('asks once, and before the first step is announced as the create step', async () => {
    const steps: string[] = []
    const mayHire = vi.fn(async () => FULL)
    const { deps } = world({ mayHire })

    await hire(GANZA, deps, { onStep: step => steps.push(step) })

    expect(mayHire).toHaveBeenCalledTimes(1)
    expect(steps).toEqual(['text'])
  })
})
