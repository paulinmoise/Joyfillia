// Brief 296, item 4, end to end through the plugin's own wiring (`bindNewConversation`). A new conversation with no
// Workspace open opens the Chief of Staff's chat; with one open it starts a Session in its folder. When she has no chat yet, the first one is created in her own folder (brief
// 275, slice 3, step 3), never with none: main refuses a create that names no folder. The engine side of the chat's
// creation is canonical-chat-agent-folder.joybot.test.ts's own.
import { beforeEach, expect, it, vi } from 'vitest'

const { agentFolder, hostMock, requestForBotMock } = vi.hoisted(() => ({
  agentFolder: vi.fn(async (_agentId: string): Promise<null | string> => null),
  hostMock: {
    newChatInFolder: vi.fn(),
    notify: vi.fn(),
    openSession: vi.fn(),
    request: vi.fn(),
    state: { connectionId: { get: () => 'local' }, sessions: { get: () => [] } }
  },
  requestForBotMock: vi.fn()
}))

vi.mock('@hermes/plugin-sdk', async () => {
  const { atom } = await import('nanostores')

  return {
    BOT_CHAT_SESSION_HYDRATION_TIMEOUT_MS: 15_000,
    atom,
    host: hostMock,
    useQuery: () => ({ data: [], isError: false }),
    useValue: () => undefined
  }
})

vi.mock('../hermes-bots/routing', () => ({
  backendTargetProfile: (route: { targetProfile?: string } | null, name: string) => route?.targetProfile ?? name,
  botConnectionRoute: () => null,
  botRosterMeta: () => ({}),
  botWorkspaceOwnerKey: (bot: { name?: string } | null) => `bot:${bot?.name || 'default'}`,
  requestForBot: requestForBotMock
}))

vi.mock('../hermes-bots/data', () => ({
  $botMeta: { get: () => ({}), set: vi.fn() },
  botMetaKey: (bot: { name?: string }) => bot?.name ?? '',
  botOwner: (owner: { name?: string } | string) =>
    typeof owner === 'string'
      ? { bot: { name: owner }, key: owner, name: owner, route: null }
      : { bot: owner, key: owner?.name, name: owner?.name, route: null },
  cachedUnionRoster: () => ({ profiles: [] }),
  persistBotMetaSnapshot: vi.fn(),
  saveBotMeta: vi.fn(),
  useRoster: () => ({ data: { profiles: [] }, isError: false, isPending: false })
}))

vi.mock('../hermes-bots/shared', () => ({ getPluginCtx: () => null }))
vi.mock('../hermes-bots/roster-pane', () => ({ BotsPane: () => null }))
vi.mock('./brain/api', () => ({ brainApi: { agentFolder } }))
vi.mock('./staff/api', () => ({ staffApi: {} }))
vi.mock('./settings/keys', () => ({ keysApi: {} }))
vi.mock('./brain/useBrain', () => ({ noteAttach: vi.fn() }))
vi.mock('react-router', () => ({ useLocation: () => ({ pathname: '/home', search: '' }) }))
vi.mock('./missions/api', () => ({ missionsApi: {}, saidWhy: () => null }))
vi.mock('./licence/useLicence', () => ({ refusalBefore: vi.fn(async () => null) }))

import { bindAgentFolders, bindNewConversation } from './hermes'
import { bindChiefChat, setOpenWorkspace, startNewConversation } from './newConversation'

let sent: { method: string; params: Record<string, unknown> }[]

beforeEach(() => {
  vi.clearAllMocks()
  sent = []
  setOpenWorkspace(null)
  hostMock.openSession.mockResolvedValue(undefined)
  requestForBotMock.mockImplementation(async (_bot: unknown, method: string, params: Record<string, unknown>) => {
    sent.push({ method, params: params ?? {} })

    if (method === 'session.list') {
      return { sessions: [] }
    }

    if (method === 'session.create') {
      return { session_id: 'runtime-1', stored_session_id: 'stored-1' }
    }

    return {}
  })
  agentFolder.mockImplementation(async agentId => `/home/a/Joyfillia/Agents/${agentId}`)
  bindAgentFolders()
  bindChiefChat(null)
  bindNewConversation()
})

const created = () => sent.filter(frame => frame.method === 'session.create')

it('with no folder and no chat yet for the Chief of Staff, the one create names her own folder', async () => {
  const engine = vi.fn()

  startNewConversation(engine)
  await vi.waitFor(() => expect(hostMock.openSession).toHaveBeenCalled())

  expect(engine).not.toHaveBeenCalled()
  expect(created()).toHaveLength(1)
  expect(created()[0]?.params.profile).toBe('default')
  expect(created()[0]?.params.cwd).toBe('/home/a/Joyfillia/Agents/default')
  expect(created()[0]?.params.cwd_explicit).toBe(true)
})

it('inside a Workspace the same call starts a Session in its folder, with no create made here and the Chief left alone', async () => {
  setOpenWorkspace({ agentId: 'frank', folder: '/home/a/Joyfillia/Bakery site' })
  const engine = vi.fn()

  startNewConversation(engine)

  await vi.waitFor(() =>
    expect(hostMock.newChatInFolder).toHaveBeenCalledWith(
      '/home/a/Joyfillia/Bakery site',
      { connectionId: 'local', profile: 'frank' },
      undefined
    )
  )
  expect(engine).not.toHaveBeenCalled()
  expect(sent).toEqual([])
})

it('when the Chief of Staff has no folder of her own, nothing is created and the person is told', async () => {
  agentFolder.mockResolvedValue(null)

  startNewConversation(vi.fn())
  await vi.waitFor(() => expect(hostMock.notify).toHaveBeenCalledWith({ kind: 'error', message: "Couldn't open this conversation" }))

  expect(created()).toEqual([])
})
