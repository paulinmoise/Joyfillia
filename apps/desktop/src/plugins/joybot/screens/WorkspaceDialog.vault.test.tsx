import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { Workspace } from '../brain/api'
import type { VaultEntry } from '../settings/vault'

const brain = vi.hoisted(() => ({ createWorkspace: vi.fn(), saveWorkspace: vi.fn() }))
const vaultApi = vi.hoisted(() => ({ list: vi.fn(), choose: vi.fn() }))

vi.mock('../brain/api', () => ({
  brainApi: brain,
  refusal: (error: unknown) => (error as { refusal?: string } | null)?.refusal ?? null
}))
vi.mock('../settings/vault', async importOriginal => ({ ...(await importOriginal<object>()), vaultApi }))

import { VaultError } from '../settings/vault'

import { WorkspaceDialog } from './WorkspaceDialog'

const entry = (name: string, workspaceIds: number[]): VaultEntry => ({
  name,
  kind: 'key',
  host: null,
  commandName: `VAULT_${name.toUpperCase().replace(/\W+/g, '_')}`,
  workspaceIds,
  yesAgents: [],
  addedAt: '',
  changedAt: ''
})

const BAKERY: Workspace = { id: 2, name: 'Bakery', memberIds: [], readerIds: [], memoryCount: 0 }
const onClose = vi.fn()
const onSaved = vi.fn()
const tick = (name: string) => screen.getByRole('checkbox', { name: `Agents here may use ${name}` }) as HTMLInputElement

beforeEach(() => {
  brain.createWorkspace.mockResolvedValue({ ...BAKERY, id: 7, name: 'Lending' })
  brain.saveWorkspace.mockResolvedValue(BAKERY)
  vaultApi.list.mockResolvedValue([entry('Delivery service key', [2]), entry('Till password', [3])])
  vaultApi.choose.mockResolvedValue([])
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('WorkspaceDialog, names from the Vault', () => {
  it('ticks the names already chosen for this Workspace', async () => {
    render(<WorkspaceDialog agents={[]} onClose={onClose} onSaved={onSaved} workspace={BAKERY} />)

    await waitFor(() => expect(tick('Delivery service key').checked).toBe(true))
    expect(tick('Till password').checked).toBe(false)
  })

  it('chooses the ticked names for the Workspace when it is saved', async () => {
    render(<WorkspaceDialog agents={[]} onClose={onClose} onSaved={onSaved} workspace={BAKERY} />)

    await waitFor(() => tick('Till password'))
    fireEvent.click(tick('Till password'))
    fireEvent.click(tick('Delivery service key'))
    fireEvent.click(screen.getByRole('button', { name: 'Save' }))

    await waitFor(() => expect(vaultApi.choose).toHaveBeenCalledWith(2, ['Till password']))
    await waitFor(() => expect(onSaved).toHaveBeenCalledTimes(1))
  })

  it('chooses names for a new Workspace once it exists', async () => {
    render(<WorkspaceDialog agents={[]} onClose={onClose} onSaved={onSaved} />)

    fireEvent.change(screen.getByLabelText('Name'), { target: { value: 'Lending' } })
    await waitFor(() => tick('Till password'))
    fireEvent.click(tick('Till password'))
    fireEvent.click(screen.getByRole('button', { name: 'Create' }))

    await waitFor(() => expect(vaultApi.choose).toHaveBeenCalledWith(7, ['Till password']))
  })

  it('leaves the names as they are when no tick changed', async () => {
    render(<WorkspaceDialog agents={[]} onClose={onClose} onSaved={onSaved} workspace={BAKERY} />)

    await waitFor(() => tick('Till password'))
    fireEvent.click(screen.getByRole('button', { name: 'Save' }))

    await waitFor(() => expect(onSaved).toHaveBeenCalledTimes(1))
    expect(vaultApi.choose).not.toHaveBeenCalled()
  })

  it('leaves the names as they are, and says so, when the Vault cannot be read', async () => {
    vaultApi.list.mockRejectedValue(new VaultError(null))
    render(<WorkspaceDialog agents={[]} onClose={onClose} onSaved={onSaved} workspace={BAKERY} />)

    expect(await screen.findByText('The Vault cannot be read right now; its names are left as they are.')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Save' }))

    await waitFor(() => expect(onSaved).toHaveBeenCalledTimes(1))
    expect(vaultApi.choose).not.toHaveBeenCalled()
  })

  it('says the Vault’s refusal and stays open when the names are not taken', async () => {
    vaultApi.choose.mockRejectedValue(new VaultError('“Till password” is not in the Vault.'))
    render(<WorkspaceDialog agents={[]} onClose={onClose} onSaved={onSaved} workspace={BAKERY} />)

    await waitFor(() => tick('Till password'))
    fireEvent.click(tick('Till password'))
    fireEvent.click(screen.getByRole('button', { name: 'Save' }))

    expect((await screen.findByRole('alert')).textContent).toContain('“Till password” is not in the Vault.')
    expect(onClose).not.toHaveBeenCalled()
  })

  it('says when nothing is in the Vault yet', async () => {
    vaultApi.list.mockResolvedValue([])
    render(<WorkspaceDialog agents={[]} onClose={onClose} onSaved={onSaved} workspace={BAKERY} />)

    expect(await screen.findByText('Nothing is in the Vault yet.')).toBeTruthy()
  })
})

describe('WorkspaceDialog, names from the Vault, while open', () => {
  it('keeps the ticks made when the page draws the dialog again with the same Workspace', async () => {
    const view = render(<WorkspaceDialog agents={[]} onClose={onClose} onSaved={onSaved} workspace={BAKERY} />)

    await waitFor(() => tick('Till password'))
    fireEvent.click(tick('Till password'))
    view.rerender(<WorkspaceDialog agents={[]} onClose={onClose} onSaved={onSaved} workspace={{ ...BAKERY }} />)

    await new Promise(resolve => setTimeout(resolve, 0))
    expect(tick('Till password').checked).toBe(true)
    expect(vaultApi.list).toHaveBeenCalledTimes(1)
  })
})
