import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hermes = vi.hoisted(() => ({ hireAgent: vi.fn(), useAgents: vi.fn(), goTo: vi.fn() }))
const brain = vi.hoisted(() => ({ useWorkspaces: vi.fn() }))
const getPro = vi.hoisted(() => ({ openGetPro: vi.fn() }))

vi.mock('../hermes', () => hermes)
vi.mock('../brain/useBrain', () => brain)
vi.mock('../licence/proDialog', () => getPro)
vi.mock('../ui/mascots/Mascot', () => ({ Mascot: ({ name }: { name: string }) => <span data-mascot={name} /> }))

import { HireDialog } from './HireDialog'

const FULL = 'On Free, you can have 4 Agents, the Chief of Staff included. Get Pro for more.'

beforeEach(() => {
  hermes.useAgents.mockReturnValue({ agents: [], reach: 'ready' })
  brain.useWorkspaces.mockReturnValue([])
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('hiring when Free has no room', () => {
  it("says so in the add-on's words, offers Get Pro, and keeps the form as filled in", async () => {
    hermes.hireAgent.mockResolvedValue({ ok: false, reached: 'create', limit: FULL })
    render(<HireDialog onClose={vi.fn()} />)

    fireEvent.change(screen.getByRole('textbox', { name: 'Name' }), { target: { value: 'Ganza' } })
    fireEvent.change(screen.getByRole('textbox', { name: 'Role' }), { target: { value: 'Writer for the bakery' } })
    fireEvent.click(screen.getByRole('button', { name: 'Hire' }))

    await waitFor(() => expect(screen.getByRole('alert').textContent).toBe(FULL))
    // Not the "could not be created" of a hire that broke, and not a retry of the same step.
    expect(screen.queryByRole('button', { name: 'Try again' })).toBeNull()
    expect((screen.getByRole('textbox', { name: 'Name' }) as HTMLInputElement).value).toBe('Ganza')

    fireEvent.click(screen.getByRole('button', { name: 'Get Pro' }))
    expect(getPro.openGetPro).toHaveBeenCalledWith(FULL)
  })
})
