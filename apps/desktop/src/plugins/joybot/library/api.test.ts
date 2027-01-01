import { afterEach, describe, expect, it, vi } from 'vitest'

const rest = vi.hoisted(() => ({ call: vi.fn() }))

vi.mock('../brain/api', async original => ({ ...(await original<Record<string, unknown>>()), call: rest.call }))

import { LONG_WAIT_MS } from '../brain/api'

import { AsksAgain, AsksForHistory, AsksToReplace, libraryApi, sentenceOf, toState } from './api'

const wireItem = { id: 'shop', kind: 'starter-kit', name: 'A shop page', line: 'One page.', adds: ['site/index.html'], skills: ['plain'], prompts: [] }

afterEach(() => vi.clearAllMocks())

describe('the reasons the add-on gives', () => {
  it.each(['inside-history', 'prompt-gone'])('has words for %s, and does not take it for another', why => {
    expect(toState({ why })?.why).toBe(why)
  })
})

describe("the Library's doors, as the engine gives them", () => {
  it('reads the shelf, with what a Workspace has added', async () => {
    rest.call.mockResolvedValue({ items: [wireItem], added: ['shop'] })

    const shelf = await libraryApi.shelf(3)

    expect(rest.call).toHaveBeenCalledWith('/library?workspace_id=3')
    expect(shelf.added).toEqual(['shop'])
    expect(shelf.items[0]).toMatchObject({ id: 'shop', kind: 'starter-kit', adds: ['site/index.html'], steps: [], instruction: null })
  })

  it('reads the shelf with nothing added when no Workspace is asked for', async () => {
    rest.call.mockResolvedValue({ items: [], added: [] })
    await libraryApi.shelf(null)

    expect(rest.call).toHaveBeenCalledWith('/library')
  })

  it('adds an item and gives back what was kept and how the trust update went', async () => {
    rest.call.mockResolvedValue({
      added: { item_id: 'shop', copied: ['a'], skipped: ['site/index.html'], skills: [], prompts: [], replaced: null, kept: [], already: false },
      trust: { changed: ['frank'], failed: [{ agent: 'shema', reason: 'OSError' }] }
    })

    const result = await libraryApi.add(3, 'shop')

    expect(rest.call).toHaveBeenCalledWith('/library/add', { method: 'POST', body: { workspace_id: 3, item_id: 'shop' } })
    expect(result.added.skipped).toEqual(['site/index.html'])
    expect(result.trust.failed).toEqual([{ agent: 'shema', reason: 'OSError' }])
  })

  it('turns the 409 of a second design pack into the question, and asks again with replace', async () => {
    rest.call.mockRejectedValueOnce(new Error('409: {"detail":"This Workspace already has a design pack."}'))
    await expect(libraryApi.add(3, 'calm')).rejects.toBeInstanceOf(AsksToReplace)

    rest.call.mockResolvedValue({ added: { item_id: 'calm' }, trust: { changed: [], failed: [] } })
    await libraryApi.add(3, 'calm', true)

    expect(rest.call).toHaveBeenLastCalledWith('/library/add', { method: 'POST', body: { workspace_id: 3, item_id: 'calm', replace: true } })
  })

  it("lets any other failure through, and reads the add-on's own sentence of a refusal", async () => {
    const refused = new Error('422: {"detail":"This Workspace already has 50 saved prompts."}')
    rest.call.mockRejectedValue(refused)

    await expect(libraryApi.add(3, 'x')).rejects.toBe(refused)
    expect(sentenceOf(refused, 422)).toBe('This Workspace already has 50 saved prompts.')
    expect(sentenceOf(refused, 409)).toBeNull()
    expect(sentenceOf(new Error('boom'), 422)).toBeNull()
  })

  it('removes an item and gives back the trust update', async () => {
    rest.call.mockResolvedValue({ ok: true })

    expect(await libraryApi.remove(3, 'plain')).toEqual({ changed: [], failed: [] })
    expect(rest.call).toHaveBeenCalledWith('/library/remove', { method: 'POST', body: { workspace_id: 3, item_id: 'plain' } })
  })

  it('reads who uses each added item, or why nobody does, and takes an answer it does not know for "not used"', async () => {
    const state = { used_by: ['frank'], why: null, names: [], more: 0, skill: '.agents/skills/plain', seen: null }
    rest.call.mockResolvedValue({
      items: [],
      added: ['plain', 'log', 'odd', 'broken'],
      states: {
        plain: state,
        log: { ...state, used_by: [], why: 'others', names: ['.agents/skills/mine', 7], more: 2 },
        odd: { ...state, used_by: [], why: 'a-later-reason' },
        broken: 'nothing'
      }
    })

    const { states } = await libraryApi.shelf(3)

    expect(states.plain).toEqual({ usedBy: ['frank'], why: null, names: [], more: 0, skill: '.agents/skills/plain', seen: null })
    expect(states.log).toMatchObject({ why: 'others', names: ['.agents/skills/mine'], more: 2 })
    expect(states.odd?.why).toBe('unreadable')
    expect(states.broken).toBeUndefined()
  })

  it('reads a shelf of an add-on that does not tell states yet', async () => {
    rest.call.mockResolvedValue({ items: [], added: ['plain'] })

    expect((await libraryApi.shelf(3)).states).toEqual({})
  })

  it('sends back what the question was drawn from, and turns a 409 of a removal into being asked again', async () => {
    rest.call.mockResolvedValueOnce({ ok: true, left: '.agents/.plain.removed-1' })

    expect((await libraryApi.remove(3, 'plain', 'abc')).left).toBe('.agents/.plain.removed-1')
    expect(rest.call).toHaveBeenCalledWith('/library/remove', { method: 'POST', body: { workspace_id: 3, item_id: 'plain', seen: 'abc' } })

    rest.call.mockRejectedValueOnce(new Error('409: {"detail":"This skill was changed.","seen":"def"}'))
    await expect(libraryApi.remove(3, 'plain')).rejects.toBeInstanceOf(AsksAgain)
  })

  it('carries what a design pack’s question showed of a changed skill, and sends it back with the yes', async () => {
    rest.call.mockRejectedValueOnce(new Error('409: {"detail":"Adding it replaces it.","seen":"def"}'))
    await expect(libraryApi.add(3, 'calm')).rejects.toMatchObject({ message: 'Adding it replaces it.', seen: 'def' })

    rest.call.mockResolvedValue({ added: { item_id: 'calm' } })
    await libraryApi.add(3, 'calm', 'def')

    expect(rest.call).toHaveBeenLastCalledWith('/library/add', {
      method: 'POST',
      body: { workspace_id: 3, item_id: 'calm', replace: true, seen: 'def' }
    })
  })

  it('tells the question about a folder’s history from the one about a design pack, and waits long for its yes', async () => {
    rest.call.mockRejectedValueOnce(new Error('409: {"detail":"This folder has no history yet.","seen":null,"asks":"history"}'))
    await expect(libraryApi.add(3, 'plain')).rejects.toBeInstanceOf(AsksForHistory)

    rest.call.mockResolvedValue({ added: { item_id: 'plain', history: true } })

    expect((await libraryApi.add(3, 'plain', false, true)).added.history).toBe(true)
    expect(rest.call).toHaveBeenLastCalledWith('/library/add', {
      method: 'POST',
      body: { workspace_id: 3, item_id: 'plain', first_save: true },
      timeoutMs: LONG_WAIT_MS
    })

    rest.call.mockResolvedValue({ added: { item_id: 'plain' } })
    expect((await libraryApi.add(3, 'plain')).added.history).toBe(false)
  })

  it('reads why a folder keeps no history, and takes only the two answers it knows', async () => {
    for (const [told, read] of [['no-history', 'no-history'], ['inside-history', 'inside-history'], [null, null], ['later', null], [undefined, null]]) {
      rest.call.mockResolvedValueOnce({ items: [], added: [], history: told })
      expect((await libraryApi.shelf(3)).history).toBe(read)
    }
  })
})
