// The strip above the message box of a Session on its own copy (brief 040): "Merge into the folder" with the
// team's clash card, and "Throw it away" only after the Owner's yes.
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const world = vi.hoisted(() => ({
  rows: [] as { id: string; cwd: string; profile: string; title: string; session_key?: string }[],
  closeSession: vi.fn(),
  startSession: vi.fn(),
  notify: vi.fn(),
  api: { bound: vi.fn(), state: vi.fn(), merge: vi.fn(), follow: vi.fn(), keepFolders: vi.fn(), throwAway: vi.fn() }
}))

vi.mock('@hermes/plugin-sdk', async () => {
  const { atom } = await import('nanostores')
  const { useStore } = await import('@nanostores/react')

  return {
    useValue: useStore,
    // The open list is read after a close, to see that the Session left it (landing.ts).
    host: { notify: world.notify, state: { focusedStoredSessionId: atom<null | string>(null), sessions: atom([]) } }
  }
})

vi.mock('../hermes', () => ({
  useConversationRows: () => world.rows,
  closeSession: world.closeSession,
  startSession: world.startSession,
  goHome: vi.fn()
}))
vi.mock('../brain/useBrain', () => ({ useWorkspaces: () => [{ id: 7, name: 'MenyaAI', folder: 'D:\\Work\\MenyaAI', memberIds: [] }] }))
vi.mock('./copies', () => ({ copiesApi: world.api }))

import { host } from '@hermes/plugin-sdk'

import { setSpeakers } from '../conversations'

import { OnACopy } from './OnACopy'

const focused = host.state.focusedStoredSessionId as unknown as { set: (id: null | string) => void }
const COPY = 'D:\\Work\\MenyaAI\\.worktrees\\session-0123abcd'
const clash = [{ path: 'prices.md', folder: { is: 'text', text: 'Sponge 9\n' }, copy: { is: 'text', text: 'Sponge 11\n' } }]

beforeEach(() => {
  world.rows = [
    { id: 'c-copy', cwd: COPY, profile: 'frank', title: 'Price list' },
    { id: 'c-folder', cwd: 'D:\\Work\\MenyaAI', profile: 'frank', title: 'Landing page' },
    { id: 'c-worker', cwd: 'D:\\Work\\MenyaAI\\.worktrees\\mission-1-1', profile: 'frank', title: 'Worker' }
  ]
  setSpeakers({ 'c-copy': { id: 'frank', name: 'Frank' } })
  // The add-on's binding (review 077, finding 4): only c-copy is held to the copy.
  world.api.bound.mockImplementation(async (ids: string[]) =>
    ids.includes('c-copy') ? { name: 'session-0123abcd', path: COPY, workspaceId: 7 } : null
  )
  world.api.state.mockResolvedValue({ unmerged: 1, unsaved: false })
  world.api.merge.mockResolvedValue({ merged: true, removed: true, clash: [] })
  world.api.keepFolders.mockResolvedValue({ kept: ['prices.md'] })
  world.api.throwAway.mockResolvedValue({ thrown_away: 'session-0123abcd' })
  world.closeSession.mockResolvedValue(undefined)
  world.startSession.mockResolvedValue(null)
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
  focused.set(null)
  setSpeakers({})
})

describe('the strip of a Session on a copy', () => {
  it('shows only for a Session whose folder is a copy made for a Session', async () => {
    focused.set('c-copy')
    render(<OnACopy />)
    expect(await screen.findByText('On a copy of MenyaAI’s folder')).toBeTruthy()
    expect(await screen.findByText('Changed, not merged yet')).toBeTruthy()
    cleanup()

    for (const id of ['c-folder', 'c-worker', null]) {
      focused.set(id)
      render(<OnACopy />)
      expect(screen.queryByText(/On a copy of/)).toBeNull()
      cleanup()
    }
  })

  it('never says that nothing changed when the copy holds what its saves do not', async () => {
    world.api.state.mockResolvedValue({ unmerged: 0, unsaved: false, more: true })
    focused.set('c-copy')
    render(<OnACopy />)
    expect(await screen.findByText('Changed, not merged yet')).toBeTruthy()
  })

  it('merges into the folder with a line naming the Agent and the Session, then closes the Session', async () => {
    focused.set('c-copy')
    render(<OnACopy />)
    fireEvent.click(await screen.findByRole('button', { name: 'Merge into the folder' }))

    await waitFor(() => expect(world.closeSession).toHaveBeenCalledWith('c-copy'))
    expect(world.api.merge).toHaveBeenCalledWith(7, 'session-0123abcd', 'Work of Frank: Price list')
  })

  it('shows the clash card on a clash, keeps the folder’s version in the copy, and closes nothing', async () => {
    world.api.merge.mockResolvedValue({ merged: false, removed: false, clash })
    focused.set('c-copy')
    render(<OnACopy />)
    fireEvent.click(await screen.findByRole('button', { name: 'Merge into the folder' }))

    fireEvent.click(await screen.findByRole('button', { name: 'Keep the folder’s prices.md' }))
    await waitFor(() => expect(world.api.keepFolders).toHaveBeenCalledWith(7, 'session-0123abcd', ['prices.md']))
    expect(await screen.findByText(/Merge into the folder again/)).toBeTruthy()
    expect(world.closeSession).not.toHaveBeenCalled()
  })

  it('keeps a merged copy that holds left-out files, says why, and closes nothing', async () => {
    world.api.merge.mockResolvedValue({ merged: true, removed: false, clash: [], note: 'Merged. The copy is kept: .env' })
    focused.set('c-copy')
    render(<OnACopy />)
    fireEvent.click(await screen.findByRole('button', { name: 'Merge into the folder' }))

    expect(await screen.findByText('Merged. The copy is kept: .env')).toBeTruthy()
    expect(world.closeSession).not.toHaveBeenCalled()
  })

  it('throws it away only after the Owner’s yes, then closes the Session', async () => {
    focused.set('c-copy')
    render(<OnACopy />)
    fireEvent.click(await screen.findByRole('button', { name: 'Throw it away' }))
    expect(world.api.throwAway).not.toHaveBeenCalled()

    fireEvent.click(screen.getByRole('button', { name: 'Keep it' }))
    expect(world.api.throwAway).not.toHaveBeenCalled()

    fireEvent.click(screen.getByRole('button', { name: 'Throw it away' }))
    fireEvent.click(screen.getByRole('button', { name: 'Yes, throw it away' }))
    await waitFor(() => expect(world.closeSession).toHaveBeenCalledWith('c-copy'))
    expect(world.api.throwAway).toHaveBeenCalledWith(7, 'session-0123abcd')
  })

  it.each([
    ['Merge into the folder', [], 'Your work is now in MenyaAI’s folder.'],
    ['Throw it away', ['Yes, throw it away'], 'The copy was thrown away. MenyaAI’s folder stays as it is.']
  ])('lands after “%s” on a new Session with the same Agent in the Workspace’s folder, told in one line', async (press, then, line) => {
    focused.set('c-copy')
    render(<OnACopy />)

    for (const name of [press, ...then]) {
      fireEvent.click(await screen.findByRole('button', { name }))
    }

    await waitFor(() => expect(world.startSession).toHaveBeenCalledWith('frank', 'D:\\Work\\MenyaAI'))
    await waitFor(() => expect(world.notify).toHaveBeenCalledWith({ kind: 'success', message: line, persistent: true }))
  })

  it.each([
    ['the merge clashes', { merged: false, removed: false, clash }],
    ['the merged copy is kept', { merged: true, removed: false, clash: [], note: 'Merged. The copy is kept: .env' }]
  ])('stays where it is when %s', async (_, done) => {
    world.api.merge.mockResolvedValue(done)
    focused.set('c-copy')
    render(<OnACopy />)
    fireEvent.click(await screen.findByRole('button', { name: 'Merge into the folder' }))

    // The press is over once the button reads as it did before it.
    await waitFor(() => expect(world.api.merge).toHaveBeenCalled())
    expect(await screen.findByRole('button', { name: 'Merge into the folder' })).toBeTruthy()
    expect(world.startSession).not.toHaveBeenCalled()
    expect(world.notify).not.toHaveBeenCalled()
  })

  it('says the add-on’s own words when a merge is refused', async () => {
    world.api.merge.mockRejectedValue(new Error('422: {"detail": "The Agent is still working on this copy."}'))
    focused.set('c-copy')
    render(<OnACopy />)
    fireEvent.click(await screen.findByRole('button', { name: 'Merge into the folder' }))

    expect(await screen.findByText('The Agent is still working on this copy.')).toBeTruthy()
    expect(world.closeSession).not.toHaveBeenCalled()
  })

  it('stays after the Agent moved out of its copy: it follows the add-on’s binding, not the folder', async () => {
    world.rows[0] = { ...world.rows[0], cwd: 'D:\\Work\\MenyaAI', session_key: 'k-copy' }
    focused.set('c-copy')
    render(<OnACopy />)
    expect(await screen.findByText('On a copy of MenyaAI’s folder')).toBeTruthy()
    expect(world.api.bound).toHaveBeenCalledWith(['c-copy', 'k-copy'])

    fireEvent.click(screen.getByRole('button', { name: 'Merge into the folder' }))
    await waitFor(() => expect(world.api.merge).toHaveBeenCalledWith(7, 'session-0123abcd', 'Work of Frank: Price list'))
  })

  it('takes up a merge that goes on already, and closes the Session once when it ends', async () => {
    let end = (_done: unknown) => {}
    world.api.state.mockResolvedValue({ unmerged: 1, unsaved: false, merging: true })
    world.api.follow.mockReturnValue(new Promise(resolve => (end = resolve)))
    focused.set('c-copy')
    // Two strips of the same Session follow the same merge: the one left, and the one opened again.
    render(<OnACopy />).unmount()
    render(<OnACopy />)
    render(<OnACopy />)
    const going = (await screen.findAllByRole('button', { name: 'Merging…' })) as HTMLButtonElement[]
    expect(going.every(button => button.disabled)).toBe(true)
    expect(world.api.follow).toHaveBeenCalledWith(7, 'session-0123abcd')
    expect(world.closeSession).not.toHaveBeenCalled()

    end({ merged: true, removed: true, clash: [] })
    await waitFor(() => expect(world.closeSession).toHaveBeenCalledWith('c-copy'))
    await waitFor(() => expect(world.startSession).toHaveBeenCalled())
    expect(world.closeSession).toHaveBeenCalledTimes(1)
    expect(world.api.merge).not.toHaveBeenCalled()
  })

  it('shows nothing for a Session that moved into a copy it is not bound to', async () => {
    world.rows.push({ id: 'c-moved', cwd: COPY, profile: 'frank', title: 'Moved in' })
    focused.set('c-moved')
    render(<OnACopy />)
    await waitFor(() => expect(world.api.bound).toHaveBeenCalledWith(['c-moved']))
    expect(screen.queryByText(/On a copy of/)).toBeNull()
  })
})
