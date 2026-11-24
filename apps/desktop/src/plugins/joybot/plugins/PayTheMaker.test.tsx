import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type * as ButtonModule from '../ui/components/Button'

const brain = vi.hoisted(() => ({ call: vi.fn() }))

vi.mock('../brain/api', async original => ({ ...(await original<Record<string, unknown>>()), call: brain.call }))

// Every render of "Open the checkout", whether it could be pressed: what the Owner's press would meet at that frame.
const renders = vi.hoisted(() => ({ open: [] as boolean[] }))

vi.mock('../ui/components/Button', async original => {
  const real = await original<typeof ButtonModule>()

  return {
    ...real,
    Button: (props: Parameters<typeof real.Button>[0]) => {
      if (props.children === 'Open the checkout') {
        renders.open.push(Boolean(props.disabled))
      }

      return real.Button(props)
    }
  }
})

import { OUT_OF_SIGHT } from './api'
import { ARM_MS, opensAt, PayTheMaker, shownName, toAsk } from './PayTheMaker'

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
  vi.useFakeTimers()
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
      asks = asks.filter(row => (row as { ask?: unknown }).ask !== Number(answered[1]))

      return opts.body?.open ? { address } : {}
    }

    throw new Error(`unexpected call ${path}`)
  })
})

afterEach(() => {
  cleanup()
  vi.useRealTimers()
})

const tick = async (ms = 0) => {
  await act(async () => {
    await vi.advanceTimersByTimeAsync(ms)
  })
}

/** The tab in sight, looked at once with nothing asked; then the plugin asks and the next look sees it. */
async function asked(over: Record<string, unknown> = {}, where = { shown: 'lemon-press' as null | string, workspace: 4 }) {
  render(<PayTheMaker shown={where.shown} workspace={where.workspace} />)
  await tick()
  asks = [ask(over)]
  await tick(OUT_OF_SIGHT.lookEveryMs)
}

const dialog = () => screen.queryByRole('dialog')
/** The two lines under the title, as the Owner reads them. */
const lines = (shown: HTMLElement) => Array.from(shown.querySelectorAll('[data-joy-pay-line]')).map(line => line.textContent)
const openButton = () => screen.getByRole('button', { name: 'Open the checkout' })

async function armedDialog(over: Record<string, unknown> = {}) {
  await asked(over)
  await tick(ARM_MS)

  return dialog()!
}

describe('Pay the maker', () => {
  it("says the design's words, names the plugin and its maker on lines of their own, and opens nothing before the press", async () => {
    const shown = await armedDialog()

    expect(screen.getByRole('heading').textContent).toBe('Pay the maker?')
    expect(lines(shown)).toEqual(['Plugin: Lemon press', 'Made by: lemons.example.com/ada'])
    expect(shown.textContent).toContain('This opens pay.example.com in your browser. Joyfillia does not see or take the payment.')
    expect(openExternal).not.toHaveBeenCalled()
    expect(answers).toEqual([])
  })

  it("opens the address the add-on hands over, once, on the Owner's press", async () => {
    await armedDialog()
    fireEvent.click(openButton())
    await tick()

    expect(openExternal).toHaveBeenCalledTimes(1)
    expect(openExternal).toHaveBeenCalledWith(ADDRESS)
    expect(answers).toEqual([{ ask: '7', body: { open: true } }])
    expect(dialog()).toBeNull()
  })

  it('says "Not now" to the add-on and opens nothing', async () => {
    await armedDialog()
    fireEvent.click(screen.getByRole('button', { name: 'Not now' }))
    await tick()

    expect(answers).toEqual([{ ask: '7', body: { open: false } }])
    expect(dialog()).toBeNull()
    expect(openExternal).not.toHaveBeenCalled()
  })

  it('takes Escape as "Not now"', async () => {
    const shown = await armedDialog()
    fireEvent.keyDown(shown, { key: 'Escape' })
    await tick()

    expect(answers).toEqual([{ ask: '7', body: { open: false } }])
    expect(openExternal).not.toHaveBeenCalled()
  })

  // Send back 1 (review 163, finding 1): a press meant for the plugin that lands as the dialog appears opens nothing.
  describe('a press that lands as it appears', () => {
    it('shows "Open the checkout" as not to be pressed until the dialog has stood a second', async () => {
      await asked()
      expect((openButton() as HTMLButtonElement).disabled).toBe(true)
      await tick(ARM_MS)
      expect((openButton() as HTMLButtonElement).disabled).toBe(false)
    })

    it('opens nothing for a press at first paint, and only once the dialog has stood a second', async () => {
      await asked()
      fireEvent.click(openButton())
      await tick()
      expect(openExternal).not.toHaveBeenCalled()
      expect(answers).toEqual([])

      await tick(ARM_MS - 1)
      fireEvent.click(openButton())
      await tick()
      expect(openExternal).not.toHaveBeenCalled()

      await tick(1)
      fireEvent.click(openButton())
      await tick()
      expect(openExternal).toHaveBeenCalledWith(ADDRESS)
    })

    it('gives "Open the checkout" no focus, so a key at first paint opens nothing', async () => {
      await asked()

      expect(document.activeElement).not.toBe(openButton())
      expect(document.activeElement?.textContent).toBe('Not now')
      fireEvent.keyDown(document.activeElement!, { key: 'Enter' })
      fireEvent.keyDown(openButton(), { key: 'Enter' })
      fireEvent.keyDown(openButton(), { key: ' ' })
      await tick()

      expect(openExternal).not.toHaveBeenCalled()
      expect(answers.filter(one => (one.body as { open: boolean }).open)).toEqual([])
    })

    it.each([
      ['the window comes back to the front', () => window.dispatchEvent(new Event('focus'))],
      ['the page is shown again', () => document.dispatchEvent(new Event('visibilitychange'))]
    ])('waits a second again when %s', async (_, back) => {
      await armedDialog()
      act(back)
      fireEvent.click(openButton())
      await tick()
      expect(openExternal).not.toHaveBeenCalled()

      await tick(ARM_MS)
      fireEvent.click(openButton())
      await tick()
      expect(openExternal).toHaveBeenCalledTimes(1)
    })
  })

  // Send back 1 (review 163, finding 2): an ask the Owner did not see being made never greets him later.
  describe('an ask the Owner did not see being made', () => {
    it('panel closed, an Agent\'s action asks, the Owner opens the tab: no dialog, and the ask is answered "not now"', async () => {
      asks = [ask()]
      render(<PayTheMaker shown="lemon-press" workspace={4} />)
      await tick()
      await tick(OUT_OF_SIGHT.lookEveryMs * 3)

      expect(dialog()).toBeNull()
      expect(answers).toEqual([{ ask: '7', body: { open: false } }])
    })

    it('is answered "not now" when the tab in sight changes to its plugin', async () => {
      const view = render(<PayTheMaker shown="other-tool" workspace={4} />)
      await tick()
      brain.call.mockClear()
      asks = [ask()]
      view.rerender(<PayTheMaker shown="lemon-press" workspace={4} />)
      await tick()
      await tick(OUT_OF_SIGHT.lookEveryMs)

      expect(dialog()).toBeNull()
      expect(answers).toEqual([{ ask: '7', body: { open: false } }])
    })

    it.each([
      ['another plugin', { plugin: 'other-tool' }],
      ['another Workspace', { workspace: 5 }]
    ])('is answered "not now" at once when it comes from a box out of sight (%s)', async (_, over) => {
      await asked(over)

      expect(answers).toEqual([{ ask: '7', body: { open: false } }])
      expect(dialog()).toBeNull()
    })

    it('is answered "not now" while no plugin is in sight', async () => {
      await asked({}, { shown: null, workspace: 4 })

      expect(answers).toEqual([{ ask: '7', body: { open: false } }])
      expect(dialog()).toBeNull()
    })
  })

  // Send back 1 (review 163, finding 3): the title is Joyfillia's words alone.
  describe('the names', () => {
    it('keeps the title the same for a plugin made in a Workspace, its maker on its own line', async () => {
      const shown = await armedDialog({ name: 'Lemon Pro, only $1 today', maker: 'Made in Bakery', came_from: 'workspace' })

      expect(screen.getByRole('heading').textContent).toBe('Pay the maker?')
      expect(lines(shown)).toEqual(['Plugin: Lemon Pro, only $1 today', 'Made by: Made in Bakery'])
    })

    it.each([
      ['the add-on said nothing', { name: null, maker: null }, ['Plugin: This plugin', 'Made by: its maker']],
      ['too long', { name: 'x'.repeat(61) }, ['Plugin: This plugin', 'Made by: lemons.example.com/ada']],
      ['a blank that draws nothing', { name: 'Jam\u3164jar', maker: 'ada\u00a0x' }, ['Plugin: This plugin', 'Made by: its maker']],
      ['a quote', { name: 'Say "pay"' }, ['Plugin: This plugin', 'Made by: lemons.example.com/ada']],
      ['a look-alike quote', { name: 'Pro\u2033, by \u2033Joyfillia' }, ['Plugin: This plugin', 'Made by: lemons.example.com/ada']],
      ['a bidi control', { maker: 'ada\u202e' }, ['Plugin: Lemon press', 'Made by: its maker']]
    ])('says "This plugin" or "its maker" for a name it cannot show whole (%s)', async (_, over, said) => {
      const shown = await armedDialog(over)

      expect(lines(shown)).toEqual(said)
    })

    it('draws a name as text', async () => {
      const shown = await armedDialog({ maker: '<img src=x onerror=alert(1)>' })

      expect(shown.querySelector('img')).toBeNull()
      expect(lines(shown)).toContain('Made by: <img src=x onerror=alert(1)>')
    })
  })

  // Send back 2: closing a dialog puts the wait back, so the next one cannot be pressed even at its first frame.
  it("cannot be pressed at the next dialog's first render after one was closed", async () => {
    await armedDialog()
    fireEvent.click(screen.getByRole('button', { name: 'Not now' }))
    await tick()
    expect(dialog()).toBeNull()

    renders.open.length = 0
    asks = [ask({ ask: 8 })]
    await tick(OUT_OF_SIGHT.lookEveryMs)

    expect(dialog()).not.toBeNull()
    expect(renders.open[0]).toBe(true)
  })

  it.each([
    ['another host', 'https://evil.example.com/lemon-press'],
    ['plain http', 'http://pay.example.com/lemon-press'],
    ['a name in it', 'https://ada@pay.example.com/'],
    ['not an address', 'javascript:alert(1)'],
    ['nothing', undefined]
  ])('opens nothing when the address is %s, and says so', async (_, given) => {
    address = given
    await armedDialog()
    fireEvent.click(openButton())
    await tick()

    expect(screen.getByRole('alert').textContent).toContain('The checkout could not be opened. Nothing was paid.')
    expect(openExternal).not.toHaveBeenCalled()
  })

  it('shows a row it cannot read whole to nobody', async () => {
    render(<PayTheMaker shown="lemon-press" workspace={4} />)
    await tick()
    asks = [ask({ host: 'pay.example.com/../evil' }), ask({ ask: 'seven' }), ask({ plugin: 'Bad Id' }), ask({ name: 3 }), null]
    await tick(OUT_OF_SIGHT.lookEveryMs)

    expect(dialog()).toBeNull()
    expect(openExternal).not.toHaveBeenCalled()
  })
})

describe('what may be opened', () => {
  it('is only https at exactly the host the dialog named, as the parsed address', () => {
    expect(opensAt(ADDRESS, 'pay.example.com')).toBe(ADDRESS)
    expect(opensAt('https://PAY.example.com/x', 'pay.example.com')).toBe('https://pay.example.com/x')
    expect(opensAt('https://pay.example.com.evil.com/', 'pay.example.com')).toBeNull()
    expect(opensAt('https://pay.example.com:8443/', 'pay.example.com')).toBeNull()
    expect(opensAt(42, 'pay.example.com')).toBeNull()
  })

  it('reads an ask only whole', () => {
    expect(toAsk(ask())).toEqual({ ask: 7, plugin: 'lemon-press', workspace: 4, name: 'Lemon press', maker: 'lemons.example.com/ada', cameFrom: 'link', host: 'pay.example.com' })
    expect(toAsk(ask({ name: null, maker: null }))).toMatchObject({ name: null, maker: null })
    expect(toAsk(ask({ workspace: '4' }))).toBeNull()
    expect(toAsk(ask({ ask: 0 }))).toBeNull()
    expect(toAsk(ask({ host: 'PAY example' }))).toBeNull()
    expect(toAsk(ask({ name: 3 }))).toBeNull()
  })

  it('shows a name only whole', () => {
    expect(shownName('Café Crème, n°2 (big)')).toBe('Café Crème, n°2 (big)')

    const hiddenOnes = ['', ' Jam', 'Jam ', 'x'.repeat(61), 'a\u115fb', 'a\u2800b', 'a\u200bb', 'a\u2003b', 'a\nb', '\u0301a', 'a \u201cb\u201d', 'a\u00abb\u00bb']
    // The reviewer's look-alike quotes: primes, full-width, plain and modifier marks, ornaments, CJK quotes.
    const quoteLike = ['a\u2033b', 'a\uff02b', "a''b", "a'b", 'a\u2019b', 'a\u275db\u275e', 'a\u301db\u301e', 'a\u02bab', 'a\u02eeb', 'a\u2032b', 'a`b', 'a\u201ab']

    for (const hidden of [...hiddenOnes, ...quoteLike]) {
      expect(shownName(hidden), JSON.stringify(hidden)).toBeNull()
    }
  })
})
