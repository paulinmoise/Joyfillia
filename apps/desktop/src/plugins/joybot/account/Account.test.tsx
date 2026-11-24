import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { account as words } from '../i18n/en/account'

import type { AccountStatus } from './api'

const api = vi.hoisted(() => ({
  status: vi.fn(),
  askCode: vi.fn(),
  signIn: vi.fn(),
  signOut: vi.fn(),
  askDeleteCode: vi.fn(),
  deleteAccount: vi.fn()
}))

vi.mock('./api', async original => ({ ...(await original<object>()), accountApi: api }))

import { Account } from './Account'
import { toStatus } from './api'

const text = words.card

const OUT: AccountStatus = { on: true, testService: false, sentence: null, signedIn: false, email: null }
const IN: AccountStatus = { ...OUT, signedIn: true, email: 'owner@example.test' }

describe('Your account', () => {
  afterEach(() => {
    cleanup()
    vi.clearAllMocks()
  })

  it('says no account is needed, offers Sign in, and offers no delete when signed out', async () => {
    api.status.mockResolvedValue(OUT)
    render(<Account />)
    expect(await screen.findByText(text.none)).toBeTruthy()
    expect(screen.getByRole('button', { name: text.signIn })).toBeTruthy()
    expect(screen.queryByText(words.delete.open)).toBeNull()
    expect(screen.queryByText(words.testService)).toBeNull()
  })

  it('says when it is the test service on this computer', async () => {
    api.status.mockResolvedValue({ ...OUT, testService: true })
    render(<Account />)
    expect(await screen.findByText(words.testService)).toBeTruthy()
  })

  it('shows who is signed in, and signs out', async () => {
    api.status.mockResolvedValueOnce(IN).mockResolvedValue(OUT)
    api.signOut.mockResolvedValue({ toldService: true })
    render(<Account />)
    expect(await screen.findByText('owner@example.test')).toBeTruthy()
    expect(screen.getByText(words.delete.open)).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: text.signOut }))
    await screen.findByText(text.none)
    expect(api.signOut).toHaveBeenCalledWith(false)
  })

  it('says so when the service could not be told of a sign out', async () => {
    api.status.mockResolvedValueOnce(IN).mockResolvedValue(OUT)
    api.signOut.mockResolvedValue({ toldService: false })
    render(<Account />)
    fireEvent.click(await screen.findByRole('button', { name: text.signOut }))
    expect(await screen.findByText(text.notTold)).toBeTruthy()
  })

  it('signs out everywhere', async () => {
    api.status.mockResolvedValueOnce(IN).mockResolvedValue(OUT)
    api.signOut.mockResolvedValue({ toldService: true })
    render(<Account />)
    fireEvent.click(await screen.findByRole('button', { name: text.signOutEverywhere }))
    expect(await screen.findByText(text.everywhere)).toBeTruthy()
    expect(api.signOut).toHaveBeenCalledWith(true)
  })

  // Brief 140: with no service address the dialog still opens, says the service is off, and sends nothing.
  it('shows why the service is off; Sign in still opens, says so in the dialog, and sends nothing', async () => {
    api.status.mockResolvedValue({ ...OUT, on: false, sentence: 'The online service is off.' })
    render(<Account />)
    expect(await screen.findByText('The online service is off.')).toBeTruthy()

    fireEvent.click(screen.getByRole('button', { name: text.signIn }))
    const dialog = screen.getByRole('dialog')
    expect(within(dialog).getByText('The online service is off.')).toBeTruthy()

    fireEvent.change(within(dialog).getByLabelText(words.signIn.email), { target: { value: 'owner@example.test' } })
    const send = within(dialog).getByRole('button', { name: words.signIn.send }) as HTMLButtonElement
    expect(send.disabled).toBe(true)
    fireEvent.submit(send.closest('form') as HTMLFormElement)
    expect(api.askCode).not.toHaveBeenCalled()
  })

  it('says the service is off in the dialog in its own words when the add-on gave none', async () => {
    api.status.mockResolvedValue({ ...OUT, on: false, sentence: null })
    render(<Account />)
    fireEvent.click(await screen.findByRole('button', { name: text.signIn }))
    expect(within(screen.getByRole('dialog')).getByText(words.signIn.off)).toBeTruthy()
  })

  it('opens Sign in and reads the account again once signed in', async () => {
    api.status.mockResolvedValueOnce(OUT).mockResolvedValue(IN)
    api.askCode.mockResolvedValue({ requestId: 'req-abcdefgh', email: 'owner@example.test' })
    api.signIn.mockResolvedValue({ email: 'owner@example.test' })
    render(<Account />)
    fireEvent.click(await screen.findByRole('button', { name: text.signIn }))
    fireEvent.change(screen.getByLabelText(words.signIn.email), { target: { value: 'owner@example.test' } })
    fireEvent.click(screen.getByRole('button', { name: words.signIn.send }))
    fireEvent.change(await screen.findByLabelText(words.signIn.code), { target: { value: '12345678' } })
    fireEvent.click(within(screen.getByRole('dialog')).getByRole('button', { name: words.signIn.submit }))
    expect(await screen.findByText('owner@example.test')).toBeTruthy()
    expect(screen.queryByRole('dialog')).toBeNull()
  })

  it('deletes the account: says what is deleted, sends a code, deletes with it', async () => {
    api.status.mockResolvedValueOnce(IN).mockResolvedValue(OUT)
    api.askDeleteCode.mockResolvedValue({ requestId: 'req-deletion', email: 'owner@example.test' })
    api.deleteAccount.mockResolvedValue(undefined)
    render(<Account />)
    fireEvent.click(await screen.findByText(words.delete.open))
    expect(screen.getByText(words.delete.what)).toBeTruthy()
    expect(api.askDeleteCode).not.toHaveBeenCalled()
    fireEvent.click(screen.getByRole('button', { name: words.delete.send }))
    expect(await screen.findByText(words.delete.sent('owner@example.test'))).toBeTruthy()
    fireEvent.change(screen.getByLabelText(words.delete.code), { target: { value: '87654321' } })
    fireEvent.click(within(screen.getByRole('dialog')).getByRole('button', { name: words.delete.confirm }))
    expect(await screen.findByText(words.delete.done)).toBeTruthy()
    expect(api.deleteAccount).toHaveBeenCalledWith('req-deletion', '87654321')
  })

  it("keeps the account when Keep my account is chosen", async () => {
    api.status.mockResolvedValue(IN)
    render(<Account />)
    fireEvent.click(await screen.findByText(words.delete.open))
    fireEvent.click(screen.getByRole('button', { name: words.delete.keep }))
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    expect(api.askDeleteCode).not.toHaveBeenCalled()
    expect(api.deleteAccount).not.toHaveBeenCalled()
  })

  it("says the account cannot be shown when the add-on does not answer", async () => {
    api.status.mockRejectedValue(new Error('no answer'))
    render(<Account />)
    expect(await screen.findByText(words.unreachable)).toBeTruthy()
  })
})

describe("the add-on's answer", () => {
  it('keeps only what the page shows, and an email only when signed in', () => {
    const read = toStatus({ on: true, test_service: true, sentence: '', signed_in: false, email: 'x@example.test', account_token: 'acc_x' } as never)
    expect(read).toEqual({ on: true, testService: true, sentence: null, signedIn: false, email: null })
    expect(JSON.stringify(read)).not.toContain('acc_')
  })

  it('reads anything not of its shape as signed out and off', () => {
    expect(toStatus({ on: 'yes', signed_in: 1, email: 5 } as never)).toEqual({ on: false, testService: false, sentence: null, signedIn: false, email: null })
  })
})
