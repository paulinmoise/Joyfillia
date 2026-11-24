// Stage 6, phase 10 (brief 148): the preview's "One page" and "Board" in the panel's header.
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { Workspace } from '../brain/api'

const hermes = vi.hoisted(() => ({
  sendPicture: vi.fn(),
  wantTerminal: vi.fn(),
  useToolTabs: vi.fn((): { id: string; label: string; url: string; web: boolean }[] => []),
  useAgentWork: vi.fn(() => ({ changed: [], commands: [] }))
}))

vi.mock('@hermes/plugin-sdk', () => ({
  PreviewTab: ({ tabId }: { tabId: string }) => <div data-testid="page">{tabId}</div>,
  TerminalPanel: () => null
}))
vi.mock('../hermes', () => hermes)
vi.mock('./FilesPanel', () => ({ FilesPanel: () => null }))

import type { PreviewSize } from './Bar'
import { ToolPanel } from './ToolPanel'

const CAKES: Workspace = { id: 4, name: 'Kigali Cakes', memberIds: ['frank'], readerIds: [], memoryCount: 0, folder: 'D:\\cakes', tint: null }
const FRANK = { name: 'Frank', working: false, dot: 'bg-agent-frank' }
const page = (id: string, label: string) => ({ id, label, url: `file:///${id}`, web: true })
const handlers = { onClose: vi.fn(), onFill: vi.fn(), onSize: vi.fn(), onTool: vi.fn() }

const panel = (size: PreviewSize = 'desktop') => <ToolPanel agent={FRANK} filled size={size} tool="preview" workspace={CAKES} {...handlers} />

beforeEach(() => {
  hermes.useToolTabs.mockReturnValue([page('home', 'Home'), page('cakes', 'Cakes'), page('delivery', 'Delivery')])
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

const views = () => screen.getByRole('radiogroup', { name: 'How to show the pages' })
const frames = () => screen.queryAllByRole('group')

describe('the preview board in the tool panel', () => {
  it('shows one page until Board is chosen, then every page in a frame', () => {
    render(panel())

    expect(within(views()).getByRole('radio', { name: 'One page' }).getAttribute('aria-checked')).toBe('true')
    expect(screen.getAllByTestId('page').map(found => found.textContent)).toEqual(['delivery'])
    expect(frames()).toHaveLength(0)

    fireEvent.click(within(views()).getByRole('radio', { name: 'Board' }))

    expect(within(views()).getByRole('radio', { name: 'Board' }).getAttribute('aria-checked')).toBe('true')
    expect(frames()).toHaveLength(3)
    // The pages' own tabs are not shown over the board: its frames are the pages.
    expect(screen.queryByRole('tablist')).toBeNull()
  })

  it('changes all three frames with the size choice', () => {
    const view = render(panel('desktop'))

    fireEvent.click(within(views()).getByRole('radio', { name: 'Board' }))
    fireEvent.click(screen.getByRole('radio', { name: 'Phone' }))
    expect(handlers.onSize).toHaveBeenCalledWith('phone')

    view.rerender(panel('phone'))
    expect(frames().map(frame => frame.getAttribute('data-width'))).toEqual(['390', '390', '390'])
  })

  it('goes back to one page, the one whose title was pressed', () => {
    render(panel())

    fireEvent.click(within(views()).getByRole('radio', { name: 'Board' }))
    fireEvent.click(screen.getByRole('button', { name: 'Show Cakes as one page' }))

    expect(within(views()).getByRole('radio', { name: 'One page' }).getAttribute('aria-checked')).toBe('true')
    expect(frames()).toHaveLength(0)
    expect(screen.getAllByTestId('page').map(found => found.textContent)).toEqual(['cakes'])
    expect(screen.getByRole('tab', { name: 'Cakes' }).getAttribute('aria-selected')).toBe('true')
  })

  it('offers a picture only of one page, never of the board', () => {
    render(panel())

    expect(screen.getByRole('button', { name: 'Send a picture' })).toBeTruthy()
    fireEvent.click(within(views()).getByRole('radio', { name: 'Board' }))
    expect(screen.queryByRole('button', { name: 'Send a picture' })).toBeNull()
  })
})
