// The chip "In the folder / On a copy" under a new Session's message box (brief 040).
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const world = vi.hoisted(() => ({
  request: vi.fn(),
  call: vi.fn(),
  plans: vi.fn(),
  getDraft: vi.fn(),
  newChatInFolder: vi.fn(),
  notify: vi.fn(),
  refusal: vi.fn()
}))

vi.mock('@hermes/plugin-sdk', async () => {
  const { atom } = await import('nanostores')
  const { useStore } = await import('@nanostores/react')

  return {
    useValue: useStore,
    host: {
      state: { focusedStoredSessionId: atom<null | string>(null), focusedUsage: atom(null), connectionId: atom('local'), sessions: atom([]) },
      request: world.request,
      navigate: vi.fn(),
      thinking: { level: atom('medium'), set: vi.fn() },
      composer: { getDraft: world.getDraft },
      newChatInFolder: world.newChatInFolder,
      notify: world.notify
    }
  }
})

vi.mock('../brain/api', async () => ({ ...(await vi.importActual('../brain/api')), call: world.call }))
vi.mock('../licence/useLicence', () => ({ refusalBefore: world.refusal }))
vi.mock('../plans/api', () => ({ plansApi: { plans: world.plans, setThinks: vi.fn() } }))

import { setSpeakers } from '../conversations'
import { setDraftSession } from '../draft'

import { AsksFirst } from './AsksFirst'

const CAKES = 'D:\\Work\\Kigali Cakes'
const COPY = `${CAKES}\\.worktrees\\session-0123abcd`

/** What the add-on answers: the copy for a make, `dropped` for a drop, and the Agent's settings. */
const doors = (make: () => Promise<unknown> = async () => ({ copy: { name: 'session-0123abcd', path: COPY } })) =>
  world.call.mockImplementation(async (path: string, opts?: { method?: string }) => {
    if (path === '/sessions/copies/make') {
      return make()
    }

    if (path === '/sessions/copies/drop-unused') {
      return { dropped: true }
    }

    return opts?.method ? {} : { reads_only: false }
  })

beforeEach(() => {
  world.request.mockResolvedValue({ value: 'manual' })
  world.plans.mockRejectedValue(new Error('not asked'))
  world.getDraft.mockResolvedValue('Build a page for the prices')
  world.refusal.mockResolvedValue(null)
  doors()
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
  setDraftSession(null)
})

const chip = async (label: string) => screen.findByRole('button', { name: label })

describe('the chip "In the folder / On a copy"', () => {
  it('is offered under a new Session, in the folder at first', async () => {
    setDraftSession({ agentId: 'frank', folder: CAKES })
    render(<AsksFirst />)

    fireEvent.click(await chip('In the folder'))
    expect(screen.getAllByRole('menuitemradio').map(item => item.textContent?.split('It ')[0])).toEqual(['In the folder', 'On a copy'])
    expect(screen.getByText(/saved first/)).toBeTruthy()
  })

  it('makes a copy for the Session’s folder and starts the Session there, with the words already typed', async () => {
    setDraftSession({ agentId: 'frank', folder: CAKES })
    render(<AsksFirst />)

    fireEvent.click(await chip('In the folder'))
    fireEvent.click(screen.getByRole('menuitemradio', { name: /On a copy/ }))

    await waitFor(() => expect(world.newChatInFolder).toHaveBeenCalledTimes(1))
    expect(world.call).toHaveBeenCalledWith('/sessions/copies/make', { method: 'POST', body: { folder: CAKES }, timeoutMs: 180_000 })
    expect(world.newChatInFolder).toHaveBeenCalledWith(COPY, { connectionId: 'local', profile: 'frank' }, 'Build a page for the prices')
    expect(await chip('On a copy')).toBeTruthy()
  })

  it('says so, and stays in the folder, when the copy cannot be made', async () => {
    doors(async () => {
      throw new Error('This folder is itself a copy')
    })
    setDraftSession({ agentId: 'frank', folder: CAKES })
    render(<AsksFirst />)

    fireEvent.click(await chip('In the folder'))
    fireEvent.click(screen.getByRole('menuitemradio', { name: /On a copy/ }))

    expect(await screen.findByRole('alert')).toBeTruthy()
    expect(world.newChatInFolder).not.toHaveBeenCalled()
    expect(await chip('In the folder')).toBeTruthy()
  })

  it("says the add-on's own sentence when the copy is refused, and not \"try again\"", async () => {
    const sentence = 'This folder already holds the start of a history Joyfillia did not make. Remove its `.git` folder, then try again.'

    doors(async () => {
      throw new Error(`POST /sessions/copies/make 422: ${JSON.stringify({ detail: sentence })}`)
    })
    setDraftSession({ agentId: 'frank', folder: CAKES })
    render(<AsksFirst />)

    fireEvent.click(await chip('In the folder'))
    fireEvent.click(screen.getByRole('menuitemradio', { name: /On a copy/ }))

    expect((await screen.findByRole('alert')).textContent).toBe(sentence)
    expect(world.newChatInFolder).not.toHaveBeenCalled()
  })

  it('drops the new copy and starts nothing when Free has no room for another Session', async () => {
    world.refusal.mockResolvedValue('Free keeps 3 Sessions open in a folder.')
    setDraftSession({ agentId: 'frank', folder: CAKES })
    render(<AsksFirst />)

    fireEvent.click(await chip('In the folder'))
    fireEvent.click(screen.getByRole('menuitemradio', { name: /On a copy/ }))

    await waitFor(() => expect(world.call).toHaveBeenCalledWith('/sessions/copies/drop-unused', { method: 'POST', body: { copy: COPY } }))
    expect(world.refusal).toHaveBeenCalledWith('sessions', { openSessions: 0 })
    expect(world.newChatInFolder).not.toHaveBeenCalled()
    expect(world.notify).toHaveBeenCalledWith({ kind: 'error', message: 'Free keeps 3 Sessions open in a folder.' })
  })

  it('goes back to the folder and drops the copy, which has had no message', async () => {
    setDraftSession({ agentId: 'frank', folder: COPY })
    render(<AsksFirst />)

    fireEvent.click(await chip('On a copy'))
    fireEvent.click(screen.getByRole('menuitemradio', { name: /In the folder/ }))

    await waitFor(() => expect(world.newChatInFolder).toHaveBeenCalledWith(CAKES, { connectionId: 'local', profile: 'frank' }, 'Build a page for the prices'))
    expect(world.call).toHaveBeenCalledWith('/sessions/copies/drop-unused', { method: 'POST', body: { copy: COPY } })
  })

  it('is not offered once the Session has its first message', async () => {
    const { host } = await import('@hermes/plugin-sdk')
    const focused = host.state.focusedStoredSessionId as unknown as { set: (id: null | string) => void }

    setSpeakers({ 'c-frank': { id: 'frank', name: 'Frank' } })
    focused.set('c-frank')
    render(<AsksFirst />)

    await waitFor(() => expect(world.request).toHaveBeenCalled())
    expect(screen.queryByRole('button', { name: 'In the folder' })).toBeNull()
    expect(screen.queryByRole('button', { name: 'On a copy' })).toBeNull()
    focused.set(null)
    setSpeakers({})
  })
})
