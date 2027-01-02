import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { account as words } from '../i18n/en/account'

const api = vi.hoisted(() => ({ askCode: vi.fn(), signIn: vi.fn() }))

vi.mock('./api', async original => ({ ...(await original<object>()), accountApi: api }))

import { AGAIN_AFTER_S, codeDigits, SignIn } from './SignIn'

const text = words.signIn
const refused = (sentence: string) => new Error(`POST failed 422: ${JSON.stringify({ detail: sentence })}`)

describe('Sign in', () => {
  beforeEach(() => {
    api.askCode.mockResolvedValue({ requestId: 'req-abcdefgh', email: 'owner@example.test' })
    api.signIn.mockResolvedValue({ email: 'owner@example.test' })
  })

  afterEach(() => {
    cleanup()
    vi.useRealTimers()
    vi.clearAllMocks()
  })

  const askForCode = async () => {
    fireEvent.change(screen.getByLabelText(text.email), { target: { value: ' owner@example.test ' } })
    fireEvent.click(screen.getByRole('button', { name: text.send }))
    await screen.findByText(text.sent('owner@example.test'))
  }

  it('asks for the email, then signs in with the 8-digit code', async () => {
    const onSignedIn = vi.fn()
    const onClose = vi.fn()
    render(<SignIn onClose={onClose} onSignedIn={onSignedIn} />)
    expect(screen.getByText(text.noNeed)).toBeTruthy()
    await askForCode()
    expect(api.askCode).toHaveBeenCalledWith('owner@example.test')
    expect(screen.getByText(text.noNeed)).toBeTruthy()

    const field = screen.getByLabelText(text.code) as HTMLInputElement
    fireEvent.change(field, { target: { value: '1234 56a78' } })
    expect(field.value).toBe('12345678')
    fireEvent.click(screen.getByRole('button', { name: text.submit }))
    await waitFor(() => expect(onSignedIn).toHaveBeenCalledWith('owner@example.test'))
    expect(api.signIn).toHaveBeenCalledWith('req-abcdefgh', '12345678')
    expect(onClose).toHaveBeenCalled()
  })

  it('does not sign in with fewer than 8 digits', async () => {
    render(<SignIn onClose={vi.fn()} onSignedIn={vi.fn()} />)
    await askForCode()
    fireEvent.change(screen.getByLabelText(text.code), { target: { value: '1234567' } })
    expect((screen.getByRole('button', { name: text.submit }) as HTMLButtonElement).disabled).toBe(true)
  })

  it("shows the add-on's sentence when a code is refused, and stays on the code", async () => {
    api.signIn.mockRejectedValue(refused('That code is not the one we sent. Check it and try again.'))
    render(<SignIn onClose={vi.fn()} onSignedIn={vi.fn()} />)
    await askForCode()
    fireEvent.change(screen.getByLabelText(text.code), { target: { value: '00000000' } })
    fireEvent.click(screen.getByRole('button', { name: text.submit }))
    expect((await screen.findByRole('alert')).textContent).toBe('That code is not the one we sent. Check it and try again.')
    expect(screen.getByLabelText(text.code)).toBeTruthy()
  })

  it('lets a code be sent again only after 60 seconds', async () => {
    // Only the countdown's own clock is faked, and it moves only when the test moves it: with every
    // timer faked and real time let through, a slow run showed 59 where the test reads 60.
    vi.useFakeTimers({ toFake: ['setInterval', 'clearInterval'] })
    render(<SignIn onClose={vi.fn()} onSignedIn={vi.fn()} />)
    await askForCode()
    const again = () => screen.getByRole('button', { name: /Send it again/ }) as HTMLButtonElement
    expect(again().disabled).toBe(true)
    expect(again().textContent).toBe(text.againIn(AGAIN_AFTER_S))
    // The countdown starts in an effect: let it start before the clock moves, or a busy computer fails this.
    await act(async () => {})
    act(() => {
      vi.advanceTimersByTime(AGAIN_AFTER_S * 1000)
    })
    expect(again().disabled).toBe(false)
    fireEvent.click(again())
    await waitFor(() => expect(api.askCode).toHaveBeenCalledTimes(2))
    expect(api.askCode).toHaveBeenLastCalledWith('owner@example.test')
  })

  it('keeps only the digits of a code, at most 8', () => {
    expect(codeDigits(' 12-34 56 78 9')).toBe('12345678')
    expect(codeDigits('abc')).toBe('')
  })
})
