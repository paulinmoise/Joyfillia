import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const world = vi.hoisted(() => ({ request: vi.fn() }))

vi.mock('@hermes/plugin-sdk', async () => {
  const { atom } = await import('nanostores')
  const { useStore } = await import('@nanostores/react')
  const focusedStoredSessionId = atom<null | string>(null)

  return { useValue: useStore, host: { state: { focusedStoredSessionId }, request: world.request } }
})

import { host } from '@hermes/plugin-sdk'

import { setSessionSpeakers, setSpeakers } from '../conversations'
import { setDraftSession } from '../draft'

import { AsksFirst, readAsks, writeAsks } from './AsksFirst'

const focused = host.state.focusedStoredSessionId as unknown as { set: (id: null | string) => void }

const answers = (value: unknown) =>
  world.request.mockImplementation(async (method: string) => (method === 'config.get' ? { value } : { value: 'ok' }))

beforeEach(() => {
  answers('manual')
  setSpeakers({ 'c-frank': { id: 'frank', name: 'Frank' } })
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
  focused.set(null)
  setSpeakers({})
  setSessionSpeakers({})
  setDraftSession(null)
})

describe('reading and writing how much an Agent asks', () => {
  it("asks the engine for that Agent's setting, and for the first Agent without a name", async () => {
    answers('smart')

    expect(await readAsks('frank')).toBe('smart')
    expect(world.request).toHaveBeenLastCalledWith('config.get', { key: 'approvals.mode', profile: 'frank' })

    await readAsks('default')
    expect(world.request).toHaveBeenLastCalledWith('config.get', { key: 'approvals.mode' })
  })

  it('reads anything it does not know as the careful setting', async () => {
    for (const value of ['manual', 'off', '', undefined, 42]) {
      answers(value)
      expect(await readAsks('frank')).toBe('manual')
    }
  })

  it("writes the setting for that Agent", async () => {
    await writeAsks('frank', 'smart')

    expect(world.request).toHaveBeenLastCalledWith('config.set', { key: 'approvals.mode', value: 'smart', profile: 'frank' })
  })
})

describe('the chip under the message box', () => {
  it('is nothing while the Agent of the conversation is not known', async () => {
    focused.set('some-other-chat')
    const { container } = render(<AsksFirst />)

    await waitFor(() => expect(container.firstElementChild).toBeNull())
    expect(world.request).not.toHaveBeenCalled()
  })

  it('says how much the Agent of this conversation asks', async () => {
    focused.set('c-frank')
    render(<AsksFirst />)

    expect(await screen.findByRole('button', { name: 'Asks first' })).toBeTruthy()
  })

  it('works for a Session that was just started, by the Agent it was started with', async () => {
    answers('smart')
    setDraftSession({ agentId: 'teta', folder: 'D:\\cakes' })
    render(<AsksFirst />)

    expect(await screen.findByRole('button', { name: 'Asks when unsure' })).toBeTruthy()
    expect(world.request).toHaveBeenCalledWith('config.get', { key: 'approvals.mode', profile: 'teta' })
  })

  it('offers the two settings, says whose setting it is, and never offers "never ask"', async () => {
    focused.set('c-frank')
    render(<AsksFirst />)
    fireEvent.click(await screen.findByRole('button', { name: 'Asks first' }))

    expect(screen.getAllByRole('menuitemradio').map(item => item.getAttribute('aria-checked'))).toEqual(['true', 'false'])
    expect(screen.getByText(/in all its conversations/)).toBeTruthy()
    expect(screen.getByRole('menu').textContent ?? '').not.toMatch(/never ask|without asking/i)
  })

  it('changes the setting, shows it at once and closes the menu', async () => {
    focused.set('c-frank')
    render(<AsksFirst />)
    fireEvent.click(await screen.findByRole('button', { name: 'Asks first' }))
    fireEvent.click(screen.getByRole('menuitemradio', { name: /Asks when unsure/ }))

    expect(screen.getByRole('button', { name: 'Asks when unsure' })).toBeTruthy()
    expect(screen.queryByRole('menu')).toBeNull()
    await waitFor(() =>
      expect(world.request).toHaveBeenCalledWith('config.set', { key: 'approvals.mode', value: 'smart', profile: 'frank' })
    )
  })

  it('goes back and says so when the engine does not take the change', async () => {
    world.request.mockImplementation(async (method: string) => {
      if (method === 'config.get') {
        return { value: 'manual' }
      }

      throw new Error('no')
    })
    focused.set('c-frank')
    render(<AsksFirst />)
    fireEvent.click(await screen.findByRole('button', { name: 'Asks first' }))
    fireEvent.click(screen.getByRole('menuitemradio', { name: /Asks when unsure/ }))

    await waitFor(() => expect(screen.getByRole('alert').textContent).toBe("That didn't save. Try again."))
    expect(screen.getByRole('button', { name: 'Asks first' })).toBeTruthy()
  })

  it('writes nothing when the setting that is already on is chosen', async () => {
    focused.set('c-frank')
    render(<AsksFirst />)
    fireEvent.click(await screen.findByRole('button', { name: 'Asks first' }))
    fireEvent.click(screen.getByRole('menuitemradio', { name: /Asks first/ }))

    expect(world.request).not.toHaveBeenCalledWith('config.set', expect.anything())
  })
})
