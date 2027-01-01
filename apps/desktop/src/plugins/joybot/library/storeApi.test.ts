import { afterEach, describe, expect, it, vi } from 'vitest'

const rest = vi.hoisted(() => ({ call: vi.fn() }))

vi.mock('../brain/api', async original => ({ ...(await original<Record<string, unknown>>()), call: rest.call }))

import { AsksToReplace } from './api'
import { parsePage, parseStoreLook, refusalOf, storeApi } from './storeApi'

const SHA = 'a'.repeat(64)
const TOKEN = '0'.repeat(32)

const card = (over: Record<string, unknown> = {}) => ({
  id: 'item-0000001',
  maker_id: 'maker-000001',
  kind: 'plugin',
  name: 'Booking calendar',
  line: 'People pick a time; you get a note.',
  reaches: ['Keeps notes in its own box'],
  price: { kind: 'free' },
  checked: true,
  ...over
})

const page = (over: Record<string, unknown> = {}) => ({
  ...card(),
  maker_name: 'Kagabo Studio',
  sha256: SHA,
  versions: [{ version: 1 }],
  ...over
})

afterEach(() => vi.clearAllMocks())

describe("the store's doors, as the add-on gives them", () => {
  it('lists cards, leaves out what it cannot read and counts it with what the add-on left out', async () => {
    rest.call.mockResolvedValue({
      items: [card(), card({ checked: false }), card({ kind: 'script' }), card({ name: 7 }), 'x'],
      left_out: 2
    })

    const listed = await storeApi.items(' cal ', 'plugin')

    expect(rest.call).toHaveBeenCalledWith('/online/store/items?q=cal&kind=plugin')
    expect(listed.items.map(item => item.id)).toEqual(['item-0000001'])
    expect(listed.leftOut).toBe(6)
  })

  it('asks for the whole store with no search', async () => {
    rest.call.mockResolvedValue({ items: [], left_out: 0 })
    await storeApi.items('', null)

    expect(rest.call).toHaveBeenCalledWith('/online/store/items')
  })

  it('keeps every word as text, without controls or direction marks', async () => {
    rest.call.mockResolvedValue({
      items: [card({ name: 'Booking‮calendar', line: '<img src=x onerror=alert(1)>' })],
      left_out: 0
    })

    const [shown] = (await storeApi.items('', null)).items

    expect(shown.name).toBe('Bookingcalendar')
    expect(shown.line).toBe('<img src=x onerror=alert(1)>')
  })

  it("reads a maker's site price only as https, with its host", () => {
    expect(
      parsePage(page({ price: { kind: 'maker_site', url: 'https://maker.example/buy', host: 'maker.example' } }))?.price
    ).toEqual({
      kind: 'maker_site',
      url: 'https://maker.example/buy',
      host: 'maker.example'
    })
    expect(parsePage(page({ price: { kind: 'maker_site', url: 'javascript:alert(1)', host: 'x' } }))).toBeNull()
  })

  it('refuses an item page that is not plainly one', () => {
    expect(parsePage(page())?.makerName).toBe('Kagabo Studio')

    for (const bad of [
      page({ sha256: 'x' }),
      page({ versions: [] }),
      page({ versions: [{ version: 0 }] }),
      page({ maker_name: '' }),
      null
    ]) {
      expect(parsePage(bad)).toBeNull()
    }
  })

  it('does not ask for an item, a maker or a look by an id that is not one', async () => {
    expect(await storeApi.item('../x')).toBeNull()
    expect(await storeApi.maker('a b')).toBeNull()
    expect(rest.call).not.toHaveBeenCalled()
  })

  it('sends Report it as the id and the reason, nothing else', async () => {
    rest.call.mockResolvedValue({ done: true })
    await storeApi.report('item-0000001', 'It asks for my bank password.')

    expect(rest.call).toHaveBeenCalledWith('/online/store/report', {
      method: 'POST',
      body: { item_id: 'item-0000001', reason: 'It asks for my bank password.' }
    })
  })

  it('reads a look: a Library item with what it adds, and refuses one that is not plainly a look', () => {
    const adds = {
      id: 'market-stall',
      kind: 'starter-kit',
      name: 'Market stall',
      line: 'A shop.',
      adds: ['prices.md'],
      skills: [],
      prompts: []
    }

    const looked = parseStoreLook({
      kind: 'starter-kit',
      item: page({ kind: 'starter-kit' }),
      staged: TOKEN,
      adds,
      follows: [{ path: '.agents/skills/calm/SKILL.md', text: 'Be calm.' }]
    })

    expect(looked).toMatchObject({ kind: 'starter-kit', staged: TOKEN, adds: { adds: ['prices.md'] } })
    expect(looked?.kind !== 'plugin' && looked?.follows).toEqual([
      { path: '.agents/skills/calm/SKILL.md', text: 'Be calm.' }
    ])
    expect(parseStoreLook({ kind: 'starter-kit', item: page({ kind: 'starter-kit' }), staged: TOKEN, adds })).toBeNull()
    expect(
      parseStoreLook({
        kind: 'starter-kit',
        item: page({ kind: 'starter-kit' }),
        staged: TOKEN,
        adds,
        follows: [{ path: 7 }]
      })
    ).toBeNull()
    expect(
      parseStoreLook({ kind: 'starter-kit', item: page({ kind: 'starter-kit' }), staged: 'x', adds, follows: [] })
    ).toBeNull()
    expect(
      parseStoreLook({ kind: 'prompt', item: page({ kind: 'starter-kit' }), staged: TOKEN, adds, follows: [] })
    ).toBeNull()
    expect(parseStoreLook({ kind: 'plugin', item: page(), look: { nonsense: true } })).toMatchObject({
      kind: 'plugin',
      look: null
    })
  })

  it("reads the add-on's refusal, with the key check's findings and never more", () => {
    const keys = new Error(
      '422: {"detail":{"message":"This package holds what looks like a key or a password, so it was not opened.","findings":[{"path":"app.js","line":1,"sentence":"Looks like a key."},{"path":7}]}}'
    )

    expect(refusalOf(keys)).toEqual({
      sentence: 'This package holds what looks like a key or a password, so it was not opened.',
      findings: [{ path: 'app.js', line: 1, sentence: 'Looks like a key.' }]
    })
    expect(refusalOf(new Error('422: {"detail":"Say what is wrong with it."}'))).toEqual({
      sentence: 'Say what is wrong with it.',
      findings: []
    })
    expect(refusalOf(new Error('boom'))).toBeNull()
  })

  it('adds a Library item it looked at, and turns the 409 into the question', async () => {
    rest.call.mockResolvedValue({
      added: { item_id: 'market-stall', copied: ['prices.md'] },
      trust: { changed: [], failed: [] }
    })
    const result = await storeApi.add(TOKEN, 3)

    expect(rest.call).toHaveBeenCalledWith('/online/store/add', {
      method: 'POST',
      body: { staged: TOKEN, workspace_id: 3 }
    })
    expect(result.added.copied).toEqual(['prices.md'])

    rest.call.mockRejectedValueOnce(new Error('409: {"detail":"This Workspace already has a design pack."}'))
    await expect(storeApi.add(TOKEN, 3)).rejects.toBeInstanceOf(AsksToReplace)

    rest.call.mockRejectedValueOnce(new Error('409: {"detail":"Its skill was changed.","seen":"def"}'))
    await expect(storeApi.add(TOKEN, 3, true)).rejects.toMatchObject({ seen: 'def' })
    rest.call.mockResolvedValueOnce({ added: {} })
    await storeApi.add(TOKEN, 3, 'def')
    expect(rest.call).toHaveBeenLastCalledWith('/online/store/add', {
      method: 'POST',
      body: { staged: TOKEN, workspace_id: 3, replace: true, seen: 'def' }
    })
  })
})
