// Stage 6, phase 6 (brief 136): a draft box. An Agent's `plugin_check` puts each action of its draft on the door's list
// with the draft stamp; the renderer opens a box of the draft family out of sight to answer, never the installed
// plugin's box, and never one while plugins are paused.
import { act, cleanup, render } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const brain = vi.hoisted(() => ({ call: vi.fn() }))

vi.mock('../brain/api', async original => ({ ...(await original<Record<string, unknown>>()), call: brain.call }))

import { closeAllPlugins, lookAtWaiting, OUT_OF_SIGHT, pluginPartition, pluginsApi, pluginsOpen, stopOutOfSight } from './api'
import { Box } from './Box'
import { PluginsTool } from './PluginTabs'

const waits = (plugin: string, workspace: number, draft = false) => ({ plugin, workspace, draft })

const listed = (id: string) => ({
  id,
  name: id,
  description: '',
  version: '1.0.0',
  kind: 'simple',
  reach: { network: [], account: null, files: [], checkout: null },
  actions: [],
  maker: 'Joyfillia',
  came_from: 'first_set'
})

async function shelfSays(paused: boolean, ids: string[] = ['notepad']) {
  brain.call.mockResolvedValueOnce({ plugins: ids.map(listed), paused })
  await pluginsApi.list()
}

beforeEach(() => closeAllPlugins())
afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe("a draft's partition", () => {
  it('is of the draft family, apart from the installed plugin of the same id', () => {
    expect(pluginPartition('notepad', 3, true)).toBe('joyfillia-draft-notepad-3')
    expect(pluginPartition('notepad', 3)).toBe('joyfillia-plugin-notepad-3')
  })

  it.each([
    ['capitals', 'Notepad', 3],
    ['only digits', '1234', 3],
    ['no Workspace', 'notepad', 0]
  ])('is refused for %s', (_why, id, workspace) => {
    expect(pluginPartition(id as string, workspace as number, true)).toBeNull()
  })
})

describe('draft boxes out of sight', () => {
  it('opens one for a waiting draft, even of a plugin not installed, and not as the installed box', async () => {
    await shelfSays(false)

    lookAtWaiting([waits('cake-orders', 3, true), waits('notepad', 3, true)], 1000)

    expect(pluginsOpen().drafts).toEqual([
      { id: 'cake-orders', workspace: 3, openedAt: 1000, lastWaiting: 1000 },
      { id: 'notepad', workspace: 3, openedAt: 1000, lastWaiting: 1000 }
    ])
    expect(pluginsOpen().outOfSight).toEqual([])
  })

  it('opens none while plugins are paused, or before the shelf has said they are not', async () => {
    lookAtWaiting([waits('cake-orders', 3, true)], 0)
    expect(pluginsOpen().drafts).toEqual([])

    await shelfSays(true)
    lookAtWaiting([waits('cake-orders', 3, true)], 0)
    expect(pluginsOpen().drafts).toEqual([])
  })

  it('closes one idle for a minute and one 10 minutes after it opened', async () => {
    await shelfSays(false)
    lookAtWaiting([waits('cake-orders', 3, true)], 0)
    lookAtWaiting([], OUT_OF_SIGHT.idleMs)
    expect(pluginsOpen().drafts).toEqual([])

    for (let at = OUT_OF_SIGHT.idleMs; at <= OUT_OF_SIGHT.idleMs + OUT_OF_SIGHT.longestMs; at += OUT_OF_SIGHT.lookEveryMs) {
      lookAtWaiting([waits('cake-orders', 3, true)], at)
    }

    expect(pluginsOpen().drafts).toEqual([])
  })

  it('closes one at the first look that no longer lists it, so a next check starts on a fresh page (brief 166)', async () => {
    await shelfSays(false)
    lookAtWaiting([waits('cake-orders', 3, true)], 0)

    // The add-on lists a draft while its box holds a call it has not answered; once answered, it is not listed.
    lookAtWaiting([], OUT_OF_SIGHT.lookEveryMs)
    expect(pluginsOpen().drafts).toEqual([])

    lookAtWaiting([waits('cake-orders', 3, true)], 2 * OUT_OF_SIGHT.lookEveryMs)
    expect(pluginsOpen().drafts).toEqual([{ id: 'cake-orders', workspace: 3, openedAt: 2 * OUT_OF_SIGHT.lookEveryMs, lastWaiting: 2 * OUT_OF_SIGHT.lookEveryMs }])
  })

  it('opens at most as many as the out-of-sight limit', async () => {
    await shelfSays(false)

    lookAtWaiting(['aaa', 'bbb', 'ccc', 'ddd'].map(id => waits(id, 3, true)), 0)

    expect(pluginsOpen().drafts).toHaveLength(OUT_OF_SIGHT.most)
  })

  it('Stop closes a draft box and leaves the installed box of the same id', async () => {
    await shelfSays(false)
    lookAtWaiting([waits('notepad', 3), waits('notepad', 3, true)], 0)

    stopOutOfSight('notepad', 3, 0, true)

    expect(pluginsOpen().drafts).toEqual([])
    expect(pluginsOpen().outOfSight.map(box => box.id)).toEqual(['notepad'])
  })
})

describe('the box element for a draft', () => {
  it("is a webview on the draft family's partition and the plugin's own start page", () => {
    render(<Box draft id="cake-orders" workspace={3} />)

    const [view] = Array.from(document.querySelectorAll('webview'))

    expect(view.getAttribute('partition')).toBe('joyfillia-draft-cake-orders-3')
    expect(view.getAttribute('src')).toBe('joyfillia-plugin://cake-orders/')
    expect(view.getAttributeNames().sort()).toEqual(['class', 'partition', 'src'])
  })
})

describe('the bar with a draft box', () => {
  it('mounts it off screen, muted from reading and the keyboard, on the draft family', async () => {
    await shelfSays(false)
    render(<PluginsTool />)

    act(() => lookAtWaiting([waits('cake-orders', 3, true)], Date.now()))

    const place = document.querySelector('[data-joy-plugins-out-of-sight]') as HTMLElement
    const [view] = Array.from(place.querySelectorAll('webview'))

    expect(place.getAttribute('aria-hidden')).toBe('true')
    expect(place.hasAttribute('inert')).toBe(true)
    expect(view.getAttribute('partition')).toBe('joyfillia-draft-cake-orders-3')
  })
})
