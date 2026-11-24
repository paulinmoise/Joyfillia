import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { bindKeysApi, bindKeysVault, type EngineApi, keysApi, type VaultKeys } from './keys'

let api: ReturnType<typeof vi.fn>

beforeEach(() => {
  api = vi.fn()
  bindKeysApi(api as unknown as EngineApi)
})

describe('keysApi', () => {
  it("says an Agent has an email key from the engine's own list, which never carries the key", async () => {
    api.mockResolvedValue({ AGENTMAIL_API_KEY: { is_set: true, redacted_value: '***' }, OTHER: { is_set: true } })

    expect(await keysApi.agentMail('frank')).toBe(true)
    expect(api).toHaveBeenCalledWith({ path: '/api/env', profile: 'frank' })
  })

  it.each([
    ['the key is not on the list', {}],
    ['the key is listed but not set', { AGENTMAIL_API_KEY: { is_set: false } }],
    ['the answer is not a list', null]
  ])('says there is no key when %s', async (_name, answer) => {
    api.mockResolvedValue(answer)

    expect(await keysApi.agentMail('frank')).toBe(false)
  })

  it('hands a typed key to the engine for that Agent only, without the spaces around it', async () => {
    api.mockResolvedValue({ ok: true })

    await keysApi.setAgentMail('frank', '  am_live_abc  ')

    expect(api).toHaveBeenCalledTimes(1)
    expect(api).toHaveBeenCalledWith({
      path: '/api/env',
      method: 'PUT',
      body: { key: 'AGENTMAIL_API_KEY', value: 'am_live_abc' },
      profile: 'frank',
      priority: 'foreground'
    })
  })

  it('names the first Agent as the engine does', async () => {
    api.mockResolvedValue({ ok: true })

    await keysApi.setAgentMail('default', 'am_live_abc')

    expect(api.mock.calls[0][0].profile).toBe('default')
  })

  it('refuses an empty key without calling the engine', async () => {
    await expect(keysApi.setAgentMail('frank', '   ')).rejects.toThrow('empty')

    expect(api).not.toHaveBeenCalled()
  })

  it('fails when the engine does not say the key was saved', async () => {
    api.mockResolvedValue({ ok: false })

    await expect(keysApi.setAgentMail('frank', 'am_live_abc')).rejects.toThrow()
  })

  it('never puts the key in the error it throws', async () => {
    api.mockRejectedValue(new Error('500: could not write am_live_abc'))

    const failure = await keysApi.setAgentMail('frank', 'am_live_abc').catch((error: Error) => error)

    expect(String((failure as Error).message)).not.toContain('am_live_abc')
  })

  it('removes a key for that Agent only', async () => {
    api.mockResolvedValue({ ok: true })

    await keysApi.removeAgentMail('frank')

    expect(api).toHaveBeenCalledWith({
      path: '/api/env',
      method: 'DELETE',
      body: { key: 'AGENTMAIL_API_KEY' },
      profile: 'frank',
      priority: 'foreground'
    })
  })
})

describe('the starter model', () => {
  it('hands the key to the engine for the first Agent, then starts the Company on the low-cost model', async () => {
    api.mockResolvedValue({ ok: true })

    await keysApi.connectStarterModel('  sk-or-v1-abc  ')

    expect(api.mock.calls.map(call => call[0])).toEqual([
      {
        path: '/api/env',
        method: 'PUT',
        body: { key: 'OPENROUTER_API_KEY', value: 'sk-or-v1-abc' },
        profile: 'default',
        priority: 'foreground'
      },
      {
        path: '/api/model/set',
        method: 'POST',
        body: { scope: 'main', provider: 'openrouter', model: 'z-ai/glm-5.3-flash' },
        profile: 'default',
        priority: 'foreground'
      }
    ])
  })

  it('sets no model when the key was not saved', async () => {
    api.mockResolvedValue({ ok: false })

    await expect(keysApi.connectStarterModel('sk-or-v1-abc')).rejects.toThrow()
    expect(api).toHaveBeenCalledTimes(1)
  })

  it('fails when the engine does not take the model', async () => {
    api.mockResolvedValueOnce({ ok: true }).mockResolvedValueOnce({ ok: false, confirm_required: true })

    await expect(keysApi.connectStarterModel('sk-or-v1-abc')).rejects.toThrow()
  })

  it('never repeats the key in a failure, whatever the engine said', async () => {
    api.mockRejectedValue(new Error('could not write sk-or-v1-abc'))

    const failure = await keysApi.connectStarterModel('sk-or-v1-abc').catch((error: Error) => error.message)

    expect(failure).not.toContain('sk-or-v1-abc')
  })

  it('asks the engine nothing for an empty key', async () => {
    await expect(keysApi.connectStarterModel('   ')).rejects.toThrow()
    expect(api).not.toHaveBeenCalled()
  })
})

// Stage 5, phase 7: once an Agent's keys are in the Vault, a typed key goes there and not into the old file.
describe('keys moved into the Vault', () => {
  let vault: { save: ReturnType<typeof vi.fn>; remove: ReturnType<typeof vi.fn>; held: ReturnType<typeof vi.fn> }

  beforeEach(() => {
    vault = { save: vi.fn(), remove: vi.fn(), held: vi.fn() }
    bindKeysVault(vault as unknown as VaultKeys)
    api.mockResolvedValue({ ok: true })
  })

  afterEach(() => {
    bindKeysVault(null)
  })

  it('keeps a typed key in the Vault and writes nothing to the old file when the Vault says it kept it', async () => {
    vault.save.mockResolvedValue('vault')

    await keysApi.setAgentMail('frank', '  am_live_abc  ')
    await keysApi.saveModelKey('OPENAI_API_KEY', 'sk-proj-abc')

    expect(vault.save.mock.calls).toEqual([
      ['frank', 'AGENTMAIL_API_KEY', 'am_live_abc'],
      ['default', 'OPENAI_API_KEY', 'sk-proj-abc']
    ])
    expect(api).not.toHaveBeenCalled()
  })

  it("the starter model's key goes into the Vault, then the Company starts on the low-cost model", async () => {
    vault.save.mockResolvedValue('vault')

    await keysApi.connectStarterModel('sk-or-v1-abc')

    expect(vault.save).toHaveBeenCalledWith('default', 'OPENROUTER_API_KEY', 'sk-or-v1-abc')
    expect(api.mock.calls.map(call => call[0].path)).toEqual(['/api/model/set'])
  })

  it("writes the old file as before when that Agent's keys were never moved", async () => {
    vault.save.mockResolvedValue('file')
    vault.remove.mockResolvedValue('file')

    await keysApi.setAgentMail('frank', 'am_live_abc')
    await keysApi.removeAgentMail('frank')

    expect(api.mock.calls.map(call => [call[0].method, call[0].path, call[0].profile])).toEqual([
      ['PUT', '/api/env', 'frank'],
      ['DELETE', '/api/env', 'frank']
    ])
  })

  it('removes a moved key from the Vault and not from the old file', async () => {
    vault.remove.mockResolvedValue('vault')

    await keysApi.removeModelKey('OPENROUTER_API_KEY')

    expect(vault.remove).toHaveBeenCalledWith('default', 'OPENROUTER_API_KEY')
    expect(api).not.toHaveBeenCalled()
  })

  it.each([
    ['refuses', () => Promise.reject(new Error('403: refused am_live_abc'))],
    ['answers something else', () => Promise.resolve('elsewhere')]
  ])('when the Vault %s, fails without writing the old file and without the key', async (_name, answer) => {
    vault.save.mockImplementation(answer)
    vault.remove.mockImplementation(answer)

    const saved = await keysApi.setAgentMail('frank', 'am_live_abc').catch((error: Error) => error.message)
    const removed = await keysApi.removeAgentMail('frank').catch((error: Error) => error.message)

    expect(saved).toContain('the Vault did not')
    expect(saved).not.toContain('am_live_abc')
    expect(removed).toContain('the Vault did not')
    expect(api).not.toHaveBeenCalled()
  })

  it('says an Agent has an email key when the Vault holds it, and only its name is asked for', async () => {
    api.mockResolvedValue({})
    vault.held.mockResolvedValue(['OPENROUTER_API_KEY', 'AGENTMAIL_API_KEY'])

    expect(await keysApi.agentMail('frank')).toBe(true)
    expect(vault.held).toHaveBeenCalledWith('frank')
  })

  it('says there is no email key when neither the old file nor the Vault has one, or the Vault cannot be asked', async () => {
    api.mockResolvedValue({})
    vault.held.mockResolvedValueOnce(['OPENROUTER_API_KEY']).mockRejectedValueOnce(new Error('down'))

    expect(await keysApi.agentMail('frank')).toBe(false)
    expect(await keysApi.agentMail('frank')).toBe(false)
  })
})
