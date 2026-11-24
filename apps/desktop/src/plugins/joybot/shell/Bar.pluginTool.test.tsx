// Stage 6, phase 5a (brief 125): the Plugins button, a fourth tool after Terminal, and the boxes out of sight it carries.
import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const brain = vi.hoisted(() => ({ call: vi.fn() }))
const shelf = vi.hoisted(() => ({ usePlugins: vi.fn() }))

vi.mock('../hermes', () => ({ goTo: vi.fn() }))
vi.mock('../face', () => ({ AgentFace: ({ id }: { id: string }) => <span data-testid="face">{id}</span> }))
vi.mock('../brain/api', async original => ({ ...(await original<Record<string, unknown>>()), call: brain.call }))
vi.mock('../plugins/usePlugins', () => shelf)

import { closeAllPlugins, lookAtWaiting, pluginsApi } from '../plugins/api'

import { Bar } from './Bar'

const tools = (over = {}) => ({ shown: null, previews: 0, files: true, onShow: vi.fn(), ...over })

beforeEach(async () => {
  closeAllPlugins()
  brain.call.mockResolvedValueOnce({
    plugins: [{ id: 'notepad', name: 'Notepad', description: '', version: '1.0.0', kind: 'simple', reach: { network: [], account: null, files: [], checkout: null }, actions: [], maker: 'Joyfillia', came_from: 'first_set' }],
    paused: false
  })
  await pluginsApi.list()
  shelf.usePlugins.mockReturnValue({ shelf: { plugins: [], unreadable: 0 }, unreachable: false, refresh: vi.fn() })
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('the Plugins button in the bar', () => {
  it('comes after Terminal, and opens its menu', () => {
    render(<Bar conversationId="c-1" path="/c-1" tools={tools({ previews: 1 })} waiting={0} />)

    const group = screen.getByRole('group', { name: 'Tools' })

    const names = within(group)
      .getAllByRole('button')
      .map(button => button.getAttribute('aria-label'))

    expect(names).toEqual(['Preview', 'Files', 'Terminal'])

    // Right after the Tools, and always in the same place, so a box out of sight is never drawn again.
    const plugins = screen.getByRole('button', { name: 'Plugins' })

    expect(group.nextElementSibling).toBe(plugins)

    fireEvent.click(plugins)

    expect(screen.getByRole('menu', { name: 'Plugins' })).toBeTruthy()
  })

  it('is pressed, with its name, while the panel shows a plugin', () => {
    render(<Bar conversationId="c-1" path="/c-1" tools={tools({ shown: 'plugin' })} waiting={0} />)

    const button = screen.getByRole('button', { name: 'Plugins' })

    expect(button.getAttribute('aria-pressed')).toBe('true')
    expect(button.textContent).toBe('Plugins')
  })

  it('carries a dot while a box runs out of sight beside a conversation', () => {
    render(<Bar conversationId="c-1" path="/c-1" tools={tools()} waiting={0} />)

    act(() => lookAtWaiting([{ plugin: 'notepad', workspace: 3, draft: false }], 0))

    expect(screen.getByRole('button', { name: 'Plugins: one is answering an Agent' })).toBeTruthy()
    expect(document.querySelector('[data-joy-plugins-dot]')).toBeTruthy()
    expect(document.querySelector('[data-joy-plugins-out-of-sight] webview')?.getAttribute('partition')).toBe('joyfillia-plugin-notepad-3')
  })

  it('is not in the bar of a page that is no conversation while nothing runs out of sight', () => {
    render(<Bar conversationId={null} path="/home" waiting={0} />)

    expect(screen.queryByRole('button', { name: /^Plugins/ })).toBeNull()
  })

  it.each(['/home', '/approvals', '/plugins', '/brain'])('on %s, which is no conversation, shows the dot of a box out of sight and reaches its Stop', path => {
    render(<Bar conversationId={null} path={path} waiting={0} />)

    act(() => lookAtWaiting([{ plugin: 'notepad', workspace: 3, draft: false }], 0))

    expect(document.querySelector('[data-joy-plugins-out-of-sight] webview')).toBeTruthy()
    expect(document.querySelector('[data-joy-plugins-dot]')).toBeTruthy()

    fireEvent.click(screen.getByRole('button', { name: 'Plugins: one is answering an Agent' }))
    fireEvent.click(screen.getByRole('button', { name: 'Stop Notepad' }))

    expect(document.querySelector('[data-joy-plugins-out-of-sight] webview')).toBeNull()
    expect(document.querySelector('[data-joy-plugins-dot]')).toBeNull()
  })

  it('keeps a box out of sight running, without opening it again, when the page changes', () => {
    const view = render(<Bar conversationId="c-1" path="/c-1" tools={tools()} waiting={0} />)

    act(() => lookAtWaiting([{ plugin: 'notepad', workspace: 3, draft: false }], 0))

    const box = document.querySelector('[data-joy-plugins-out-of-sight] webview')

    view.rerender(<Bar conversationId={null} path="/home" waiting={0} />)

    expect(document.querySelector('[data-joy-plugins-out-of-sight] webview')).toBe(box)
  })
})
