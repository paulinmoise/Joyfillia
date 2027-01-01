import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hermes = vi.hoisted(() => ({ goTo: vi.fn() }))

const where = vi.hoisted(() => ({ place: 'home' as 'home' | number }))

vi.mock('../hermes', () => hermes)
vi.mock('./place', () => ({ usePlace: () => where.place }))
vi.mock('./workspaces', () => ({ useAllWorkspaces: () => [{ id: 1, name: 'MenyaAI' }] }))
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
    render(<Bar conversationId={null} path="/home" waiting={0} />)

    expect(screen.getByRole('heading', { name: 'Home' })).toBeTruthy()
    expect(screen.getByText(/^\w+day \d{1,2} \w+$/)).toBeTruthy()
  })

  it.each([
    ['/approvals', 'Inbox'],
    ['/brain', 'Brain'],
    ['/joybot-settings', 'Settings'],
    ['/mission', 'Mission'],
    ['/welcome', 'Joyfillia']
  ])('names the page at %s', (path, name) => {
    render(<Bar conversationId={null} path={path} waiting={0} />)

    expect(screen.getByRole('heading', { name })).toBeTruthy()
  })

  // Brief 372: beside "Brain", whose knowledge it is (JF-13).
  it('says on the Brain what the Workspace or the Company knows', () => {
    const { rerender } = render(<Bar conversationId={null} knows="MenyaAI" path="/brain" waiting={0} />)

    expect(screen.getByText('What MenyaAI knows')).toBeTruthy()

    rerender(<Bar conversationId={null} path="/brain" waiting={0} />)
    expect(screen.getByText('What your Company knows')).toBeTruthy()

    rerender(<Bar conversationId={null} knows="MenyaAI" path="/home" waiting={0} />)
    expect(screen.queryByText('What MenyaAI knows')).toBeNull()
  })

  it('names on the Library the Workspace it is in, and no Workspace on Home (JF-15)', () => {
    where.place = 1
    render(<Bar conversationId={null} knows="MenyaAI" path="/library" waiting={0} />)

    expect(screen.getByText('Ready-made things to add to MenyaAI')).toBeTruthy()

    cleanup()
    where.place = 'home'
    render(<Bar conversationId={null} knows="Moses & Co." path="/library" waiting={0} />)

    expect(screen.getByText('Ready-made things to add to a Workspace')).toBeTruthy()
  })

  it("names an Agent's standing conversation after the Agent, with its face", () => {
    render(<Bar conversationId="c-frank" path="/c-frank" waiting={0} />)

    expect(screen.getByRole('heading', { name: 'Frank' })).toBeTruthy()
    expect(screen.getByTestId('face').textContent).toBe('frank')
  })

  // Brief 275, part B, slice 3 (JF-32): an Agent's own chat that can only be read says so beside the Agent's name.
  it("puts the words it is given beside an Agent's standing conversation, and none without them", () => {
    const { unmount } = render(<Bar conversationId="c-frank" note="Started in your home folder · read only" path="/c-frank" waiting={0} />)

    expect(screen.getByRole('heading', { name: 'Frank' })).toBeTruthy()
    expect(screen.getByText('Started in your home folder · read only')).toBeTruthy()
    unmount()

    render(<Bar conversationId="c-frank" path="/c-frank" waiting={0} />)
    expect(screen.queryByText('Started in your home folder · read only')).toBeNull()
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
    const tools = (over = {}) => ({ shown: null, previews: 0, files: true, onShow: vi.fn(), ...over })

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

    it('offer no files for a conversation that is in no Workspace', () => {
      render(<Bar conversationId="c-frank" path="/c-frank" tools={tools({ files: false })} waiting={0} />)

      expect(screen.queryByRole('button', { name: 'Files' })).toBeNull()
      expect(screen.getByRole('button', { name: 'Terminal' })).toBeTruthy()
    })

    it('mark the one tool that is showing, and write its name on it', () => {
      render(<Bar conversationId="c-frank" path="/c-frank" tools={tools({ shown: 'files' as const, previews: 1 })} waiting={0} />)

      const pressed = (name: string) => screen.getByRole('button', { name }).getAttribute('aria-pressed')

      expect([pressed('Preview'), pressed('Files'), pressed('Terminal')]).toEqual(['false', 'true', 'false'])
      expect(screen.getByRole('button', { name: 'Files' }).textContent).toBe('Files')
      expect(screen.getByRole('button', { name: 'Terminal' }).textContent).toBe('')
    })
  })

  it('opens quick actions from its Search button', () => {
    const onSearch = vi.fn()

    render(<Bar conversationId={null} onSearch={onSearch} path="/home" waiting={0} />)
    fireEvent.click(screen.getByRole('button', { name: 'Quick actions' }))

    expect(onSearch).toHaveBeenCalledTimes(1)
  })

  it('opens Approvals, and is yellow only while something waits', () => {
    const view = render(<Bar conversationId={null} path="/home" waiting={0} />)
    const quiet = screen.getByRole('button', { name: 'Inbox' })

    expect(quiet.className).not.toContain('bg-signal')
    fireEvent.click(quiet)
    expect(hermes.goTo).toHaveBeenCalledWith('/approvals')

    view.rerender(<Bar conversationId={null} path="/home" waiting={2} />)

    const asking = screen.getByRole('button', { name: 'Inbox: 2 waiting for you' })

    expect(asking.className).toContain('bg-signal')
    expect(asking.textContent).toBe('Inbox2')
  })

  it('offers to bring the list back only while it is folded away', () => {
    const onList = vi.fn()
    const view = render(<Bar conversationId={null} path="/home" waiting={0} />)

    expect(screen.queryByRole('button', { name: 'Show the list' })).toBeNull()

    view.rerender(<Bar conversationId={null} onList={onList} path="/home" waiting={0} />)
    fireEvent.click(screen.getByRole('button', { name: 'Show the list' }))

    expect(onList).toHaveBeenCalledTimes(1)
  })

  it('names the Inbox with its tray and its line, as drawn', () => {
    render(<Bar conversationId={null} path="/approvals" waiting={0} />)

    expect(screen.getByRole('heading', { name: 'Inbox' })).toBeTruthy()
    expect(screen.getByText('What waits on you, and what your Agents did')).toBeTruthy()
  })

  it('marks its button while Approvals is the page', () => {
    render(<Bar conversationId={null} path="/approvals" waiting={0} />)

    expect(screen.getByRole('button', { name: 'Inbox' }).getAttribute('aria-current')).toBe('page')
  })

  // Stage 7, phase 9 (brief 098, send back 1).
  it('names Your account, with its picture', () => {
    render(<Bar conversationId={null} path="/account" waiting={0} />)

    expect(screen.getByRole('heading', { name: 'Your account' })).toBeTruthy()
    expect(screen.queryByTestId('face')).toBeNull()
  })
})
