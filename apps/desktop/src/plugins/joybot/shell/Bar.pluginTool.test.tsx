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
  brain.call.mockResolvedValueOnce({ plugins: [], paused: false })
  await pluginsApi.list()
  shelf.usePlugins.mockReturnValue({ shelf: { plugins: [], unreadable: 0 }, unreachable: false, refresh: vi.fn() })
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('the Plugins button in the bar', () => {
  it('is the fourth tool, after Terminal, and opens its menu', () => {
    render(<Bar conversationId="c-1" path="/c-1" tools={tools({ previews: 1 })} waiting={0} />)

    const group = screen.getByRole('group', { name: 'Tools' })

    const names = within(group)
      .getAllByRole('button')
      .map(button => button.getAttribute('aria-label'))

    expect(names).toEqual(['Preview', 'Files', 'Terminal', 'Plugins'])

    fireEvent.click(within(group).getByRole('button', { name: 'Plugins' }))

    expect(screen.getByRole('menu', { name: 'Plugins' })).toBeTruthy()
  })

  it('is pressed, with its name, while the panel shows a plugin', () => {
    render(<Bar conversationId="c-1" path="/c-1" tools={tools({ shown: 'plugin' })} waiting={0} />)

    const button = screen.getByRole('button', { name: 'Plugins' })

    expect(button.getAttribute('aria-pressed')).toBe('true')
    expect(button.textContent).toBe('Plugins')
  })

  it('carries a dot while a box runs out of sight, on any page', () => {
    render(<Bar conversationId="c-1" path="/c-1" tools={tools()} waiting={0} />)

    act(() => lookAtWaiting([{ plugin: 'notepad', workspace: 3, draft: false }], 0))

    expect(screen.getByRole('button', { name: 'Plugins: one is answering an Agent' })).toBeTruthy()
    expect(document.querySelector('[data-joy-plugins-dot]')).toBeTruthy()
    // The box itself is drawn by the bar whichever page is open, off screen.
    expect(document.querySelector('[data-joy-plugins-out-of-sight] webview')?.getAttribute('partition')).toBe('joyfillia-plugin-notepad-3')
  })

  it('keeps the box out of sight open on a page that is no conversation', () => {
    render(<Bar conversationId={null} path="/brain" waiting={0} />)

    act(() => lookAtWaiting([{ plugin: 'notepad', workspace: 3, draft: false }], 0))

    expect(document.querySelector('[data-joy-plugins-out-of-sight] webview')).toBeTruthy()
  })
})
