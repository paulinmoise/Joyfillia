// Stage 6, phase 6 (brief 136): "New plugin…" (JF-23). Start puts the Owner's request for the chosen Agent; the own
// account starting point waits for the Vault; nothing starts without words.
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { pluginBuilds as words } from '../i18n/en/plugins'

import { MOST_WHAT, NewPlugin, requestFor } from './NewPlugin'

const AGENTS = [
  { id: 'frank', name: 'Frank' },
  { id: 'shema', name: 'Shema' }
]

afterEach(cleanup)

function draw(onStart = vi.fn(async (_request: string, _agent: string) => true), onClose = vi.fn(), vaultBuilt?: boolean) {
  render(<NewPlugin agents={AGENTS} chosen="frank" onClose={onClose} onStart={onStart} vaultBuilt={vaultBuilt} />)

  return { onStart, onClose }
}

const start = () => screen.getByRole('button', { name: words.start })
const tile = (name: string) => screen.getByRole('radio', { name: new RegExp(name) })

describe('New plugin', () => {
  it('is drawn as JF-23: title, lead, the field, four tiles with Simple chosen, the Session\'s Agent chosen', () => {
    draw()

    expect(screen.getByRole('dialog', { name: words.title })).toBeTruthy()
    expect(screen.getByText(words.lead)).toBeTruthy()
    expect(screen.getAllByRole('radio').filter(radio => radio.hasAttribute('data-joy-kind'))).toHaveLength(4)
    expect(tile(words.kinds.simple.name).getAttribute('aria-checked')).toBe('true')
    expect(screen.getByRole('radio', { name: 'Frank' }).getAttribute('aria-checked')).toBe('true')
  })

  it('greys own account with "Comes with the Vault" until the Vault exists', () => {
    draw(undefined, undefined, false)

    const account = tile(words.kinds.account.name) as HTMLButtonElement

    expect(account.disabled).toBe(true)
    expect(account.textContent).toContain(words.vaultLater)
    fireEvent.click(account)
    expect(tile(words.kinds.simple.name).getAttribute('aria-checked')).toBe('true')
  })

  it('takes own account now that the Vault is built (brief 215)', () => {
    draw()

    expect((tile(words.kinds.account.name) as HTMLButtonElement).disabled).toBe(false)
    expect(tile(words.kinds.account.name).textContent).not.toContain(words.vaultLater)
  })

  it('takes own account once the Vault exists', () => {
    draw(undefined, undefined, true)

    fireEvent.click(tile(words.kinds.account.name))

    expect(tile(words.kinds.account.name).getAttribute('aria-checked')).toBe('true')
  })

  it('starts nothing without words', () => {
    draw()

    expect((start() as HTMLButtonElement).disabled).toBe(true)
    fireEvent.change(screen.getByRole('textbox'), { target: { value: '   ' } })
    expect((start() as HTMLButtonElement).disabled).toBe(true)
  })

  it('Start puts the request, with the kind, for the chosen Agent, and closes', async () => {
    const { onStart, onClose } = draw()

    fireEvent.change(screen.getByRole('textbox'), { target: { value: 'Keep a list of cake orders' } })
    fireEvent.click(tile(words.kinds.service.name))
    fireEvent.click(screen.getByRole('radio', { name: 'Shema' }))
    fireEvent.click(start())

    await waitFor(() => expect(onClose).toHaveBeenCalled())
    expect(onStart).toHaveBeenCalledWith(requestFor('Keep a list of cake orders', 'service'), 'shema')
    expect(onStart.mock.calls[0][0]).toContain('plugin_start, kind service')
  })

  it('stays open and says so when the request could not be put', async () => {
    const { onClose } = draw(vi.fn(async (_request: string, _agent: string) => false))

    fireEvent.change(screen.getByRole('textbox'), { target: { value: 'A timer' } })
    fireEvent.click(start())

    expect(await screen.findByRole('alert')).toBeTruthy()
    expect(onClose).not.toHaveBeenCalled()
  })

  it('Cancel closes and puts nothing', () => {
    const { onStart, onClose } = draw()

    fireEvent.click(screen.getByRole('button', { name: words.cancel }))

    expect(onClose).toHaveBeenCalled()
    expect(onStart).not.toHaveBeenCalled()
  })
})

describe('the request', () => {
  it("holds the Owner's words, cut to their longest, and the way the build goes", () => {
    const said = requestFor(`  ${'x'.repeat(MOST_WHAT + 50)}  `, 'simple')

    expect(said).toContain('x'.repeat(MOST_WHAT))
    expect(said).not.toContain('x'.repeat(MOST_WHAT + 1))
    expect(said).toContain('plugin_check')
    expect(said).toContain('plugin_install')
  })
})
