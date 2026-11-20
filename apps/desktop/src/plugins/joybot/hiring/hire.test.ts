import { describe, expect, it, vi } from 'vitest'

import { hire, type HireDeps, type HireRequest, type Step } from './hire'

const GANZA: HireRequest = { id: 'ganza', name: 'Ganza', role: 'Writer for the bakery', mascot: 'ganza', workspaceId: 3 }
const TEXT = '# Ganza\n\nYou are Ganza.'

function world(over: Partial<HireDeps> = {}) {
  const order: string[] = []

  const note =
    <A extends unknown[], R>(name: string, answer: R) =>
    async (...args: A): Promise<R> => {
      order.push([name, ...args.map(arg => (typeof arg === 'string' ? arg : JSON.stringify(arg)))].join(' '))

      return answer
    }

  const deps: HireDeps = {
    soulFor: note('text', TEXT),
    create: note('create', undefined),
    record: note('record', undefined),
    dropInheritedKey: note('key', undefined),
    attach: note('attach', [] as string[]),
    joinWorkspace: note('workspace', undefined),
    canAnswer: note('check', true),
    hello: note('hello', true),
    ...over
  }

  return { deps, order }
}

const failing = () => Promise.reject(new Error('no'))

describe('hire', () => {
  it('creates the Agent already told who it is, records it, connects it, and only then greets', async () => {
    const { deps, order } = world()

    expect(await hire(GANZA, deps)).toEqual({ ok: true, greeted: true })
    expect(order).toEqual([
      'text Ganza Writer for the bakery',
      `create ganza ${TEXT} Writer for the bakery`,
      'key ganza',
      'record ganza {"name":"Ganza","role":"Writer for the bakery","mascot":"ganza","finished":false,"hiring":{"workspaceId":3}}',
      'attach',
      'workspace 3 ganza',
      'record ganza {"name":"Ganza","role":"Writer for the bakery","mascot":"ganza"}',
      'check ganza',
      'hello ganza'
    ])
  })

  it.each<[Step, Partial<HireDeps>, number]>([
    ['text', { soulFor: failing }, 0],
    ['create', { create: failing }, 1],
    ['key', { dropInheritedKey: failing }, 2],
    ['record', { record: failing }, 3],
    ['attach', { attach: failing }, 4],
    ['workspace', { joinWorkspace: failing }, 5]
  ])('stops at the step that failed (%s) and says which', async (step, over, done) => {
    const { deps, order } = world(over)

    expect(await hire(GANZA, deps)).toEqual({ ok: false, reached: step })
    expect(order).toHaveLength(done)
    expect(order.join('\n')).not.toContain('hello')
  })

  it('stops at "finish" when the Agent cannot be marked as ready, and does not greet', async () => {
    let writes = 0

    const { deps, order } = world({
      record: async () => {
        writes += 1

        if (writes === 2) {
          throw new Error('no')
        }
      }
    })

    expect(await hire(GANZA, deps)).toEqual({ ok: false, reached: 'finish' })
    expect(order.join('\n')).not.toContain('hello')
  })

  it('counts a Brain that this Agent could not be connected to as a failure, and no other Agent\'s', async () => {
    expect(await hire(GANZA, world({ attach: async () => ['ganza'] }).deps)).toEqual({ ok: false, reached: 'attach' })
    expect(await hire(GANZA, world({ attach: async () => ['teta'] }).deps)).toEqual({ ok: true, greeted: true })
  })

  it('finishing a half-hired Agent does not create it a second time', async () => {
    const { deps, order } = world()

    expect(await hire(GANZA, deps, { from: 'record' })).toEqual({ ok: true, greeted: true })
    // Every step after its creation, the inherited email key first.
    expect(order.slice(0, 2).map(step => step.split(' ')[0])).toEqual(['key', 'record'])
    expect(order.join('\n')).not.toMatch(/^(text|create) /m)
  })

  it('an Agent hired into no Workspace joins none', async () => {
    const { deps, order } = world()

    await hire({ ...GANZA, workspaceId: null }, deps)

    expect(order.join('\n')).not.toContain('workspace ')
    expect(order[3]).toContain('"hiring":{"workspaceId":null}')
  })

  it('an Agent that cannot answer is hired, and not greeted', async () => {
    const { deps, order } = world({ canAnswer: async () => false })

    expect(await hire(GANZA, deps)).toEqual({ ok: true, greeted: false, reason: 'no-model' })
    expect(order.join('\n')).not.toContain('hello')
  })

  it.each([
    ['does not go out', async () => false],
    ['fails', failing]
  ])('a hello that %s is not a failed hire', async (_name, hello) => {
    expect(await hire(GANZA, world({ hello: hello as HireDeps['hello'] }).deps)).toEqual({ ok: true, greeted: false })
  })

  it('makes the new Agent think the way new Agents start, once it is hired and before it is asked to say hello', async () => {
    const order: string[] = []

    const hired = world({
      startThinking: async id => void order.push(`thinks ${id}`),
      canAnswer: async () => (order.push('check'), true),
      hello: async () => (order.push('hello'), true)
    })

    expect(await hire(GANZA, hired.deps)).toEqual({ ok: true, greeted: true })
    expect(hired.order.at(-1)).toContain('record ganza')
    expect(order).toEqual(['thinks ganza', 'check', 'hello'])
  })

  it('an Agent whose way of thinking could not be set is hired all the same', async () => {
    expect(await hire(GANZA, world({ startThinking: failing }).deps)).toEqual({ ok: true, greeted: true })
  })

  it('a check that cannot be made is treated as "cannot answer"', async () => {
    expect(await hire(GANZA, world({ canAnswer: failing }).deps)).toEqual({ ok: true, greeted: false, reason: 'no-model' })
  })

  it('reports each step as it starts', async () => {
    const onStep = vi.fn()

    await hire(GANZA, world().deps, { onStep })

    expect(onStep.mock.calls.map(call => call[0])).toEqual(['text', 'create', 'key', 'record', 'attach', 'workspace', 'finish'])
  })
})
