import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const sdk = vi.hoisted(() => {
  const state = { conversation: 'boss-1' as null | string, messages: [] as unknown[] }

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

const hermes = vi.hoisted(() => ({ useConversationRows: vi.fn(), useAgents: vi.fn() }))
const brain = vi.hoisted(() => ({ useWorkspaces: vi.fn() }))
const missions = vi.hoisted(() => ({ useMissions: vi.fn() }))
const conversations = vi.hoisted(() => ({ useSpeaker: vi.fn() }))
const dialog = vi.hoisted(() => ({ opened: [] as Record<string, unknown>[] }))

vi.mock('@hermes/plugin-sdk', () => ({ host: sdk.host, useValue: sdk.useValue }))
vi.mock('../hermes', () => hermes)
vi.mock('../brain/useBrain', () => brain)
vi.mock('../missions/useMissions', () => missions)
vi.mock('../conversations', () => conversations)
vi.mock('../screens/SplitDialog', () => ({
  SplitDialog: (props: Record<string, unknown> & { onClose: () => void }) => {
    dialog.opened.push(props)

    return (
      <div role="dialog">
        split
        <button onClick={props.onClose} type="button">
          close
        </button>
      </div>
    )
  }
}))

import { BossStrip, forgetHandledReplies } from './BossStrip'

const SPLIT = 'WORKERS: Launch week\nWORKER: frank | The pricing page | hard'
const reply = (id: string, text: string) => ({ id, role: 'assistant', parts: [{ type: 'text', text }] })
const WORKSPACE = { id: 3, name: 'Bakery', folder: 'D:\\Cakes', memberIds: ['default', 'frank'], readerIds: [], memoryCount: 0 }

beforeEach(() => {
  forgetHandledReplies()
  dialog.opened.length = 0
  sdk.state.conversation = 'boss-1'
  sdk.state.messages = [reply('r1', SPLIT)]
  hermes.useConversationRows.mockReturnValue([{ id: 'boss-1', cwd: 'D:\\Cakes', profile: 'default' }])
  hermes.useAgents.mockReturnValue({ agents: [{ id: 'default', name: 'Stella' }, { id: 'frank', name: 'Frank' }], reach: 'ready' })
  brain.useWorkspaces.mockReturnValue([WORKSPACE])
  missions.useMissions.mockReturnValue({ lines: [], refresh: vi.fn() })
  conversations.useSpeaker.mockReturnValue({ id: 'default', name: 'Stella' })
})

afterEach(cleanup)

describe('BossStrip', () => {
  it('opens the dialog filled in when the Session’s Agent ends a reply with a split', () => {
    render(<BossStrip />)

    expect(screen.getByRole('dialog')).toBeTruthy()
    const props = dialog.opened.at(-1) as { boss: unknown; sessionId: string; proposal: { workers: unknown[] }; workspace: { id: number } }
    expect(props.boss).toEqual({ id: 'default', name: 'Stella' })
    expect(props.sessionId).toBe('boss-1')
    expect(props.workspace.id).toBe(3)
    expect(props.proposal.workers).toEqual([{ agent: 'frank', job: 'The pricing page', effort: 'hard' }])
  })

  it('opens it once for a reply: closed, it stays closed', () => {
    const { rerender } = render(<BossStrip />)

    fireEvent.click(screen.getByRole('button', { name: 'close' }))
    rerender(<BossStrip />)

    expect(screen.queryByRole('dialog')).toBeNull()
  })

  it('does not open for a reply without a split', () => {
    sdk.state.messages = [reply('r1', 'Here is my plan: Frank does the prices.')]
    render(<BossStrip />)

    expect(screen.queryByRole('dialog')).toBeNull()
  })

  it('does not open for a conversation that is in no Workspace', () => {
    hermes.useConversationRows.mockReturnValue([{ id: 'boss-1', cwd: 'C:\\Users\\Owner', profile: 'default' }])
    render(<BossStrip />)

    expect(screen.queryByRole('dialog')).toBeNull()
  })

  it('does not open again in a Session that already leads a team at work', () => {
    missions.useMissions.mockReturnValue({
      lines: [{ mission: { id: 4, state: 'working' }, team: { bossSession: 'boss-1', workers: [] } }],
      refresh: vi.fn()
    })
    render(<BossStrip />)

    expect(screen.queryByRole('dialog')).toBeNull()
  })
})
