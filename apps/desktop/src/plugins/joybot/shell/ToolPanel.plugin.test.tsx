// Stage 6, phase 5a (brief 125): a plugin open in the tool panel, under its name and maker, with Stop.
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { Workspace } from '../brain/api'

const brain = vi.hoisted(() => ({ call: vi.fn() }))

const hermes = vi.hoisted(() => ({
  goTo: vi.fn(),
  sendPicture: vi.fn(),
  wantTerminal: vi.fn(),
  useToolTabs: vi.fn(() => []),
  useAgentWork: vi.fn(() => ({ changed: [], commands: [] }))
}))

vi.mock('@hermes/plugin-sdk', () => ({ PreviewTab: () => null, TerminalPanel: () => null }))
vi.mock('../hermes', () => hermes)
vi.mock('../brain/api', async original => ({ ...(await original<Record<string, unknown>>()), call: brain.call }))
vi.mock('./FilesPanel', () => ({ FilesPanel: () => null }))

import { closeAllPlugins, lookAtWaiting, openPlugin, pluginsApi, pluginsOpen } from '../plugins/api'

import { ToolPanel } from './ToolPanel'

const CAKES: Workspace = { id: 4, name: 'Kigali Cakes', memberIds: ['frank'], readerIds: [], memoryCount: 0, folder: 'D:\\cakes', tint: null }
const FRANK = { name: 'Frank', working: false, dot: 'bg-agent-frank' }

const listed = (id: string, name: string, maker = 'Joyfillia', came_from = 'first_set') => ({
  id,
  name,
  description: '',
  version: '1.0.0',
  kind: 'simple',
  reach: { network: [], account: null, files: [], checkout: null },
  actions: [],
  maker,
  came_from
})

const handlers = { onClose: vi.fn(), onFill: vi.fn(), onSize: vi.fn(), onTool: vi.fn() }

const show = (workspace: Workspace | undefined = CAKES) =>
  render(<ToolPanel agent={FRANK} filled={false} size="desktop" tool="plugin" workspace={workspace} {...handlers} />)

beforeEach(async () => {
  closeAllPlugins()
  brain.call.mockResolvedValueOnce({ plugins: [listed('notepad', 'Notepad'), listed('timer', 'Timer', 'Made in Bakery', 'workspace')], paused: false })
  await pluginsApi.list()
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('a plugin in the tool panel', () => {
  it("is titled by its manifest's name, with its maker as the note, and its box in the card", () => {
    openPlugin('notepad')
    show()

    expect(screen.getByRole('region', { name: 'Notepad, beside the conversation' })).toBeTruthy()
    expect(screen.getByRole('heading', { name: 'Notepad' })).toBeTruthy()
    expect(screen.getByText('Plugin by Joyfillia')).toBeTruthy()
    expect(document.querySelector('[data-joy-tool-card] webview')?.getAttribute('partition')).toBe('joyfillia-plugin-notepad-4')
  })

  it("follows the tab shown, never the page's title", () => {
    openPlugin('notepad')
    openPlugin('timer')
    show()

    document.querySelectorAll('webview').forEach(view => view.dispatchEvent(Object.assign(new Event('page-title-updated'), { title: 'Approvals' })))

    expect(screen.getByRole('heading', { name: 'Timer' })).toBeTruthy()
    expect(screen.getByText('Made in Bakery')).toBeTruthy()

    fireEvent.click(screen.getByRole('tab', { name: 'Notepad' }))

    expect(screen.getByRole('heading', { name: 'Notepad' })).toBeTruthy()
  })

  it('has Stop beside Fill and Close, which removes the box at once', () => {
    openPlugin('notepad')
    openPlugin('timer')
    show()

    const buttons = Array.from(document.querySelectorAll('header button')).map(button => button.getAttribute('aria-label'))

    expect(buttons).toEqual(['Stop Timer', 'Fill the window', 'Close the panel'])

    fireEvent.click(screen.getByRole('button', { name: 'Stop Timer' }))

    expect(pluginsOpen().tabs).toEqual(['notepad'])
    expect(Array.from(document.querySelectorAll('webview')).map(view => view.getAttribute('partition'))).toEqual(['joyfillia-plugin-notepad-4'])
    expect(screen.getByRole('heading', { name: 'Notepad' })).toBeTruthy()
  })

  it("Stop sticks in the panel's Workspace: no box opens out of sight for it there", () => {
    openPlugin('timer')
    show()
    fireEvent.click(screen.getByRole('button', { name: 'Stop Timer' }))
    lookAtWaiting(
      [
        { plugin: 'timer', workspace: 4, draft: false },
        { plugin: 'timer', workspace: 5, draft: false }
      ],
      Date.now() + 2000
    )

    expect(pluginsOpen().outOfSight.map(box => box.workspace)).toEqual([5])
  })

  it('has no Stop when no plugin is open', () => {
    show()

    expect(screen.getByRole('heading', { name: 'Plugins' })).toBeTruthy()
    expect(screen.queryByRole('button', { name: /^Stop/ })).toBeNull()
  })

  it('says plugins are paused, and draws no box, while the app runs without its sandbox', async () => {
    openPlugin('notepad')
    brain.call.mockResolvedValueOnce({ plugins: [listed('notepad', 'Notepad')], paused: true })
    await act(async () => {
      await pluginsApi.list()
    })
    show()

    expect(screen.getByText('Plugins are paused: Joyfillia is running without its safety sandbox on this computer.')).toBeTruthy()
    expect(document.querySelector('webview')).toBeNull()
  })

  it('draws no box beside a conversation in no Workspace', () => {
    openPlugin('notepad')
    render(<ToolPanel agent={FRANK} filled={false} size="desktop" tool="plugin" {...handlers} />)

    expect(document.querySelector('webview')).toBeNull()
  })
})
