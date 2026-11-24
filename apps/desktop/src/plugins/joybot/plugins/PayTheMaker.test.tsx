import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const brain = vi.hoisted(() => ({ call: vi.fn() }))

vi.mock('../brain/api', async original => ({ ...(await original<Record<string, unknown>>()), call: brain.call }))

import { opensAt, PayTheMaker, toAsk } from './PayTheMaker'

const ADDRESS = 'https://pay.example.com/lemon-press'

const ask = (over: Record<string, unknown> = {}) => ({
  ask: 7,
  plugin: 'lemon-press',
  workspace: 4,
  name: 'Lemon press',
  maker: 'lemons.example.com/ada',
  came_from: 'link',
  host: 'pay.example.com',
  ...over
})

let asks: unknown[] = []
const answers: { ask: string; body: unknown }[] = []
let address: unknown = ADDRESS
const openExternal = vi.fn()

beforeEach(() => {
  asks = []
  answers.length = 0
  address = ADDRESS
  openExternal.mockReset().mockResolvedValue(undefined)
  ;(window as unknown as { hermesDesktop: unknown }).hermesDesktop = { openExternal }
  brain.call.mockReset().mockImplementation(async (path: string, opts?: { method?: string; body?: { open?: boolean } }) => {
    if (path === '/plugins/checkouts') {
      return { checkouts: asks }
    }

    const answered = /^\/plugins\/checkouts\/(\d+)$/.exec(path)

    if (answered && opts?.method === 'POST') {
      answers.push({ ask: answered[1], body: opts.body })
      asks = []

      return opts.body?.open ? { address } : {}
    }

    throw new Error(`unexpected call ${path}`)
  })
})

afterEach(() => {
  cleanup()
  vi.useRealTimers()
})

const shownFor = async (over: Record<string, unknown> = {}) => {
  asks = [ask(over)]
  render(<PayTheMaker shown="lemon-press" workspace={4} />)

  return screen.findByRole('dialog')
}

describe('Pay the maker', () => {
  it('names the maker and the checkout host, and opens nothing before the press', async () => {
    const dialog = await shownFor()

    expect(dialog.textContent).toContain('Pay lemons.example.com/ada?')
    expect(dialog.textContent).toContain('This opens pay.example.com in your browser. Joyfillia does not see or take the payment.')
    expect(screen.getByRole('button', { name: 'Open the checkout' })).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Not now' })).toBeTruthy()
    expect(openExternal).not.toHaveBeenCalled()
    expect(answers).toEqual([])
  })

  it("opens the address the add-on hands over, once, on the Owner's press", async () => {
    await shownFor()
    fireEvent.click(screen.getByRole('button', { name: 'Open the checkout' }))

    await waitFor(() => expect(openExternal).toHaveBeenCalledTimes(1))
    expect(openExternal).toHaveBeenCalledWith(ADDRESS)
    expect(answers).toEqual([{ ask: '7', body: { open: true } }])
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  })

  it('says "Not now" to the add-on and opens nothing', async () => {
    await shownFor()
    fireEvent.click(screen.getByRole('button', { name: 'Not now' }))

    await waitFor(() => expect(answers).toEqual([{ ask: '7', body: { open: false } }]))
    expect(screen.queryByRole('dialog')).toBeNull()
    expect(openExternal).not.toHaveBeenCalled()
  })

  it('takes Escape as "Not now"', async () => {
    const dialog = await shownFor()
    fireEvent.keyDown(dialog, { key: 'Escape' })

    await waitFor(() => expect(answers).toEqual([{ ask: '7', body: { open: false } }]))
    expect(openExternal).not.toHaveBeenCalled()
  })

  it('names the maker of a plugin made in a Workspace by its plugin', async () => {
    const dialog = await shownFor({ maker: 'Made in Bakery', came_from: 'workspace' })

    expect(dialog.textContent).toContain('Pay for Lemon press?')
    expect(dialog.textContent).toContain('Made in Bakery')
  })

  it("draws the plugin's own words as text, cut", async () => {
    const dialog = await shownFor({ maker: '<img src=x onerror=alert(1)>' + 'm'.repeat(200) })

    expect(dialog.querySelector('img')).toBeNull()
    expect(dialog.textContent).toContain('<img src=x onerror=alert(1)>')
    expect(dialog.textContent).not.toContain('m'.repeat(100))
  })

  it.each([
    ['another plugin', { plugin: 'other-tool' }],
    ['another Workspace', { workspace: 5 }]
  ])('answers an ask from a box out of sight (%s) "not now" at once, unseen', async (_, over) => {
    asks = [ask(over)]
    render(<PayTheMaker shown="lemon-press" workspace={4} />)

    await waitFor(() => expect(answers).toEqual([{ ask: '7', body: { open: false } }]))
    expect(screen.queryByRole('dialog')).toBeNull()
    expect(openExternal).not.toHaveBeenCalled()
  })

  it('answers every ask "not now" while no plugin is in sight', async () => {
    asks = [ask()]
    render(<PayTheMaker shown={null} workspace={4} />)

    await waitFor(() => expect(answers).toEqual([{ ask: '7', body: { open: false } }]))
    expect(screen.queryByRole('dialog')).toBeNull()
  })

  it.each([
    ['another host', 'https://evil.example.com/lemon-press'],
    ['plain http', 'http://pay.example.com/lemon-press'],
    ['a name in it', 'https://ada@pay.example.com/'],
    ['not an address', 'javascript:alert(1)'],
    ['nothing', undefined]
  ])('opens nothing when the address is %s, and says so', async (_, given) => {
    address = given
    await shownFor()
    fireEvent.click(screen.getByRole('button', { name: 'Open the checkout' }))

    expect((await screen.findByRole('alert')).textContent).toContain('The checkout could not be opened. Nothing was paid.')
    expect(openExternal).not.toHaveBeenCalled()
  })

  it('shows a row it cannot read whole to nobody', async () => {
    asks = [ask({ host: 'pay.example.com/../evil' }), ask({ ask: 'seven' }), ask({ plugin: 'Bad Id' }), null]
    render(<PayTheMaker shown="lemon-press" workspace={4} />)

    await waitFor(() => expect(brain.call).toHaveBeenCalledWith('/plugins/checkouts'))
    await act(async () => undefined)
    expect(screen.queryByRole('dialog')).toBeNull()
    expect(openExternal).not.toHaveBeenCalled()
  })

  it('looks again every 2 seconds', async () => {
    vi.useFakeTimers()
    render(<PayTheMaker shown="lemon-press" workspace={4} />)
    await act(async () => undefined)
    const first = brain.call.mock.calls.length
    asks = [ask()]
    await act(async () => {
      await vi.advanceTimersByTimeAsync(2_000)
    })
    expect(brain.call.mock.calls.length).toBeGreaterThan(first)
    expect(screen.getByRole('dialog').textContent).toContain('pay.example.com')
  })
})

describe('what may be opened', () => {
  it('is only https at exactly the host the dialog named', () => {
    expect(opensAt(ADDRESS, 'pay.example.com')).toBe(ADDRESS)
    expect(opensAt('https://PAY.example.com/x', 'pay.example.com')).toBe('https://PAY.example.com/x')
    expect(opensAt('https://pay.example.com.evil.com/', 'pay.example.com')).toBeNull()
    expect(opensAt('https://pay.example.com:8443/', 'pay.example.com')).toBeNull()
    expect(opensAt(42, 'pay.example.com')).toBeNull()
  })

  it('reads an ask only whole', () => {
    expect(toAsk(ask())).toEqual({ ask: 7, plugin: 'lemon-press', workspace: 4, name: 'Lemon press', maker: 'lemons.example.com/ada', cameFrom: 'link', host: 'pay.example.com' })
    expect(toAsk(ask({ workspace: '4' }))).toBeNull()
    expect(toAsk(ask({ ask: 0 }))).toBeNull()
    expect(toAsk(ask({ host: 'PAY example' }))).toBeNull()
  })
})
