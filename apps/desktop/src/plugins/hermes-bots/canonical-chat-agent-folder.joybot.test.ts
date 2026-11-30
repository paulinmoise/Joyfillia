// JOYBOT: brief 275, slice 3, step 3 (the orchestrator's go of 30 November 2026). An Agent's own chat, the Chief of
// Staff's too, is created in the Agent's own folder, which Joyfillia's plugin reads from its add-on and hands in through
// `bindAgentFolder`. With no folder, no conversation is created: the open fails, and the screen that asked says so.
// The mocks are canonical-chat-creation.test.ts's own.
import { beforeEach, expect, it, vi } from 'vitest'

import type { RosterRow } from './types'

const { hostMock, requestForBotMock } = vi.hoisted(() => ({
  hostMock: { openSession: vi.fn(), request: vi.fn() },
  requestForBotMock: vi.fn()
}))

vi.mock('@hermes/plugin-sdk', () => ({ BOT_CHAT_SESSION_HYDRATION_TIMEOUT_MS: 15_000, host: hostMock }))

vi.mock('./routing', () => ({
  backendTargetProfile: (route: { targetProfile?: string } | null, name: string) => route?.targetProfile ?? name,
  botConnectionRoute: () => null,
  botRosterMeta: () => ({}),
  botWorkspaceOwnerKey: (bot: { name?: string } | null) => `bot:${bot?.name || 'default'}`,
  requestForBot: requestForBotMock
}))

vi.mock('./data', () => ({
  $botMeta: { get: () => ({}), set: vi.fn() },
  botMetaKey: (bot: { name?: string }) => bot?.name ?? '',
  botOwner: (owner: RosterRow | string) =>
    typeof owner === 'string'
      ? { bot: { name: owner }, key: owner, name: owner, route: null }
      : { bot: owner, key: owner?.name, name: owner?.name, route: null },
  persistBotMetaSnapshot: vi.fn(),
  saveBotMeta: vi.fn()
}))

vi.mock('./shared', () => ({ getPluginCtx: () => null }))

let sent: { method: string; params: Record<string, unknown> }[]

/** The engine as the Bot Chat meets it; `existing` is a Bot Chat it already has. */
function engine(existing: null | string = null) {
  requestForBotMock.mockImplementation(async (_bot: unknown, method: string, params: Record<string, unknown>) => {
    sent.push({ method, params: params ?? {} })

    if (method === 'session.list') {
      return { sessions: existing ? [{ id: existing, title: 'Bot Chat' }] : [] }
    }

    if (method === 'session.create') {
      return { session_id: 'runtime-1', stored_session_id: 'stored-1' }
    }

    return {}
  })
}

async function loadModule() {
  vi.resetModules()

  return import('./canonical-chat')
}

beforeEach(() => {
  vi.clearAllMocks()
  sent = []
  hostMock.openSession.mockResolvedValue(undefined)
})

const created = () => sent.filter(frame => frame.method === 'session.create')

it('a new Bot Chat is created in its Agent\'s own folder, named as the folder main judges', async () => {
  engine()
  const { bindAgentFolder, createCanonicalChat } = await loadModule()
  const asked: string[] = []

  bindAgentFolder(async agentId => {
    asked.push(agentId)

    return `/home/a/Joyfillia/Agents/${agentId}`
  })

  expect(await createCanonicalChat('default')).toBe('stored-1')
  expect(await createCanonicalChat('frank')).toBe('stored-1')
  expect(asked).toEqual(['default', 'frank'])
  expect(created().map(frame => [frame.params.profile, frame.params.cwd, frame.params.cwd_explicit])).toEqual([
    ['default', '/home/a/Joyfillia/Agents/default', true],
    ['frank', '/home/a/Joyfillia/Agents/frank', true]
  ])
})

it('an Agent with no folder of its own gets no conversation: nothing is created, and the open fails saying why', async () => {
  engine()
  const { bindAgentFolder, createCanonicalChat, openBotCanonicalChat } = await loadModule()

  bindAgentFolder(async () => null)

  const failure = await createCanonicalChat('frank').catch((error: unknown) => error)
  expect(failure).toBeInstanceOf(Error)
  expect((failure as { noAgentFolder?: unknown }).noAgentFolder).toBe(true)
  await expect(openBotCanonicalChat('frank')).rejects.toMatchObject({ noAgentFolder: true })
  expect(created()).toEqual([])
  expect(hostMock.openSession).not.toHaveBeenCalled()
})

it('when Joyfillia\'s add-on cannot be read, nothing is created and the open fails', async () => {
  engine()
  const { bindAgentFolder, createCanonicalChat } = await loadModule()

  bindAgentFolder(async () => {
    throw new Error('the add-on could not be read')
  })

  await expect(createCanonicalChat('frank')).rejects.toThrow('the add-on could not be read')
  expect(created()).toEqual([])
})

it('an Agent\'s Bot Chat already there is opened as it is: its folder is not asked for (until step 4)', async () => {
  engine('old-chat')
  const { bindAgentFolder, openBotCanonicalChat } = await loadModule()
  const resolve = vi.fn(async () => null)

  bindAgentFolder(resolve)

  expect(await openBotCanonicalChat('frank')).toEqual({ openedId: 'old-chat', registryId: 'old-chat' })
  expect(resolve).not.toHaveBeenCalled()
  expect(created()).toEqual([])
})
