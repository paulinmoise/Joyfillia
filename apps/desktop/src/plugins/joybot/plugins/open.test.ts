// Stage 6, phase 5a (brief 125): which plugins are open, as `api.ts` keeps it for the bar, the panel and the page.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const brain = vi.hoisted(() => ({ call: vi.fn() }))

vi.mock('../brain/api', async original => ({ ...(await original<Record<string, unknown>>()), call: brain.call }))

import {
  closeAllPlugins,
  closeOldOutOfSight,
  isPluginId,
  lookAtWaiting,
  openPlugin,
  OUT_OF_SIGHT,
  pluginPartition,
  pluginsApi,
  pluginsOpen,
  pluginsPaused,
  pluginStartUrl,
  showPlugin,
  stopOutOfSight,
  stopPlugin,
  takeAsked
} from './api'

const listed = (over: Record<string, unknown> = {}) => ({
  id: 'notepad',
  name: 'Notepad',
  description: 'A place to write.',
  version: '1.0.0',
  kind: 'simple',
  reach: { network: [], account: null, files: [], checkout: null },
  actions: [],
  maker: 'Joyfillia',
  came_from: 'first_set',
  ...over
})

beforeEach(() => closeAllPlugins())
afterEach(() => vi.clearAllMocks())

describe("a plugin's id and its box's names (the box's own rule, copied for the renderer)", () => {
  it.each(['notepad', 'colour-picker', 'a1b', 'x'.repeat(40)])('takes %s', id => {
    expect(isPluginId(id)).toBe(true)
  })

  it.each([
    ['too short', 'ab'],
    ['too long', 'x'.repeat(41)],
    ['capitals', 'Notepad'],
    ['a dot', 'note.pad'],
    ['a slash', 'note/pad'],
    ['a space', 'note pad'],
    ['only digits', '1234'],
    ['a hex number', '0xabc'],
    ['empty', '']
  ])('refuses one with %s', (_why, id) => {
    expect(isPluginId(id)).toBe(false)
  })

  it('names the partition of the plugin family, kept in memory, and the start page on the plugin scheme', () => {
    expect(pluginPartition('notepad', 3)).toBe('joyfillia-plugin-notepad-3')
    expect(pluginStartUrl('notepad')).toBe('joyfillia-plugin://notepad/')
  })

  it.each([
    ['a bad id', 'Note', 3],
    ['Workspace 0', 'notepad', 0],
    ['a negative Workspace', 'notepad', -1],
    ['a fractional Workspace', 'notepad', 1.5],
    ['a Workspace past 16 digits', 'notepad', 1e17]
  ])('names nothing for %s', (_why, id, workspace) => {
    expect(pluginPartition(id as string, workspace as number)).toBeNull()
  })
})

describe('the tabs', () => {
  it('opens a plugin as a tab and shows it, once however often it is opened', () => {
    openPlugin('notepad')
    openPlugin('timer')
    openPlugin('notepad')

    expect(pluginsOpen().tabs).toEqual(['notepad', 'timer'])
    expect(pluginsOpen().shown).toBe('notepad')
  })

  it('opens nothing for an id that is not a plugin id', () => {
    openPlugin('../evil')
    openPlugin('1234')

    expect(pluginsOpen().tabs).toEqual([])
    expect(takeAsked()).toBe(false)
  })

  it('remembers that the panel was asked for, once', () => {
    openPlugin('notepad')

    expect(takeAsked()).toBe(true)
    expect(takeAsked()).toBe(false)
  })

  it('Stop closes the tab and shows its neighbour', () => {
    openPlugin('notepad')
    openPlugin('timer')
    openPlugin('board')
    showPlugin('timer')
    stopPlugin('timer')

    expect(pluginsOpen().tabs).toEqual(['notepad', 'board'])
    expect(pluginsOpen().shown).toBe('board')

    stopPlugin('board')
    stopPlugin('notepad')

    expect(pluginsOpen().shown).toBeNull()
  })

  it('shows only a tab that is open', () => {
    openPlugin('notepad')
    showPlugin('timer')

    expect(pluginsOpen().shown).toBe('notepad')
  })
})

describe('paused while the app runs without its sandbox', () => {
  it('is not known, and so not said, until the shelf has answered', () => {
    expect(pluginsOpen().paused).toBeNull()
    expect(pluginsPaused()).toBe(false)
  })

  it("is read from the shelf's list", async () => {
    brain.call.mockResolvedValueOnce({ plugins: [listed()], paused: true })
    await pluginsApi.list()

    expect(pluginsPaused()).toBe(true)
    expect(pluginsOpen().paused).toBe(true)

    brain.call.mockResolvedValueOnce({ plugins: [listed()], paused: false })
    await pluginsApi.list()

    expect(pluginsPaused()).toBe(false)
    expect(pluginsOpen().paused).toBe(false)
  })

  it.each([['a word', 'no'], ['nothing', undefined], ['a number', 0]])('is not known when the list says %s: nothing opens, nothing is said', async (_what, paused) => {
    brain.call.mockResolvedValueOnce({ plugins: [], paused: false })
    await pluginsApi.list()
    lookAtWaiting([{ plugin: 'notepad', workspace: 3, draft: false }], 0)
    brain.call.mockResolvedValueOnce({ plugins: [listed()], paused })
    await pluginsApi.list()
    lookAtWaiting([{ plugin: 'notepad', workspace: 3, draft: false }], 1)

    expect(pluginsOpen().paused).toBeNull()
    expect(pluginsPaused()).toBe(false)
    expect(pluginsOpen().outOfSight).toEqual([])
  })

  it('keeps what the list said of each plugin, for the tab to name it', async () => {
    brain.call.mockResolvedValueOnce({ plugins: [listed({ name: 'My <b>Notes</b>' })], paused: false })
    await pluginsApi.list()

    expect(pluginsOpen().plugins.get('notepad')?.name).toBe('My <b>Notes</b>')
  })

  it('closes the tab of a plugin the list no longer has', async () => {
    openPlugin('notepad')
    openPlugin('timer')
    brain.call.mockResolvedValueOnce({ plugins: [listed()], paused: false })
    await pluginsApi.list()

    expect(pluginsOpen().tabs).toEqual(['notepad'])
  })
})

describe('which plugins have an action waiting', () => {
  it('reads plugin, Workspace and draft, and leaves out a row it cannot read', async () => {
    brain.call.mockResolvedValueOnce({
      waiting: [
        { plugin: 'notepad', workspace: 3, draft: false },
        { plugin: 'timer', workspace: '3', draft: false },
        { plugin: 'Bad', workspace: 3, draft: false },
        { plugin: 'board', workspace: 4, draft: true },
        'nonsense'
      ]
    })

    await expect(pluginsApi.waiting()).resolves.toEqual([
      { plugin: 'notepad', workspace: 3, draft: false },
      { plugin: 'board', workspace: 4, draft: true }
    ])
    expect(brain.call).toHaveBeenCalledWith('/plugins/waiting')
  })

  it('refuses an answer that is not a list', async () => {
    brain.call.mockResolvedValueOnce({ waiting: 'all' })

    await expect(pluginsApi.waiting()).rejects.toThrow()
  })
})

describe('boxes out of sight', () => {
  const waits = (plugin: string, workspace: number, draft = false) => ({ plugin, workspace, draft })

  const INSTALLED = ['notepad', 'timer', 'board', 'colours', 'qr-code'].map(id => listed({ id, name: id }))

  beforeEach(async () => {
    brain.call.mockResolvedValueOnce({ plugins: INSTALLED, paused: false })
    await pluginsApi.list()
  })

  it('opens one for a plugin with an action waiting, not for a draft, and once only', () => {
    lookAtWaiting([waits('notepad', 3), waits('notepad', 3), waits('board', 3, true)], 1000)
    lookAtWaiting([waits('notepad', 3)], 3000)

    expect(pluginsOpen().outOfSight).toEqual([{ id: 'notepad', workspace: 3, openedAt: 1000, lastWaiting: 3000 }])
  })

  it('opens one per Workspace', () => {
    lookAtWaiting([waits('notepad', 3), waits('notepad', 4)], 0)

    expect(pluginsOpen().outOfSight.map(box => box.workspace)).toEqual([3, 4])
  })

  it('closes one idle for a minute', () => {
    lookAtWaiting([waits('notepad', 3)], 0)
    lookAtWaiting([], OUT_OF_SIGHT.idleMs - 1)

    expect(pluginsOpen().outOfSight).toHaveLength(1)

    lookAtWaiting([], OUT_OF_SIGHT.idleMs)

    expect(pluginsOpen().outOfSight).toEqual([])
  })

  it('closes one 10 minutes after it opened, even while it is kept busy', () => {
    expect(OUT_OF_SIGHT.longestMs).toBe(10 * 60 * 1000)

    for (let at = 0; at < OUT_OF_SIGHT.longestMs; at += OUT_OF_SIGHT.lookEveryMs) {
      lookAtWaiting([waits('notepad', 3)], at)
    }

    expect(pluginsOpen().outOfSight).toHaveLength(1)

    lookAtWaiting([waits('notepad', 3)], OUT_OF_SIGHT.longestMs)

    expect(pluginsOpen().outOfSight).toEqual([])

    // Closed at the limit, it is not opened again while its actions keep coming, for 10 minutes.
    lookAtWaiting([waits('notepad', 3)], OUT_OF_SIGHT.longestMs + OUT_OF_SIGHT.lookEveryMs)
    lookAtWaiting([waits('notepad', 3)], 2 * OUT_OF_SIGHT.longestMs - 1)

    expect(pluginsOpen().outOfSight).toEqual([])

    lookAtWaiting([waits('notepad', 3)], 2 * OUT_OF_SIGHT.longestMs)

    expect(pluginsOpen().outOfSight).toHaveLength(1)
  })

  it('closes one by its age without a look at the list (a request that hangs holds nothing open)', () => {
    lookAtWaiting([waits('notepad', 3), waits('timer', 3)], 0)
    lookAtWaiting([waits('timer', 3)], OUT_OF_SIGHT.idleMs - 1)
    closeOldOutOfSight(OUT_OF_SIGHT.idleMs)

    expect(pluginsOpen().outOfSight.map(box => box.id)).toEqual(['timer'])

    closeOldOutOfSight(OUT_OF_SIGHT.longestMs)

    expect(pluginsOpen().outOfSight).toEqual([])

    lookAtWaiting([waits('timer', 3)], OUT_OF_SIGHT.longestMs + 1)

    expect(pluginsOpen().outOfSight).toEqual([])
  })

  it('opens at most 3 at once; the rest wait their turn', () => {
    lookAtWaiting(['notepad', 'timer', 'board', 'colours', 'qr-code'].map(id => waits(id, 3)), 0)

    expect(pluginsOpen().outOfSight.map(box => box.id)).toEqual(['notepad', 'timer', 'board'])

    stopOutOfSight('timer', 3, 1)
    lookAtWaiting(['notepad', 'timer', 'board', 'colours', 'qr-code'].map(id => waits(id, 3)), 2)

    expect(pluginsOpen().outOfSight.map(box => box.id)).toEqual(['notepad', 'board', 'colours'])
  })

  it('opens none for a plugin the shelf does not list as installed', () => {
    lookAtWaiting([waits('ghost', 3)], 0)

    expect(pluginsOpen().outOfSight).toEqual([])
  })

  it('opens none while plugins are paused, or before it is known that they are not', async () => {
    brain.call.mockResolvedValueOnce({ plugins: [], paused: true })
    await pluginsApi.list()
    lookAtWaiting([waits('notepad', 3)], 0)

    expect(pluginsOpen().outOfSight).toEqual([])

    closeAllPlugins()
    lookAtWaiting([waits('notepad', 3)], 0)

    expect(pluginsOpen().outOfSight).toEqual([])
  })

  it('closes those it had once plugins are paused', async () => {
    lookAtWaiting([waits('notepad', 3)], 0)
    brain.call.mockResolvedValueOnce({ plugins: [], paused: true })
    await pluginsApi.list()

    expect(pluginsOpen().outOfSight).toEqual([])
  })

  it('opens none for a plugin already open as a tab in that Workspace', async () => {
    const { boxInTab } = await import('./api')
    const leave = boxInTab('notepad', 3)

    lookAtWaiting([waits('notepad', 3), waits('notepad', 4)], 0)

    expect(pluginsOpen().outOfSight.map(box => box.workspace)).toEqual([4])

    leave()
    lookAtWaiting([waits('notepad', 3)], 1)

    expect(pluginsOpen().outOfSight.map(box => box.workspace)).toEqual([4, 3])
  })

  it('closes the one out of sight when the same plugin opens as a tab in that Workspace', async () => {
    const { boxInTab } = await import('./api')

    lookAtWaiting([waits('notepad', 3)], 0)
    boxInTab('notepad', 3)

    expect(pluginsOpen().outOfSight).toEqual([])
  })

  it('Stop closes one at once, and it stays closed while its actions wait, for 10 minutes', () => {
    lookAtWaiting([waits('notepad', 3), waits('timer', 3)], 0)
    stopOutOfSight('notepad', 3, 1000)

    expect(pluginsOpen().outOfSight.map(box => box.id)).toEqual(['timer'])

    const ids = () => pluginsOpen().outOfSight.map(box => `${box.id} ${box.workspace}`)

    lookAtWaiting([waits('notepad', 3), waits('timer', 3)], 1000 + OUT_OF_SIGHT.lookEveryMs)

    expect(ids()).toEqual(['timer 3'])

    lookAtWaiting([waits('notepad', 3)], 1000 + OUT_OF_SIGHT.stoppedMs - 1)

    expect(ids()).not.toContain('notepad 3')

    // Stopped in Workspace 3 only.
    lookAtWaiting([waits('notepad', 4)], 1000 + OUT_OF_SIGHT.stoppedMs - 1)

    expect(ids()).toContain('notepad 4')

    lookAtWaiting([waits('notepad', 3), waits('notepad', 4)], 1000 + OUT_OF_SIGHT.stoppedMs)

    expect(ids()).toContain('notepad 3')
  })

  it("Stop on a tab sticks too, in that tab's Workspace", () => {
    openPlugin('notepad')
    stopPlugin('notepad', 3, 0)
    lookAtWaiting([waits('notepad', 3), waits('notepad', 4)], OUT_OF_SIGHT.lookEveryMs)

    expect(pluginsOpen().outOfSight.map(box => box.workspace)).toEqual([4])
  })

  it("Stop on a tab tells the add-on, so the plugin's calls end at once with the Owner's stop (brief 166)", () => {
    openPlugin('notepad')
    openPlugin('timer')
    stopPlugin('notepad', 3, 0)
    stopPlugin('timer', undefined, 0)

    expect(brain.call).toHaveBeenCalledWith('/plugins/stopped', { method: 'POST', body: { stopped: [{ plugin: 'notepad', workspace: 3, draft: false }] } })
    expect(brain.call).toHaveBeenCalledWith('/plugins/stopped', { method: 'POST', body: { stopped: [{ plugin: 'timer', workspace: null, draft: false }] } })
  })

  it('Stop on a tab with no Workspace on screen sticks in every Workspace', () => {
    openPlugin('notepad')
    stopPlugin('notepad', undefined, 0)
    lookAtWaiting([waits('notepad', 3), waits('notepad', 4)], OUT_OF_SIGHT.lookEveryMs)

    expect(pluginsOpen().outOfSight).toEqual([])
  })

  it('the Owner opening it himself ends the stop', () => {
    lookAtWaiting([waits('notepad', 3)], 0)
    stopOutOfSight('notepad', 3, 0)
    openPlugin('notepad')
    stopPlugin('timer')
    lookAtWaiting([waits('notepad', 3)], OUT_OF_SIGHT.lookEveryMs)

    expect(pluginsOpen().outOfSight.map(box => box.id)).toEqual(['notepad'])
  })
})
