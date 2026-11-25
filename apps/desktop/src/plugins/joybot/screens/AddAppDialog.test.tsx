import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const api = vi.hoisted(() => ({ add: vi.fn() }))

vi.mock('../apps/client', async importOriginal => ({ ...(await importOriginal<object>()), appsApi: api }))

import { AddAppDialog } from './AddAppDialog'

const AGENTS = [
  { id: 'mutoni', name: 'Mutoni' },
  { id: 'stella', name: 'Stella' }
]

const fetched = vi.fn()

beforeEach(() => {
  api.add.mockReset()
  fetched.mockReset()
  vi.stubGlobal('fetch', fetched)
})

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

describe('Add by address', () => {
  it('sends the name, the address typed and the Agents ticked to the door, and fetches nothing itself', async () => {
    api.add.mockResolvedValue({})
    const onDone = vi.fn()

    render(<AddAppDialog agents={AGENTS} onClose={vi.fn()} onDone={onDone} ready={null} />)
    fireEvent.change(screen.getByLabelText(/Its name here/), { target: { value: 'Tasks' } })
    fireEvent.change(screen.getByLabelText(/Its address/), { target: { value: 'https://tasks.example/mcp' } })
    fireEvent.click(screen.getByLabelText('Stella'))
    fireEvent.click(screen.getByRole('button', { name: 'Add' }))

    expect(api.add).toHaveBeenCalledWith({ name: 'Tasks', address: 'https://tasks.example/mcp', agents: ['stella'], signsIn: true })
    await waitFor(() => expect(onDone).toHaveBeenCalled())
    expect(fetched).not.toHaveBeenCalled()
  })

  it('shows the door’s refusal of an address in its own words', async () => {
    const words = 'Joyfillia cannot add an app at this address: it leads to this computer, a private network or a cloud’s own address.'

    api.add.mockRejectedValue({ refusal: words })
    render(<AddAppDialog agents={AGENTS} onClose={vi.fn()} onDone={vi.fn()} ready={null} />)
    fireEvent.change(screen.getByLabelText(/Its name here/), { target: { value: 'Router' } })
    fireEvent.change(screen.getByLabelText(/Its address/), { target: { value: 'https://10.0.0.1/' } })
    fireEvent.click(screen.getByRole('button', { name: 'Add' }))

    expect((await screen.findByRole('alert')).textContent).toBe(words)
  })

  it('cannot be pressed with no name or no address', () => {
    render(<AddAppDialog agents={AGENTS} onClose={vi.fn()} onDone={vi.fn()} ready={null} />)

    expect((screen.getByRole('button', { name: 'Add' }) as HTMLButtonElement).disabled).toBe(true)
  })
})

describe('a ready app', () => {
  const ready = { name: 'Calendar', description: 'Your days.', address: 'https://calendar.example/mcp', signsIn: true }

  it('shows its host, keeps its address fixed, and lets one app be added again under a second name', async () => {
    api.add.mockResolvedValue({})
    render(<AddAppDialog agents={AGENTS} onClose={vi.fn()} onDone={vi.fn()} ready={ready} />)

    expect(screen.getByText('At calendar.example')).toBeTruthy()
    expect(screen.queryByLabelText(/Its address/)).toBeNull()
    fireEvent.change(screen.getByLabelText(/Its name here/), { target: { value: 'Home' } })
    fireEvent.click(screen.getByLabelText('Mutoni'))
    fireEvent.click(screen.getByRole('button', { name: 'Add' }))

    expect(api.add).toHaveBeenCalledWith({ name: 'Home', address: 'https://calendar.example/mcp', agents: ['mutoni'], signsIn: true })
  })
})
