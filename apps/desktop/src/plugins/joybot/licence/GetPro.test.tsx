import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const brain = vi.hoisted(() => ({ call: vi.fn() }))

vi.mock('../brain/api', () => brain)

import { t } from '../i18n'

import { dateOf, GetPro, toProScreen } from './GetPro'
import { closeGetPro, forgetRenewal, openGetPro, renewPro } from './proDialog'

const text = t.licence.dialog
const FULL = 'On Free, you can have 3 Workspaces. Get Pro for more.'
const TITLE = "You've reached Free's limit of 3 Workspaces"
const BUY = 'http://127.0.0.1:43123/pro'

const free = (more: Record<string, unknown> = {}) => ({
  pro: false,
  plan: null,
  until: null,
  offline_until: null,
  sentence: null,
  buy_url: BUY,
  title: null,
  test_service: true,
  ...more
})

const OFFLINE_UNTIL = 1797595200

const pro = (more: Record<string, unknown> = {}) => free({ pro: true, plan: 'yearly', until: 1826971200, offline_until: OFFLINE_UNTIL, ...more })

/** The add-on, by door: what each answers. */
function addOn(doors: Record<string, unknown>) {
  brain.call.mockImplementation(async (path: string) => {
    const door = Object.keys(doors).find(key => path.split('?')[0] === key)

    if (!door) {
      throw new Error(`no door ${path}`)
    }

    const answer = doors[door]

    return typeof answer === 'function' ? (answer as (p: string) => unknown)(path) : answer
  })
}

const openExternal = vi.fn()

beforeEach(() => {
  ;(window as unknown as { hermesDesktop: unknown }).hermesDesktop = { openExternal }
  openExternal.mockResolvedValue(undefined)
})

afterEach(() => {
  closeGetPro()
  cleanup()
  vi.clearAllMocks()
  forgetRenewal()
})

describe('Get Pro', () => {
  it('is titled by the limit that was met, as the add-on words it, and shows Free beside Pro', async () => {
    addOn({ '/licence/pro': free({ title: TITLE }) })

    render(<GetPro onClose={() => undefined} why={FULL} />)

    expect(await screen.findByRole('dialog', { name: TITLE })).toBeTruthy()
    expect(brain.call).toHaveBeenCalledWith(`/licence/pro?${new URLSearchParams({ why: FULL })}`)
    expect(screen.getByRole('row', { name: /Workspaces 3 No limit/ })).toBeTruthy()
    expect(screen.getByText('$99')).toBeTruthy()
    expect(screen.getByText(text.foot)).toBeTruthy()
    expect(screen.getByText(text.testService)).toBeTruthy()
  })

  it('says "Joyfillia Pro" when opened by hand', async () => {
    addOn({ '/licence/pro': free() })

    render(<GetPro onClose={() => undefined} />)

    expect(await screen.findByRole('dialog', { name: text.title })).toBeTruthy()
    expect(brain.call).toHaveBeenCalledWith('/licence/pro')
  })

  it('opens the address the add-on gives in the browser, and nothing else', async () => {
    addOn({ '/licence/pro': free() })
    render(<GetPro onClose={() => undefined} />)

    fireEvent.click(await screen.findByRole('button', { name: text.buy }))

    expect(openExternal).toHaveBeenCalledWith(BUY)
    expect(openExternal).toHaveBeenCalledTimes(1)
  })

  it('opens nothing when the service is off, or the address is not a web address', async () => {
    for (const buyUrl of [null, 'javascript:alert(1)', 'file:///C:/Windows', 'http://x y']) {
      addOn({ '/licence/pro': free({ buy_url: buyUrl }) })
      const { unmount } = render(<GetPro onClose={() => undefined} />)
      const button = (await screen.findByRole('button', { name: text.buy })) as HTMLButtonElement
      expect(button.disabled).toBe(true)
      fireEvent.click(button)
      expect(screen.getByText(text.buyOff)).toBeTruthy()
      unmount()
    }

    expect(openExternal).not.toHaveBeenCalled()
  })

  it('unlocks Pro with a code: one field and "Unlock Pro"', async () => {
    addOn({ '/licence/pro': free(), '/licence/pro/activate': { ok: true, pro: pro() } })
    render(<GetPro onClose={() => undefined} />)

    fireEvent.click(await screen.findByRole('button', { name: text.haveCode }))
    fireEvent.change(screen.getByLabelText(text.codeLabel), { target: { value: ' JF-AAAA-BBBB-CCCC-DDDD ' } })
    fireEvent.click(screen.getByRole('button', { name: text.unlock }))

    expect(await screen.findByText(`This computer has Pro, yearly, until ${dateOf(1826971200)}.`)).toBeTruthy()
    expect(brain.call).toHaveBeenCalledWith('/licence/pro/activate', expect.objectContaining({ method: 'POST', body: { code: 'JF-AAAA-BBBB-CCCC-DDDD' } }))
    expect(screen.getByRole('dialog', { name: text.title })).toBeTruthy()
  })

  it("shows the add-on's sentence when a code is refused, and keeps the field", async () => {
    const no = 'That Pro code is not one we know. Check it and try again.'
    addOn({ '/licence/pro': free(), '/licence/pro/activate': { ok: false, code: 'unknown_code', sentence: no } })
    render(<GetPro onClose={() => undefined} />)

    fireEvent.click(await screen.findByRole('button', { name: text.haveCode }))
    fireEvent.change(screen.getByLabelText(text.codeLabel), { target: { value: 'JF-AAAA-BBBB-CCCC-DDDD' } })
    fireEvent.click(screen.getByRole('button', { name: text.unlock }))

    expect((await screen.findByRole('alert')).textContent).toContain(no)
    expect(screen.getByLabelText(text.codeLabel)).toBeTruthy()
  })

  it('asks before moving Pro from two computers, and moves it only on "Move Pro here"', async () => {
    const two = 'Pro is on two computers already. Move it here, or remove one first.'
    const asked: unknown[] = []
    addOn({
      '/licence/pro': free(),
      '/licence/pro/activate': (_path: string) => {
        const body = brain.call.mock.calls.at(-1)?.[1]?.body as { move?: boolean }
        asked.push(body)

        return body.move
          ? { ok: true, pro: pro() }
          : { ok: false, code: 'two_computers', sentence: two, computers: [{ name: 'Office-PC', last_seen: 1795176000 }, { name: 'Laptop', last_seen: 1795262400 }] }
      }
    })
    render(<GetPro onClose={() => undefined} />)

    fireEvent.click(await screen.findByRole('button', { name: text.haveCode }))
    fireEvent.change(screen.getByLabelText(text.codeLabel), { target: { value: 'JF-AAAA-BBBB-CCCC-DDDD' } })
    fireEvent.click(screen.getByRole('button', { name: text.unlock }))

    expect(await screen.findByText(`Office-PC, last seen ${dateOf(1795176000)}`)).toBeTruthy()
    expect(asked).toEqual([{ code: 'JF-AAAA-BBBB-CCCC-DDDD' }])

    fireEvent.click(screen.getByRole('button', { name: text.moveHere }))

    expect(await screen.findByText(/This computer has Pro/)).toBeTruthy()
    expect(asked).toEqual([{ code: 'JF-AAAA-BBBB-CCCC-DDDD' }, { code: 'JF-AAAA-BBBB-CCCC-DDDD', move: true }])
  })

  it('tells the computer that lost Pro why', async () => {
    const why = 'Pro was moved to another computer, so this computer is on Free. Nothing you made is locked or deleted.'
    addOn({ '/licence/pro': free({ sentence: why }) })

    render(<GetPro onClose={() => undefined} />)

    expect(await screen.findByText(why)).toBeTruthy()
  })

  it('on Pro, says in plain words until when Pro holds without a connection', async () => {
    addOn({ '/licence/pro': pro() })

    render(<GetPro onClose={() => undefined} />)

    expect(await screen.findByText(text.offline(dateOf(OFFLINE_UNTIL)))).toBeTruthy()
    expect(text.offline('23 December 2026')).toBe(
      'Without an internet connection, Pro holds until 23 December 2026. It renews by itself whenever this computer is online.'
    )
  })

  it('on Pro, says why when the service said Pro is ending here', async () => {
    const soon = 'Pro is now on another computer. This computer keeps Pro until 23 December 2026, then it is on Free.'
    addOn({ '/licence/pro': pro({ sentence: soon }) })

    render(<GetPro onClose={() => undefined} />)

    expect(await screen.findByText(soon)).toBeTruthy()
  })

  it('on Pro, removes this computer and goes back to Free', async () => {
    addOn({ '/licence/pro': pro({ plan: 'lifetime', until: null }), '/licence/pro/remove': { ok: true, pro: free() } })
    render(<GetPro onClose={() => undefined} />)

    expect(await screen.findByText('This computer has Pro, bought once, for life.')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: text.remove }))

    expect(await screen.findByRole('button', { name: text.buy })).toBeTruthy()
    expect(brain.call).toHaveBeenCalledWith('/licence/pro/remove', expect.objectContaining({ method: 'POST' }))
  })

  it('says it could not ask when the add-on does not answer, and shows no prices as if it had', async () => {
    brain.call.mockRejectedValue(new Error('500'))

    render(<GetPro onClose={() => undefined} />)

    expect(await screen.findByText(text.failed)).toBeTruthy()
    expect(screen.queryByRole('button', { name: text.buy })).toBeNull()
  })
})

describe('toProScreen', () => {
  it('takes only an answer it can fully read', () => {
    expect(toProScreen(free())).toMatchObject({ pro: false, buyUrl: BUY })

    for (const odd of [null, 'yes', {}, free({ pro: 'yes' }), free({ plan: 'forever' }), free({ until: -1 }), free({ until: 1.5 }), free({ title: 3 }), free({ test_service: 1 }), free({ offline_until: -5 }), free({ offline_until: 'soon' })]) {
      expect(toProScreen(odd)).toBeNull()
    }
  })
})

describe('openGetPro', () => {
  it('opens the dialog over whatever screen is open, once, and closes it', async () => {
    addOn({ '/licence/pro': free({ title: TITLE }) })

    act(() => openGetPro(FULL))
    act(() => openGetPro(FULL))

    expect(await screen.findAllByRole('dialog', { name: TITLE })).toHaveLength(1)

    act(() => closeGetPro())

    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  })

  it('closes on Escape', async () => {
    addOn({ '/licence/pro': free() })
    act(() => openGetPro())

    fireEvent.keyDown(await screen.findByRole('dialog'), { key: 'Escape' })

    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  })
})

describe('renewPro', () => {
  it('asks the add-on at most once every few hours, and never throws', async () => {
    brain.call.mockRejectedValue(new Error('offline'))

    renewPro(1_000)
    renewPro(2_000)
    renewPro(1_000 + 6 * 3600 * 1000)

    await waitFor(() => expect(brain.call).toHaveBeenCalledTimes(2))
    expect(brain.call).toHaveBeenCalledWith('/licence/pro/renew', { method: 'POST' })
  })
})

describe('the table', () => {
  it('is the Free and Pro table of the product, row for row', () => {
    const page = readFileSync(resolve(__dirname, '../../../../../../docs/product/free-and-pro.md'), 'utf8')

    // Where the drawing words a row more shortly than the product page.
    const written: Record<string, string> = { 'Live links at once': 'Live links open at once' }

    const cells = (label: string) => {
      const line = page.split('\n').find(row => row.startsWith(`| ${written[label] ?? label}`))

      return line?.split('|').slice(2, 4).map(cell => cell.trim().toLowerCase()) ?? []
    }

    const sameAs = (shown: string, written: string) =>
      /\d/.test(shown) ? (written.match(/\d+/g) ?? []).join(' ') === (shown.match(/\d+/g) ?? []).join(' ') : written === shown.toLowerCase()

    for (const row of text.rows) {
      const [free, pro] = cells(row.label)
      expect(free, row.label).toBeTruthy()
      expect(sameAs(row.free, free.split(',')[0]), `${row.label}, Free`).toBe(true)
      expect(sameAs(row.pro, pro), `${row.label}, Pro`).toBe(true)
    }
  })
})
