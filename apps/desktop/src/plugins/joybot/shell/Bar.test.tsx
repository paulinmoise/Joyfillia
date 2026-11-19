import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hermes = vi.hoisted(() => ({ goTo: vi.fn() }))

vi.mock('../hermes', () => hermes)
vi.mock('../face', () => ({ AgentFace: ({ id }: { id: string }) => <span data-testid="face">{id}</span> }))

import { setSpeakers } from '../conversations'

import { Bar } from './Bar'

beforeEach(() => {
  setSpeakers({ 'c-frank': { id: 'frank', name: 'Frank' } })
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
  setSpeakers({})
})

describe('the bar over the work', () => {
  it('names Home, with today beside it', () => {
    render(<Bar conversationId={null} path="/mission-control" waiting={0} />)

    expect(screen.getByRole('heading', { name: 'Home' })).toBeTruthy()
    expect(screen.getByText(/^\w+day \d{1,2} \w+$/)).toBeTruthy()
  })

  it.each([
    ['/approvals', 'Approvals'],
    ['/brain', 'Brain'],
    ['/joybot-settings', 'Settings'],
    ['/mission', 'Mission'],
    ['/welcome', 'Joyfillia']
  ])('names the page at %s', (path, name) => {
    render(<Bar conversationId={null} path={path} waiting={0} />)

    expect(screen.getByRole('heading', { name })).toBeTruthy()
  })

  it("names an Agent's standing conversation after the Agent, with its face", () => {
    render(<Bar conversationId="c-frank" path="/c-frank" waiting={0} />)

    expect(screen.getByRole('heading', { name: 'Frank' })).toBeTruthy()
    expect(screen.getByTestId('face').textContent).toBe('frank')
  })

  it("calls a conversation that is nobody's standing one a Session", () => {
    render(<Bar conversationId="c-other" path="/c-other" waiting={0} />)

    expect(screen.getByRole('heading', { name: 'Session' })).toBeTruthy()
  })

  it('names a Session by its own name, with the face of its Agent and a few words beside it', () => {
    render(
      <Bar
        conversationId="s-1"
        path="/s-1"
        session={{ title: 'Landing page', agentId: 'teta', note: 'With Teta' }}
        waiting={0}
      />
    )

    expect(screen.getByRole('heading', { name: 'Landing page' })).toBeTruthy()
    expect(screen.getByTestId('face').textContent).toBe('teta')
    expect(screen.getByText('With Teta')).toBeTruthy()
  })

  describe('the tools beside a conversation', () => {
    const tools = (over = {}) => ({
      open: false,
      previews: 0,
      size: 'desktop' as const,
      onClose: vi.fn(),
      onShow: vi.fn(),
      onSize: vi.fn(),
      ...over
    })

    it('are not in the bar on a page that is no conversation', () => {
      render(<Bar conversationId={null} path="/brain" waiting={0} />)

      expect(screen.queryByRole('group', { name: 'Tools' })).toBeNull()
    })

    it('offer the files and the terminal, and the preview only when there is a page to show', () => {
      const given = tools()
      const view = render(<Bar conversationId="c-frank" path="/c-frank" tools={given} waiting={0} />)

      expect(screen.queryByRole('button', { name: 'Preview' })).toBeNull()
      fireEvent.click(screen.getByRole('button', { name: 'Files' }))
      fireEvent.click(screen.getByRole('button', { name: 'Terminal' }))
      expect(given.onShow.mock.calls).toEqual([['files'], ['terminal']])

      view.rerender(<Bar conversationId="c-frank" path="/c-frank" tools={tools({ previews: 1 })} waiting={0} />)
      expect(screen.getByRole('button', { name: 'Preview' })).toBeTruthy()
    })

    it('can be closed, and choose the size of the preview, only while they are showing', () => {
      const closed = tools({ previews: 1 })
      const view = render(<Bar conversationId="c-frank" path="/c-frank" tools={closed} waiting={0} />)

      expect(screen.queryByRole('button', { name: 'Close the tools' })).toBeNull()
      expect(screen.queryByRole('radiogroup', { name: 'Size of the preview' })).toBeNull()

      const open = tools({ open: true, previews: 1, size: 'tablet' as const })

      view.rerender(<Bar conversationId="c-frank" path="/c-frank" tools={open} waiting={0} />)

      expect(screen.getByRole('radio', { name: 'Tablet' }).getAttribute('aria-checked')).toBe('true')
      fireEvent.click(screen.getByRole('radio', { name: 'Phone' }))
      expect(open.onSize).toHaveBeenCalledWith('phone')

      fireEvent.click(screen.getByRole('button', { name: 'Close the tools' }))
      expect(open.onClose).toHaveBeenCalled()
      expect(screen.getByRole('button', { name: 'Files' }).getAttribute('aria-pressed')).toBe('true')
    })

    it('offer no size while there is no page to preview', () => {
      render(<Bar conversationId="c-frank" path="/c-frank" tools={tools({ open: true })} waiting={0} />)

      expect(screen.queryByRole('radiogroup', { name: 'Size of the preview' })).toBeNull()
    })
  })

  it('opens quick actions from its Search button', () => {
    const onSearch = vi.fn()

    render(<Bar conversationId={null} onSearch={onSearch} path="/mission-control" waiting={0} />)
    fireEvent.click(screen.getByRole('button', { name: 'Quick actions' }))

    expect(onSearch).toHaveBeenCalledTimes(1)
  })

  it('opens Approvals, and is yellow only while something waits', () => {
    const view = render(<Bar conversationId={null} path="/mission-control" waiting={0} />)
    const quiet = screen.getByRole('button', { name: 'Approvals' })

    expect(quiet.className).not.toContain('bg-signal')
    fireEvent.click(quiet)
    expect(hermes.goTo).toHaveBeenCalledWith('/approvals')

    view.rerender(<Bar conversationId={null} path="/mission-control" waiting={2} />)

    const asking = screen.getByRole('button', { name: 'Approvals: 2 waiting for you' })

    expect(asking.className).toContain('bg-signal')
    expect(asking.textContent).toBe('Approvals2')
  })

  it('offers to bring the list back only while it is folded away', () => {
    const onList = vi.fn()
    const view = render(<Bar conversationId={null} path="/mission-control" waiting={0} />)

    expect(screen.queryByRole('button', { name: 'Show the list' })).toBeNull()

    view.rerender(<Bar conversationId={null} onList={onList} path="/mission-control" waiting={0} />)
    fireEvent.click(screen.getByRole('button', { name: 'Show the list' }))

    expect(onList).toHaveBeenCalledTimes(1)
  })

  it('marks its button while Approvals is the page', () => {
    render(<Bar conversationId={null} path="/approvals" waiting={0} />)

    expect(screen.getByRole('button', { name: 'Approvals' }).getAttribute('aria-current')).toBe('page')
  })
})
