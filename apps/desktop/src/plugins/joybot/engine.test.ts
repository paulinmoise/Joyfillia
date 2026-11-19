import { describe, expect, it } from 'vitest'

import { type EngineLiveSession, type EngineProfile, toProfileRows } from './engine'

const SECONDS = 1_800_000_000
const rows = (profiles: EngineProfile[], live: EngineLiveSession[] = []) => toProfileRows(profiles, live)
const only = (profile: EngineProfile, live: EngineLiveSession[] = []) => rows([profile], live).rows[0]

describe('toProfileRows', () => {
  it('converts the engine’s seconds to milliseconds', () => {
    expect(only({ name: 'frank', last_session: { id: 's1', last_active: SECONDS } }).lastActiveAt).toBe(SECONDS * 1000)
  })

  it('takes the newest of its conversations and workers as the last sign of life', () => {
    const row = only({
      name: 'frank',
      canonical_session: { id: 'c1', last_active: SECONDS + 5 },
      last_session: { id: 's1', last_active: SECONDS + 60 },
      worker_session: { id: 'w1', last_active: SECONDS + 30 }
    })

    expect(row.lastActiveAt).toBe((SECONDS + 60) * 1000)
  })

  it('reports the worker’s own last report separately', () => {
    const row = only({ name: 'frank', last_session: { id: 's1', last_active: SECONDS + 60 }, worker_session: { id: 'w1', last_active: SECONDS } })

    expect(row.workerActiveAt).toBe(SECONDS * 1000)
    expect(only({ name: 'frank', last_session: { id: 's1', last_active: SECONDS } }).workerActiveAt).toBeNull()
  })

  it('has no times when the Agent has never done anything', () => {
    const row = only({ name: 'frank' })

    expect(row.lastActiveAt).toBeNull()
    expect(row.workerActiveAt).toBeNull()
    expect(row.busy).toBe(false)
  })

  it('previews its own conversation first, then its latest one', () => {
    expect(only({ name: 'frank', canonical_session: { id: 'c1', preview: 'From the chat' }, last_session: { id: 's1', preview: 'Other' } }).lastMessagePreview).toBe('From the chat')
    expect(only({ name: 'frank', canonical_session: { id: 'c1', preview: '' }, last_session: { id: 's1', preview: 'Other' } }).lastMessagePreview).toBe('Other')
    expect(only({ name: 'frank' }).lastMessagePreview).toBeNull()
  })

  it('points at the newest link of its conversation', () => {
    expect(only({ name: 'frank', canonical_session: { id: 'c1', resolved_id: 'c9' } }).chatSessionId).toBe('c9')
    expect(only({ name: 'frank', canonical_session: { id: 'c1' } }).chatSessionId).toBe('c1')
    expect(only({ name: 'frank' }).chatSessionId).toBeNull()
  })

  it('carries name, display name and saved details through untouched', () => {
    const meta = { joybot: { mascot: 'teta' } }
    const row = only({ name: 'frank', display_name: 'Frank', ui_meta: meta })

    expect(row.name).toBe('frank')
    expect(row.display_name).toBe('Frank')
    expect(row.ui_meta).toBe(meta)
  })

  it('is busy while one of its conversations is working or starting', () => {
    const profile: EngineProfile = { name: 'frank', canonical_session: { id: 'c1', resolved_id: 'c9' }, last_session: { id: 's1' } }

    expect(only(profile, [{ session_key: 'c9', status: 'working' }]).busy).toBe(true)
    expect(only(profile, [{ session_key: 's1', status: 'starting' }]).busy).toBe(true)
    expect(only(profile, [{ session_key: 'c1', status: 'idle' }]).busy).toBe(false)
    expect(only(profile, [{ session_key: 'someone-else', status: 'working' }]).busy).toBe(false)
  })

  it('lists who is waiting for the Owner', () => {
    const result = rows(
      [
        { name: 'frank', canonical_session: { id: 'c1' } },
        { name: 'teta', last_session: { id: 't1' } }
      ],
      [
        { session_key: 't1', status: 'waiting' },
        { session_key: 'c1', status: 'working' },
        { session_key: 'unknown', status: 'waiting' }
      ]
    )

    expect([...result.waiting]).toEqual(['teta'])
    expect(result.rows.find(row => row.name === 'teta')?.busy).toBe(false)
  })

  it('ignores conversations with no id and rows with odd values', () => {
    const profile = { name: 'frank', canonical_session: null, last_session: { preview: 12 }, worker_session: { last_active: 'soon' } } as unknown as EngineProfile

    expect(() => only(profile, [{ session_key: '', status: 'working' }])).not.toThrow()
    expect(only(profile, [{ session_key: '', status: 'working' }]).busy).toBe(false)
    expect(only(profile).lastMessagePreview).toBeNull()
    expect(only(profile).workerActiveAt).toBeNull()
  })
})
