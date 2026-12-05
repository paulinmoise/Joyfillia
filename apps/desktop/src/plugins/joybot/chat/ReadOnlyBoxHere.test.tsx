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
  openAgentChat: vi.fn(async () => {})
}))

const place = vi.hoisted(() => ({ askNewWorkspace: vi.fn() }))

vi.mock('../hermes', () => hermes)
vi.mock('../shell/place', () => place)
vi.mock('../shell/workspaces', () => ({ useAllWorkspaces: () => [{ id: 1, name: 'Home', folder: 'C:\\Users\\WD' }] }))

import { ReadOnlyBoxHere } from './ReadOnlyBoxHere'

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('ReadOnlyBoxHere', () => {
  it("renames the Agent's own chat and opens its new one, on the press only", async () => {
    render(<ReadOnlyBoxHere storedId="c-frank" />)
    expect(hermes.renameSessionTo).not.toHaveBeenCalled()

    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'New Session' })))
    expect(hermes.renameSessionTo).toHaveBeenCalledWith('c-frank', 'frank', 'Earlier conversation with Frank')
    expect(hermes.openAgentChat).toHaveBeenCalledWith('frank')
    expect(place.askNewWorkspace).not.toHaveBeenCalled()
  })

  it("asks for a new Workspace in a Workspace's Session", async () => {
    render(<ReadOnlyBoxHere storedId="s-1" />)

    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'New Session' })))
    expect(place.askNewWorkspace).toHaveBeenCalledTimes(1)
    expect(hermes.renameSessionTo).not.toHaveBeenCalled()
  })
})
