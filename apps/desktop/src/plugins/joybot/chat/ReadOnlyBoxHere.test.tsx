// Brief 275, part B, slice 4: the box bound into the composer starts afresh with what is on screen: the staff, the
// conversation on screen as the sidebar judged it (onScreen.ts), and the Workspaces. Only the press starts it. The list
// is shaped as on the app: an Agent's own chat is hidden, so not in it; its folder is the engine's record.
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

const hermes = vi.hoisted(() => ({
  useAgents: vi.fn(() => ({ agents: [{ id: 'frank', name: 'Frank', chatSessionId: 'c-frank' }], reach: 'ready' })),
  useConversationRows: vi.fn(() => [{ id: 's-1', profile: 'frank', cwd: 'C:\\Users\\WD' }]),
  useStoredConversation: vi.fn((id: null | string) => (id === 'c-frank' ? { id, profile: 'frank', cwd: 'C:\\Users\\WD' } : null)),
  renameSessionTo: vi.fn(async (_id: string, _agent: string, title: string) => title),
  archiveConversationIn: vi.fn(async (_id: string, _agent: string) => {}),
  openAgentChat: vi.fn(async () => {})
}))

const place = vi.hoisted(() => ({ askNewWorkspace: vi.fn() }))

vi.mock('../hermes', () => hermes)
vi.mock('../shell/place', () => place)
vi.mock('../shell/workspaces', () => ({ useAllWorkspaces: () => [{ id: 1, name: 'Home', folder: 'C:\\Users\\WD' }] }))
vi.mock('../brain/useBrain', () => ({ useHomeFolder: () => 'C:\\Users\\WD' }))

import { setReadOnlyConversation } from '../readOnly'

import { ReadOnlyBoxHere } from './ReadOnlyBoxHere'

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('ReadOnlyBoxHere', () => {
  it("archives the Agent's own chat in his profile, renames it and opens his new one, on the press only", async () => {
    setReadOnlyConversation('c-frank')
    render(<ReadOnlyBoxHere storedId="c-frank" />)
    expect(hermes.archiveConversationIn).not.toHaveBeenCalled()

    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'New Session' })))
    expect(hermes.archiveConversationIn).toHaveBeenCalledWith('c-frank', 'frank')
    expect(hermes.renameSessionTo).toHaveBeenCalledWith('c-frank', 'frank', 'Earlier conversation with Frank')
    expect(hermes.openAgentChat).toHaveBeenCalledWith('frank', 'c-frank')
    expect(place.askNewWorkspace).not.toHaveBeenCalled()
  })

  it('archives nothing when the conversation is not the one the sidebar marked read only', async () => {
    setReadOnlyConversation('s-1')
    render(<ReadOnlyBoxHere storedId="c-frank" />)

    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'New Session' })))
    expect(hermes.archiveConversationIn).not.toHaveBeenCalled()
    expect(hermes.openAgentChat).not.toHaveBeenCalled()
    expect(screen.getByRole('alert').textContent).toBe('Joyfillia could not start a new Session. Try again in a moment.')
  })

  it("asks for a new Workspace in a Workspace's Session", async () => {
    setReadOnlyConversation('s-1')
    render(<ReadOnlyBoxHere storedId="s-1" />)

    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'New Session' })))
    expect(place.askNewWorkspace).toHaveBeenCalledTimes(1)
    expect(hermes.renameSessionTo).not.toHaveBeenCalled()
  })
})
