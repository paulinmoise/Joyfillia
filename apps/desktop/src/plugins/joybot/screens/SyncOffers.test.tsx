import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import type { SyncOffer } from '../account/syncApi'
import { t } from '../i18n'
import { sync as words } from '../i18n/en/sync'

const api = vi.hoisted(() => ({ state: vi.fn(), switchTo: vi.fn(), run: vi.fn(), notHere: vi.fn(), look: vi.fn() }))
const sheet = vi.hoisted(() => ({ installLook: vi.fn() }))

vi.mock('../account/syncApi', async original => ({ ...(await original<object>()), syncApi: api }))
vi.mock('../plugins/sheetApi', async original => ({ ...(await original<object>()), installLook: sheet.installLook }))

import { canDo, SyncOffers } from './SyncOffers'

const text = words.offer
const OFFER = 'a1b2c3d4e5f60718293a4b5c6d7e8f90'
const NOTHING = { network: [], account: null, files: [], checkout: null }

const FROM_OTHER: SyncOffer = {
  offer: OFFER,
  kind: 'sync',
  from: null,
  name: 'Timer',
  version: '1.0.0',
  reach: NOTHING
}

const SHARED: SyncOffer = {
  ...FROM_OTHER,
  offer: 'b'.repeat(32),
  kind: 'shared',
  from: 'ana@example.test',
  name: 'Jam jar'
}

/** What the sheet reads: the shelf's facts for the staged copy, from sync. */
const LOOK = {
  staged: 'c'.repeat(32),
  fingerprint: 'f'.repeat(64),
  name: 'Timer',
  version: '1.0.0',
  maker: 'Your other computer',
  cameFrom: 'sync' as const,
  commit: '',
  updateOf: null,
  reach: { network: [], account: [], files: [], checkout: [] },
  added: { network: [], account: [], files: [], checkout: [] },
  removed: { network: [], account: [], files: [], checkout: [] },
  actions: []
}

function on(offers: SyncOffer[]) {
  api.state.mockResolvedValue({ on: true, offers, refused: [] })
  api.run.mockResolvedValue({ sent: [], notSent: [], offers })
}

describe('plugins for this computer, on the Approvals screen', () => {
  afterEach(() => {
    cleanup()
    vi.clearAllMocks()
  })

  it('shows nothing, and sends nothing, while sync is off', async () => {
    api.state.mockResolvedValue({ on: false, offers: [], refused: [] })
    const { container } = render(<SyncOffers />)

    await waitFor(() => expect(api.state).toHaveBeenCalled())
    expect(container.textContent).toBe('')
    expect(api.run).not.toHaveBeenCalled()
  })

  it('says a plugin came from the other computer and what it can do, and installs nothing on its own', async () => {
    on([FROM_OTHER])
    render(<SyncOffers />)
    expect(await screen.findByText('Timer')).toBeTruthy()
    expect(screen.getByText(new RegExp(text.fromOther))).toBeTruthy()
    expect(screen.getByText(new RegExp(`${text.reach.box}`))).toBeTruthy()
    expect(sheet.installLook).not.toHaveBeenCalled()
  })

  it('frames the person who shared a plugin apart from Joyfillia’s words', async () => {
    on([SHARED])
    render(<SyncOffers />)
    const sender = await screen.findByText('ana@example.test')

    expect(sender.tagName).toBe('Q')
  })

  it('installs only on the install sheet’s yes', async () => {
    on([FROM_OTHER])
    api.look.mockResolvedValue(LOOK)
    sheet.installLook.mockResolvedValue(undefined)
    render(<SyncOffers />)
    fireEvent.click(await screen.findByRole('button', { name: text.install }))
    await waitFor(() => expect(api.look).toHaveBeenCalledWith(OFFER))
    expect(sheet.installLook).not.toHaveBeenCalled()
    fireEvent.click(within(await screen.findByRole('dialog')).getByRole('button', { name: t.installSheet.install }))
    await waitFor(() => expect(sheet.installLook).toHaveBeenCalledWith({ staged: LOOK.staged, seen: LOOK.fingerprint }))
  })

  it('"Not here" turns the card down', async () => {
    on([FROM_OTHER])
    api.notHere.mockResolvedValue(undefined)
    render(<SyncOffers />)
    fireEvent.click(await screen.findByRole('button', { name: text.notHere }))
    await waitFor(() => expect(api.notHere).toHaveBeenCalledWith(OFFER))
    await waitFor(() => expect(screen.queryByText('Timer')).toBeNull())
  })

  it('says what a plugin reaches in Joyfillia’s words', () => {
    expect(canDo(NOTHING)).toBe(text.reach.box)
    expect(canDo({ network: ['api.example.com'], account: null, files: ['save'], checkout: null })).toBe(
      `${text.reach.talksTo('api.example.com')}; ${text.reach.save}`
    )
  })
})

describe('what arrived and was refused, on the Approvals screen', () => {
  afterEach(() => {
    cleanup()
    vi.clearAllMocks()
  })

  it('shows Joyfillia’s words only and takes "Not here"', async () => {
    const token = 'd'.repeat(32)

    api.state.mockResolvedValue({
      on: true,
      offers: [],
      refused: [{ offer: token, kind: 'shared', sentence: 'It holds a key.' }]
    })
    api.run.mockResolvedValue({ sent: [], notSent: [], arrivedRefused: 0, offers: [] })
    api.notHere.mockResolvedValue(undefined)
    render(<SyncOffers />)
    expect(await screen.findByText(text.refusedShared)).toBeTruthy()
    expect(screen.queryByRole('button', { name: text.install })).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: text.notHere }))
    await waitFor(() => expect(api.notHere).toHaveBeenCalledWith(token))
    await waitFor(() => expect(screen.queryByText(text.refusedShared)).toBeNull())
  })
})
