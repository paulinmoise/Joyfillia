// The Chief of Staff's card for a request on Home that is a job for a team (brief 040). It is made from an
// Agent's words: nothing starts until the Owner presses it, and the press only opens the built dialog.
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const sdk = vi.hoisted(() => {
  const state = { conversation: 'chief-1' as null | string, messages: [] as unknown[] }

  return {
    state,
    host: {
      state: {
        focusedStoredSessionId: { get: () => state.conversation },
        messages: { get: () => state.messages }
      }
    },
    useValue: (atom: { get: () => unknown }) => atom.get()
  }
})

const hermes = vi.hoisted(() => ({ useConversationRows: vi.fn(), useAgents: vi.fn(), goTo: vi.fn(), missionPath: (id: number) => `/missions/${id}` }))
const brain = vi.hoisted(() => ({ useWorkspaces: vi.fn() }))
const conversations = vi.hoisted(() => ({ useSpeaker: vi.fn() }))
const dialog = vi.hoisted(() => ({ opened: [] as Record<string, unknown>[] }))
const calls = vi.hoisted(() => ({ teamStart: vi.fn(), missionsStart: vi.fn() }))

vi.mock('@hermes/plugin-sdk', () => ({ host: sdk.host, useValue: sdk.useValue }))
vi.mock('../hermes', () => hermes)
vi.mock('../brain/useBrain', () => brain)
vi.mock('../conversations', () => conversations)
vi.mock('./api', () => ({ teamApi: { start: calls.teamStart } }))
vi.mock('../missions/api', () => ({ missionsApi: { start: calls.missionsStart } }))
vi.mock('../screens/SplitDialog', () => ({
  SplitDialog: (props: Record<string, unknown> & { onClose: () => void; onStarted: (id: number) => void }) => {
    dialog.opened.push(props)

    return (
      <div role="dialog">
        <button onClick={props.onClose} type="button">
          close
        </button>
        <button onClick={() => props.onStarted(12)} type="button">
          started
        </button>
      </div>
    )
  }
}))

import { forgetHandledCards, MissionCard } from './MissionCard'

const FROM_HOME = 'This is a job for a team.\nWORKERS: Research a bakery idea\nWORKER: frank | Find the numbers | hard\nIN: menyaai'
const reply = (id: string, text: string) => ({ id, role: 'assistant', parts: [{ type: 'text', text }] })
const MENYA = { id: 3, name: 'MenyaAI', folder: 'D:\\MenyaAI', memberIds: ['frank'], readerIds: [], memoryCount: 0 }

beforeEach(() => {
  forgetHandledCards()
  dialog.opened.length = 0
  sdk.state.conversation = 'chief-1'
  sdk.state.messages = [reply('r1', FROM_HOME)]
  // The Chief of Staff's own conversation is in its own home, in no Workspace's folder.
  hermes.useConversationRows.mockReturnValue([{ id: 'chief-1', cwd: 'C:\\Users\\Moses\\.hermes', profile: '' }])
  hermes.useAgents.mockReturnValue({ agents: [{ id: 'default', name: 'Stella' }, { id: 'frank', name: 'Frank' }], reach: 'ready' })
  brain.useWorkspaces.mockReturnValue([MENYA])
  conversations.useSpeaker.mockReturnValue({ id: 'default', name: 'Stella' })
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('the card from Home', () => {
  it('shows the Chief of Staff’s proposal for an existing Workspace, and starts nothing by itself', () => {
    render(<MissionCard />)

    expect(screen.getByText('This is a job for a team. Start a Mission in MenyaAI?')).toBeTruthy()
    expect(screen.getByText('Frank: Find the numbers')).toBeTruthy()
    expect(screen.queryByRole('dialog')).toBeNull()
    expect(calls.teamStart).not.toHaveBeenCalled()
    expect(calls.missionsStart).not.toHaveBeenCalled()
  })

  it('opens the built dialog, filled in, for that Workspace, with the Chief of Staff as Boss, only when pressed', () => {
    render(<MissionCard />)
    fireEvent.click(screen.getByRole('button', { name: 'Set it up' }))

    expect(screen.getByRole('dialog')).toBeTruthy()
    const props = dialog.opened.at(-1) as Record<string, unknown>
    expect(props.workspace).toBe(MENYA)
    expect(props.boss).toEqual({ id: 'default', name: 'Stella' })
    expect(props.sessionId).toBe('chief-1')
    expect(props.proposal).toEqual({ job: 'Research a bakery idea', workers: [{ agent: 'frank', job: 'Find the numbers', effort: 'hard' }], workspace: 'menyaai' })
    expect(calls.teamStart).not.toHaveBeenCalled()
  })

  it('opens the Mission once the dialog started it', () => {
    render(<MissionCard />)
    fireEvent.click(screen.getByRole('button', { name: 'Set it up' }))
    fireEvent.click(screen.getByRole('button', { name: 'started' }))

    expect(hermes.goTo).toHaveBeenCalledWith('/missions/12')
  })

  it('goes away with Not now, and does not come back for that reply', () => {
    const { rerender } = render(<MissionCard />)
    fireEvent.click(screen.getByRole('button', { name: 'Not now' }))
    expect(screen.queryByText(/job for a team/)).toBeNull()

    rerender(<MissionCard />)
    expect(screen.queryByText(/job for a team/)).toBeNull()
  })

  it('is not shown for a Workspace that does not exist, a reply with no Workspace, or another Agent', () => {
    sdk.state.messages = [reply('r2', FROM_HOME.replace('menyaai', 'Nowhere Ltd'))]
    render(<MissionCard />)
    expect(screen.queryByText(/job for a team/)).toBeNull()
    cleanup()

    sdk.state.messages = [reply('r3', 'WORKERS: Job\nWORKER: frank | Part')]
    render(<MissionCard />)
    expect(screen.queryByText(/job for a team/)).toBeNull()
    cleanup()

    sdk.state.messages = [reply('r4', FROM_HOME)]
    conversations.useSpeaker.mockReturnValue({ id: 'frank', name: 'Frank' })
    render(<MissionCard />)
    expect(screen.queryByText(/job for a team/)).toBeNull()
  })

  it('leaves a Chief of Staff’s Session inside a Workspace to the Session’s own split', () => {
    hermes.useConversationRows.mockReturnValue([{ id: 'chief-1', cwd: 'D:\\MenyaAI', profile: '' }])
    render(<MissionCard />)

    expect(screen.queryByText(/job for a team/)).toBeNull()
  })
})
