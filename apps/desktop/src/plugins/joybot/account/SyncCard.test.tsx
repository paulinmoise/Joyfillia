import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { sync as words } from '../i18n/en/sync'

const api = vi.hoisted(() => ({ state: vi.fn(), switchTo: vi.fn(), run: vi.fn(), notHere: vi.fn(), look: vi.fn() }))

vi.mock('./syncApi', async original => ({ ...(await original<object>()), syncApi: api }))

import { SyncCard } from './SyncCard'

const text = words.card

describe('Your plugins on your other computers (D1, card 5)', () => {
  afterEach(() => {
    cleanup()
    vi.clearAllMocks()
  })

  it('shows the one switch, off, and the one line', async () => {
    api.state.mockResolvedValue({ on: false, offers: [] })
    render(<SyncCard signedIn />)
    const toggle = await screen.findByRole('switch', { name: text.switch })

    await waitFor(() => expect(toggle.hasAttribute('disabled')).toBe(false))
    expect(toggle.getAttribute('aria-checked')).toBe('false')
    expect(screen.getByText(text.line)).toBeTruthy()
    expect(api.run).not.toHaveBeenCalled()
  })

  it('cannot be switched on before signing in', async () => {
    api.state.mockResolvedValue({ on: false, offers: [] })
    render(<SyncCard signedIn={false} />)
    expect(await screen.findByText(text.signInFirst)).toBeTruthy()
    expect(screen.getByRole('switch', { name: text.switch }).hasAttribute('disabled')).toBe(true)
  })

  it('switched on, sends and says what was not sent, with the add-on’s sentence', async () => {
    api.state.mockResolvedValue({ on: false, offers: [] })
    api.switchTo.mockResolvedValue(true)
    api.run.mockResolvedValue({
      sent: ['jam-jar'],
      notSent: [{ name: 'tea-pot', sentence: 'It holds a key.' }],
      offers: []
    })
    render(<SyncCard signedIn />)
    const toggle = await screen.findByRole('switch', { name: text.switch })

    await waitFor(() => expect(toggle.hasAttribute('disabled')).toBe(false))
    fireEvent.click(toggle)
    expect(await screen.findByText(text.sent(1))).toBeTruthy()
    expect(api.switchTo).toHaveBeenCalledWith(true)
    expect(screen.getByText('tea-pot')).toBeTruthy()
    expect(screen.getByText(/It holds a key\./)).toBeTruthy()
  })

  it('switched off, sends nothing', async () => {
    api.state.mockResolvedValue({ on: true, offers: [] })
    api.switchTo.mockResolvedValue(false)
    render(<SyncCard signedIn />)
    const toggle = await screen.findByRole('switch', { name: text.switch })

    await waitFor(() => expect(toggle.getAttribute('aria-checked')).toBe('true'))
    fireEvent.click(toggle)
    await waitFor(() => expect(toggle.getAttribute('aria-checked')).toBe('false'))
    expect(api.switchTo).toHaveBeenCalledWith(false)
    expect(api.run).not.toHaveBeenCalled()
  })
})

describe('Your account says only Joyfillia’s words about what arrived', () => {
  afterEach(() => {
    cleanup()
    vi.clearAllMocks()
  })

  it('counts what arrived and was refused, apart from "Not sent"', async () => {
    api.state.mockResolvedValue({ on: false, offers: [], refused: [] })
    api.switchTo.mockResolvedValue(true)
    api.run.mockResolvedValue({ sent: [], notSent: [], arrivedRefused: 2, offers: [] })
    render(<SyncCard signedIn />)
    const toggle = await screen.findByRole('switch', { name: text.switch })

    await waitFor(() => expect(toggle.hasAttribute('disabled')).toBe(false))
    fireEvent.click(toggle)
    expect(await screen.findByText(text.arrivedRefused(2))).toBeTruthy()
    expect(screen.queryByText(text.notSent)).toBeNull()
  })
})
