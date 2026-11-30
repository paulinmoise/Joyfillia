// JOYBOT: brief 275, slice 2. The group chat's sync between windows wrote its rooms under the default Agent's
// `ui_meta` key `hermes-bots-groups` (plugins/hermes-bots/group-chat.ts). The Owner's ruling of 30 November 2026 took
// its rule off main's list again: Joyfillia no longer sends it (plugin.tsx, group-chat.ts), and main refuses it.
import { beforeEach, describe, expect, it, vi } from 'vitest'

import type * as groupChat from '@/plugins/hermes-bots/group-chat'
import { createGroupGateway, drain, runTimersInline, scriptedStorage } from '@/plugins/hermes-bots/group-test-utils'
import type { GroupChat } from '@/plugins/hermes-bots/types'

import { socketDoorPass } from '../../electron/socket-door'

const { host } = vi.hoisted(() => ({ host: {} as Record<string, unknown> }))

vi.mock('@hermes/plugin-sdk', async () => {
  const { pluginSdkMock } = await import('@/plugins/hermes-bots/group-test-utils')

  return pluginSdkMock(host)
})

const PNG = `data:image/png;base64,${'iVBORw0KGgo'.repeat(40)}`

/** What the window's sync sends for these rooms: the params of its last `profiles.configure`. */
async function syncOf(rooms: Record<string, unknown>, options: { deletedRooms?: string[] } = {}) {
  vi.resetModules()
  const gateway = createGroupGateway()

  for (const key of Object.keys(host)) {
    delete host[key]
  }

  Object.assign(host, gateway.host)
  const [chat, shared] = await Promise.all([import('@/plugins/hermes-bots/group-chat'), import('@/plugins/hermes-bots/shared')])
  shared.setPluginCtx(scriptedStorage(gateway.storage))
  ;(chat as typeof groupChat).$groupChats.set(rooms as unknown as Record<string, GroupChat>)
  chat.scheduleGroupChatServerSync(chat.$groupChats.get(), { changedRooms: Object.keys(rooms), ...options })
  await drain(() => gateway.rpcFor('profiles.configure').length < 1, 80)

  return gateway.rpcFor('profiles.configure').at(-1)!.params as Record<string, unknown>
}

const frame = (params: unknown) => JSON.stringify({ jsonrpc: '2.0', id: 9, method: 'profiles.configure', params })
const passes = (params: unknown) => socketDoorPass(frame(params)).answer.listed

const message = (i: number, text = `line ${i}`) => ({
  at: 1000 + i,
  from: i % 2 ? { kind: 'member', name: 'Ada', source: 'local:ada' } : { kind: 'user', name: 'You' },
  id: `w:${i}`,
  text,
  thread: `t${i % 3}`
})

const room = (overrides: Record<string, unknown> = {}) => ({
  log: Array.from({ length: 30 }, (_, i) => message(i)),
  members: [
    { name: 'Ada', handle: 'ada', connectionId: 'local', connectionKind: 'local', connectionLabel: 'This computer' },
    { name: 'Bob', handle: 'bob', sourceScoped: true, hermesHandleTaken: true }
  ],
  roomId: 'room-1',
  engine: { kind: 'gateway', connectionId: 'local', profile: 'default', roomId: 'room-1' },
  holdDetection: false,
  image: PNG,
  sessions: {},
  syncRevision: 4,
  watermarks: {},
  ...overrides
})

beforeEach(() => {
  runTimersInline()
})

describe('the group chat sync through main\'s list', () => {
  it('is refused, in the shape the window\'s own sync builds', async () => {
    const params = await syncOf({ Research: room(), Notes: room({ roomId: 'room-2', engine: 'desktop', image: null }) }, { deletedRooms: ['Old'] })

    expect(Object.keys(params.ui_meta as object)).toEqual(['hermes-bots-groups'])
    expect(passes(params)).toBe(false)
  })
})
