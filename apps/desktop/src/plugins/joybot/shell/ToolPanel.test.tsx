import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { Workspace } from '../brain/api'
import type { AgentCommand } from '../work'

const hermes = vi.hoisted(() => ({
  sendPicture: vi.fn(),
  wantTerminal: vi.fn(),
  useToolTabs: vi.fn((): { id: string; label: string; url: string; web: boolean }[] => []),
  useAgentWork: vi.fn((): { changed: string[]; commands: unknown[] } => ({ changed: [], commands: [] }))
}))

vi.mock('@hermes/plugin-sdk', () => ({
  PreviewTab: ({ tabId }: { tabId: string }) => <div data-testid="page">{tabId}</div>,
  TerminalPanel: () => <div data-testid="own-terminal" />
}))
vi.mock('../hermes', () => hermes)
vi.mock('./FilesPanel', () => ({
  FilesPanel: ({ changed, onPage, onView, workspace }: { changed: string[]; onPage: () => void; onView?: (saves: boolean) => void; workspace: Workspace }) => (
    <div data-testid="files">
      {`${workspace.name} ${changed.length}`}
      <button onClick={onPage} type="button">
        files: as a page
      </button>
      <button onClick={() => onView?.(true)} type="button">
        files: see what changed
      </button>
      <button onClick={() => onView?.(false)} type="button">
        files: back to the files
      </button>
    </div>
  )
}))

vi.mock('../share/ShareDialog', () => ({
  ShareDialog: ({ workspaceId, chosen, title, subtitle, onClose }: { workspaceId: number; chosen: null | string[]; title: string; subtitle: string; onClose: () => void }) => (
    <div role="dialog">
      {`share ${workspaceId} ${chosen === null ? 'the whole folder' : chosen.join(',')} "${title}" "${subtitle}"`}
      <button onClick={onClose} type="button">
        share: close
      </button>
    </div>
  )
}))

import { type Tool, ToolPanel } from './ToolPanel'

const CAKES: Workspace = { id: 4, name: 'Kigali Cakes', memberIds: ['frank'], readerIds: [], memoryCount: 0, folder: 'D:\\cakes', tint: null }
const FRANK = { name: 'Frank', working: false, dot: 'bg-agent-frank' }
const page = (id: string, label = id) => ({ id, label, url: `file:///${id}`, web: true })

const command = (over: Partial<AgentCommand> = {}): AgentCommand => ({ id: 'c1', command: 'npm install', output: 'added 3 packages', running: false, failed: false, refused: false, ...over })

const handlers = { onClose: vi.fn(), onFill: vi.fn(), onSize: vi.fn(), onTool: vi.fn() }

const show = (tool: Tool, over: Partial<Parameters<typeof ToolPanel>[0]> = {}) =>
  render(<ToolPanel agent={FRANK} filled={false} size="desktop" tool={tool} workspace={CAKES} {...handlers} {...over} />)

beforeEach(() => {
  hermes.useToolTabs.mockReturnValue([])
  hermes.useAgentWork.mockReturnValue({ changed: [], commands: [] })
  hermes.sendPicture.mockResolvedValue(true)
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('the tool panel', () => {
  it('is named by the tool it shows, with a few words on what that is', () => {
    show('preview')

    expect(screen.getByRole('region', { name: 'Preview, beside the conversation' })).toBeTruthy()
    expect(screen.getByRole('heading', { name: 'Preview' })).toBeTruthy()
    expect(screen.getByText('What Frank is building, live')).toBeTruthy()
  })

  it('says at its foot what the Agent is doing and how many files it changed', () => {
    hermes.useAgentWork.mockReturnValue({ changed: ['D:\\cakes\\a.txt', 'D:\\cakes\\b.txt'], commands: [] })
    const view = show('terminal', { agent: { ...FRANK, working: true } })

    expect(screen.getByRole('status').textContent).toBe('Frank is working.')
    expect(screen.getByText('2 files changed')).toBeTruthy()

    view.rerender(<ToolPanel agent={FRANK} filled={false} size="desktop" tool="terminal" workspace={CAKES} {...handlers} />)
    expect(screen.getByRole('status').textContent).toBe('Frank is ready.')
  })

  it('closes, and fills the window and comes back', () => {
    const view = show('files')

    fireEvent.click(screen.getByRole('button', { name: 'Close the panel' }))
    expect(handlers.onClose).toHaveBeenCalled()

    fireEvent.click(screen.getByRole('button', { name: 'Fill the window' }))
    expect(handlers.onFill).toHaveBeenLastCalledWith(true)

    view.rerender(<ToolPanel agent={FRANK} filled size="desktop" tool="files" workspace={CAKES} {...handlers} />)
    fireEvent.click(screen.getByRole('button', { name: 'Back beside the conversation' }))
    expect(handlers.onFill).toHaveBeenLastCalledWith(false)
  })
})

describe('the preview', () => {
  // Brief 140: ShareDialog was drawn only by its own test. D3 and JF-09 open it from "Share" on the preview's bar.
  it("opens Share to the web for the Workspace's whole folder from Share on its bar, and closes it", () => {
    hermes.useToolTabs.mockReturnValue([page('index')])
    show('preview')

    expect(screen.queryByRole('dialog')).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Share' }))
    expect(screen.getByRole('dialog').textContent).toContain('share 4 the whole folder "Kigali Cakes" "Kigali Cakes · the whole folder"')

    fireEvent.click(screen.getByRole('button', { name: 'share: close' }))
    expect(screen.queryByRole('dialog')).toBeNull()
  })

  it('offers no Share for a conversation in no Workspace, or a Workspace with no folder', () => {
    hermes.useToolTabs.mockReturnValue([page('index')])
    const view = show('preview', { workspace: undefined })
    expect(screen.queryByRole('button', { name: 'Share' })).toBeNull()

    view.rerender(<ToolPanel agent={FRANK} filled={false} size="desktop" tool="preview" workspace={{ ...CAKES, folder: null }} {...handlers} />)
    expect(screen.queryByRole('button', { name: 'Share' })).toBeNull()
  })

  it('says so while there is no page, and offers no size and no picture', () => {
    show('preview')

    expect(screen.getByText(/Nothing to preview yet/)).toBeTruthy()
    expect(screen.queryByRole('radiogroup', { name: 'Size of the preview' })).toBeNull()
    expect(screen.queryByRole('button', { name: /Send a picture/ })).toBeNull()
  })

  it('shows the page that was opened last, and another when the Owner picks it', () => {
    hermes.useToolTabs.mockReturnValue([page('index', 'Kigali Cakes'), { ...page('notes'), web: false }, page('prices', 'Prices')])
    show('preview')

    expect(screen.getByTestId('page').textContent).toBe('prices')
    expect(screen.getAllByRole('tab').map(tab => tab.textContent)).toEqual(['Kigali Cakes', 'Prices'])

    fireEvent.click(screen.getByRole('tab', { name: 'Kigali Cakes' }))
    expect(screen.getByTestId('page').textContent).toBe('index')
  })

  it('writes out the hidden signs in the name of a previewed file', () => {
    hermes.useToolTabs.mockReturnValue([page('index'), page('bill', 'invoice\u202egpj.txt')])
    show('preview')

    expect(screen.getByRole('tab', { name: 'invoice[U+202E]gpj.txt' })).toBeTruthy()
  })

  it('offers no list of pages for one page', () => {
    hermes.useToolTabs.mockReturnValue([page('index')])
    show('preview')

    expect(screen.queryByRole('tablist', { name: 'Pages to preview' })).toBeNull()
  })

  it('chooses the size the page is shown at', () => {
    hermes.useToolTabs.mockReturnValue([page('index')])
    show('preview', { size: 'tablet' })

    expect(screen.getByRole('radio', { name: 'Tablet' }).getAttribute('aria-checked')).toBe('true')
    fireEvent.click(screen.getByRole('radio', { name: 'Phone' }))
    expect(handlers.onSize).toHaveBeenCalledWith('phone')
  })

  it('puts a picture of the page in the message box and says so', async () => {
    hermes.useToolTabs.mockReturnValue([page('index')])
    show('preview')
    fireEvent.click(screen.getByRole('button', { name: /Send a picture/ }))

    expect(hermes.sendPicture).toHaveBeenCalledWith(screen.getByRole('region'))
    await waitFor(() => expect(screen.getByRole('status').textContent).toBe('The picture is in the message box.'))
  })

  it('says so when the picture could not be taken', async () => {
    hermes.sendPicture.mockResolvedValue(false)
    hermes.useToolTabs.mockReturnValue([page('index')])
    show('preview')
    fireEvent.click(screen.getByRole('button', { name: /Send a picture/ }))

    await waitFor(() => expect(screen.getByRole('status').textContent).toBe('The picture could not be taken.'))
  })
})

describe('the files', () => {
  it("are the Workspace's, with the files the Agent changed in this conversation", () => {
    hermes.useAgentWork.mockReturnValue({ changed: ['D:\\cakes\\a.txt'], commands: [] })
    show('files')

    expect(screen.getByTestId('files').textContent).toContain('Kigali Cakes 1')
  })

  it('go to the preview when a file is opened as a page', () => {
    show('files')
    fireEvent.click(screen.getByRole('button', { name: 'files: as a page' }))

    expect(handlers.onTool).toHaveBeenCalledWith('preview')
  })

  it('are not shown for a conversation in no Workspace, and it says why', () => {
    show('files', { workspace: undefined })

    expect(screen.queryByTestId('files')).toBeNull()
    expect(screen.getAllByText('Files are shown for a Session in a Workspace.').length).toBeGreaterThan(0)
  })
})

describe('the terminal', () => {
  it("shows the Agent's commands as they run, and the Owner's own terminal under them", () => {
    hermes.useAgentWork.mockReturnValue({
      changed: [],
      commands: [command(), command({ id: 'c2', command: 'npm run dev', output: '', running: true }), command({ id: 'c3', command: 'npm test', output: '1 failed', failed: true })]
    })
    show('terminal')

    const log = screen.getByRole('log', { name: 'Frank’s commands' })

    expect(log.textContent).toContain('$ npm install')
    expect(log.textContent).toContain('added 3 packages')
    expect(log.textContent).toContain('npm run devRunning')
    expect(log.textContent).toContain('npm testDid not work')
    expect(screen.getByTestId('own-terminal')).toBeTruthy()
    expect(hermes.wantTerminal).toHaveBeenCalledWith(true)
  })

  it('tags a refused command “Not run”, never as one that ran and did not work', () => {
    hermes.useAgentWork.mockReturnValue({
      changed: [],
      commands: [command({ command: 'rm -rf build', output: 'Not allowed, so it was not run.', failed: true, refused: true })]
    })
    show('terminal')

    const log = screen.getByRole('log', { name: 'Frank’s commands' })

    expect(log.textContent).toContain('rm -rf buildNot runNot allowed, so it was not run.')
    expect(log.textContent).not.toContain('Did not work')
  })

  it('says so while the Agent has run nothing', () => {
    show('terminal')

    expect(screen.getByText('Frank has run no command in this conversation.')).toBeTruthy()
  })

  it("does not ask for the Owner's terminal while another tool is shown", () => {
    show('files')

    expect(hermes.wantTerminal).not.toHaveBeenCalled()
    expect(screen.queryByTestId('own-terminal')).toBeNull()
  })
})

describe('the heading of the Files tool', () => {
  it('becomes Save and share while that view is open, and Files again after', () => {
    show('files')
    expect(screen.getByRole('heading', { name: 'Files' })).toBeTruthy()

    fireEvent.click(screen.getByRole('button', { name: 'files: see what changed' }))
    expect(screen.getByRole('heading', { name: 'Save and share' })).toBeTruthy()
    expect(screen.getByText('What changed, in plain words')).toBeTruthy()
    expect(screen.getByRole('region', { name: 'Save and share, beside the conversation' })).toBeTruthy()

    fireEvent.click(screen.getByRole('button', { name: 'files: back to the files' }))
    expect(screen.getByRole('heading', { name: 'Files' })).toBeTruthy()
    expect(screen.queryByText('What changed, in plain words')).toBeNull()
  })

  it('is not carried to another tool', () => {
    const { rerender } = show('files')

    fireEvent.click(screen.getByRole('button', { name: 'files: see what changed' }))
    rerender(<ToolPanel agent={FRANK} filled={false} size="desktop" tool="terminal" workspace={CAKES} {...handlers} />)
    rerender(<ToolPanel agent={FRANK} filled={false} size="desktop" tool="files" workspace={CAKES} {...handlers} />)

    expect(screen.getByRole('heading', { name: 'Files' })).toBeTruthy()
  })
})

describe('the Terminal of a Boss’s Session', () => {
  const team = {
    missionId: 7,
    workspaceId: 4,
    lead: 'frank',
    sentence: 'Launch week',
    team: {
      bossSession: 'launch',
      workers: [{ position: 1, agent: 'shema', title: 'Questions page', copy: 'mission-7-1', copyEnded: null, status: 'running' as const, failedReason: null }]
    }
  }

  it('shows the team’s panes and foot in place of the Owner’s own terminal', () => {
    hermes.useAgentWork.mockReturnValue({ changed: [], commands: [command()] })
    show('terminal', { team })

    expect(screen.getByRole('region', { name: 'Frank · Boss' })).toBeTruthy()
    expect(screen.getByRole('log', { name: 'Frank’s commands' }).textContent).toContain('npm install')
    expect(screen.getByRole('region', { name: 'shema · Questions page' })).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Merge what is done' })).toBeTruthy()
    expect(screen.queryByTestId('own-terminal')).toBeNull()
    expect(hermes.wantTerminal).not.toHaveBeenCalled()
  })
})
