// The one door every new Session goes through: the Roadmap, a prompt, the quick action, the "+" in the
// Sessions list. Free's limit on open Sessions is checked here, so no caller can forget it.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const licence = vi.hoisted(() => ({ refusalBefore: vi.fn() }))
const draft = vi.hoisted(() => ({ setDraftSession: vi.fn() }))

vi.mock('@hermes/plugin-sdk', async () => {
  const { atom } = await import('nanostores')
  const { useStore } = await import('@nanostores/react')

  return {
    atom,
    useValue: useStore,
    useQuery: () => ({ data: [], isError: false }),
    host: {
      state: {
        gateway: atom('open'),
        connectionId: atom('local'),
        sessions: atom<unknown[]>([]),
        focusedStoredSessionId: atom<null | string>(null),
        focusedSessionId: atom<null | string>(null),
        busy: atom(false),
        awaitingResponse: atom(false)
      },
      request: vi.fn(),
      composer: { submit: vi.fn(() => true), setDraft: vi.fn(async () => true) },
      notify: vi.fn(),
      navigate: vi.fn(),
      newChatInFolder: vi.fn()
    }
  }
})

vi.mock('../hermes-bots/data', () => ({ useRoster: () => ({ data: { profiles: [] }, isError: false, isPending: false }), cachedUnionRoster: () => ({ profiles: [] }) }))
vi.mock('../hermes-bots/canonical-chat', () => ({ openBotCanonicalChat: vi.fn() }))
vi.mock('./brain/api', () => ({ brainApi: {} }))
vi.mock('./staff/api', () => ({ staffApi: {} }))
vi.mock('./settings/keys', () => ({ keysApi: {} }))
vi.mock('./brain/useBrain', () => ({ noteAttach: vi.fn() }))
vi.mock('../hermes-bots/roster-pane', () => ({ BotsPane: () => null }))
vi.mock('react-router', () => ({ useLocation: () => ({ pathname: '/home', search: '' }) }))
vi.mock('./missions/api', () => ({ missionsApi: {}, saidWhy: () => null }))
vi.mock('./licence/useLicence', () => licence)
vi.mock('./draft', () => draft)

import { host as sdkHost } from '@hermes/plugin-sdk'

import { setSpeakers } from './conversations'
import { startSession } from './hermes'

const host = sdkHost as unknown as {
  state: { sessions: { set: (rows: unknown[]) => void } }
  notify: ReturnType<typeof vi.fn>
  newChatInFolder: ReturnType<typeof vi.fn>
}

const CAKES = 'D:\\Work\\Cakes'
const FULL = 'On Free, a Workspace has 5 open Sessions. Close one, or get Pro.'
const row = (id: string, over: Record<string, unknown> = {}) => ({ id, cwd: CAKES, ...over })

beforeEach(() => {
  licence.refusalBefore.mockResolvedValue(null)
  host.state.sessions.set([])
  setSpeakers({})
})

afterEach(() => vi.clearAllMocks())

describe('startSession on Free', () => {
  it("counts the folder's open Sessions itself: not another folder's, a closed one, nor an Agent's standing conversation", async () => {
    host.state.sessions.set([
      row('a'),
      row('b'),
      row('c'),
      row('elsewhere', { cwd: 'C:\\Users\\moses' }),
      row('closed', { archived: true }),
      row('standing-frank')
    ])
    setSpeakers({ 'standing-frank': { id: 'frank', name: 'Frank' } })

    await startSession('frank', CAKES)

    expect(licence.refusalBefore).toHaveBeenCalledWith('sessions', { openSessions: 3 })
  })

  it('starts the Session, with the words if there are any, when there is room', async () => {
    expect(await startSession('frank', CAKES, 'Build a page')).toBeNull()

    expect(host.newChatInFolder).toHaveBeenCalledWith(CAKES, { connectionId: 'local', profile: 'frank' }, 'Build a page')
    expect(draft.setDraftSession).toHaveBeenCalledWith({ agentId: 'frank', folder: CAKES })
  })

  it("starts nothing when Free's five are open: it says why, and gives the sentence back to the caller", async () => {
    licence.refusalBefore.mockResolvedValue(FULL)

    expect(await startSession('frank', CAKES)).toBe(FULL)

    expect(host.newChatInFolder).not.toHaveBeenCalled()
    expect(draft.setDraftSession).not.toHaveBeenCalled()
    expect(host.notify).toHaveBeenCalledWith({ kind: 'error', message: FULL })
  })
})
