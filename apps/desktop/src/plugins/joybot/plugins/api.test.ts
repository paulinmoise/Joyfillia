import { afterEach, describe, expect, it, vi } from 'vitest'

const brain = vi.hoisted(() => ({ call: vi.fn() }))

vi.mock('../brain/api', async original => ({ ...(await original<Record<string, unknown>>()), call: brain.call }))

import { cut, MAX, openPlugin, pluginsApi, pluginsPaused, toPlugin } from './api'

const wire = (over: Record<string, unknown> = {}) => ({
  id: 'notepad',
  name: 'Notepad',
  description: 'A place to write.',
  version: '1.0.0',
  start: 'index.html',
  kind: 'simple',
  reach: { network: [], account: null, files: [], checkout: null },
  actions: [{ name: 'add', says: 'Add a note', input: {}, output: {}, changes: true, choice: 'asks_first' }],
  maker: 'Joyfillia',
  came_from: 'first_set',
  link: '',
  commit: '',
  installed_at: '2026-11-23T10:00:00Z',
  updated_at: '2026-11-23T10:00:00Z',
  ...over
})

afterEach(() => vi.clearAllMocks())

describe("a plugin's words", () => {
  it('are cut to a length, with an ellipsis', () => {
    const long = 'x'.repeat(500)

    expect(cut(long, 10)).toBe(`${'x'.repeat(9)}…`)
    expect(cut('short', 10)).toBe('short')
  })

  it('lose control and direction-changing characters, and line breaks become spaces', () => {
    expect(cut('a\u0000b‮c⁦d\ne\tf', 40)).toBe('abcd e f')
  })

  it('are not HTML: markup stays as the characters it is', () => {
    expect(cut('<img src=x onerror=alert(1)>', 80)).toBe('<img src=x onerror=alert(1)>')
  })

  it('cut by whole characters, never through a pair', () => {
    expect(cut('😀😀😀', 2)).toBe('😀…')
  })
})

describe('reading a plugin from the add-on', () => {
  it('turns the shapes of the add-on into the screens', () => {
    const plugin = toPlugin(wire({ link: 'https://git.example.org/ana/notes', came_from: 'link', commit: 'abc123' }))

    expect(plugin).toMatchObject({
      id: 'notepad',
      name: 'Notepad',
      maker: 'Joyfillia',
      cameFrom: 'link',
      link: 'https://git.example.org/ana/notes',
      reach: { network: [], account: null, files: [], checkout: null },
      actions: [{ name: 'add', says: 'Add a note', changes: true, choice: 'asks_first' }]
    })
  })

  it("cuts the maker's name, the description and an action's sentence", () => {
    const plugin = toPlugin(
      wire({ name: 'N'.repeat(300), maker: 'M'.repeat(300), description: 'D'.repeat(2000), actions: [{ name: 'a', says: 'S'.repeat(900), input: {}, output: {}, changes: false, choice: 'allowed' }] })
    )

    expect(plugin.name.length).toBeLessThanOrEqual(MAX.name)
    expect(plugin.maker.length).toBeLessThanOrEqual(MAX.maker)
    expect(plugin.description.length).toBeLessThanOrEqual(MAX.description)
    expect(plugin.actions[0].says.length).toBeLessThanOrEqual(MAX.says)
  })

  it('reads a choice it does not know as the careful one', () => {
    expect(toPlugin(wire({ actions: [{ name: 'a', says: 's', input: {}, output: {}, changes: false, choice: 'whenever' }] })).actions[0].choice).toBe('not_allowed')
  })

  it('refuses a row it cannot read whole', () => {
    expect(() => toPlugin(wire({ id: 7 }))).toThrow()
    expect(() => toPlugin(wire({ reach: null }))).toThrow()
    expect(() => toPlugin(wire({ reach: { network: 'api.example.com', account: null, files: [], checkout: null } }))).toThrow()
    expect(() => toPlugin(wire({ actions: 'add' }))).toThrow()
    expect(() => toPlugin(wire({ actions: [{ name: 'a' }] }))).toThrow()
    expect(() => toPlugin(null)).toThrow()
  })

  it('reads the account and the checkout of a reach', () => {
    const plugin = toPlugin(wire({ reach: { network: ['api.example.com'], account: { host: 'api.example.com', key: 'k' }, files: ['pick'], checkout: 'pay.example.com' } }))

    expect(plugin.reach).toEqual({ network: ['api.example.com'], account: { host: 'api.example.com', key: 'k' }, files: ['pick'], checkout: 'pay.example.com' })
  })
})

describe("the shelf's doors, one function each", () => {
  it('list: GET /plugins; a row it cannot read is counted and left out', async () => {
    brain.call.mockResolvedValue({ plugins: [wire(), wire({ id: 9 }), wire({ id: 'timer', name: 'Timer' })] })

    const shelf = await pluginsApi.list()

    expect(brain.call).toHaveBeenCalledWith('/plugins')
    expect(shelf.plugins.map(plugin => plugin.id)).toEqual(['notepad', 'timer'])
    expect(shelf.unreadable).toBe(1)
  })

  it('list: an answer that is not a list is an error, not an empty shelf', async () => {
    brain.call.mockResolvedValue({ plugins: 'none' })

    await expect(pluginsApi.list()).rejects.toThrow()
  })

  it('setChoice: PUT /plugins/<id>/actions/<action> with the choice, and returns the choices the add-on kept', async () => {
    brain.call.mockResolvedValue({ choices: { add: 'allowed', odd: 'sideways' } })

    const choices = await pluginsApi.setChoice('notepad', 'add', 'allowed')

    expect(brain.call).toHaveBeenCalledWith('/plugins/notepad/actions/add', { method: 'PUT', body: { choice: 'allowed' } })
    expect(choices).toEqual({ add: 'allowed', odd: 'not_allowed' })
  })

  it('puts the id and the action into the path as one piece each', async () => {
    brain.call.mockResolvedValue({ choices: {} })

    await pluginsApi.setChoice('a/../b', 'x?y', 'allowed')

    expect(brain.call.mock.calls[0][0]).toBe('/plugins/a%2F..%2Fb/actions/x%3Fy')
  })

  it('copy: POST /plugins/<id>/copy with the Workspace', async () => {
    brain.call.mockResolvedValue({ id: 'notepad-copy', path: 'plugins/notepad-copy' })

    expect(await pluginsApi.copy('notepad', 3)).toEqual({ id: 'notepad-copy', path: 'plugins/notepad-copy' })
    expect(brain.call).toHaveBeenCalledWith('/plugins/notepad/copy', { method: 'POST', body: { workspace_id: 3 } })
  })

  it('remove: POST /plugins/<id>/remove with whether to keep its data', async () => {
    brain.call.mockResolvedValue({ ok: true })

    await pluginsApi.remove('notepad', false)

    expect(brain.call).toHaveBeenCalledWith('/plugins/notepad/remove', { method: 'POST', body: { keep_data: false } })
  })

  it('look: POST /plugins/look with the Workspace and the folder; the sheet gets its facts and the token', async () => {
    brain.call.mockResolvedValue({
      plugin: { id: 'notepad', name: 'Notepad', description: 'A place to write.', version: '1.0.0', start: 'index.html', kind: 'simple', reach: { network: [], account: null, files: [], checkout: null }, actions: [{ name: 'add', says: 'Add a note', input: {}, output: {}, changes: true }] },
      maker: 'Made in Bakery',
      came_from: 'workspace',
      commit: '',
      files: 3,
      size: 1200,
      fingerprint: 'f1',
      update_of: '0.9.0',
      new: { network: ['api.example.com'], account: [], files: [], checkout: [] },
      removed: { network: [], account: [], files: [], checkout: [] },
      changed_actions: ['add'],
      new_actions: [],
      choices: { add: 'asks_first' },
      staged: 'tok'
    })

    const looked = await pluginsApi.look(3, 'plugins/notepad')

    expect(brain.call).toHaveBeenCalledWith('/plugins/look', { method: 'POST', body: { workspace_id: 3, path: 'plugins/notepad' } })
    expect(looked).toMatchObject({ staged: 'tok', fingerprint: 'f1', updateOf: '0.9.0', changedActions: ['add'], newActions: [], choices: { add: 'asks_first' }, maker: 'Made in Bakery' })
    expect(looked.new.network).toEqual(['api.example.com'])
    expect(looked.plugin.id).toBe('notepad')
  })

  it('install: POST /plugins/install with the token and the fingerprint it was shown', async () => {
    brain.call.mockResolvedValue({ plugin: wire(), new: { network: [], account: [], files: [], checkout: [] }, removed: { network: [], account: [], files: [], checkout: [] } })

    const installed = await pluginsApi.install('tok', 'f1')

    expect(brain.call).toHaveBeenCalledWith('/plugins/install', { method: 'POST', body: { staged: 'tok', seen: 'f1' } })
    expect(installed.plugin.id).toBe('notepad')
  })
})

describe('what 5a fills', () => {
  it('opening a plugin does nothing until the tab is built, and the pause is off until the box says it is on', () => {
    expect(() => openPlugin('notepad')).not.toThrow()
    expect(pluginsPaused()).toBe(false)
  })
})

describe("the add-on's sentence for a refusal", () => {
  it('is the detail of a 422 or a 404, cut like any words of someone else', async () => {
    const { why } = await import('./api')

    expect(why(new Error('422: {"detail":"The choice must be one of allowed."}'))).toBe('The choice must be one of allowed.')
    expect(why(new Error(`404: {"detail":"${'N'.repeat(500)} has no action."}`))!.length).toBeLessThanOrEqual(240)
    expect(why(new Error('500: {"detail":"boom"}'))).toBeNull()
    expect(why(new Error('network'))).toBeNull()
    expect(why('nope')).toBeNull()
  })
})
