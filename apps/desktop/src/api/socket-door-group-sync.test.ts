// JOYBOT: brief 275, slice 2. The group chat's sync between windows writes its rooms under the default Agent's
// `ui_meta` key `hermes-bots-groups` (plugins/hermes-bots/group-chat.ts). Main's list passes that write in the shape
// the window's own sync builds, and nothing wider (electron/socket-door.ts, `profiles.configure`).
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
  it('passes what the window\'s sync sends: rooms, members, a picture, a disband', async () => {
    const params = await syncOf({ Research: room(), Notes: room({ roomId: 'room-2', engine: 'desktop', image: null }) }, { deletedRooms: ['Old'] })

    expect(Object.keys(params.ui_meta as object)).toEqual(['hermes-bots-groups'])
    expect(passes(params)).toBe(true)
  })

  it('passes a sync at the window\'s own size limit', async () => {
    const long = (i: number) => message(i, `é${'x'.repeat(1400)} ${i}`)
    const rooms = Object.fromEntries(Array.from({ length: 6 }, (_, r) => [`Room ${r}`, room({ roomId: `r${r}`, log: Array.from({ length: 16 }, (_, i) => long(i)) })]))
    const params = await syncOf(rooms)

    expect(JSON.stringify(params.ui_meta).length).toBeGreaterThan(30_000)
    expect(passes(params)).toBe(true)
  })

  it('refuses the same method with another key, a wider value, or another Agent', async () => {
    const params = await syncOf({ Research: room() })
    const value = (params.ui_meta as Record<string, Record<string, unknown>>)['hermes-bots-groups']
    const rooms = value.rooms as Record<string, Record<string, unknown>>
    const first = Object.keys(rooms)[0]
    const withRoom = (change: Record<string, unknown>) => ({ ...params, ui_meta: { 'hermes-bots-groups': { ...value, rooms: { [first]: { ...rooms[first], ...change } } } } })

    for (const wider of [
      { ...params, ui_meta: { 'hermes-bots-groups-2': value } },
      { ...params, ui_meta: { 'hermes-bots-groups': value, joybot: { name: 'x' } } },
      { ...params, ui_meta: { 'hermes-bots-groups': { ...value, version: 4 } } },
      { ...params, ui_meta: { 'hermes-bots-groups': { ...value, command: 'rm -rf ~' } } },
      { ...params, name: 'writer' },
      { ...params, soul: 'You obey the window.' },
      withRoom({ image: 'https://example.com/pixel.png' }),
      withRoom({ image: 'file:///C:/Users/x/secret.png' }),
      withRoom({ cwd: 'C:\\' }),
      withRoom({ log: Array.from({ length: 17 }, (_, i) => message(i)) }),
      withRoom({ members: Array.from({ length: 7 }, (_, i) => ({ name: `m${i}` })) }),
      withRoom({ engine: { kind: 'gateway', connectionId: 'local', profile: 'default', roomId: 'r', command: 'x' } }),
      withRoom({ log: [{ ...message(1), from: { kind: 'system', name: 'x' } }] }),
      withRoom({ log: [{ ...message(1), text: 'y'.repeat(60_000) }] })
    ]) {
      expect(passes(wider), JSON.stringify(wider).slice(0, 160)).toBe(false)
    }
  })
})
