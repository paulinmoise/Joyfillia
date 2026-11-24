import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const brain = vi.hoisted(() => ({ call: vi.fn() }))

vi.mock('../brain/api', () => brain)

import { t } from '../i18n'

import { CARD_SEEN, Light, LightCard, toLight } from './Light'

const text = t.settings.light

const wire = (on: boolean, chosen: boolean | null, memory = 7.8) => ({
  on,
  chosen,
  memory_gb: memory,
  tasks_at_once: on ? 2 : 4,
  agents_at_once: on ? 2 : null
})

beforeEach(() => {
  window.localStorage.clear()
})

afterEach(() => {
  cleanup()
  brain.call.mockReset()
})

describe('toLight', () => {
  it('reads what the add-on says', () => {
    expect(toLight(wire(true, null))).toEqual({ on: true, chosen: null, memoryGb: 7.8 })
    expect(toLight(wire(false, false, 15.9))).toEqual({ on: false, chosen: false, memoryGb: 15.9 })
  })

  it.each([
    ['nothing', null],
    ['a word', 'on'],
    ['on as text', { ...wire(true, null), on: 'true' }],
    ['chosen as a number', { ...wire(true, null), chosen: 1 }],
    ['no memory', { on: true, chosen: null }],
    ['memory below nothing', wire(true, null, -1)],
    ['memory not a number', { ...wire(true, null), memory_gb: Number.NaN }]
  ])('refuses %s', (_name, value) => {
    expect(toLight(value)).toBeNull()
  })
})

describe('the words', () => {
  it('say a third turn does not start, never that it waits', () => {
    for (const words of [text.note, text.card]) {
      expect(words).toMatch(/third Agent's turn does not start/)
      expect(words).toContain('send it again when another has finished')
      expect(words).not.toMatch(/wait/i)
    }
  })
})

describe('the switch in Settings', () => {
  it('shows the design sentence and that light mode is on', async () => {
    brain.call.mockResolvedValue(wire(true, null))
    render(<Light />)

    expect(((await screen.findByRole('checkbox', { name: text.switch })) as HTMLInputElement).checked).toBe(true)
    expect(screen.getByText(text.note)).toBeTruthy()
    expect(screen.getByText(text.byMemoryOn)).toBeTruthy()
  })

  it('switches light mode off through the add-on, and shows what it answers', async () => {
    brain.call.mockImplementation((path: string, opts?: { method?: string; body?: unknown }) =>
      Promise.resolve(opts?.method === 'PUT' ? wire(false, false) : wire(true, null))
    )
    render(<Light />)

    fireEvent.click(await screen.findByRole('checkbox', { name: text.switch }))

    await waitFor(() => expect((screen.getByRole('checkbox', { name: text.switch }) as HTMLInputElement).checked).toBe(false))
    expect(brain.call).toHaveBeenCalledWith('/light', { method: 'PUT', body: { on: false } })
  })

  it('gives the choice back to the memory', async () => {
    brain.call.mockImplementation((path: string, opts?: { method?: string }) =>
      Promise.resolve(opts?.method === 'PUT' ? wire(true, null) : wire(false, false))
    )
    render(<Light />)

    fireEvent.click(await screen.findByRole('button', { name: text.giveBack }))

    await waitFor(() => expect((screen.getByRole('checkbox', { name: text.switch }) as HTMLInputElement).checked).toBe(true))
    expect(brain.call).toHaveBeenCalledWith('/light', { method: 'PUT', body: { on: null } })
    expect(screen.queryByRole('button', { name: text.giveBack })).toBeNull()
  })

  it('says so when the switch did not move, and keeps what was there', async () => {
    brain.call.mockImplementation((path: string, opts?: { method?: string }) =>
      opts?.method === 'PUT' ? Promise.reject(new Error('down')) : Promise.resolve(wire(true, null))
    )
    render(<Light />)

    fireEvent.click(await screen.findByRole('checkbox', { name: text.switch }))

    expect((await screen.findByRole('alert')).textContent).toBe(text.failed)
    expect((screen.getByRole('checkbox', { name: text.switch }) as HTMLInputElement).checked).toBe(true)
  })

  it('shows no switch it cannot read', async () => {
    brain.call.mockResolvedValue({ on: 'maybe' })
    render(<Light />)

    expect(await screen.findByText(text.unknown)).toBeTruthy()
    expect(screen.queryByRole('checkbox')).toBeNull()
  })
})

describe('the card on Home', () => {
  it('shows once on an 8 GB computer where the memory turned light mode on', async () => {
    brain.call.mockResolvedValue(wire(true, null))
    render(<LightCard />)

    expect(await screen.findByText(text.card)).toBeTruthy()

    fireEvent.click(screen.getByRole('button', { name: text.cardClose }))

    expect(screen.queryByText(text.card)).toBeNull()
    expect(window.localStorage.getItem(CARD_SEEN)).toBe('1')
  })

  it('does not show again once closed', async () => {
    window.localStorage.setItem(CARD_SEEN, '1')
    brain.call.mockResolvedValue(wire(true, null))
    render(<LightCard />)

    await Promise.resolve()
    expect(screen.queryByText(text.card)).toBeNull()
    expect(brain.call).not.toHaveBeenCalled()
  })

  it.each([
    ['the Owner chose light mode', wire(true, true)],
    ['light mode is off', wire(false, null, 15.9)],
    ['the memory was not read', wire(true, null, 0)],
    ['the answer cannot be read', { on: true }]
  ])('does not show when %s', async (_name, answer) => {
    brain.call.mockResolvedValue(answer)
    render(<LightCard />)

    await waitFor(() => expect(brain.call).toHaveBeenCalled())
    await Promise.resolve()
    expect(screen.queryByText(text.card)).toBeNull()
  })
})
