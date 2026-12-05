import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { act, cleanup, render, renderHook } from '@testing-library/react'
import { type ReactNode } from 'react'
import { afterEach, beforeEach, describe, expect, it, type Mock, vi } from 'vitest'

// What the engine and Hermes's own parts answer, set per test.
const world = vi.hoisted(() => ({
  roster: { data: { profiles: [] as Record<string, unknown>[] }, isError: false, isPending: false },
  live: { data: [] as { session_key: string; status: string }[] | undefined, isError: false },
  realQuery: false,
  open: null as unknown as Mock<(...args: unknown[]) => Promise<null | { openedId: string; registryId: string }>>,
  soulFor: null as unknown as Mock<(name: string, role: string) => Promise<string>>,
  workspaces: [] as { id: number; memberIds: string[] }[],
  saveWorkspace: null as unknown as Mock<(id: number, change: { memberIds: string[] }) => Promise<unknown>>,
  keys: {
    agentMail: null as unknown as Mock<(id: string) => Promise<boolean>>,
    removeAgentMail: null as unknown as Mock<(id: string) => Promise<void>>,
    connectStarterModel: null as unknown as Mock<(key: string) => Promise<void>>,
    checkStarterKey: null as unknown as Mock<(key: string) => Promise<string>>
  },
  attachAgents: null as unknown as Mock<() => Promise<unknown>>,
  noteAttach: null as unknown as Mock<(report: unknown) => void>,
  soul: null as unknown as Mock<(agentId: string) => Promise<{ text: string; replace: boolean; current: boolean }>>,
  missions: {
    start: null as unknown as Mock<(asked: unknown) => Promise<unknown>>,
    accept: null as unknown as Mock<(id: number) => Promise<unknown>>,
    sendBack: null as unknown as Mock<(id: number) => Promise<unknown>>
  },
  search: ''
}))

vi.mock('@hermes/plugin-sdk', async () => {
  const { atom } = await import('nanostores')
  const { useStore } = await import('@nanostores/react')
  const tanstack = await import('@tanstack/react-query')

  return {
    atom,
    useValue: useStore,
    // The real one where a test reads through it (useStoredConversation); the running-conversations query elsewhere.
    useQuery: (options: Parameters<typeof tanstack.useQuery>[0]) => (world.realQuery ? tanstack.useQuery(options) : world.live),
    host: {
      state: {
        gateway: atom('open'),
        connectionId: atom('local'),
        focusedStoredSessionId: atom<null | string>(null),
        focusedSessionId: atom<null | string>(null),
        busy: atom(false),
        awaitingResponse: atom(false)
      },
      request: vi.fn(),
      sessionRecord: vi.fn(),
      archiveSessionIn: vi.fn(async () => {}),
      composer: { submit: vi.fn(() => true), setDraft: vi.fn(async () => true) },
      notify: vi.fn(),
      navigate: vi.fn()
    }
  }
})

vi.mock('../hermes-bots/data', () => ({ useRoster: () => world.roster, cachedUnionRoster: () => world.roster.data }))
vi.mock('../hermes-bots/canonical-chat', () => ({ openBotCanonicalChat: (...args: unknown[]) => world.open(...args) }))
vi.mock('./brain/api', () => ({
  brainApi: {
    attachAgents: () => world.attachAgents(),
    summary: async () => ({ reachable: true, workspaces: world.workspaces }),
    saveWorkspace: (id: number, change: { memberIds: string[] }) => world.saveWorkspace(id, change)
  }
}))
vi.mock('./staff/api', () => ({
  staffApi: {
    soul: (agentId: string) => world.soul(agentId),
    soulFor: (name: string, role: string) => world.soulFor(name, role)
  }
}))
vi.mock('./settings/keys', () => ({
  keysApi: {
    agentMail: (id: string) => world.keys.agentMail(id),
    removeAgentMail: (id: string) => world.keys.removeAgentMail(id),
    connectStarterModel: (key: string) => world.keys.connectStarterModel(key),
    checkStarterKey: (key: string) => world.keys.checkStarterKey(key)
  }
}))
vi.mock('./brain/useBrain', () => ({ noteAttach: (report: unknown) => world.noteAttach(report) }))
vi.mock('../hermes-bots/roster-pane', () => ({ BotsPane: () => <button data-bots-pane type="button" /> }))
vi.mock('react-router', () => ({ useLocation: () => ({ pathname: '/home', search: world.search }) }))
vi.mock('./missions/api', () => ({
  missionsApi: {
    start: (asked: unknown) => world.missions.start(asked),
    accept: (id: number) => world.missions.accept(id),
    sendBack: (id: number) => world.missions.sendBack(id)
  },
  saidWhy: () => null
}))

import { host as sdkHost } from '@hermes/plugin-sdk'

import * as hermes from './hermes'

const START = new Date(2026, 10, 16, 9, 0, 0)
const seconds = (date: Date) => date.getTime() / 1000

interface Settable<T> {
  set: (value: T) => void
}

interface MockHost {
  state: {
    gateway: Settable<string>
    focusedStoredSessionId: Settable<null | string>
    focusedSessionId: Settable<null | string>
    busy: Settable<boolean>
    awaitingResponse: Settable<boolean>
  }
  composer: { submit: ReturnType<typeof vi.fn>; setDraft: ReturnType<typeof vi.fn> }
  notify: ReturnType<typeof vi.fn>
  request: ReturnType<typeof vi.fn>
}

const host = sdkHost as unknown as MockHost

/** The conversation `c-1` is on screen and connected, as it is once Hermes has finished opening it. */
function conversationConnected() {
  host.state.focusedStoredSessionId.set('c-1')
  host.state.focusedSessionId.set('runtime-1')
}

beforeEach(() => {
  vi.useFakeTimers()
  vi.setSystemTime(START)
  world.roster = { data: { profiles: [] }, isError: false, isPending: false }
  world.live = { data: [], isError: false }
  world.realQuery = false
  world.open = vi.fn(async () => ({ openedId: 'c-1', registryId: 'c-1' }))
  world.attachAgents = vi.fn(async () => ({ attached: [], unchanged: [], failed: [] }))
  world.noteAttach = vi.fn()
  // An Agent whose own text is the Owner's writing: nothing more happens after a save.
  world.soul = vi.fn(async () => ({ text: '', replace: false, current: false }))
  world.soulFor = vi.fn(async () => '# Ganza')
  world.workspaces = [{ id: 3, memberIds: ['frank'] }]
  world.saveWorkspace = vi.fn(async () => ({}))
  world.keys.agentMail = vi.fn(async () => false)
  world.keys.removeAgentMail = vi.fn(async () => {})
  world.missions.start = vi.fn(async () => ({ mission: { id: 3, lead: 'frank' }, brief: 'JoyBot: the Owner gives you Mission 3…' }))
  world.missions.accept = vi.fn(async () => ({ mission: { id: 3, lead: 'frank' }, brief: 'The Owner accepted Mission 3…' }))
  world.missions.sendBack = vi.fn(async () => ({ mission: { id: 3, lead: 'frank' }, brief: 'The Owner sent Mission 3 back…' }))
  world.search = ''
  host.state.gateway.set('open')
  host.state.focusedStoredSessionId.set(null)
  host.state.focusedSessionId.set(null)
  host.state.busy.set(false)
  host.state.awaitingResponse.set(false)
  // A message box that takes the message: the conversation starts working at once.
  host.composer.submit.mockReset().mockImplementation(() => {
    host.state.awaitingResponse.set(true)

    return true
  })
  host.composer.setDraft.mockClear()
  host.notify.mockClear()
})

afterEach(() => {
  cleanup()
  vi.useRealTimers()
})

describe('useAgents', () => {
  // Kept first: the adapter remembers the first time the engine answers, and every later test reaches it.
  it('is starting while the engine has never answered', () => {
    host.state.gateway.set('connecting')

    expect(renderHook(() => hermes.useAgents()).result.current.reach).toBe('connecting')
  })

  it('stops calling an Agent "working" once its worker has gone quiet, even if the engine keeps answering the same', async () => {
    world.roster.data = { profiles: [{ name: 'frank', worker_session: { id: 'w1', last_active: seconds(START) - 10 } }] }

    const { result } = renderHook(() => hermes.useAgents())

    expect(result.current.agents[0].state).toBe('working')

    act(() => {
      vi.advanceTimersByTime(3 * 60_000)
    })

    expect(result.current.agents[0].state).toBe('idle')
  })

  it('does not claim to be ready when who is working or waiting cannot be read', async () => {
    world.roster.data = { profiles: [{ name: 'frank' }] }
    world.live = { data: undefined, isError: true }


    expect(renderHook(() => hermes.useAgents()).result.current.reach).toBe('lost')
  })

  it('reads a reconnect after a good start as lost, not as starting', async () => {
    world.roster.data = { profiles: [{ name: 'frank' }] }

    const { result } = renderHook(() => hermes.useAgents())

    expect(result.current.reach).toBe('ready')

    act(() => host.state.gateway.set('connecting'))

    expect(result.current.reach).toBe('lost')
    expect(result.current.agents).toHaveLength(1)
  })

  it("leaves out Agents served from another computer and rows the engine can't serve", async () => {
    world.roster.data = {
      profiles: [{ name: 'frank' }, { name: 'far', remoteSource: 'office-pc' }, { name: 'gone', ghost: true }, { name: 'off', unserved: true }]
    }


    expect(renderHook(() => hermes.useAgents()).result.current.agents.map(a => a.id)).toEqual(['frank'])
  })

  it('shows the first profile as the Chief of Staff', async () => {
    world.roster.data = { profiles: [{ name: 'default' }] }

    const [chief] = renderHook(() => hermes.useAgents()).result.current.agents

    expect(chief).toMatchObject({ name: 'Stella', role: 'Chief of Staff', mascot: 'stella' })
  })
})

describe('connecting Agents to the Brain', () => {
  it('connects every Agent once each time the engine becomes reachable', () => {
    world.roster.data = { profiles: [{ name: 'frank' }] }
    // Start from "not reachable", whatever earlier tests left behind.
    host.state.gateway.set('connecting')
    const first = renderHook(() => hermes.useAgents())

    world.attachAgents.mockClear()
    act(() => host.state.gateway.set('open'))
    renderHook(() => hermes.useAgents())
    first.rerender()

    expect(world.attachAgents).toHaveBeenCalledTimes(1)

    act(() => host.state.gateway.set('connecting'))
    act(() => host.state.gateway.set('open'))

    expect(world.attachAgents).toHaveBeenCalledTimes(2)
  })
})

describe('RosterKeeper', () => {
  // Hermes's roster pane also keeps conversation state up to date. It runs here, unseen.
  it('hides the roster from sight, focus and clicks', () => {
    const { container } = render(<hermes.RosterKeeper />)
    const keeper = container.firstElementChild as HTMLElement

    expect(keeper.querySelector('[data-bots-pane]')).toBeTruthy()
    expect(keeper.hidden).toBe(true)
    expect(keeper.getAttribute('aria-hidden')).toBe('true')
    expect(keeper.hasAttribute('inert')).toBe(true)
  })
})

describe('openAgentChat', () => {
  it("hands Hermes the Agent's roster row, which it needs to avoid starting a second conversation", async () => {
    const row = { name: 'frank', canonical_session: { id: 'c-1' } }

    world.roster.data = { profiles: [row] }


    await hermes.openAgentChat('frank')

    expect(world.open).toHaveBeenCalledWith(row)
  })

  // The walk of 5 December 2026 ("New Session" left the window on the old chat). "New Session" has just archived
  // Frank's chat, but the roster read before the archive still names it as his (canonical_session). With that pointer,
  // Hermes finds no "Bot Chat" by name and asks the engine about the pointer by `session.info`, which main refuses (not
  // on the list since 30 November): it then fails closed and opens nothing. The archive is the engine's own answer.
  it("opens a new chat, not the one just archived, while the roster still names that one as the Agent's", async () => {
    world.roster.data = {
      profiles: [
        { name: 'frank', canonical_session: { id: 'local-5a922a', resolved_id: 'local-5a922a' }, display_name: 'Frank' },
        { name: 'teta', canonical_session: { id: 'c-teta' } }
      ]
    }

    await hermes.openAgentChat('frank', 'local-5a922a')

    expect(world.open).toHaveBeenCalledWith({ name: 'frank', canonical_session: null, display_name: 'Frank' })
  })

  it("keeps the roster's pointer when it names another chat than the one archived", async () => {
    const row = { name: 'frank', canonical_session: { id: 'c-new' } }
    world.roster.data = { profiles: [row] }

    await hermes.openAgentChat('frank', 'local-5a922a')
    expect(world.open).toHaveBeenLastCalledWith(row)

    // By the lineage tip too: the Agent's chat on screen is the tip (engine.ts `chatSessionId`).
    const tip = { name: 'frank', canonical_session: { id: 'c-root', resolved_id: 'local-5a922a' } }
    world.roster.data = { profiles: [tip] }

    await hermes.openAgentChat('frank', 'local-5a922a')
    expect(world.open).toHaveBeenLastCalledWith({ name: 'frank', canonical_session: null })
  })

  it('fails when the conversation does not open', async () => {
    world.open = vi.fn(async () => null)


    await expect(hermes.openAgentChat('frank')).rejects.toThrow()
  })
})

describe('sendToChiefOfStaff', () => {
  it("opens the Chief of Staff's conversation and sends there, by its id", async () => {
    conversationConnected()

    await hermes.sendToChiefOfStaff('Find three cake sellers')

    expect(world.open).toHaveBeenCalledWith('default')
    expect(host.composer.submit).toHaveBeenCalledWith('c-1', 'Find three cake sellers')
  })

  // A first-ever conversation is on screen a few seconds before it is connected.
  // Its message box takes a send in that gap and drops it without a word.
  it('holds the message while the conversation is on screen but not yet connected', async () => {
    host.state.focusedStoredSessionId.set('c-1')

    const sent = hermes.sendToChiefOfStaff('hello')

    await vi.advanceTimersByTimeAsync(3_000)
    expect(host.composer.submit).not.toHaveBeenCalled()

    host.state.focusedSessionId.set('runtime-1')
    await vi.advanceTimersByTimeAsync(500)
    await sent

    expect(host.composer.submit).toHaveBeenCalledTimes(1)
    expect(host.composer.submit).toHaveBeenCalledWith('c-1', 'hello')
  })

  it('does not send into another conversation that happens to be connected', async () => {
    host.state.focusedStoredSessionId.set('someone-else')
    host.state.focusedSessionId.set('runtime-9')

    const sent = hermes.sendToChiefOfStaff('hello')
    const outcome = expect(sent).rejects.toThrow()

    await vi.advanceTimersByTimeAsync(60_000)
    await outcome

    expect(host.composer.submit).not.toHaveBeenCalled()
  })

  it('tells the Owner and keeps the words when the message box says yes and nothing goes out', async () => {
    conversationConnected()
    host.composer.submit.mockReset().mockReturnValue(true)

    const sent = hermes.sendToChiefOfStaff('hello')
    const outcome = expect(sent).rejects.toThrow()

    await vi.advanceTimersByTimeAsync(10_000)
    await outcome

    expect(host.composer.submit).toHaveBeenCalledTimes(1)
    expect(host.composer.setDraft).toHaveBeenCalledWith('c-1', 'hello')
    expect(host.notify).toHaveBeenCalledWith({ kind: 'error', message: "That didn't send. Try again." })
  })

  it('counts a reply that has already finished by the time it looks', async () => {
    conversationConnected()
    // The whole turn happens inside the send: working, then done.
    host.composer.submit.mockReset().mockImplementation(() => {
      host.state.busy.set(true)
      host.state.busy.set(false)

      return true
    })

    await hermes.sendToChiefOfStaff('hello')

    expect(host.notify).not.toHaveBeenCalled()
  })

  it('tells the Owner and keeps the words when the conversation will not take them', async () => {
    conversationConnected()
    host.composer.submit.mockReset().mockReturnValue(false)

    const sent = hermes.sendToChiefOfStaff('hello')
    const outcome = expect(sent).rejects.toThrow()

    await vi.advanceTimersByTimeAsync(60_000)
    await outcome

    expect(host.composer.setDraft).toHaveBeenCalledWith('c-1', 'hello')
    expect(host.notify).toHaveBeenCalledWith({ kind: 'error', message: "That didn't send. Try again." })
  })
})

describe('answerApproval', () => {
  const request = sdkHost.request as unknown as Mock<(method: string, params: Record<string, unknown>, timeoutMs?: number) => Promise<unknown>>

  const waitingRequest = (over: Record<string, unknown> = {}) => ({
    id: '7',
    callId: 't1',
    agentId: 'frank',
    sessionId: 's1',
    kind: 'email' as const,
    summary: 'Email to anna@example.com: Quote',
    to: 'anna@example.com',
    subject: 'Quote',
    body: 'Dear Anna',
    command: 'agentmail send',
    askedAt: '2026-11-16T00:10:00Z',
    outcome: null,
    decidedAt: null,
    ...over
  })

  const card = (who: string) => `JoyBot: sending outside\n${who}\nSubject: Quote\nDear Anna`

  /** A card as Hermes lists it: its own id and the text, whose last line names the request it is for. */
  const waitingCard = (requestId: string, number: string, who = 'Email to anna@example.com') => ({
    request_id: requestId,
    description: `${card(who)}\nRequest ${number}`
  })

  beforeEach(() => {
    request.mockReset()
  })

  it("answers the Agent's waiting request by its own id, in the Agent's conversation", async () => {
    request.mockImplementation(async method =>
      method === 'approval.pending'
        ? { approvals: [waitingCard('p1', '7')] }
        : { status: 'resolved', prompt_id: 'p1' }
    )

    expect(await hermes.answerApproval(waitingRequest(), 'once')).toBe(true)

    expect(request.mock.calls[0].slice(0, 2)).toEqual(['approval.pending', { session_id: 's1', profile: 'frank' }])
    expect(request.mock.calls[1].slice(0, 2)).toEqual([
      'approval.respond',
      { session_id: 's1', request_id: 'p1', choice: 'once', profile: 'frank' }
    ])
  })

  it('gives the answer a full approval wait, not the usual few seconds', async () => {
    request.mockImplementation(async method =>
      method === 'approval.pending' ? { approvals: [waitingCard('p1', '7')] } : { status: 'resolved' }
    )

    await hermes.answerApproval(waitingRequest(), 'deny')

    expect(request.mock.calls[1][2]).toBeGreaterThanOrEqual(60_000)
  })

  it('names no Agent for the first Agent, as Hermes expects', async () => {
    request.mockImplementation(async method =>
      method === 'approval.pending' ? { approvals: [waitingCard('p1', '7')] } : { status: 'resolved' }
    )

    await hermes.answerApproval(waitingRequest({ agentId: 'default' }), 'once')

    expect(request.mock.calls[0][1]).toEqual({ session_id: 's1', profile: undefined })
  })

  it('answers a request to change something outside a Workspace\'s folder in the same way', async () => {
    request.mockImplementation(async method =>
      method === 'approval.pending'
        ? { approvals: [{ request_id: 'f1', description: "JoyBot: outside the Workspace's folder\nChange C:\\notes.txt\nRequest 7" }] }
        : { status: 'resolved' }
    )

    expect(await hermes.answerApproval(waitingRequest(), 'deny')).toBe(true)
    expect(request.mock.calls[1][1]).toEqual({ session_id: 's1', request_id: 'f1', choice: 'deny', profile: 'frank' })
  })

  // Brief 140: the two new first lines are answered like the two the app knew.
  it.each([
    ["a plugin's action", "JoyBot: a plugin's action\nThe plugin card-box: add_card\nWorkspace: Zz check\nInput: {}\nRequest 7"],
    ['a publish', 'JoyBot: publishing a copy\nPublish a copy to a link anyone can open\nA copy of 1 file or folder from Zz check: notes.txt.\nRequest 7']
  ])('answers a request for %s in the same way', async (_kind, description) => {
    request.mockImplementation(async method =>
      method === 'approval.pending' ? { approvals: [{ request_id: 'k1', description }] } : { status: 'resolved' }
    )

    expect(await hermes.answerApproval(waitingRequest(), 'once')).toBe(true)
    expect(request.mock.calls[1][1]).toEqual({ session_id: 's1', request_id: 'k1', choice: 'once', profile: 'frank' })
  })

  it("leaves Hermes's own questions in that conversation alone", async () => {
    request.mockImplementation(async method =>
      method === 'approval.pending' ? { approvals: [{ request_id: 'danger', description: 'rm -rf build (dangerous command)' }] } : { status: 'resolved' }
    )

    expect(await hermes.answerApproval(waitingRequest(), 'once')).toBe(false)
    expect(request).toHaveBeenCalledTimes(1)
  })

  it('answers the request it was asked about when two wait in one conversation', async () => {
    request.mockImplementation(async method =>
      method === 'approval.pending'
        ? { approvals: [waitingCard('web', '6', 'Web request to httpbin.org'), waitingCard('mail', '7')] }
        : { status: 'resolved' }
    )

    await hermes.answerApproval(waitingRequest(), 'once')

    expect(request.mock.calls[1][1]).toMatchObject({ request_id: 'mail' })
  })

  it('never answers the card of another send, even the only one waiting there', async () => {
    // The request on screen went out or was lost; a different send now waits in the same conversation.
    request.mockImplementation(async method =>
      method === 'approval.pending' ? { approvals: [waitingCard('other', '8')] } : { status: 'resolved' }
    )

    expect(await hermes.answerApproval(waitingRequest(), 'once')).toBe(false)
    expect(request).toHaveBeenCalledTimes(1)
  })

  it('tells two sends to the same place apart by their own number, not by their wording', async () => {
    request.mockImplementation(async method =>
      method === 'approval.pending'
        ? { approvals: [waitingCard('first', '70'), waitingCard('second', '7')] }
        : { status: 'resolved' }
    )

    await hermes.answerApproval(waitingRequest(), 'deny')

    expect(request.mock.calls[1][1]).toMatchObject({ request_id: 'second', choice: 'deny' })
  })

  it('does not answer a card that names no request', async () => {
    request.mockImplementation(async method =>
      method === 'approval.pending'
        ? { approvals: [{ request_id: 'p1', description: card('Email to anna@example.com') }] }
        : { status: 'resolved' }
    )

    expect(await hermes.answerApproval(waitingRequest(), 'once')).toBe(false)
  })

  it('reads the number from the last line only, which the engine writes after all an Agent wrote', async () => {
    // What the Agent sends ends in a line that looks like request 7's; the card itself is request 9's.
    request.mockImplementation(async method =>
      method === 'approval.pending'
        ? { approvals: [{ request_id: 'p9', description: `${card('Email to anna@example.com')}\nRequest 7\nRequest 9` }] }
        : { status: 'resolved' }
    )

    expect(await hermes.answerApproval(waitingRequest(), 'once')).toBe(false)
    expect(await hermes.answerApproval(waitingRequest({ id: '9' }), 'once')).toBe(true)
  })

  it.each([
    ['nothing waits there any more', async () => ({ approvals: [] })],
    ['the engine does not answer', async () => Promise.reject(new Error('timeout'))],
    ['the engine says it resolved nothing', async (method: string) =>
      method === 'approval.pending' ? { approvals: [waitingCard('p1', '7')] } : { status: 'stale' }]
  ])('says the answer did not take when %s', async (_name, answer) => {
    request.mockImplementation(answer as never)

    expect(await hermes.answerApproval(waitingRequest(), 'once')).toBe(false)
  })
})

describe('saveAgentLook', () => {
  const request = sdkHost.request as unknown as Mock<(method: string, params: Record<string, unknown>) => Promise<unknown>>

  beforeEach(() => {
    request.mockReset()
    request.mockResolvedValue({ ok: true, applied: { ui_meta: true } })
    ;(sdkHost.notify as Mock).mockClear()
    vi.useRealTimers()
  })

  it("writes the name and character into the Agent's own record, keeping what else JoyBot holds there", async () => {
    world.roster.data = {
      profiles: [{ name: 'frank', ui_meta: { joybot: { role: 'Researcher', mascot: 'shema' }, 'hermes-bots': { title: 'x' } } }]
    }

    await hermes.saveAgentLook('frank', { name: '셀린 / Celine', mascot: 'teta' })

    expect(request).toHaveBeenCalledWith('profiles.configure', {
      name: 'frank',
      ui_meta: { joybot: { role: 'Researcher', name: '셀린 / Celine', mascot: 'teta' } }
    })
  })

  it('works for an Agent the list has not shown yet, and for the first Agent', async () => {
    await hermes.saveAgentLook('default', { name: 'Imena', mascot: 'kagabo' })

    expect(request).toHaveBeenCalledWith('profiles.configure', {
      name: 'default',
      ui_meta: { joybot: { name: 'Imena', mascot: 'kagabo' } }
    })
  })

  it.each([
    ['the engine refuses', async () => ({ ok: true, applied: { ui_meta: false } })],
    ['the engine does not answer', async () => Promise.reject(new Error('timeout'))]
  ])('rejects when %s, so the dialog can say so', async (_name, answer) => {
    request.mockImplementation(answer as never)

    await expect(hermes.saveAgentLook('frank', { name: 'Celine', mascot: 'teta' })).rejects.toBeTruthy()
  })

  it('keeps the role the Owner typed with the name and character', async () => {
    await hermes.saveAgentLook('frank', { name: 'Celine', mascot: 'teta', role: 'Researcher for the bakery' })

    expect(request).toHaveBeenCalledWith('profiles.configure', {
      name: 'frank',
      ui_meta: { joybot: { name: 'Celine', mascot: 'teta', role: 'Researcher for the bakery' } }
    })
  })

  it('then tells the Agent who it now is, and asks its standing conversation to take that up', async () => {
    world.soul.mockResolvedValue({ text: '# Celine', replace: true, current: false })
    request.mockImplementation(async method =>
      method === 'cli.exec' ? { blocked: false, code: 0, output: '{}' } : { ok: true, applied: { ui_meta: true, soul: true } }
    )

    await hermes.saveAgentLook('frank', { name: 'Celine', mascot: 'teta' })

    await vi.waitFor(() => expect(request).toHaveBeenCalledWith('profiles.configure', { name: 'frank', soul: '# Celine' }))
    expect(request).toHaveBeenCalledWith('cli.exec', { argv: ['-p', 'frank', 'sessions', 'refresh-prompts', '--json'] })
    expect(world.soul).toHaveBeenCalledWith('frank')
    expect(sdkHost.notify).not.toHaveBeenCalled()
  })

  it('says so when the look was saved and the Agent could not be told', async () => {
    world.soul.mockRejectedValue(new Error('offline'))

    await hermes.saveAgentLook('frank', { name: 'Celine', mascot: 'teta' })

    await vi.waitFor(() =>
      expect(sdkHost.notify).toHaveBeenCalledWith({
        kind: 'error',
        message: 'Saved, but Celine could not be told who it now is. Save again to retry.'
      })
    )
  })

  it.each([
    ['the command was blocked', { blocked: true, code: -1, output: '' }],
    ['the command failed', { blocked: false, code: 1, output: 'No session' }]
  ])('does not write the text when %s', async (_name, answer) => {
    world.soul.mockResolvedValue({ text: '# Celine', replace: true, current: false })
    request.mockImplementation(async method => (method === 'cli.exec' ? answer : { ok: true, applied: { ui_meta: true, soul: true } }))

    expect(await hermes.tellAgentWhoItIs('frank')).toBe('failed')
    expect(request).not.toHaveBeenCalledWith('profiles.configure', { name: 'frank', soul: '# Celine' })
  })

  it("leaves the Owner's own text alone and says nothing", async () => {
    await hermes.saveAgentLook('frank', { name: 'Celine', mascot: 'teta' })
    await vi.waitFor(() => expect(world.soul).toHaveBeenCalled())

    expect(request).toHaveBeenCalledTimes(1)
    expect(sdkHost.notify).not.toHaveBeenCalled()
  })

  it('shows the new look at once, before the list of Agents is read again', async () => {
    world.roster.data = { profiles: [{ name: 'frank' }] }
    const { result } = renderHook(() => hermes.useAgents())

    await act(async () => {
      await hermes.saveAgentLook('frank', { name: 'Celine', mascot: 'teta' })
    })

    expect(result.current.agents.find(agent => agent.id === 'frank')).toMatchObject({ name: 'Celine', mascot: 'teta' })
  })
})

describe('hireAgent', () => {
  const request = sdkHost.request as unknown as Mock<(method: string, params: Record<string, unknown>) => Promise<unknown>>
  const GANZA = { id: 'ganza', name: 'Ganza', role: 'Writer', mascot: 'ganza' as const, workspaceId: 3 }

  beforeEach(() => {
    vi.useRealTimers()
    request.mockReset()
    request.mockImplementation(async method =>
      method === 'setup.runtime_check' ? { ok: false } : { ok: true, applied: { ui_meta: true } }
    )
  })

  it('creates the Agent told who it is, with no command of its own left on the PC', async () => {
    expect(await hermes.hireAgent(GANZA)).toEqual({ ok: true, greeted: false, reason: 'no-model' })

    expect(world.soulFor).toHaveBeenCalledWith('Ganza', 'Writer')
    expect(request).toHaveBeenCalledWith('profiles.create', { name: 'ganza', description: 'Writer', soul: '# Ganza', no_alias: true })
    expect(request).toHaveBeenCalledWith('profiles.configure', {
      name: 'ganza',
      ui_meta: { joybot: { name: 'Ganza', role: 'Writer', mascot: 'ganza', finished: false, hiring: { workspaceId: 3 } } }
    })
    expect(request).toHaveBeenLastCalledWith('setup.runtime_check', { profile: 'ganza' })
    expect(world.attachAgents).toHaveBeenCalled()
  })

  it('writes the finished record whole, so nothing of the hiring is left in it', async () => {
    await hermes.hireAgent(GANZA)

    expect(request).toHaveBeenCalledWith('profiles.configure', {
      name: 'ganza',
      ui_meta: { joybot: { name: 'Ganza', role: 'Writer', mascot: 'ganza' } }
    })
  })

  it("removes the email key a new Agent inherits from the first Agent's keys", async () => {
    world.keys.agentMail.mockResolvedValue(true)

    await hermes.hireAgent(GANZA)

    expect(world.keys.removeAgentMail).toHaveBeenCalledWith('ganza')
  })

  it('removes no key when the new Agent has none', async () => {
    await hermes.hireAgent(GANZA)

    expect(world.keys.removeAgentMail).not.toHaveBeenCalled()
  })

  it('adds the Agent to the Workspace beside the Members it has', async () => {
    await hermes.hireAgent(GANZA)

    expect(world.saveWorkspace).toHaveBeenCalledWith(3, { memberIds: ['frank', 'ganza'] })
  })

  it('fails at the Workspace step when that Workspace is gone', async () => {
    world.workspaces = []

    expect(await hermes.hireAgent(GANZA)).toEqual({ ok: false, reached: 'workspace' })
  })

  it('stops when the engine does not create the Agent', async () => {
    request.mockImplementation(async method => {
      if (method === 'profiles.create') {
        throw new Error('4062: profile exists')
      }

      return { ok: true, applied: { ui_meta: true } }
    })

    expect(await hermes.hireAgent(GANZA)).toEqual({ ok: false, reached: 'create' })
    expect(request).not.toHaveBeenCalledWith('profiles.configure', expect.anything())
  })
})

describe('the hire dialog', () => {
  it('opens and closes', () => {
    const { result } = renderHook(() => hermes.useHiring())

    expect(result.current).toBe(false)
    act(() => hermes.openHireAgent())
    expect(result.current).toBe(true)
    act(() => hermes.closeHireAgent())
    expect(result.current).toBe(false)
  })
})

describe('agentCanAnswer', () => {
  const request = sdkHost.request as unknown as Mock<(method: string, params: Record<string, unknown>) => Promise<unknown>>

  beforeEach(() => {
    vi.useRealTimers()
    request.mockReset()
  })

  it('asks the engine whether that Agent has a model it can use', async () => {
    request.mockResolvedValue({ ok: true })

    expect(await hermes.agentCanAnswer('default')).toBe(true)
    expect(request).toHaveBeenCalledWith('setup.runtime_check', { profile: 'default' })
  })

  it('takes anything but a plain yes for no', async () => {
    request.mockResolvedValue({ ok: false, error: 'No inference provider is configured.' })
    expect(await hermes.agentCanAnswer('default')).toBe(false)

    request.mockResolvedValue(undefined)
    expect(await hermes.agentCanAnswer('default')).toBe(false)
  })
})

describe('connectStarterModel', () => {
  const request = sdkHost.request as unknown as Mock<(method: string, params?: Record<string, unknown>) => Promise<unknown>>

  beforeEach(() => {
    vi.useRealTimers()
    request.mockReset()
    world.keys.connectStarterModel = vi.fn(async () => {})
    world.keys.checkStarterKey = vi.fn(async () => 'ok')
  })

  it('saves the key and the model, then asks whether the Chief of Staff can answer', async () => {
    const order: string[] = []

    world.keys.connectStarterModel = vi.fn(async () => void order.push('save'))
    request.mockImplementation(async method => (order.push(method), method === 'setup.runtime_check' ? { ok: true } : {}))

    expect(await hermes.connectStarterModel('sk-or-v1-abc')).toBe(true)
    expect(world.keys.connectStarterModel).toHaveBeenCalledWith('sk-or-v1-abc')
    expect(order).toEqual(['save', 'setup.runtime_check'])
    expect(request).toHaveBeenLastCalledWith('setup.runtime_check', { profile: 'default' })
  })

  it('keeps no key the provider does not know, or could not be asked about, and says which', async () => {
    for (const why of ['refused', 'unchecked'] as const) {
      world.keys.checkStarterKey = vi.fn(async () => why)

      await expect(hermes.connectStarterModel('sk-or-v1-wrong')).rejects.toMatchObject({ name: 'KeyNotTaken', why })
    }

    expect(world.keys.connectStarterModel).not.toHaveBeenCalled()
    expect(request).not.toHaveBeenCalled()
  })

  // Brief 275, slice 2, the Owner's ruling of 30 November 2026: main's relay refuses `reload.env`, and a saved key
  // reaches the first Agent's next turn without it (the run in the brief's Report).
  it('never asks the engine to read its keys again', async () => {
    request.mockResolvedValue({ ok: false })

    expect(await hermes.connectStarterModel('sk-or-v1-abc')).toBe(false)
    expect(request.mock.calls.map(([method]) => method)).not.toContain('reload.env')
  })

  it('rejects, and asks nothing more, when the key was not saved', async () => {
    world.keys.connectStarterModel = vi.fn(async () => {
      throw new Error('the engine did not save the key')
    })

    await expect(hermes.connectStarterModel('sk-or-v1-abc')).rejects.toThrow()
    expect(request).not.toHaveBeenCalled()
  })
})

describe('sendTestEmail', () => {
  it("asks that Agent, in its own conversation, to write to its own inbox and to nobody else", async () => {
    conversationConnected()

    await hermes.sendTestEmail('frank')

    expect(world.open).toHaveBeenCalledWith('frank')

    const [conversation, words] = host.composer.submit.mock.calls[0] as [string, string]

    expect(conversation).toBe('c-1')
    expect(words).toContain('your own inbox')
    expect(words).toContain('to nobody else')
    // No address is written for it: the Agent looks its own inbox up, and the card shows it.
    expect(words).not.toMatch(/@/)
  })
})

describe('a Mission', () => {
  beforeEach(() => {
    // The engine says the Boss can answer.
    host.request.mockResolvedValue({ ok: true })
  })

  const ASKED = { sentence: 'Compare two suppliers', workspaceId: 1, lead: 'frank', leadName: 'Frank' }
  const MISSION = { id: 3, lead: 'frank' } as never

  it("starts with its brief sent into the Boss's own conversation, as if the Owner had typed it there", async () => {
    conversationConnected()

    const started = await hermes.startMission(ASKED)

    expect(world.missions.start).toHaveBeenCalledWith({ sentence: 'Compare two suppliers', workspaceId: 1, lead: 'frank' })
    expect(world.open).toHaveBeenCalledWith('frank')
    expect(host.composer.submit.mock.calls).toEqual([['c-1', 'JoyBot: the Owner gives you Mission 3…']])
    expect(started).toMatchObject({ ok: true, delivered: true })
    expect(host.notify).not.toHaveBeenCalled()
  })

  it('tells the Owner, with the number of the Mission, when its brief did not reach the Boss', async () => {
    world.open = vi.fn(async () => null)

    const started = await hermes.startMission(ASKED)

    expect(started).toMatchObject({ ok: true, delivered: false })
    expect(host.notify).toHaveBeenCalledTimes(1)
    expect(host.notify.mock.calls[0][0]).toMatchObject({ kind: 'error', message: expect.stringContaining('Mission 3 was created') })
  })

  it('says it once: no notice while the screen that says it is still the one in the window', async () => {
    world.open = vi.fn(async () => null)
    window.location.hash = '#/home'

    await hermes.startMission(ASKED)
    expect(host.notify).not.toHaveBeenCalled()

    window.location.hash = '#/mission?id=3'
    await hermes.decideMission(MISSION, 'accept', 'Frank')
    expect(host.notify).not.toHaveBeenCalled()

    // The Boss's conversation opened and the send then failed: the screen that asked is gone.
    window.location.hash = '#/chat-somewhere'
    await hermes.decideMission(MISSION, 'send-back', 'Frank')
    expect(host.notify).toHaveBeenCalledTimes(1)
    window.location.hash = ''
  })

  it('starts no Mission for a Boss that has no model to answer with', async () => {
    host.request.mockResolvedValue({ ok: false })

    expect(await hermes.startMission(ASKED)).toEqual({ ok: false, refused: null, noModel: true })
    expect(host.request).toHaveBeenCalledWith('setup.runtime_check', { profile: 'frank' })
    expect(world.missions.start).not.toHaveBeenCalled()
  })

  it("gives the Boss the Owner's call in the Boss's own conversation", async () => {
    conversationConnected()

    await hermes.decideMission(MISSION, 'accept', 'Frank')
    await hermes.decideMission(MISSION, 'send-back', 'Frank')

    expect(world.missions.accept).toHaveBeenCalledWith(3)
    expect(world.missions.sendBack).toHaveBeenCalledWith(3)
    expect(host.composer.submit.mock.calls.map(call => call[1])).toEqual(['The Owner accepted Mission 3…', 'The Owner sent Mission 3 back…'])
  })

  it('has a page of its own, found by its number', () => {
    expect(hermes.missionPath(12)).toBe('/mission?id=12')

    world.search = '?id=12'
    expect(renderHook(() => hermes.useMissionId()).result.current).toBe(12)

    for (const rubbish of ['', '?id=', '?id=abc', '?id=-1', '?id=1.5', '?id=0', '?other=3']) {
      world.search = rubbish
      expect(renderHook(() => hermes.useMissionId()).result.current).toBeNull()
    }
  })
})

describe('waitYourTurn', () => {
  const host = sdkHost as unknown as { request: Mock }

  it('puts a conversation that cuts the Agent short on waiting its turn', async () => {
    host.request.mockReset()
    host.request.mockResolvedValueOnce({ key: 'busy', value: 'interrupt', scope: 'session' }).mockResolvedValueOnce({})

    expect(await hermes.waitYourTurn('run-1')).toBe(true)
    expect(host.request).toHaveBeenNthCalledWith(1, 'config.get', { key: 'busy', session_id: 'run-1' })
    expect(host.request).toHaveBeenNthCalledWith(2, 'config.set', { key: 'busy', value: 'queue', session_id: 'run-1' })
  })

  it.each(['queue', 'steer', undefined])('leaves a conversation set to %j as it is', async value => {
    host.request.mockReset()
    host.request.mockResolvedValueOnce({ value })

    expect(await hermes.waitYourTurn('run-1')).toBe(false)
    expect(host.request).toHaveBeenCalledTimes(1)
  })
})

describe('stillOn', () => {
  afterEach(() => {
    window.location.hash = ''
  })

  it('says whether that page is the one in the window, whatever follows its path', () => {
    window.location.hash = '#/welcome'
    expect(hermes.stillOn('/welcome')).toBe(true)

    window.location.hash = '#/welcome?from=start'
    expect(hermes.stillOn('/welcome')).toBe(true)

    window.location.hash = '#/welcome-back'
    expect(hermes.stillOn('/welcome')).toBe(false)

    window.location.hash = '#/c-1'
    expect(hermes.stillOn('/welcome')).toBe(false)
  })
})

// Part B by hand (5 December 2026): an Agent's own chat is hidden, never in the list of Sessions. The window reads its
// folder from the engine's own record of it, by its stored id, in the Agent's profile.
describe('storedConversation', () => {
  it("reads the engine's record of one conversation: its folder and its Agent", async () => {
    const record = sdkHost.sessionRecord as unknown as Mock
    record.mockResolvedValueOnce({ id: 'local-5a922a', cwd: 'C:\\Users\\WD', profile: 'frank', title: 'Bot Chat', hidden: true })
    expect(await hermes.storedConversation('local-5a922a', 'frank')).toEqual({ id: 'local-5a922a', cwd: 'C:\\Users\\WD', profile: 'frank' })
    expect(record).toHaveBeenCalledWith('local-5a922a', 'frank')

    record.mockResolvedValueOnce({ id: 'local-5a922a' })
    expect(await hermes.storedConversation('local-5a922a', null)).toEqual({ id: 'local-5a922a', cwd: null, profile: null })
  })
})

// The walk of 5 December 2026: once archived, Frank's old chat is no longer his in the roster, so the profile it is read
// in changes from 'frank' to none. Read again under a new key, it would be unknown for a moment, the sidebar would drop
// the read-only box, and the engine's message box would stand in a chat main refuses. The record is one per stored id.
describe('useStoredConversation', () => {
  it("keeps one conversation's record when the profile it is asked in changes, and reads it once", async () => {
    const record = sdkHost.sessionRecord as unknown as Mock
    record.mockReset()
    record.mockResolvedValue({ id: 'local-5a922a', cwd: 'C:\\Users\\WD', profile: 'frank' })
    vi.useRealTimers()
    world.realQuery = true
    const client = new QueryClient()
    const wrapper = ({ children }: { children: ReactNode }) => <QueryClientProvider client={client}>{children}</QueryClientProvider>

    const { result, rerender } = renderHook(
      ({ profile }: { profile: null | string }) => hermes.useStoredConversation('local-5a922a', profile, true),
      { initialProps: { profile: 'frank' as null | string }, wrapper }
    )

    await vi.waitFor(() => expect(result.current).toEqual({ id: 'local-5a922a', cwd: 'C:\\Users\\WD', profile: 'frank' }))
    rerender({ profile: null })
    expect(result.current).toEqual({ id: 'local-5a922a', cwd: 'C:\\Users\\WD', profile: 'frank' })
    expect(record).toHaveBeenCalledTimes(1)
    client.clear()
  })
})

// The orchestrator's ruling of 5 December 2026: "New Session" archives an Agent's own chat (the engine's own retire of
// its name), in the Agent's profile.
describe('archiveConversationIn', () => {
  it("archives a stored conversation in the Agent's profile", async () => {
    await hermes.archiveConversationIn('local-5a922a', 'frank')
    expect(sdkHost.archiveSessionIn).toHaveBeenCalledWith('local-5a922a', 'frank')
  })
})
