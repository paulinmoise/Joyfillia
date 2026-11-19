/**
 * GWIZABOT: the first Agent is tagged @gbot. The engine's own word for it is
 * still 'hermes' (it tells Agents so, and resolves only that), so a typed or
 * Agent-written @hermes keeps reaching the first Agent, and what goes to the
 * engine's own resolvers stays the engine's word.
 */

import { describe, expect, it, vi } from 'vitest'

import {
  botHandle,
  botMentionTag,
  claimDefaultHandles,
  engineBotHandle,
  mentionNameForms,
  resolveRosterMentions
} from './data'
import { parseGroupChatMentions } from './group-rounds'
import type { GroupMember, RosterRow } from './types'

vi.mock('@hermes/plugin-sdk', async () => {
  const { atom } = await import('nanostores')

  return {
    atom,
    host: { request: vi.fn(), state: { connectionId: { get: () => 'local' }, profile: { get: () => 'default' } } },
    queryClient: { invalidateQueries: vi.fn() },
    useQuery: vi.fn(),
    useValue: vi.fn()
  }
})

vi.mock('./shared', () => ({ getPluginCtx: () => null, ID: 'hermes-bots' }))

const rows = (names: string[]) => claimDefaultHandles(names.map(name => ({ name }) as RosterRow))

describe('the @gbot handle', () => {
  it('names the first Agent @gbot, whatever handle an older row or room stored for it', () => {
    expect(botHandle('default')).toBe('gbot')
    expect(botHandle('default', { handle: 'hermes', name: 'default' })).toBe('gbot')
    expect(botHandle('default', { handle: 'gbot', name: 'default' })).toBe('gbot')
    expect(botMentionTag({ name: 'default' } as RosterRow)).toBe('gbot')
    expect(botHandle('keza')).toBe('keza')
  })

  it('a typed @gbot reaches the first Agent', () => {
    const found = resolveRosterMentions('@gbot ping', rows(['default', 'keza']), { name: 'keza' })

    expect(found.map(row => row.name)).toEqual(['default'])
  })

  it('an @hermes written by an Agent, as the engine taught it, still reaches the first Agent', () => {
    const found = resolveRosterMentions('@hermes ping', rows(['default', 'keza']), { name: 'keza' })

    expect(found.map(row => row.name)).toEqual(['default'])
  })

  it('an Agent really named gbot keeps @gbot, and the first Agent answers to @default', () => {
    const roster = rows(['default', 'gbot', 'keza'])
    const byName = Object.fromEntries(roster.map(row => [row.name, botHandle(row.name, row)]))

    expect(byName).toEqual({ default: 'default', gbot: 'gbot', keza: 'keza' })
    expect(resolveRosterMentions('@gbot ping', roster, { name: 'keza' }).map(row => row.name)).toEqual(['gbot'])
    expect(resolveRosterMentions('@default ping', roster, { name: 'keza' }).map(row => row.name)).toEqual(['default'])
  })

  it('an Agent renamed "GwizaApp" cannot take the first Agent its tag', () => {
    expect(mentionNameForms('GwizaApp')).toEqual([])
  })

  it('gives the engine its own word for the first Agent', () => {
    expect(engineBotHandle('default')).toBe('hermes')
    expect(engineBotHandle('default', { handle: 'gbot', name: 'default' })).toBe('hermes')
    expect(engineBotHandle('default', { hermesHandleTaken: true, name: 'default' })).toBe('default')
    expect(engineBotHandle('keza')).toBe('keza')
    expect(engineBotHandle('default', { handle: 'default-vera', name: 'default' })).toBe('default-vera')
  })
})

describe('@gbot in a group chat', () => {
  const members: GroupMember[] = [{ name: 'default' }, { name: 'keza' }]

  it.each(['@gbot', '@hermes'])('%s reaches the first Agent alone', tag => {
    const { everyone, mentioned } = parseGroupChatMentions(`${tag} what do you think?`, members)

    expect(everyone).toBe(false)
    expect([...mentioned]).toHaveLength(1)
    expect(String([...mentioned][0])).toContain('default')
  })
})

describe('an Agent the Owner renamed in GwizaBot', () => {
  const renamed = [
    { name: 'default' },
    { name: 'keza', ui_meta: { gwizabot: { name: '셀린 / Celine' } } },
    { name: 'teta', ui_meta: { gwizabot: { name: '셀린' } } }
  ] as RosterRow[]

  it('is tagged by the part of its name a tag can hold, and still by its id', () => {
    expect(botMentionTag(renamed[1])).toBe('celine')
    expect(resolveRosterMentions('@celine ping', renamed, { name: 'default' }).map(row => row.name)).toEqual(['keza'])
    expect(resolveRosterMentions('@keza ping', renamed, { name: 'default' }).map(row => row.name)).toEqual(['keza'])
  })

  it('keeps its id as its tag when the name has nothing a tag can hold', () => {
    expect(botMentionTag(renamed[2])).toBe('teta')
  })
})
