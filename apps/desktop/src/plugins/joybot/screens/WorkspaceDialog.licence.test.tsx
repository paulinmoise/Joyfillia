// The Brain's own "new Workspace" dialog goes to the same door as Home's: POST /workspaces, which refuses
// with 402 and the add-on's sentence when Free has no room. It shows that sentence with Get Pro.
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const api = vi.hoisted(() => ({ createWorkspace: vi.fn(), saveWorkspace: vi.fn() }))
const getPro = vi.hoisted(() => ({ openGetPro: vi.fn() }))

vi.mock('../brain/api', () => ({
  brainApi: api,
  refusal: (error: unknown) => (error as { refusal?: string } | null)?.refusal ?? null
}))
vi.mock('../licence/proDialog', () => getPro)

import { WorkspaceDialog } from './WorkspaceDialog'

const FULL = 'On Free, you can have 3 Workspaces. Get Pro for more.'
const onSaved = vi.fn()

const create = () => {
  render(<WorkspaceDialog agents={[]} onClose={vi.fn()} onSaved={onSaved} />)
  fireEvent.change(screen.getByLabelText('Name'), { target: { value: 'Lending' } })
  fireEvent.click(screen.getByRole('button', { name: 'Create' }))
}

beforeEach(() => {
  api.createWorkspace.mockRejectedValue(new Error(`POST /workspaces 402: ${JSON.stringify({ detail: FULL })}`))
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('the Brain’s new Workspace dialog on Free', () => {
  it("shows the add-on's sentence, not a vague failure, when Free has no room", async () => {
    create()

    await waitFor(() => expect(screen.getByRole('alert').textContent).toContain(FULL))
    expect(screen.getAllByRole('alert')).toHaveLength(1)
    expect(onSaved).not.toHaveBeenCalled()
  })

  it('offers Get Pro with that sentence', async () => {
    create()

    await waitFor(() => expect(screen.getByRole('alert')).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: 'Get Pro' }))
    expect(getPro.openGetPro).toHaveBeenCalledWith(FULL)
  })

  it('leaves another failure as it was, with no Get Pro', async () => {
    api.createWorkspace.mockRejectedValue(new Error('network down'))
    create()

    await waitFor(() => expect(screen.getByRole('alert')).toBeTruthy())
    expect(screen.queryByRole('button', { name: 'Get Pro' })).toBeNull()
    expect(screen.queryByText(FULL)).toBeNull()
  })
})
