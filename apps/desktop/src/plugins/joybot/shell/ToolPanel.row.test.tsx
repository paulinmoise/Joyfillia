// Brief 397: where the preview's buttons stand, as JF-01, JF-09 and JF-24 draw them. In one row that could not fold,
// the last of them ran off the panel. jsdom has no widths: that each can be reached is looked at on the real app.
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { Workspace } from '../brain/api'

const hermes = vi.hoisted(() => ({
  sendPicture: vi.fn(),
  wantTerminal: vi.fn(),
  useToolTabs: vi.fn((): { id: string; label: string; url: string; web: boolean }[] => []),
  useAgentWork: vi.fn(() => ({ changed: [], commands: [] }))
}))

const comments = vi.hoisted(() => ({ toggle: vi.fn() }))

vi.mock('@hermes/plugin-sdk', () => ({
  PreviewTab: ({ tabId }: { tabId: string }) => <div data-testid="page">{tabId}</div>,
  TerminalPanel: () => null
}))
vi.mock('../hermes', () => hermes)
vi.mock('./FilesPanel', () => ({ FilesPanel: () => null }))
vi.mock('./Comments', () => ({
  IconComment: () => null,
  useEngineComments: () => ({ ready: true, on: false, count: 0, handed: null, toggle: comments.toggle, send: vi.fn(), clear: vi.fn() })
}))

import { type Tool, ToolPanel } from './ToolPanel'

const CAKES: Workspace = { id: 4, name: 'Kigali Cakes', memberIds: ['frank'], readerIds: [], memoryCount: 0, folder: 'D:\\cakes', tint: null }
const FRANK = { name: 'Frank', working: false, dot: 'bg-agent-frank' }
const handlers = { onClose: vi.fn(), onFill: vi.fn(), onSize: vi.fn(), onTool: vi.fn() }

function show(tool: Tool = 'preview') {
  const { container } = render(<ToolPanel agent={FRANK} filled={false} size="desktop" tool={tool} workspace={CAKES} {...handlers} />)
  const part = (selector: string) => within(container.querySelector(selector) as HTMLElement)

  return { card: part('[data-joy-tool-card]'), foot: part('footer'), heading: part('header') }
}

beforeEach(() => {
  hermes.useToolTabs.mockReturnValue([{ id: 'home', label: 'Home', url: 'file:///home', web: true }])
  hermes.sendPicture.mockResolvedValue(true)
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('where the buttons of the preview stand', () => {
  it('keeps only Share, full size and close in the heading', () => {
    const { heading } = show()

    expect(heading.getAllByRole('button').map(button => button.getAttribute('aria-label') ?? button.textContent)).toEqual([
      'Share',
      'Fill the window',
      'Close the panel'
    ])
    expect(heading.queryAllByRole('radiogroup')).toHaveLength(0)
  })

  it('puts the sizes, then One page and Board, in the card over the page', () => {
    const { card } = show()
    const choices = card.getAllByRole('radiogroup')

    expect(choices.map(choice => within(choice).getAllByRole('radio').map(option => option.textContent))).toEqual([
      ['Desktop', 'Tablet', 'Phone'],
      ['One page', 'Board']
    ])
    expect(choices[1].compareDocumentPosition(card.getByTestId('page'))).toBe(Node.DOCUMENT_POSITION_FOLLOWING)
  })

  it('puts Send a picture and Comment in the foot, beside what the Agent does, and both work there', () => {
    const { foot } = show()

    expect(foot.getByRole('status').textContent).toBe('Frank is ready.')
    fireEvent.click(foot.getByRole('button', { name: 'Send a picture' }))
    expect(hermes.sendPicture).toHaveBeenCalledTimes(1)
    fireEvent.click(foot.getByRole('button', { name: 'Comment' }))
    expect(comments.toggle).toHaveBeenCalledTimes(1)
  })

  it('takes both out of the foot while every page is shown side by side', () => {
    const { foot } = show()

    fireEvent.click(screen.getByRole('radio', { name: 'Board' }))

    expect(foot.queryAllByRole('button')).toHaveLength(0)
    expect(screen.getAllByRole('radiogroup')).toHaveLength(2)
  })

  it.each(['files', 'terminal'] as const)('shows none of them beside another tool: %s', tool => {
    show(tool)

    expect(screen.queryAllByRole('radiogroup')).toHaveLength(0)
    expect(screen.queryByRole('button', { name: 'Send a picture' })).toBeNull()
    expect(screen.queryByRole('button', { name: 'Comment' })).toBeNull()
  })
})
