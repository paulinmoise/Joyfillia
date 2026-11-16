import { beforeEach, describe, expect, it, vi } from 'vitest'

import { bindKeysApi, type EngineApi, keysApi } from './keys'

let api: ReturnType<typeof vi.fn>

beforeEach(() => {
  api = vi.fn()
  bindKeysApi(api as unknown as EngineApi)
})

describe('keysApi', () => {
  it("says an Agent has an email key from the engine's own list, which never carries the key", async () => {
    api.mockResolvedValue({ AGENTMAIL_API_KEY: { is_set: true, redacted_value: '***' }, OTHER: { is_set: true } })

    expect(await keysApi.agentMail('keza')).toBe(true)
    expect(api).toHaveBeenCalledWith({ path: '/api/env', profile: 'keza' })
  })

  it.each([
    ['the key is not on the list', {}],
    ['the key is listed but not set', { AGENTMAIL_API_KEY: { is_set: false } }],
    ['the answer is not a list', null]
  ])('says there is no key when %s', async (_name, answer) => {
    api.mockResolvedValue(answer)

    expect(await keysApi.agentMail('keza')).toBe(false)
  })

  it('hands a typed key to the engine for that Agent only, without the spaces around it', async () => {
    api.mockResolvedValue({ ok: true })

    await keysApi.setAgentMail('keza', '  am_live_abc  ')

    expect(api).toHaveBeenCalledTimes(1)
    expect(api).toHaveBeenCalledWith({
      path: '/api/env',
      method: 'PUT',
      body: { key: 'AGENTMAIL_API_KEY', value: 'am_live_abc' },
      profile: 'keza',
      priority: 'foreground'
    })
  })

  it('names the first Agent as the engine does', async () => {
    api.mockResolvedValue({ ok: true })

    await keysApi.setAgentMail('default', 'am_live_abc')

    expect(api.mock.calls[0][0].profile).toBe('default')
  })

  it('refuses an empty key without calling the engine', async () => {
    await expect(keysApi.setAgentMail('keza', '   ')).rejects.toThrow('empty')

    expect(api).not.toHaveBeenCalled()
  })

  it('fails when the engine does not say the key was saved', async () => {
    api.mockResolvedValue({ ok: false })

    await expect(keysApi.setAgentMail('keza', 'am_live_abc')).rejects.toThrow()
  })

  it('never puts the key in the error it throws', async () => {
    api.mockRejectedValue(new Error('500: could not write am_live_abc'))

    const failure = await keysApi.setAgentMail('keza', 'am_live_abc').catch((error: Error) => error)

    expect(String((failure as Error).message)).not.toContain('am_live_abc')
  })

  it('removes a key for that Agent only', async () => {
    api.mockResolvedValue({ ok: true })

    await keysApi.removeAgentMail('keza')

    expect(api).toHaveBeenCalledWith({
      path: '/api/env',
      method: 'DELETE',
      body: { key: 'AGENTMAIL_API_KEY' },
      profile: 'keza',
      priority: 'foreground'
    })
  })
})
