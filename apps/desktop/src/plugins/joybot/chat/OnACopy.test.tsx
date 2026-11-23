// The strip above the message box of a Session on its own copy (brief 040): "Merge into the folder" with the
// team's clash card, and "Throw it away" only after the Owner's yes.
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const world = vi.hoisted(() => ({
  rows: [] as { id: string; cwd: string; profile: string; title: string }[],
  closeSession: vi.fn(),
  api: { state: vi.fn(), merge: vi.fn(), keepFolders: vi.fn(), throwAway: vi.fn() }
}))

vi.mock('@hermes/plugin-sdk', async () => {
  const { atom } = await import('nanostores')
  const { useStore } = await import('@nanostores/react')

  return { useValue: useStore, host: { state: { focusedStoredSessionId: atom<null | string>(null) } } }
})

vi.mock('../hermes', () => ({ useConversationRows: () => world.rows, closeSession: world.closeSession }))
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
  world.api.state.mockResolvedValue({ unmerged: 1, unsaved: false })
  world.api.merge.mockResolvedValue({ merged: true, removed: true, clash: [] })
  world.api.keepFolders.mockResolvedValue({ kept: ['prices.md'] })
  world.api.throwAway.mockResolvedValue({ thrown_away: 'session-0123abcd' })
  world.closeSession.mockResolvedValue(undefined)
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

  it('says the add-on’s own words when a merge is refused', async () => {
    world.api.merge.mockRejectedValue(new Error('422: {"detail": "The Agent is still working on this copy."}'))
    focused.set('c-copy')
    render(<OnACopy />)
    fireEvent.click(await screen.findByRole('button', { name: 'Merge into the folder' }))

    expect(await screen.findByText('The Agent is still working on this copy.')).toBeTruthy()
    expect(world.closeSession).not.toHaveBeenCalled()
  })
})
