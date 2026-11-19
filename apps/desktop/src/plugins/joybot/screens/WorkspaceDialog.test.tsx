import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { JoyAgent } from '../agents'
import type { Workspace } from '../brain/api'

const api = vi.hoisted(() => ({ createWorkspace: vi.fn(), saveWorkspace: vi.fn() }))

vi.mock('../brain/api', () => ({
  brainApi: api,
  refusal: (error: unknown) => (error as { refusal?: string } | null)?.refusal ?? null
}))

import { WorkspaceDialog } from './WorkspaceDialog'

const agent = (id: string, name: string): JoyAgent => ({
  id,
  name,
  role: '',
  mascot: 'frank',
  workspace: null,
  status: '',
  state: 'idle',
  lastActive: '',
  chatSessionId: null
})

const STAFF = [agent('default', 'Stella'), agent('frank', 'Frank'), agent('shema', 'Shema'), agent('teta', 'Teta')]
const BAKERY: Workspace = { id: 2, name: 'Bakery', memberIds: ['frank'], readerIds: ['teta'], memoryCount: 4 }

const onClose = vi.fn()
const onSaved = vi.fn()

const place = (name: string) => screen.getByLabelText(`${name}'s place in this Workspace`) as HTMLSelectElement
const nameField = () => screen.getByLabelText('Name') as HTMLInputElement

beforeEach(() => {
  api.createWorkspace.mockResolvedValue({ id: 7, name: 'Lending', memberIds: [], readerIds: [], memoryCount: 0 })
  api.saveWorkspace.mockResolvedValue(BAKERY)
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('WorkspaceDialog', () => {
  it('creates a Workspace with the chosen Agents as Members and Readers', async () => {
    render(<WorkspaceDialog agents={STAFF} onClose={onClose} onSaved={onSaved} />)

    fireEvent.change(nameField(), { target: { value: ' Lending ' } })
    fireEvent.change(place('Frank'), { target: { value: 'member' } })
    fireEvent.change(place('Teta'), { target: { value: 'reader' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create' }))

    await waitFor(() => expect(api.createWorkspace).toHaveBeenCalledWith('Lending'))
    await waitFor(() => expect(api.saveWorkspace).toHaveBeenCalledWith(7, { memberIds: ['frank'], readerIds: ['teta'] }))
    await waitFor(() => expect(onSaved).toHaveBeenCalledTimes(1))
    expect(onClose).toHaveBeenCalledTimes(1)
  })

  it('creates a Workspace with nobody in it yet', async () => {
    render(<WorkspaceDialog agents={STAFF} onClose={onClose} onSaved={onSaved} />)

    fireEvent.change(nameField(), { target: { value: 'Lending' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create' }))

    await waitFor(() => expect(onSaved).toHaveBeenCalledTimes(1))
    expect(api.saveWorkspace).not.toHaveBeenCalled()
  })

  it('shows who is already in an existing Workspace, then renames it and changes them', async () => {
    render(<WorkspaceDialog agents={STAFF} onClose={onClose} onSaved={onSaved} workspace={BAKERY} />)

    expect(nameField().value).toBe('Bakery')
    expect([place('Frank').value, place('Shema').value, place('Teta').value]).toEqual(['member', 'none', 'reader'])

    fireEvent.change(nameField(), { target: { value: 'Kigali Bakery' } })
    fireEvent.change(place('Frank'), { target: { value: 'none' } })
    fireEvent.change(place('Shema'), { target: { value: 'member' } })
    fireEvent.click(screen.getByRole('button', { name: 'Save' }))

    await waitFor(() =>
      expect(api.saveWorkspace).toHaveBeenCalledWith(2, { name: 'Kigali Bakery', memberIds: ['shema'], readerIds: ['teta'] })
    )
    expect(api.createWorkspace).not.toHaveBeenCalled()
  })

  it('keeps an Agent that no longer exists in the Workspace it was in', async () => {
    const withGhost = { ...BAKERY, memberIds: ['frank', 'old-intern'] }

    render(<WorkspaceDialog agents={STAFF} onClose={onClose} onSaved={onSaved} workspace={withGhost} />)
    fireEvent.click(screen.getByRole('button', { name: 'Save' }))

    await waitFor(() =>
      expect(api.saveWorkspace).toHaveBeenCalledWith(2, { name: 'Bakery', memberIds: ['frank', 'old-intern'], readerIds: ['teta'] })
    )
  })

  // The review's finding: an Agent that showed up after the dialog opened (the list of Agents was
  // still loading) read as "Not in it", and Save removed it from the Workspace.
  it('keeps a Member whose Agent appears after the dialog opened', async () => {
    const view = render(<WorkspaceDialog agents={[STAFF[0]]} onClose={onClose} onSaved={onSaved} workspace={BAKERY} />)

    view.rerender(<WorkspaceDialog agents={STAFF} onClose={onClose} onSaved={onSaved} workspace={BAKERY} />)

    expect([place('Frank').value, place('Teta').value]).toEqual(['member', 'reader'])
    fireEvent.click(screen.getByRole('button', { name: 'Save' }))

    await waitFor(() =>
      expect(api.saveWorkspace).toHaveBeenCalledWith(2, { name: 'Bakery', memberIds: ['frank'], readerIds: ['teta'] })
    )
  })

  it('never offers the Chief of Staff, who belongs to the whole Company', () => {
    render(<WorkspaceDialog agents={STAFF} onClose={onClose} onSaved={onSaved} />)

    expect(screen.queryByLabelText("Stella's place in this Workspace")).toBeNull()
    expect(screen.getByLabelText("Frank's place in this Workspace")).toBeTruthy()
  })

  it('shows the refusal for a name already used, and stays open', async () => {
    api.createWorkspace.mockRejectedValue({ refusal: 'There is already a Workspace called "Bakery".' })
    render(<WorkspaceDialog agents={STAFF} onClose={onClose} onSaved={onSaved} />)

    fireEvent.change(nameField(), { target: { value: 'Bakery' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create' }))

    await waitFor(() => expect(screen.getByRole('alert').textContent).toBe('There is already a Workspace called "Bakery".'))
    expect(onClose).not.toHaveBeenCalled()
    expect(nameField().value).toBe('Bakery')
  })

  it('does not save an empty name', () => {
    render(<WorkspaceDialog agents={STAFF} onClose={onClose} onSaved={onSaved} />)

    expect((screen.getByRole('button', { name: 'Create' }) as HTMLButtonElement).disabled).toBe(true)
    fireEvent.change(nameField(), { target: { value: '   ' } })
    expect((screen.getByRole('button', { name: 'Create' }) as HTMLButtonElement).disabled).toBe(true)
  })

  it('says to hire first when there is no Agent to add', () => {
    render(<WorkspaceDialog agents={[STAFF[0]]} onClose={onClose} onSaved={onSaved} />)

    expect(screen.getByText('Hire an Agent first, then add it here.')).toBeTruthy()
  })

  it('closes on Cancel and on Escape without saving', () => {
    render(<WorkspaceDialog agents={STAFF} onClose={onClose} onSaved={onSaved} />)

    fireEvent.click(screen.getByRole('button', { name: 'Cancel' }))
    fireEvent.keyDown(screen.getByRole('dialog'), { key: 'Escape' })

    expect(onClose).toHaveBeenCalledTimes(2)
    expect(api.createWorkspace).not.toHaveBeenCalled()
  })
})
