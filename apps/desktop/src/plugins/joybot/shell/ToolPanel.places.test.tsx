import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { useContext } from 'react'
import { createPortal } from 'react-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'

import type { Workspace } from '../brain/api'

vi.mock('@hermes/plugin-sdk', () => ({ PreviewTab: () => null, TerminalPanel: () => null, useQuery: () => ({}) }))
vi.mock('../hermes', () => ({
  sendPicture: vi.fn(),
  wantTerminal: vi.fn(),
  useToolTabs: () => [],
  useAgentWork: () => ({ changed: [], commands: [] })
}))

// The Files tool, standing in for Save and share: it draws into the places the panel gives it.
vi.mock('./FilesPanel', async () => {
  const { PanelPlaces } = await import('./SaveAndShare')

  return {
    FilesPanel: ({ onView }: { onView?: (saves: boolean) => void }) => {
      const places = useContext(PanelPlaces)

      return (
        <div data-testid="files">
          <button onClick={() => onView?.(true)} type="button">
            files: see what changed
          </button>
          <button onClick={() => onView?.(false)} type="button">
            files: back to the files
          </button>
          {places.foot && createPortal(<span>2 saves are only on this computer.</span>, places.foot)}
          {places.heading && createPortal(<button type="button">Get the latest</button>, places.heading)}
        </div>
      )
    }
  }
})

import { ToolPanel } from './ToolPanel'

const CAKES: Workspace = { id: 4, name: 'Kigali Cakes', memberIds: ['frank'], readerIds: [], memoryCount: 0, folder: 'D:\\cakes', tint: null }
const FRANK = { name: 'Frank', working: false, dot: 'bg-agent-frank' }
const handlers = { onClose: vi.fn(), onFill: vi.fn(), onSize: vi.fn(), onTool: vi.fn() }

const show = () => render(<ToolPanel agent={FRANK} filled={false} size="desktop" tool="files" workspace={CAKES} {...handlers} />)

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('the places the panel gives Save and share', () => {
  it('puts the foot below the white card, in place of the panel’s own foot, and a button in the heading', () => {
    const { container } = show()
    const card = container.querySelector('[data-joy-tool-card]')
    const header = container.querySelector('header')

    expect(card).toBeTruthy()
    expect(screen.getByRole('status')).toBeTruthy()

    fireEvent.click(screen.getByRole('button', { name: 'files: see what changed' }))

    const foot = screen.getByText('2 saves are only on this computer.')

    expect(within(card as HTMLElement).queryByText('2 saves are only on this computer.')).toBeNull()
    expect(foot.closest('footer')).toBeTruthy()
    expect(card?.compareDocumentPosition(foot) ?? 0).toBe(Node.DOCUMENT_POSITION_FOLLOWING)
    expect(screen.queryByRole('status')).toBeNull()
    expect(within(header as HTMLElement).getByRole('button', { name: 'Get the latest' })).toBeTruthy()

    fireEvent.click(screen.getByRole('button', { name: 'files: back to the files' }))
    expect(screen.queryByText('2 saves are only on this computer.')).toBeNull()
    expect(screen.getByRole('status')).toBeTruthy()
  })

  it('gives no place for a foot to the files themselves', () => {
    show()

    expect(screen.queryByText('2 saves are only on this computer.')).toBeNull()
  })
})
