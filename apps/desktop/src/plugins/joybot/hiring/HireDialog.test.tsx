import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { JoyAgent } from '../agents'

const hermes = vi.hoisted(() => ({ hireAgent: vi.fn(), useAgents: vi.fn(), goTo: vi.fn() }))
const brain = vi.hoisted(() => ({ useWorkspaces: vi.fn() }))

vi.mock('../hermes', () => hermes)
vi.mock('../brain/useBrain', () => brain)
vi.mock('../ui/mascots/Mascot', () => ({
  Mascot: ({ name }: { name: string }) => <span data-mascot={name} />
}))

import { HireDialog } from './HireDialog'

const agent = (id: string, name: string, mascot: JoyAgent['mascot']): JoyAgent => ({
  id,
  name,
  role: '',
  mascot,
  workspace: null,
  status: '',
  state: 'idle',
  lastActive: '',
  chatSessionId: null
})

const STAFF = [agent('default', 'Stella', 'stella'), agent('frank', 'Frank', 'frank')]
const onClose = vi.fn()

const show = () => render(<HireDialog onClose={onClose} />)
const field = (name: string) => screen.getByRole('textbox', { name }) as HTMLInputElement
const workspace = () => screen.getByRole('combobox', { name: 'Workspace' }) as HTMLSelectElement
const hireButton = () => screen.getByRole('button', { name: 'Hire' })

function fill(name = 'Ganza', role = 'Writer for the bakery') {
  fireEvent.change(field('Name'), { target: { value: name } })
  fireEvent.change(field('Role'), { target: { value: role } })
}

beforeEach(() => {
  vi.clearAllMocks()
  hermes.useAgents.mockReturnValue({ agents: STAFF, reach: 'ready' })
  hermes.hireAgent.mockResolvedValue({ ok: true, greeted: true })
  brain.useWorkspaces.mockReturnValue([{ id: 3, name: 'Bakery', memberIds: ['frank'], readerIds: [], memoryCount: 0 }])
})

afterEach(cleanup)

describe('HireDialog', () => {
  it('asks for a name, a role, a character and a Workspace', () => {
    show()

    expect(field('Name').value).toBe('')
    expect(field('Role').value).toBe('')
    expect(screen.getAllByRole('radio')).toHaveLength(8)
    expect([...workspace().options].map(option => option.text)).toEqual(['None for now', 'Bakery'])
  })

  it('starts on a character no Agent wears yet', () => {
    show()

    expect((screen.getByRole('radio', { name: 'Shema' }) as HTMLInputElement).checked).toBe(true)
  })

  it('hires with what was typed and picked, then closes', async () => {
    show()
    fill()
    fireEvent.click(screen.getByRole('radio', { name: 'Ganza' }))
    fireEvent.change(workspace(), { target: { value: '3' } })
    fireEvent.click(hireButton())

    await waitFor(() => expect(onClose).toHaveBeenCalled())
    expect(hermes.hireAgent).toHaveBeenCalledWith(
      { id: 'ganza', name: 'Ganza', role: 'Writer for the bakery', mascot: 'ganza', workspaceId: 3 },
      expect.objectContaining({ from: 'text' })
    )
  })

  it('hires into no Workspace when none is picked', async () => {
    show()
    fill()
    fireEvent.click(hireButton())

    await waitFor(() => expect(hermes.hireAgent).toHaveBeenCalled())
    expect(hermes.hireAgent.mock.calls[0][0]).toMatchObject({ workspaceId: null })
  })

  it.each([
    ['Frank', 'Writer', 'You already have an Agent called Frank.'],
    ['joybot', 'Writer', 'That name belongs to the app. Pick another.'],
    ['', 'Writer', 'An Agent needs a name.'],
    ['Ganza', '  ', 'An Agent needs a role: what it does, in one sentence.'],
    ['Ganza', 'x'.repeat(201), 'A role is at most 200 characters.']
  ])('refuses the name %j with the role %j, and hires nobody', (name, role, reason) => {
    show()
    fill(name, role)
    fireEvent.click(hireButton())

    expect(screen.getByRole('alert').textContent).toBe(reason)
    expect(hermes.hireAgent).not.toHaveBeenCalled()
  })

  it('says which step failed and tries again from where it can', async () => {
    hermes.hireAgent.mockResolvedValueOnce({ ok: false, reached: 'attach' })
    show()
    fill()
    fireEvent.click(hireButton())

    await waitFor(() =>
      expect(screen.getByRole('alert').textContent).toBe('Ganza was created, but could not be connected to the Brain.')
    )
    expect(onClose).not.toHaveBeenCalled()

    fireEvent.click(screen.getByRole('button', { name: 'Try again' }))

    await waitFor(() => expect(onClose).toHaveBeenCalled())
    expect(hermes.hireAgent).toHaveBeenCalledTimes(2)
    expect(hermes.hireAgent.mock.calls[1][0]).toMatchObject({ id: 'ganza' })
    expect(hermes.hireAgent.mock.calls[1][1]).toMatchObject({ from: 'record' })
  })

  it('starts over when nothing was created', async () => {
    hermes.hireAgent.mockResolvedValueOnce({ ok: false, reached: 'create' })
    show()
    fill()
    fireEvent.click(hireButton())

    await waitFor(() => expect(screen.getByRole('alert').textContent).toBe('Ganza could not be created. Nothing was changed.'))
    fireEvent.click(screen.getByRole('button', { name: 'Try again' }))

    await waitFor(() => expect(hermes.hireAgent).toHaveBeenCalledTimes(2))
    expect(hermes.hireAgent.mock.calls[1][1]).toMatchObject({ from: 'text' })
  })

  it('tells the Owner to connect a model when the new Agent cannot answer', async () => {
    hermes.hireAgent.mockResolvedValue({ ok: true, greeted: false, reason: 'no-model' })
    show()
    fill()
    fireEvent.click(hireButton())

    await waitFor(() =>
      expect(screen.getByRole('status').textContent).toBe('Ganza is hired, but cannot answer yet: no model is connected.')
    )
    expect(onClose).not.toHaveBeenCalled()

    fireEvent.click(screen.getByRole('button', { name: 'Connect a model' }))

    expect(hermes.goTo).toHaveBeenCalledWith('/settings?tab=providers&pview=keys')
    expect(onClose).toHaveBeenCalled()
  })

  it('does not hire twice while a hire is under way', () => {
    hermes.hireAgent.mockReturnValue(new Promise(() => {}))
    show()
    fill()
    fireEvent.click(hireButton())
    fireEvent.click(screen.getByRole('button', { name: 'Hiring…' }))

    expect(hermes.hireAgent).toHaveBeenCalledTimes(1)
  })
})
