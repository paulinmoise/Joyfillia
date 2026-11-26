import { beforeEach, describe, expect, it, vi } from 'vitest'

const call = vi.hoisted(() => vi.fn())

vi.mock('../brain/api', () => ({ call }))

import { shown, UNSHOWN, vaultApi, VaultError } from './vault'

/** A made-up value: it must reach the add-on's door and nowhere else. */
const PLANTED = 'zz-planted-9f3c1e-not-a-real-key'

const WIRE = {
  name: 'Delivery service key',
  kind: 'key',
  host: 'api.delivery.example',
  command_name: 'VAULT_DELIVERY_SERVICE_KEY',
  workspace_ids: [2],
  yes_agents: [],
  added_at: '2026-11-24T08:00:00Z',
  changed_at: '2026-11-24T08:00:00Z'
}

/** How the desktop bridge reports a refused call. */
const refused = (status: number, detail: unknown) => new Error(`POST /api/plugins/joybot/vault/add: ${status}: ${JSON.stringify({ detail })}`)

beforeEach(() => {
  call.mockReset()
})

describe('vaultApi', () => {
  it('lists the names, in the shapes the screens use', async () => {
    call.mockResolvedValue({ entries: [WIRE] })

    expect(await vaultApi.list()).toEqual([
      {
        name: 'Delivery service key',
        kind: 'key',
        host: 'api.delivery.example',
        commandName: 'VAULT_DELIVERY_SERVICE_KEY',
        workspaceIds: [2],
        yesAgents: [],
        addedAt: '2026-11-24T08:00:00Z',
        changedAt: '2026-11-24T08:00:00Z'
      }
    ])
    expect(call).toHaveBeenCalledWith('/vault')
  })

  it.each([
    ['not an object', null],
    ['no list', {}],
    ['an entry with no name', { entries: [{ ...WIRE, name: '' }] }],
    ['a kind it does not know', { entries: [{ ...WIRE, kind: 'token' }] }],
    ['a Workspace that is not a number', { entries: [{ ...WIRE, workspace_ids: ['2'] }] }]
  ])('refuses an answer it cannot read: %s', async (_name, answer) => {
    call.mockResolvedValue(answer)

    await expect(vaultApi.list()).rejects.toBeInstanceOf(VaultError)
  })

  it('never shows a field an answer should not have, such as a value', async () => {
    call.mockResolvedValue({ entries: [{ ...WIRE, value: PLANTED }] })

    expect(JSON.stringify(await vaultApi.list())).not.toContain(PLANTED)
  })

  it('sends a key with its host to the add door, and only there', async () => {
    call.mockResolvedValue({ entry: WIRE })

    const entry = await vaultApi.add({ name: 'Delivery service key', kind: 'key', value: PLANTED, host: 'api.delivery.example' })

    expect(call).toHaveBeenCalledTimes(1)
    expect(call).toHaveBeenCalledWith('/vault/add', {
      method: 'POST',
      body: { name: 'Delivery service key', kind: 'key', value: PLANTED, host: 'api.delivery.example' }
    })
    expect(JSON.stringify(entry)).not.toContain(PLANTED)
  })

  it('sends a saved login with its site and the name signed in with', async () => {
    call.mockResolvedValue({ entry: { ...WIRE, kind: 'login', host: 'shop.example' } })

    await vaultApi.add({ name: 'Shop admin', kind: 'login', value: PLANTED, host: 'shop.example', username: 'moses' })

    expect(call.mock.calls[0][1].body).toEqual({ name: 'Shop admin', kind: 'login', value: PLANTED, host: 'shop.example', username: 'moses' })
  })

  it('sends a password with no host and no username', async () => {
    call.mockResolvedValue({ entry: { ...WIRE, kind: 'password', host: null } })

    await vaultApi.add({ name: 'Till', kind: 'password', value: PLANTED, host: 'shop.example', username: 'moses' })

    expect(call.mock.calls[0][1].body).toEqual({ name: 'Till', kind: 'password', value: PLANTED })
  })

  it('sends a key with no host without one', async () => {
    call.mockResolvedValue({ entry: { ...WIRE, host: null } })

    await vaultApi.add({ name: 'Any key', kind: 'key', value: PLANTED, host: '  ' })

    expect(call.mock.calls[0][1].body).toEqual({ name: 'Any key', kind: 'key', value: PLANTED })
  })

  it('refuses an empty value without calling the door', async () => {
    await expect(vaultApi.add({ name: 'Any key', kind: 'key', value: '' })).rejects.toBeInstanceOf(VaultError)
    await expect(vaultApi.change('Any key', 'key', { value: '' })).rejects.toBeInstanceOf(VaultError)

    expect(call).not.toHaveBeenCalled()
  })

  it('changes a value under its name, on the change door', async () => {
    call.mockResolvedValue({ entry: WIRE })

    await vaultApi.change('Delivery service key', 'key', { value: PLANTED, host: 'api.delivery.example' })

    expect(call).toHaveBeenCalledWith('/vault/change', {
      method: 'POST',
      body: { name: 'Delivery service key', value: PLANTED, host: 'api.delivery.example' }
    })
  })

  it("sends a key's emptied site as empty, and no site when none is given (review 217)", async () => {
    call.mockResolvedValue({ entry: WIRE })

    await vaultApi.change('Delivery service key', 'key', { value: PLANTED, host: '  ' })
    await vaultApi.change('Delivery service key', 'key', { value: PLANTED })

    expect(call.mock.calls[0][1].body).toStrictEqual({ name: 'Delivery service key', value: PLANTED, host: '' })
    expect(call.mock.calls[1][1].body).toStrictEqual({ name: 'Delivery service key', value: PLANTED })
  })

  it("gives the door's own refusal and never the bridge's message", async () => {
    call.mockRejectedValue(refused(422, 'That name is already in the Vault.'))

    const failure = await vaultApi.add({ name: 'Delivery service key', kind: 'key', value: PLANTED }).catch((error: unknown) => error)

    expect(failure).toBeInstanceOf(VaultError)
    expect((failure as VaultError).message).toBe('That name is already in the Vault.')
  })

  // The Vault's review fixes (b28cb264fc8): a request that is not JSON is 415, one too long is 413.
  it.each([
    [413, 'That request is too long for the Vault.'],
    [415, 'The Vault takes requests from the app only.'],
    [422, 'A site is a plain name of letters, digits and hyphens.']
  ])("gives the door's own words for a %s", async (status, detail) => {
    call.mockRejectedValue(refused(status, detail))

    const failure = (await vaultApi.add({ name: 'K', kind: 'login', value: PLANTED, host: 'shop.example.' }).catch((error: unknown) => error)) as VaultError

    expect(failure.refusal).toBe(detail)
  })

  it("does not take a 500's text as the add-on's words", async () => {
    call.mockRejectedValue(refused(500, 'Internal Server Error'))

    const failure = (await vaultApi.remove('K').catch((error: unknown) => error)) as VaultError

    expect(failure.refusal).toBeNull()
  })

  it('gives a fixed sentence when the failure says nothing it can read, and keeps nothing of it', async () => {
    call.mockRejectedValue(new Error(`bridge failed while sending ${PLANTED}`))

    const failure = (await vaultApi.add({ name: 'K', kind: 'key', value: PLANTED }).catch((error: unknown) => error)) as VaultError

    expect(failure).toBeInstanceOf(VaultError)
    expect(failure.refusal).toBeNull()
    expect(JSON.stringify({ message: failure.message, stack: failure.stack, cause: String(failure.cause) })).not.toContain(PLANTED)
  })

  it("does not repeat a refusal that would hold the value (the door never writes one, but the screen won't trust it)", async () => {
    call.mockRejectedValue(refused(422, `Refused: ${PLANTED}`))

    const failure = (await vaultApi.add({ name: 'K', kind: 'key', value: PLANTED }).catch((error: unknown) => error)) as VaultError

    expect(failure.message).not.toContain(PLANTED)
    expect(failure.refusal).toBeNull()
  })

  it("does not repeat a change door's refusal that would hold the value", async () => {
    call.mockRejectedValue(refused(422, `Refused: ${PLANTED}`))

    const failure = (await vaultApi.change('K', 'key', { value: PLANTED }).catch((error: unknown) => error)) as VaultError

    expect(failure.message).not.toContain(PLANTED)
    expect(failure.refusal).toBeNull()
  })

  it.each([
    ['a sign that turns the text around', 'Shop\u202Egnp.exe'],
    ['a sign that cannot be seen', 'Open\u200BRouter key'],
    ['a control character', 'Key\u0007'],
    ['a line break of its own', 'Key\u2028two']
  ])('draws a placeholder in place of text with %s', (_name, text) => {
    expect(shown(text)).toBe(UNSHOWN)
  })

  it.each([['plain words', 'Delivery service key'], ['other alphabets', 'Café Kigali 東京'], ['markup, which is only text', '<img src=x onerror=alert(1)>']])(
    'draws %s as they are',
    (_name, text) => {
      expect(shown(text)).toBe(text)
    }
  )

  it("does not take a refusal with a sign that turns the text around as the add-on's words", async () => {
    call.mockRejectedValue(refused(422, 'Refused \u202Eereh'))

    const failure = (await vaultApi.remove('K').catch((error: unknown) => error)) as VaultError

    expect(failure.refusal).toBeNull()
  })

  it('removes, chooses names for a Workspace and takes back a yes, on their doors', async () => {
    call.mockResolvedValueOnce({ ok: true })
    await vaultApi.remove('Delivery service key')
    expect(call).toHaveBeenLastCalledWith('/vault/remove', { method: 'POST', body: { name: 'Delivery service key' } })

    call.mockResolvedValueOnce({ chosen: ['Delivery service key'] })
    expect(await vaultApi.choose(2, ['Delivery service key'])).toEqual(['Delivery service key'])
    expect(call).toHaveBeenLastCalledWith('/vault/choose', { method: 'POST', body: { workspace_id: 2, names: ['Delivery service key'] } })

    call.mockResolvedValueOnce({ ok: true })
    await vaultApi.takeBack('Shop admin', 'teta')
    expect(call).toHaveBeenLastCalledWith('/vault/take-back', { method: 'POST', body: { name: 'Shop admin', agent_id: 'teta' } })
  })

  it('fails a door that does not say it was done', async () => {
    call.mockResolvedValue({ ok: false })

    await expect(vaultApi.remove('K')).rejects.toBeInstanceOf(VaultError)
  })

  // Brief 158's doors: keys-from-before answers {left, in_vault}; move and put-back answer {ok, steps, refreshed}.
  describe('keys from before (phase 7)', () => {
    it('counts the keys still in the older file', async () => {
      call.mockResolvedValue({ left: 3, in_vault: 0 })

      expect(await vaultApi.keysFromBefore()).toEqual({ state: 'left', count: 3 })
      expect(call).toHaveBeenCalledWith('/vault/keys-from-before')
    })

    it('says all are in the Vault only when none is left and some are in the Vault', async () => {
      call.mockResolvedValue({ left: 0, in_vault: 4 })

      expect(await vaultApi.keysFromBefore()).toEqual({ state: 'moved' })
    })

    it('says nothing was found when neither place holds a key', async () => {
      call.mockResolvedValue({ left: 0, in_vault: 0 })

      expect(await vaultApi.keysFromBefore()).toEqual({ state: 'none' })
    })

    it.each([
      ['the door is not there', () => call.mockRejectedValue(refused(404, 'Not Found'))],
      ['an answer it cannot read', () => call.mockResolvedValue({ left: 'none', in_vault: 0 })],
      ['no count of the Vault', () => call.mockResolvedValue({ left: 0 })],
      ['a count below nothing', () => call.mockResolvedValue({ left: -1, in_vault: 2 })],
      ['no answer', () => call.mockResolvedValue(null)]
    ])('cannot tell, and never says "moved", when %s', async (_name, arrange) => {
      arrange()

      expect(await vaultApi.keysFromBefore()).toEqual({ state: 'unknown' })
    })

    it('moves them and gives every step, by name, on its door', async () => {
      call.mockResolvedValue({
        ok: false,
        steps: [
          { agent: 'default', key: 'OPENROUTER_API_KEY', moved: true, why: '' },
          { agent: 'frank', key: 'AGENTMAIL_API_KEY', moved: false, why: 'The Vault did not give the same key back.' }
        ],
        refreshed: true
      })

      expect(await vaultApi.moveKeys()).toEqual({
        ok: false,
        refreshed: true,
        steps: [
          { agent: 'default', key: 'OPENROUTER_API_KEY', moved: true, why: '' },
          { agent: 'frank', key: 'AGENTMAIL_API_KEY', moved: false, why: 'The Vault did not give the same key back.' }
        ]
      })
      expect(call).toHaveBeenLastCalledWith('/vault/move', { method: 'POST', body: {} })
    })

    it('puts them back on its door', async () => {
      call.mockResolvedValue({ ok: true, steps: [], refreshed: false })

      expect(await vaultApi.putKeysBack()).toEqual({ ok: true, steps: [], refreshed: false })
      expect(call).toHaveBeenLastCalledWith('/vault/put-back', { method: 'POST', body: {} })
    })

    it.each([
      ['no list of steps', { ok: true, refreshed: true }],
      ['a step without a name', { ok: true, steps: [{ agent: 'default', moved: true, why: '' }], refreshed: true }],
      ['ok said without every step done', { ok: true, steps: [{ agent: 'a', key: 'K', moved: false, why: 'no' }], refreshed: true }],
      ['no word on the refresh', { ok: true, steps: [] }]
    ])('refuses a move answer with %s', async (_name, answer) => {
      call.mockResolvedValue(answer)

      await expect(vaultApi.moveKeys()).rejects.toBeInstanceOf(VaultError)
    })
  })
})
