// Stage 6, phase 5a (brief 125): plugins as tabs in the tool panel, the Plugins button and its menu, and the boxes
// opened out of sight for an Agent's waiting action.
import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const brain = vi.hoisted(() => ({ call: vi.fn() }))
const shelf = vi.hoisted(() => ({ usePlugins: vi.fn() }))
const hermes = vi.hoisted(() => ({ goTo: vi.fn() }))

vi.mock('../brain/api', async original => ({ ...(await original<Record<string, unknown>>()), call: brain.call }))
vi.mock('./usePlugins', () => shelf)
vi.mock('../hermes', () => hermes)

import { closeAllPlugins, lookAtWaiting, openPlugin, OUT_OF_SIGHT, type Plugin, pluginsApi, pluginsOpen, stopOutOfSight } from './api'
import { pluginHeading, PluginsTool, PluginTabs } from './PluginTabs'

const plugin = (over: Partial<Plugin> = {}): Plugin => ({
  id: 'notepad',
  name: 'Notepad',
  description: 'A place to write.',
  version: '1.0.0',
  kind: 'simple',
  reach: { network: [], account: null, files: [], checkout: null },
  actions: [],
  maker: 'Joyfillia',
  cameFrom: 'first_set',
  link: '',
  commit: '',
  installedAt: '',
  updatedAt: '',
  ...over
})

const NOTEPAD = plugin()
const TIMER = plugin({ id: 'timer', name: 'Timer', maker: 'Made in Bakery', cameFrom: 'workspace' })

const wire = (p: Plugin) => ({ ...p, came_from: p.cameFrom, actions: [] })

/** The shelf's list as the add-on gives it, read through `api.ts` so the tabs know the plugins. */
async function listed(plugins: Plugin[], paused = false) {
  brain.call.mockResolvedValueOnce({ plugins: plugins.map(wire), paused })
  await act(async () => {
    await pluginsApi.list()
  })
  shelf.usePlugins.mockReturnValue({ shelf: { plugins, unreadable: 0 }, unreachable: false, refresh: vi.fn() })
}

const webviews = () => Array.from(document.querySelectorAll('webview'))

beforeEach(() => {
  closeAllPlugins()
  shelf.usePlugins.mockReturnValue({ shelf: null, unreachable: false, refresh: vi.fn() })
})

afterEach(() => {
  cleanup()
  vi.useRealTimers()
  vi.clearAllMocks()
})

describe('the heading of a plugin open in the panel', () => {
  it("is the manifest's name, and the maker the shelf kept", async () => {
    await listed([NOTEPAD, TIMER])
    act(() => openPlugin('notepad'))

    expect(pluginHeading(pluginsOpen())).toEqual({ title: 'Notepad', note: 'Plugin by Joyfillia', id: 'notepad' })

    act(() => openPlugin('timer'))

    // From a Workspace's folder the maker is said in place of the "by" line.
    expect(pluginHeading(pluginsOpen())).toEqual({ title: 'Timer', note: 'Made in Bakery', id: 'timer' })
  })

  it('says Plugins when none is open', () => {
    expect(pluginHeading(pluginsOpen())).toEqual({ title: 'Plugins', note: '', id: null })
  })
})

describe('the tabs', () => {
  it('opens a plugin in a box on its partition for the Workspace on screen', async () => {
    await listed([NOTEPAD])
    act(() => openPlugin('notepad'))
    render(<PluginTabs workspace={3} />)

    expect(webviews().map(view => view.getAttribute('partition'))).toEqual(['joyfillia-plugin-notepad-3'])
    expect(screen.getByRole('region', { name: 'Notepad, a plugin' })).toBeTruthy()
  })

  it('shows several as tabs named by their manifests, and picks one', async () => {
    await listed([NOTEPAD, TIMER])
    act(() => {
      openPlugin('notepad')
      openPlugin('timer')
    })
    render(<PluginTabs workspace={3} />)

    const tabs = within(screen.getByRole('tablist', { name: 'Open plugins' })).getAllByRole('tab')

    expect(tabs.map(tab => tab.textContent)).toEqual(['Notepad', 'Timer'])
    expect(tabs[1].getAttribute('aria-selected')).toBe('true')

    fireEvent.click(tabs[0])

    expect(pluginsOpen().shown).toBe('notepad')
    // Both boxes stay open; only the one shown is seen.
    expect(webviews()).toHaveLength(2)
  })

  it("never takes its name from the page: the page's title changes nothing", async () => {
    await listed([NOTEPAD, TIMER])
    act(() => {
      openPlugin('notepad')
      openPlugin('timer')
    })
    render(<PluginTabs workspace={3} />)

    for (const view of webviews()) {
      view.dispatchEvent(Object.assign(new Event('page-title-updated'), { title: '<b>Joyfillia</b> Approvals' }))
    }

    expect(screen.getAllByRole('tab').map(tab => tab.textContent)).toEqual(['Notepad', 'Timer'])
    expect(document.body.textContent).not.toContain('Approvals')
    expect(document.querySelector('b')).toBeNull()
  })

  it('draws a name with markup in it as text', async () => {
    await listed([NOTEPAD, plugin({ id: 'board', name: '<img src=x onerror=alert(1)>Board' })])
    act(() => {
      openPlugin('notepad')
      openPlugin('board')
    })
    render(<PluginTabs workspace={3} />)

    expect(screen.getByRole('tab', { name: '<img src=x onerror=alert(1)>Board' })).toBeTruthy()
    expect(document.querySelector('img')).toBeNull()
  })

  it('Stop removes the box', async () => {
    await listed([NOTEPAD, TIMER])
    act(() => {
      openPlugin('notepad')
      openPlugin('timer')
    })
    render(<PluginTabs workspace={3} />)

    expect(webviews()).toHaveLength(2)

    const { stopPlugin } = await import('./api')

    act(() => stopPlugin('timer'))

    expect(webviews().map(view => view.getAttribute('partition'))).toEqual(['joyfillia-plugin-notepad-3'])
  })

  it('opens no box while plugins are paused, and says why', async () => {
    await listed([NOTEPAD], true)
    act(() => openPlugin('notepad'))
    render(<PluginTabs workspace={3} />)

    expect(webviews()).toHaveLength(0)
    expect(screen.getByText('Plugins are paused: Joyfillia is running without its safety sandbox on this computer.')).toBeTruthy()
  })

  it('opens no box before the shelf has said plugins are not paused', async () => {
    brain.call.mockResolvedValueOnce({ plugins: [wire(NOTEPAD)] })
    await act(async () => {
      await pluginsApi.list()
    })
    act(() => openPlugin('notepad'))
    render(<PluginTabs workspace={3} />)

    expect(webviews()).toHaveLength(0)
  })

  it('opens no box for a Session outside a Workspace', async () => {
    await listed([NOTEPAD])
    act(() => openPlugin('notepad'))
    render(<PluginTabs />)

    expect(webviews()).toHaveLength(0)
    expect(screen.getByText('A plugin opens in a Session of a Workspace, which keeps its data.')).toBeTruthy()
  })

  it('says how to open one when none is open', async () => {
    await listed([NOTEPAD])
    render(<PluginTabs workspace={3} />)

    expect(screen.getByText('No plugin is open. Pick one from Plugins in the bar.')).toBeTruthy()
  })
})

describe('Pay the maker beside the tabs (phase 8a)', () => {
  it('shows a paid plugin\'s ask made while its tab is in sight, and answers another\'s "not now"', async () => {
    const PAID = plugin({ id: 'lemon-press', name: 'Lemon press', kind: 'paid', maker: 'lemons.example.com/ada', cameFrom: 'link' })
    await listed([NOTEPAD, PAID])
    act(() => {
      openPlugin('notepad')
      openPlugin('lemon-press')
    })
    vi.useFakeTimers()
    const answered: string[] = []
    let standing: unknown[] = []
    const ask = (n: number, id: string) => ({ ask: n, plugin: id, workspace: 3, name: id, maker: 'lemons.example.com/ada', came_from: 'link', host: 'pay.example.com' })
    brain.call.mockImplementation(async (path: string) => {
      if (path === '/plugins/checkouts') {
        return { checkouts: standing }
      }

      answered.push(path)

      return {}
    })
    render(<PluginTabs workspace={3} />)
    await act(async () => {
      await vi.advanceTimersByTimeAsync(0)
    })
    // Asked after the Owner looked: the one in sight becomes the dialog, the other is answered unseen.
    standing = [ask(1, 'notepad'), ask(2, 'lemon-press')]
    await act(async () => {
      await vi.advanceTimersByTimeAsync(OUT_OF_SIGHT.lookEveryMs)
    })

    expect(screen.getByRole('dialog').textContent).toContain('Plugin: lemon-press')
    expect(screen.getByRole('dialog').textContent).toContain('Made by: lemons.example.com/ada')
    expect(answered).toEqual(['/plugins/checkouts/1'])
  })
})

describe('the Plugins button and its menu', () => {
  const tools = (shown: 'plugin' | 'preview' | null = null) => ({ shown, onShow: vi.fn() })

  it('lists the installed plugins, and opening one shows the panel', async () => {
    await listed([NOTEPAD, TIMER])

    const given = tools()

    render(<PluginsTool onShow={given.onShow} shown={given.shown} />)
    fireEvent.click(screen.getByRole('button', { name: 'Plugins' }))

    const menu = screen.getByRole('menu', { name: 'Plugins' })

    expect(within(menu).getAllByRole('menuitem').map(item => item.textContent)).toEqual(['Notepad', 'Timer', 'All plugins…', 'New plugin…'])

    fireEvent.click(within(menu).getByRole('menuitem', { name: 'Timer' }))

    expect(pluginsOpen().tabs).toEqual(['timer'])
    expect(given.onShow).toHaveBeenCalledWith('plugin')
    expect(screen.queryByRole('menu')).toBeNull()
  })

  it('does not fold the panel away when it already shows plugins', async () => {
    await listed([NOTEPAD])

    const given = tools('plugin')

    render(<PluginsTool onShow={given.onShow} shown={given.shown} />)
    fireEvent.click(screen.getByRole('button', { name: 'Plugins' }))
    fireEvent.click(screen.getByRole('menuitem', { name: 'Notepad' }))

    expect(given.onShow).not.toHaveBeenCalled()
    expect(pluginsOpen().shown).toBe('notepad')
  })

  it('shows the panel for a plugin opened from the Plugins page, once the bar has tools', async () => {
    await listed([NOTEPAD])
    act(() => openPlugin('notepad'))

    const given = tools('preview')

    render(<PluginsTool onShow={given.onShow} shown={given.shown} />)

    expect(given.onShow).toHaveBeenCalledTimes(1)
    expect(given.onShow).toHaveBeenCalledWith('plugin')
  })

  it('goes to the Plugins page from All plugins…', async () => {
    await listed([NOTEPAD])
    render(<PluginsTool onShow={vi.fn()} shown={null} />)
    fireEvent.click(screen.getByRole('button', { name: 'Plugins' }))
    fireEvent.click(screen.getByRole('menuitem', { name: 'All plugins…' }))

    expect(hermes.goTo).toHaveBeenCalledWith('/plugins')
  })

  it('says plugins are paused and opens none while the app runs without its sandbox', async () => {
    await listed([NOTEPAD], true)

    const given = tools()

    render(<PluginsTool onShow={given.onShow} shown={given.shown} />)
    fireEvent.click(screen.getByRole('button', { name: 'Plugins' }))

    expect(screen.getByText('Plugins are paused: Joyfillia is running without its safety sandbox on this computer.')).toBeTruthy()
    expect((screen.getByRole('menuitem', { name: 'Notepad' }) as HTMLButtonElement).disabled).toBe(true)
  })

  it('carries a dot while a box runs out of sight, and lists it with Stop', async () => {
    await listed([NOTEPAD])
    render(<PluginsTool onShow={vi.fn()} shown={null} />)

    expect(document.querySelector('[data-joy-plugins-dot]')).toBeNull()

    act(() => lookAtWaiting([{ plugin: 'notepad', workspace: 3, draft: false }], 0))

    const button = screen.getByRole('button', { name: 'Plugins: one is answering an Agent' })

    expect(document.querySelector('[data-joy-plugins-dot]')).toBeTruthy()

    fireEvent.click(button)

    expect(screen.getByText('Notepad is answering an Agent')).toBeTruthy()

    fireEvent.click(screen.getByRole('button', { name: 'Stop Notepad' }))

    expect(pluginsOpen().outOfSight).toEqual([])
    expect(document.querySelector('[data-joy-plugins-dot]')).toBeNull()
  })
})

describe('boxes out of sight', () => {
  const waiting = (rows: { plugin: string; workspace: number; draft: boolean }[]) => {
    brain.call.mockImplementation(async (path: string) => (path === '/plugins/waiting' ? { waiting: rows } : { plugins: [wire(NOTEPAD)], paused: false }))
  }

  it('looks at the waiting list every 2 seconds and opens a box out of sight, off screen and hidden from reading', async () => {
    vi.useFakeTimers()
    waiting([{ plugin: 'notepad', workspace: 3, draft: false }])
    render(<PluginsTool />)

    await act(async () => {
      await vi.advanceTimersByTimeAsync(OUT_OF_SIGHT.lookEveryMs)
    })
    await act(async () => {
      await vi.advanceTimersByTimeAsync(OUT_OF_SIGHT.lookEveryMs)
    })

    expect(brain.call).toHaveBeenCalledWith('/plugins/waiting')
    expect(webviews().map(view => view.getAttribute('partition'))).toEqual(['joyfillia-plugin-notepad-3'])

    const place = document.querySelector('[data-joy-plugins-out-of-sight]') as HTMLElement

    expect(place.getAttribute('aria-hidden')).toBe('true')
    expect(place.hasAttribute('inert')).toBe(true)
  })

  it("tells the add-on at the Owner's Stop, and again when a call comes for the plugin his Stop holds (brief 166)", async () => {
    vi.useFakeTimers()
    waiting([{ plugin: 'notepad', workspace: 3, draft: false }])
    render(<PluginsTool />)

    await act(async () => {
      await vi.advanceTimersByTimeAsync(2 * OUT_OF_SIGHT.lookEveryMs)
    })
    expect(webviews()).toHaveLength(1)

    act(() => stopOutOfSight('notepad', 3))

    const told = { method: 'POST', body: { stopped: [{ plugin: 'notepad', workspace: 3, draft: false }] } }

    expect(brain.call).toHaveBeenCalledWith('/plugins/stopped', told)
    brain.call.mockClear()

    await act(async () => {
      await vi.advanceTimersByTimeAsync(OUT_OF_SIGHT.lookEveryMs)
    })

    expect(webviews()).toHaveLength(0)
    expect(brain.call).toHaveBeenCalledWith('/plugins/stopped', told)
  })

  it('says nothing for a box closed at the 10-minute limit: that is not the Owner stopping it', async () => {
    vi.useFakeTimers()
    waiting([{ plugin: 'notepad', workspace: 3, draft: false }])
    render(<PluginsTool />)

    await act(async () => {
      await vi.advanceTimersByTimeAsync(OUT_OF_SIGHT.longestMs + 3 * OUT_OF_SIGHT.lookEveryMs)
    })

    expect(webviews()).toHaveLength(0)
    expect(brain.call.mock.calls.filter(([path]) => path === '/plugins/stopped')).toEqual([])
  })

  it('closes a box out of sight 10 minutes after it opened, even while it is kept busy', async () => {
    vi.useFakeTimers()
    waiting([{ plugin: 'notepad', workspace: 3, draft: false }])
    render(<PluginsTool />)

    await act(async () => {
      await vi.advanceTimersByTimeAsync(2 * OUT_OF_SIGHT.lookEveryMs)
    })

    expect(webviews()).toHaveLength(1)

    const openedAt = pluginsOpen().outOfSight[0].openedAt

    await act(async () => {
      await vi.advanceTimersByTimeAsync(OUT_OF_SIGHT.longestMs - (Date.now() - openedAt) - 1)
    })

    expect(webviews()).toHaveLength(1)

    await act(async () => {
      await vi.advanceTimersByTimeAsync(OUT_OF_SIGHT.lookEveryMs)
    })

    expect(pluginsOpen().outOfSight.every(box => box.openedAt !== openedAt)).toBe(true)
  })

  it('opens nothing while plugins are paused', async () => {
    vi.useFakeTimers()
    brain.call.mockImplementation(async (path: string) =>
      path === '/plugins/waiting' ? { waiting: [{ plugin: 'notepad', workspace: 3, draft: false }] } : { plugins: [wire(NOTEPAD)], paused: true }
    )
    render(<PluginsTool />)

    await act(async () => {
      await vi.advanceTimersByTimeAsync(5 * OUT_OF_SIGHT.lookEveryMs)
    })

    expect(webviews()).toHaveLength(0)
  })

  it('closes a box by its age on every tick, while the request for the waiting list hangs', async () => {
    vi.useFakeTimers()
    waiting([{ plugin: 'notepad', workspace: 3, draft: false }])
    render(<PluginsTool />)

    await act(async () => {
      await vi.advanceTimersByTimeAsync(2 * OUT_OF_SIGHT.lookEveryMs)
    })

    expect(webviews()).toHaveLength(1)

    brain.call.mockImplementation(() => new Promise(() => undefined))

    await act(async () => {
      await vi.advanceTimersByTimeAsync(OUT_OF_SIGHT.idleMs + OUT_OF_SIGHT.lookEveryMs)
    })

    expect(webviews()).toHaveLength(0)
  })

  it('mutes a box out of sight', async () => {
    vi.useFakeTimers()
    waiting([{ plugin: 'notepad', workspace: 3, draft: false }])
    render(<PluginsTool />)

    await act(async () => {
      await vi.advanceTimersByTimeAsync(2 * OUT_OF_SIGHT.lookEveryMs)
    })

    const view = webviews()[0] as HTMLElement & { setAudioMuted?: (muted: boolean) => void }
    const muted = vi.fn()

    view.setAudioMuted = muted
    view.dispatchEvent(new Event('did-attach'))

    expect(muted).toHaveBeenCalledWith(true)
  })

  it('stops looking when it is gone', async () => {
    vi.useFakeTimers()
    waiting([])

    const view = render(<PluginsTool />)

    await act(async () => {
      await vi.advanceTimersByTimeAsync(OUT_OF_SIGHT.lookEveryMs)
    })
    view.unmount()
    brain.call.mockClear()
    await vi.advanceTimersByTimeAsync(5 * OUT_OF_SIGHT.lookEveryMs)

    expect(brain.call).not.toHaveBeenCalled()
  })
})
