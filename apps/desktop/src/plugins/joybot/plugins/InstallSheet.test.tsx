import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { t } from '../i18n'

import { InstallSheet } from './InstallSheet'
import { hostShown, parseLook, plain } from './sheetApi'

const words = t.installSheet
/** A right-to-left override, and the bell: text that turns round or hides. */
const RLO = String.fromCodePoint(0x202e)
const BELL = String.fromCodePoint(7)
const TOKEN = 'a1b2c3d4e5f60718293a4b5c6d7e8f90'
const OTHER_TOKEN = '0f9e8d7c6b5a49382716f5e4d3c2b1a0'

/** What the shelf's `/plugins/look` answers, for a plugin from a link that talks to one host. */
const wire = (over: Record<string, unknown> = {}, plugin: Record<string, unknown> = {}) => ({
  plugin: {
    id: 'exchange-rates',
    name: 'Exchange rates',
    description: 'Rates.',
    version: '1.2.0',
    start: 'index.html',
    kind: 'simple',
    reach: { network: ['api.example.com'], account: null, files: ['save'], checkout: null },
    actions: [
      { name: 'rate', says: "Look up today's rate", input: {}, output: {}, changes: false },
      { name: 'convert', says: 'Convert a price', input: {}, output: {}, changes: false }
    ],
    ...plugin
  },
  maker: 'git.example.org/ana/rates',
  came_from: 'link',
  commit: '3f9c2a7b1d04aa11bb22cc33dd44ee55ff667788',
  files: 3,
  size: 1200,
  fingerprint: 'f'.repeat(64),
  update_of: null,
  new: { network: [], account: [], files: [], checkout: [] },
  removed: { network: [], account: [], files: [], checkout: [] },
  changed_actions: [],
  new_actions: [],
  choices: { rate: 'asks_first', convert: 'asks_first' },
  staged: TOKEN,
  ...over
})

const look = (over: Record<string, unknown> = {}, plugin: Record<string, unknown> = {}) => {
  const parsed = parseLook(wire(over, plugin))

  if (!parsed) {
    throw new Error('the look should be readable')
  }

  return parsed
}

const show = (shown = look(), props: Partial<Parameters<typeof InstallSheet>[0]> = {}) => {
  const onInstall = vi.fn()
  const onCancel = vi.fn()

  const { baseElement } = render(<InstallSheet look={shown} onCancel={onCancel} onInstall={onInstall} {...props} />)

  return { baseElement, onInstall, onCancel }
}

afterEach(cleanup)

describe('the install sheet: what it lists', () => {
  it('shows the name, where it came from, the version and the first 12 characters of the commit', () => {
    show()

    expect(screen.getByRole('heading', { name: 'Exchange rates' })).toBeTruthy()
    expect(screen.getByText('from git.example.org/ana/rates')).toBeTruthy()
    expect(screen.getByText(/Version 1\.2\.0/)).toBeTruthy()
    expect(screen.getByText(/3f9c2a7b1d04/)).toBeTruthy()
    expect(screen.queryByText(/3f9c2a7b1d04a/)).toBeNull()
  })

  it('says "by Joyfillia" for the first set and "Made in <Workspace>" in place of the by line for a Workspace', () => {
    const first = look({ came_from: 'first_set', maker: 'Joyfillia', commit: '' })
    show(first)
    expect(screen.getByText('by Joyfillia')).toBeTruthy()
    cleanup()

    show(look({ came_from: 'workspace', maker: 'Made in Kigali Cakes', commit: '' }))
    expect(screen.getByText('Made in Kigali Cakes')).toBeTruthy()
    expect(screen.queryByText(/^by /)).toBeNull()
  })

  it('lists its own box, then every host, the files and nothing else', () => {
    show()
    const reach = screen.getByRole('list', { name: words.reach.heading })
    const rows = within(reach).getAllByRole('listitem')

    expect(rows[0].textContent).toContain('Its own box.')
    expect(rows[1].textContent).toContain('Talks to api.example.com')
    expect(rows[1].textContent).toContain('Only this address. Everything it sends there leaves your computer.')
    expect(rows[2].textContent).toContain('Saves a file where you choose')
    expect(rows).toHaveLength(3)
  })

  it('lists all three hosts, an account, both file kinds and a checkout: nothing is summarised', () => {
    show(
      look(
        {},
        {
          kind: 'paid',
          reach: {
            network: ['a.example.com', 'b.example.com', 'c.example.com'],
            account: { host: 'acct.example.com', key: 'rates' },
            files: ['pick', 'save'],
            checkout: 'https://pay.example.com/buy'
          }
        }
      )
    )
    const rows = within(screen.getByRole('list', { name: words.reach.heading })).getAllByRole('listitem')
    const all = rows.map(row => row.textContent).join('\n')

    for (const host of ['a.example.com', 'b.example.com', 'c.example.com']) {
      expect(all).toContain(`Talks to ${host}`)
    }

    expect(all).toContain('Uses your account at acct.example.com, through the Vault. The plugin never sees the key.')
    expect(all).toContain('Opens a file you pick, each time')
    expect(all).toContain('Saves a file where you choose')
    expect(all).toContain('Can ask you to pay git.example.org/ana/rates at pay.example.com. You decide each time.')
    expect(rows).toHaveLength(1 + 3 + 1 + 2 + 1)
    // The key's name in the Vault is not the Owner's to read and is never drawn.
    expect(all).not.toContain('rates"')
  })

  it('says it reaches nothing when it has no host, account or checkout, and still lists files it declares', () => {
    show(look({ choices: { rate: 'allowed', convert: 'allowed' } }, { reach: { network: [], account: null, files: ['pick'], checkout: null } }))
    const rows = within(screen.getByRole('list', { name: words.reach.heading })).getAllByRole('listitem')

    expect(rows.map(row => row.textContent)).toEqual([
      expect.stringContaining('Its own box.'),
      expect.stringContaining('Opens a file you pick, each time'),
      expect.stringContaining('Reaches nothing outside its box.')
    ])
  })

  it('lists every action with its sentence and the choice the shelf set, and says the choice can change later', () => {
    show(look({ choices: { rate: 'allowed', convert: 'not_allowed' } }))
    const list = screen.getByRole('list', { name: words.actions.heading })
    const [rate, convert] = within(list).getAllByRole('listitem')

    expect(rate.textContent).toContain("Look up today's rate")
    expect(convert.textContent).toContain('Convert a price')
    expect(within(rate).getByRole('radio', { name: 'Allowed' }).getAttribute('aria-checked')).toBe('true')
    expect(within(rate).getByRole('radio', { name: 'Asks first' }).getAttribute('aria-checked')).toBe('false')
    expect(within(convert).getByRole('radio', { name: 'Not allowed' }).getAttribute('aria-checked')).toBe('true')
    expect(screen.getByText('You can change these later on the Plugins page.')).toBeTruthy()
    expect(screen.getByText('Joyfillia never asks for a key inside a plugin.')).toBeTruthy()
  })

  it('shows a choice the shelf did not name as the strictest, never as allowed', () => {
    show(look({ choices: { rate: 'allowed' } }))
    const convert = within(screen.getByRole('list', { name: words.actions.heading })).getAllByRole('listitem')[1]

    expect(within(convert).getByRole('radio', { name: 'Not allowed' }).getAttribute('aria-checked')).toBe('true')
  })
})

describe('the install sheet: an update', () => {
  const update = () =>
    look(
      {
        update_of: '1.1.0',
        new: { network: ['api.example.com'], account: [], files: [], checkout: [] },
        removed: { network: ['old.example.com'], account: [], files: [], checkout: [] },
        changed_actions: ['convert']
      },
      { reach: { network: ['api.example.com', 'kept.example.com'], account: null, files: [], checkout: null } }
    )

  it('marks the new host and not the one it kept, and shows what was removed struck through', () => {
    show(update())
    const rows = within(screen.getByRole('list', { name: words.reach.heading })).getAllByRole('listitem')
    const fresh = rows.find(row => row.textContent?.includes('Talks to api.example.com'))!
    const kept = rows.find(row => row.textContent?.includes('Talks to kept.example.com'))!
    const gone = rows.find(row => row.textContent?.includes('old.example.com'))!

    expect(fresh.textContent).toContain('New since the version you have')
    expect(kept.textContent).not.toContain('New since the version you have')
    expect(gone.className).toContain('line-through')
    expect(gone.textContent).toContain(words.reach.removed)
  })

  it('marks a changed action and not an unchanged one', () => {
    show(update())
    const [rate, convert] = within(screen.getByRole('list', { name: words.actions.heading })).getAllByRole('listitem')

    expect(convert.textContent).toContain('Changed since the version you have')
    expect(rate.textContent).not.toContain('Changed since the version you have')
  })

  it('is not marked as new for an install', () => {
    show()
    expect(screen.queryByText('New since the version you have')).toBeNull()
    expect(screen.queryByText('Changed since the version you have')).toBeNull()
  })
})

describe('the install sheet: its buttons', () => {
  it('sends the token and the fingerprint it was shown on Install, and no other', () => {
    const { onInstall } = show()

    fireEvent.click(screen.getByRole('button', { name: 'Install and allow api.example.com' }))

    expect(onInstall).toHaveBeenCalledTimes(1)
    expect(onInstall).toHaveBeenCalledWith({ staged: TOKEN, seen: 'f'.repeat(64) })
  })

  it('sends the new token when the sheet is shown a new look', () => {
    const onInstall = vi.fn()
    const { rerender } = render(<InstallSheet look={look()} onCancel={vi.fn()} onInstall={onInstall} />)

    rerender(<InstallSheet look={look({ staged: OTHER_TOKEN })} onCancel={vi.fn()} onInstall={onInstall} />)
    fireEvent.click(screen.getByRole('button', { name: /^Install/ }))

    expect(onInstall).toHaveBeenCalledWith(expect.objectContaining({ staged: OTHER_TOKEN }))
  })

  it('reads "Install" for a plugin that reaches nothing and names the hosts for one that talks', () => {
    show(look({}, { reach: { network: [], account: null, files: [], checkout: null } }))
    expect(screen.getByRole('button', { name: 'Install' })).toBeTruthy()
    cleanup()

    show(look({}, { reach: { network: ['a.example.com', 'b.example.com'], account: null, files: [], checkout: null } }))
    expect(screen.getByRole('button', { name: 'Install and allow 2 addresses' })).toBeTruthy()
  })

  it("Don't install closes it and sends nothing; so does Escape", () => {
    const { onInstall, onCancel } = show()

    fireEvent.click(screen.getByRole('button', { name: "Don't install" }))
    fireEvent.keyDown(screen.getByRole('dialog'), { key: 'Escape' })

    expect(onCancel).toHaveBeenCalledTimes(2)
    expect(onInstall).not.toHaveBeenCalled()
  })

  it('cannot be pressed twice while it installs, and shows why it failed', () => {
    const { onInstall } = show(look(), { busy: true, error: 'The files changed.' })

    expect((screen.getByRole('button', { name: /^Install/ }) as HTMLButtonElement).disabled).toBe(true)
    fireEvent.click(screen.getByRole('button', { name: /^Install/ }))
    expect(onInstall).not.toHaveBeenCalled()
    expect(screen.getByRole('alert').textContent).toBe('The files changed.')
  })
})

describe('the install sheet: words that come from the manifest', () => {
  it('draws markup as text, never as HTML', () => {
    const { baseElement } = show(look({ maker: '<img src=x onerror=alert(1)>' }, { name: '<b>Bold</b>', actions: [{ name: 'a', says: '<script>x()</script>', input: {}, output: {}, changes: false }] }))

    expect(baseElement.querySelector('img')).toBeNull()
    expect(baseElement.querySelector('script')).toBeNull()
    expect(baseElement.querySelector('b')).toBeNull()
    expect(screen.getByRole('heading').textContent).toBe('<b>Bold</b>')
  })

  it('cuts a long name, maker and sentence, and strips control and direction-changing characters', () => {
    const { baseElement } = show(
      look(
        { maker: `x${'m'.repeat(400)}` },
        {
          name: `${'N'.repeat(300)}`,
          actions: [{ name: 'a', says: `go${RLO}evil${BELL}${'s'.repeat(500)}`, input: {}, output: {}, changes: false }]
        }
      )
    )

    expect(screen.getByRole('heading').textContent!.length).toBeLessThanOrEqual(61)
    expect(screen.getByRole('heading').textContent!.endsWith('…')).toBe(true)
    const says = within(screen.getByRole('list', { name: words.actions.heading })).getAllByRole('listitem')[0].textContent!

    expect(says).not.toMatch(new RegExp(`[${RLO}${BELL}]`))
    expect(says.length).toBeLessThan(260)
    expect(baseElement.textContent).not.toContain('m'.repeat(120))
  })
})

describe('a host is shown so that it cannot be mistaken', () => {
  it('shows an ordinary host as it is', () => {
    expect(hostShown('api.example.com')).toEqual({ text: 'api.example.com', odd: false })
  })

  it('shows the punycode beside a host with letters outside a to z, and marks it odd', () => {
    const shown = hostShown('аpi.example.com') // the first letter is Cyrillic

    expect(shown.odd).toBe(true)
    expect(shown.text).toContain('xn--')
    expect(shown.text).toContain('аpi.example.com')
  })

  it('marks a host already written in punycode, and shows it as written', () => {
    const shown = hostShown('xn--pi-s9b.example.com')

    expect(shown.odd).toBe(true)
    expect(shown.text).toContain('xn--pi-s9b.example.com')
  })

  it('draws the mark and the punycode on the sheet', () => {
    show(look({}, { reach: { network: ['аpi.example.com'], account: null, files: [], checkout: null } }))
    const row = within(screen.getByRole('list', { name: words.reach.heading })).getAllByRole('listitem')[1]

    expect(row.textContent).toContain('xn--')
    expect(row.textContent).toContain(words.reach.oddHost)
  })

  it('shows a host it cannot turn into an address in words, marked odd, never as it is', () => {
    expect(hostShown(`exa mple.com${RLO}`).odd).toBe(true)
  })
})

describe('what the sheet cannot fully read it refuses', () => {
  it.each([
    ['no token', { staged: undefined }],
    ['a token that is not the shelf’s', { staged: '../../etc' }],
    ['a token with capitals', { staged: TOKEN.toUpperCase() }],
    ['no fingerprint', { fingerprint: '' }],
    ['no maker', { maker: undefined }],
    ['a choice it does not know', { choices: { rate: 'whatever' } }],
    ['a reach of a kind it does not know', { new: { network: [], account: [], files: [], checkout: [], camera: ['x'] } }],
    ['a changed action that is a number', { changed_actions: [3] }],
    ['an answer that is not an object', 'nope']
  ])('refuses %s', (_name, over) => {
    const raw = typeof over === 'string' ? over : wire(over as Record<string, unknown>)

    expect(parseLook(raw)).toBeNull()
  })

  it.each([
    ['a file kind it does not know', { reach: { network: [], account: null, files: ['everything'], checkout: null } }],
    ['a host that is not text', { reach: { network: [5], account: null, files: [], checkout: null } }],
    ['an account without a host', { reach: { network: [], account: {}, files: [], checkout: null } }],
    ['no actions list', { actions: 'x' }],
    ['an action with no sentence', { actions: [{ name: 'a' }] }]
  ])('refuses a plugin with %s', (_name, plugin) => {
    expect(parseLook(wire({}, plugin))).toBeNull()
  })

  it('shows a look it refused as one that cannot be shown, with no Install', () => {
    render(<InstallSheet look={null} onCancel={vi.fn()} onInstall={vi.fn()} />)

    expect(screen.getByText(words.unreadable)).toBeTruthy()
    expect(screen.queryByRole('button', { name: /^Install/ })).toBeNull()
    expect(screen.getByRole('button', { name: "Don't install" })).toBeTruthy()
  })

  it('reads a good answer', () => {
    expect(parseLook(wire())?.staged).toBe(TOKEN)
  })
})

describe('plain', () => {
  it('cuts at a length without cutting a character in two', () => {
    expect(plain('😀'.repeat(10), 4)).toBe('😀😀😀…')
    expect(plain('abc', 10)).toBe('abc')
  })
})
