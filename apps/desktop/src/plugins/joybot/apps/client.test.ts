import { beforeEach, describe, expect, it, vi } from 'vitest'

const call = vi.hoisted(() => vi.fn())

vi.mock('../brain/api', () => ({ call }))

import { appsApi, AppsError, bindAppsEngine, type ConnectedApp, httpsHost } from './client'

const engine = vi.fn()

const WIRE = {
  entry: 'joybot_address_3',
  kind: 'address',
  name: 'Notes',
  address: 'https://notes.example/mcp',
  level: 'write',
  ask_changes: true,
  agents: ['teta'],
  actions: [
    { tool: 'list_pages', read_only: true, reads: true, on: true, asks: true },
    { tool: 'pay_invoice', read_only: false, reads: false, on: true, asks: true }
  ],
  spends: ['pay_invoice'],
  shown: { list_pages: 'list_pages', pay_invoice: 'pay_invoice' },
  signed_in: { teta: true },
  added_at: '2026-11-23T08:00:00Z',
  saved_at: '2026-11-23T08:00:00Z',
  paused_in: []
}

const refused = (status: number, detail: unknown) => new Error(`POST /api/plugins/joybot/apps: ${status}: ${JSON.stringify({ detail })}`)

/** The engine's own routes as each call reached them: path, method, Agent. */
const engineCalls = () => engine.mock.calls.map(([request]) => [request.path, request.method ?? 'GET', request.profile])

beforeEach(() => {
  call.mockReset()
  engine.mockReset()
  engine.mockResolvedValue({ ok: true })
  bindAppsEngine(engine)
})

describe('appsApi.list', () => {
  it('reads each app with its actions, what spends and who is signed in', async () => {
    call.mockResolvedValue({ apps: [WIRE] })
    const [app] = await appsApi.list()

    expect(call).toHaveBeenCalledWith('/apps')
    expect(app.level).toBe('write')
    expect(app.signedIn).toEqual({ teta: true })
    expect(app.actions.map(one => [one.tool, one.reads, one.spends])).toEqual([
      ['list_pages', true, false],
      ['pay_invoice', false, true]
    ])
  })

  it.each([
    ['no list', {}],
    ['an entry name not Joyfillia’s', { apps: [{ ...WIRE, entry: 'notes' }] }],
    ['a level it does not know', { apps: [{ ...WIRE, level: 'admin' }] }],
    ['an action without its marks', { apps: [{ ...WIRE, actions: [{ tool: 'x' }] }] }]
  ])('refuses an answer it cannot read: %s', async (_name, answer) => {
    call.mockResolvedValue(answer)
    await expect(appsApi.list()).rejects.toBeInstanceOf(AppsError)
  })
})

/** The add-on's doors as each call reached them: path, method, body. */
const doorCalls = () => call.mock.calls.map(([path, opts]) => [path, opts?.method ?? 'GET', opts?.body])

/** Answers each door: the app for the apps doors, a refusal for the connector of one Agent. */
function doors(app: unknown, failFor: null | string = null) {
  call.mockImplementation(async (path: string, opts?: { method: string; body?: { agent?: string } }) => {
    if (path.endsWith('/connectors') && opts?.body?.agent === failFor) {
      throw refused(502, "Joyfillia could not write this app into the Agent's settings. Nothing of it was left there.")
    }

    return path.includes('/connectors') ? { ok: true } : opts?.method === 'DELETE' ? { removed: 'x' } : { app }
  })
}

describe('appsApi.add', () => {
  it('adds through the apps door, then has the add-on write the connector for each allowed Agent', async () => {
    doors({ ...WIRE, agents: ['teta', 'mutoni'], actions: [], spends: [], shown: {} })
    await appsApi.add({ name: ' Notes ', address: 'https://notes.example/mcp', agents: ['teta', 'mutoni'], signsIn: true })

    expect(doorCalls()).toEqual([
      ['/apps', 'POST', { kind: 'address', name: 'Notes', address: 'https://notes.example/mcp', agents: ['teta', 'mutoni'] }],
      ['/apps/joybot_address_3/connectors', 'POST', { agent: 'teta', signs_in: true }],
      ['/apps/joybot_address_3/connectors', 'POST', { agent: 'mutoni', signs_in: true }]
    ])
    expect(engine).not.toHaveBeenCalled()
  })

  it('takes back what it wrote and removes the app when one Agent’s write fails', async () => {
    doors({ ...WIRE, agents: ['teta', 'mutoni'] }, 'mutoni')

    await expect(appsApi.add({ name: 'Notes', address: 'https://notes.example/mcp', agents: ['teta', 'mutoni'], signsIn: false })).rejects.toMatchObject({
      refusal: "Joyfillia could not write this app into the Agent's settings. Nothing of it was left there."
    })
    expect(doorCalls()).toContainEqual(['/apps/joybot_address_3/connectors/remove', 'POST', { agent: 'teta' }])
    expect(doorCalls()).toContainEqual(['/apps/joybot_address_3/connectors/remove', 'POST', { agent: 'mutoni' }])
    expect(doorCalls().at(-1)).toEqual(['/apps/joybot_address_3', 'DELETE', undefined])
  })

  it('shows the door’s refusal of an address in the door’s own words, and writes nothing', async () => {
    const words = 'Joyfillia cannot add an app at this address: only an https address is taken.'

    call.mockRejectedValue(refused(422, words))

    await expect(appsApi.add({ name: 'x', address: 'http://x.example/', agents: ['teta'], signsIn: false })).rejects.toMatchObject({ refusal: words })
    expect(call).toHaveBeenCalledTimes(1)
  })

  it('does not repeat a refusal that holds a sign it cannot show', async () => {
    call.mockRejectedValue(refused(422, 'bad\u202eword'))
    await expect(appsApi.add({ name: 'x', address: 'https://x.example/', agents: [], signsIn: false })).rejects.toMatchObject({ refusal: null })
  })
})

describe('appsApi.save', () => {
  const before: ConnectedApp = {
    entry: 'joybot_address_3',
    kind: 'address',
    name: 'Notes',
    address: 'https://notes.example/mcp',
    level: 'read',
    askChanges: true,
    agents: ['teta', 'stella'],
    actions: [],
    signedIn: { teta: true, stella: false },
    addedAt: '',
    savedAt: ''
  }

  it('changes the rules first, then the connector goes for an Agent taken off and comes for one added', async () => {
    doors({ ...WIRE, agents: ['teta', 'mutoni'] })
    await appsApi.save(before, { agents: ['teta', 'mutoni'], level: 'write', actions: [{ tool: 'list_pages', readOnly: true, on: true, asks: true }] })

    expect(doorCalls()).toEqual([
      [
        '/apps/joybot_address_3',
        'PUT',
        { level: 'write', agents: ['teta', 'mutoni'], actions: [{ tool: 'list_pages', read_only: true, on: true, asks: true }] }
      ],
      ['/apps/joybot_address_3/connectors/remove', 'POST', { agent: 'stella' }],
      // How it signs in is the add-on's to read from what is written: the screen does not guess.
      ['/apps/joybot_address_3/connectors', 'POST', { agent: 'mutoni' }]
    ])
  })

  it('takes an Agent whose connector could not be written back off the list, and says so', async () => {
    doors({ ...WIRE, agents: ['teta', 'stella', 'mutoni', 'ganza'] }, 'ganza')

    await expect(appsApi.save(before, { agents: ['teta', 'stella', 'mutoni', 'ganza'] })).rejects.toMatchObject({
      refusal: "Joyfillia could not write this app into the Agent's settings. Nothing of it was left there."
    })
    expect(doorCalls()).toContainEqual(['/apps/joybot_address_3/connectors/remove', 'POST', { agent: 'mutoni' }])
    expect(doorCalls()).toContainEqual(['/apps/joybot_address_3/connectors/remove', 'POST', { agent: 'ganza' }])
    expect(doorCalls().at(-1)).toEqual([
      '/apps/joybot_address_3',
      'PUT',
      { name: 'Notes', level: 'read', ask_changes: true, agents: ['teta', 'stella'], actions: [] }
    ])
  })

  it('a failed save takes back the level, the switch, the name and the actions too: only a narrowing stays', async () => {
    const saved = { ...before, actions: [{ tool: 'list_pages', shown: 'list_pages', readOnly: true, reads: true, spends: false, on: true, asks: true }] }

    doors({ ...WIRE, agents: ['teta', 'ganza'] }, 'ganza')

    await expect(
      appsApi.save(saved, { name: 'Other', level: 'everything', askChanges: false, agents: ['teta', 'ganza'], actions: [] })
    ).rejects.toBeInstanceOf(AppsError)
    expect(doorCalls()).toContainEqual(['/apps/joybot_address_3/connectors/remove', 'POST', { agent: 'stella' }])
    expect(doorCalls().at(-1)).toEqual([
      '/apps/joybot_address_3',
      'PUT',
      {
        name: 'Notes',
        level: 'read',
        ask_changes: true,
        agents: ['teta'],
        actions: [{ tool: 'list_pages', read_only: true, on: true, asks: true }]
      }
    ])
  })

  it('writes no connector for Mail, which runs inside Joyfillia', async () => {
    doors({ ...WIRE, entry: 'joybot_mail_1', kind: 'mail', address: null, agents: ['mutoni'] })
    await appsApi.save({ ...before, entry: 'joybot_mail_1', kind: 'mail', address: null }, { agents: ['mutoni'] })
    expect(call).toHaveBeenCalledTimes(1)
  })
})

describe('appsApi.remove', () => {
  const app = { entry: 'joybot_address_3', kind: 'address', address: 'https://n.example/', agents: ['teta'] } as ConnectedApp

  it('takes the connector out of each Agent, then removes the app', async () => {
    doors(WIRE)
    await appsApi.remove(app)
    expect(doorCalls()).toEqual([
      ['/apps/joybot_address_3/connectors/remove', 'POST', { agent: 'teta' }],
      ['/apps/joybot_address_3', 'DELETE', undefined]
    ])
  })

  it('leaves the app in place when a connector could not be taken out', async () => {
    call.mockRejectedValueOnce(refused(502, 'no'))
    await expect(appsApi.remove(app)).rejects.toBeInstanceOf(AppsError)
    expect(call).toHaveBeenCalledTimes(1)
  })
})

describe('appsApi.signIn', () => {
  it('hands on an https address with its host, from the engine’s sign-in for that Agent', async () => {
    engine.mockResolvedValue({ flow_id: 'f1', status: 'authorization_required', authorization_url: 'https://auth.notes.example/authorize?x=1' })

    expect(await appsApi.signIn('joybot_address_3', 'teta')).toEqual({
      flowId: 'f1',
      url: 'https://auth.notes.example/authorize?x=1',
      host: 'auth.notes.example'
    })
    expect(engineCalls()).toEqual([['/api/mcp/servers/joybot_address_3/auth', 'POST', 'teta']])
  })

  it.each(['http://auth.example/', 'javascript:alert(1)', 'file:///C:/x', 'https://user:pw@auth.example/', null])(
    'refuses %s and cancels the flow',
    async url => {
      engine.mockResolvedValueOnce({ flow_id: 'f1', status: 'authorization_required', authorization_url: url }).mockResolvedValue({ ok: true })
      await expect(appsApi.signIn('joybot_address_3', 'teta')).rejects.toBeInstanceOf(AppsError)
      expect(engineCalls()).toContainEqual(['/api/mcp/oauth/flows/f1', 'DELETE', undefined])
    }
  )

  it('hands on the address it parsed, the one whose host it shows, never the raw string', async () => {
    engine.mockResolvedValue({ flow_id: 'f1', status: 'authorization_required', authorization_url: 'https://AUTH.example/a b?x=1#top' })

    expect(await appsApi.signIn('joybot_address_3', 'teta')).toEqual({ flowId: 'f1', url: 'https://auth.example/a%20b?x=1#top', host: 'auth.example' })
  })

  it('reads how the sign-in went', async () => {
    engine.mockResolvedValueOnce({ status: 'approved' }).mockResolvedValueOnce({ status: 'error', error: 'x' }).mockResolvedValueOnce({ status: 'authorization_required' })
    expect(await appsApi.signInState('f1')).toBe('done')
    expect(await appsApi.signInState('f1')).toBe('failed')
    expect(await appsApi.signInState('f1')).toBe('waiting')
  })
})

describe('the other doors', () => {
  it('reads the catalogue, what an app offers and what was done', async () => {
    call.mockResolvedValueOnce({ entries: [{ name: 'Calendar', description: 'Days.', address: 'https://cal.example/', signs_in: true }] })
    expect(await appsApi.catalog()).toEqual([{ name: 'Calendar', description: 'Days.', address: 'https://cal.example/', signsIn: true }])

    call.mockResolvedValueOnce({ tools: [{ tool: 'send', shown: 'send', description: '', read_only: false, reads: false, spends: false, on: false }] })
    expect(await appsApi.offered('joybot_address_3', 'teta')).toEqual([
      { tool: 'send', shown: 'send', description: '', readOnly: false, reads: false, spends: false, on: false }
    ])
    expect(call).toHaveBeenLastCalledWith('/apps/joybot_address_3/offered', { method: 'POST', body: { agent: 'teta' } })

    call.mockResolvedValueOnce({ calls: [{ tool: 't', shown: 't', agent: 'teta', session_id: 's', call_id: 'c', at: '2026-11-24T18:30:00Z', outcome: 'allowed' }] })
    expect((await appsApi.calls('joybot_address_3'))[0].agent).toBe('teta')
  })

  it('httpsHost takes only https', () => {
    expect(httpsHost('https://a.example:8443/x')).toBe('a.example:8443')
    expect(httpsHost('http://a.example/')).toBeNull()
  })
})
