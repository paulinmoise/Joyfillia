import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { accounts } from '../i18n/en/accounts'

const brain = vi.hoisted(() => ({ call: vi.fn() }))

vi.mock('../brain/api', async original => ({ ...(await original<object>()), call: brain.call }))

import { CreditsCard, creditsLine, isCreditsProvider, toCredits } from './AccountCard'

const text = accounts.credits

const OPEN = {
  available: true,
  sentence: null,
  signed_in: true,
  test_service: false,
  buy_url: 'http://127.0.0.1:4100/credits',
  prices: [
    { model: 'quick-model', credits_per_usual_turn: 2, quick: true },
    { model: 'large-model', credits_per_usual_turn: 12, quick: false }
  ],
  balance: { balance: 1840, monthly: 2000, monthly_ends_at: Date.UTC(2026, 11, 1, 12) / 1000, packs: 500, starter: 0, starter_ends_at: null }
}

describe('what the add-on says of credits', () => {
  it('reads the prices, the balance and the page to buy them', () => {
    const credits = toCredits(OPEN)

    expect(credits.available).toBe(true)
    expect(credits.prices).toEqual([
      { model: 'quick-model', perTurn: 2, quick: true },
      { model: 'large-model', perTurn: 12, quick: false }
    ])
    expect(credits.balance?.balance).toBe(1840)
    expect(credits.buyUrl).toBe('http://127.0.0.1:4100/credits')
  })

  it.each([
    ['nothing', null],
    ['not open', { ...OPEN, available: false }],
    ['a price in words', { ...OPEN, prices: [{ model: 'quick-model', credits_per_usual_turn: '2', quick: true }] }],
    ['a name with a line break', { ...OPEN, prices: [{ model: 'quick\nmodel', credits_per_usual_turn: 2, quick: true }] }],
    ['no model', { ...OPEN, prices: [] }]
  ])('is not available when the answer is %s', (_what, wire) => {
    expect(toCredits(wire).available).toBe(false)
  })

  it('opens no page that is not a web address', () => {
    expect(toCredits({ ...OPEN, buy_url: 'file:///C:/x' }).buyUrl).toBeNull()
  })

  it('knows the credits provider by either name the engine gives it', () => {
    expect(isCreditsProvider('joyfillia-credits')).toBe(true)
    expect(isCreditsProvider('custom:Joyfillia credits')).toBe(true)
    expect(isCreditsProvider('openrouter')).toBe(false)
  })
})

describe("the picker's credits line", () => {
  const prices = toCredits(OPEN).prices

  it('says about how many credits a usual turn costs, for a model on credits', () => {
    expect(creditsLine({ provider: 'joyfillia-credits', model: 'quick-model' }, prices)).toBe('about 2 credits a turn')
    expect(creditsLine({ provider: 'joyfillia-credits', model: 'large-model' }, prices)).toBe('about 12 credits a turn')
  })

  it('says nothing for a model on a key, or one the service did not price', () => {
    expect(creditsLine({ provider: 'openrouter', model: 'quick-model' }, prices)).toBeNull()
    expect(creditsLine({ provider: 'joyfillia-credits', model: 'other-model' }, prices)).toBeNull()
  })
})

describe('Joyfillia credits on the AI accounts page', () => {
  afterEach(() => {
    cleanup()
    vi.clearAllMocks()
  })

  it('reads "Not available yet" before credits are open', async () => {
    brain.call.mockResolvedValue({ available: false, sentence: 'Not available yet', prices: [], test_service: false })
    render(<CreditsCard />)
    expect(await screen.findByText(text.notYet)).toBeTruthy()
    expect(screen.queryByRole('button', { name: text.buy })).toBeNull()
    expect(brain.call).toHaveBeenCalledWith('/online/credits')
  })

  it('reads "Not available yet" when the add-on cannot be asked', async () => {
    brain.call.mockRejectedValue(new Error('away'))
    render(<CreditsCard />)
    expect(await screen.findByText(text.notYet)).toBeTruthy()
  })

  it('shows the balance, the monthly credits, the packs and the usual turn, and opens the page to buy', async () => {
    const opened = vi.fn().mockResolvedValue(undefined)

    window.hermesDesktop = { ...window.hermesDesktop, openExternal: opened }
    brain.call.mockResolvedValue(OPEN)
    render(<CreditsCard />)
    expect(await screen.findByText('1,840 credits')).toBeTruthy()
    expect(screen.getByText('Monthly: 2,000, renews on 1 December')).toBeTruthy()
    expect(screen.getByText('Packs: 500 left, they never run out')).toBeTruthy()
    expect(screen.getByText('A usual turn on the quick model costs about 2 credits.')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: text.buy }))
    expect(opened).toHaveBeenCalledWith('http://127.0.0.1:4100/credits')
  })

  it('asks to sign in when not signed in', async () => {
    brain.call.mockResolvedValue({ ...OPEN, signed_in: false, balance: null })
    render(<CreditsCard />)
    expect(await screen.findByText(text.signIn)).toBeTruthy()
  })
})
