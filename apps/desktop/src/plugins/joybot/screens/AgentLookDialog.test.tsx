import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { JoyAgent } from '../agents'

import { AgentLookDialog } from './AgentLookDialog'

const hermes = vi.hoisted(() => ({ saveAgentLook: vi.fn() }))

vi.mock('../hermes', () => hermes)
vi.mock('../ui/mascots/Mascot', () => ({
  Mascot: ({ name, label }: { name: string; label?: string }) => <span aria-label={label} data-mascot={name} />
}))

const FRANK: JoyAgent = {
  id: 'frank',
  name: 'frank',
  role: 'Researcher',
  mascot: 'shema',
  workspace: 'Bakery',
  status: '',
  state: 'idle',
  lastActive: '',
  chatSessionId: null
}

const onClose = vi.fn()

const show = (agent: JoyAgent = FRANK) => render(<AgentLookDialog agent={agent} onClose={onClose} />)
const nameField = () => screen.getByRole('textbox', { name: 'Name' }) as HTMLInputElement
const roleField = () => screen.getByRole('textbox', { name: 'Role' }) as HTMLInputElement
const character = (name: string) => screen.getByRole('radio', { name })
const preview = () => screen.getByTestId('look-preview').querySelector('[data-mascot]')?.getAttribute('data-mascot')

beforeEach(() => {
  vi.clearAllMocks()
  hermes.saveAgentLook.mockResolvedValue(undefined)
})

afterEach(cleanup)

describe('AgentLookDialog', () => {
  it('opens on the name and character the Agent has now', () => {
    show()

    expect(nameField().value).toBe('frank')
    expect((character('Shema') as HTMLInputElement).checked).toBe(true)
    expect(preview()).toBe('shema')
  })

  it('offers every character, each by its name', () => {
    show()

    expect(screen.getAllByRole('radio')).toHaveLength(8)
  })

  it('shows the picked character and the typed name before anything is saved', () => {
    show()

    fireEvent.click(character('Teta'))
    fireEvent.change(nameField(), { target: { value: '셀린 / Celine' } })

    expect(preview()).toBe('teta')
    expect(screen.getByTestId('look-preview').textContent).toContain('셀린 / Celine')
    expect(hermes.saveAgentLook).not.toHaveBeenCalled()
  })

  it('saves the name and the character for that Agent and closes', async () => {
    show()

    fireEvent.click(character('Teta'))
    fireEvent.change(nameField(), { target: { value: ' 셀린 / Celine ' } })
    fireEvent.click(screen.getByRole('button', { name: 'Save' }))

    await waitFor(() => expect(onClose).toHaveBeenCalled())
    expect(hermes.saveAgentLook).toHaveBeenCalledWith('frank', { name: '셀린 / Celine', mascot: 'teta', role: 'Researcher' })
  })

  it('says why a name is refused and saves nothing', () => {
    show()

    fireEvent.change(nameField(), { target: { value: '   ' } })
    fireEvent.click(screen.getByRole('button', { name: 'Save' }))

    expect(screen.getByRole('alert').textContent).toBe('An Agent needs a name.')
    expect(hermes.saveAgentLook).not.toHaveBeenCalled()
    expect(onClose).not.toHaveBeenCalled()
  })

  it('stays open and says so when the engine does not take the change', async () => {
    hermes.saveAgentLook.mockRejectedValue(new Error('no'))
    show()

    fireEvent.click(screen.getByRole('button', { name: 'Save' }))

    expect((await screen.findByRole('alert')).textContent).toBe("That didn't save. Try again.")
    expect(onClose).not.toHaveBeenCalled()
  })

  it('cannot be saved twice while the first save is on its way', () => {
    hermes.saveAgentLook.mockReturnValue(new Promise(() => {}))
    show()

    fireEvent.click(screen.getByRole('button', { name: 'Save' }))
    fireEvent.click(screen.getByRole('button', { name: 'Save' }))

    expect(hermes.saveAgentLook).toHaveBeenCalledTimes(1)
  })

  it('opens on the role the Agent has now, and saves a new one', async () => {
    show()
    expect(roleField().value).toBe('Researcher')

    fireEvent.change(roleField(), { target: { value: ' Analyst for the bakery ' } })
    fireEvent.click(screen.getByRole('button', { name: 'Save' }))

    await waitFor(() => expect(onClose).toHaveBeenCalled())
    expect(hermes.saveAgentLook).toHaveBeenCalledWith('frank', { name: 'frank', mascot: 'shema', role: 'Analyst for the bakery' })
  })

  it('refuses a role that is longer than a sentence, and saves nothing', () => {
    show()

    fireEvent.change(roleField(), { target: { value: 'x'.repeat(201) } })
    fireEvent.click(screen.getByRole('button', { name: 'Save' }))

    expect(screen.getByRole('alert').textContent).toBe('A role is at most 200 characters.')
    expect(hermes.saveAgentLook).not.toHaveBeenCalled()
  })
})
