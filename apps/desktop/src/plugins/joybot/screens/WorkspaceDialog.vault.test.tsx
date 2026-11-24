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

describe('WorkspaceDialog, names from the Vault, review fixes', () => {
  it('makes no second Workspace when its names could not be saved: it settles on the one made and tries the names again', async () => {
    vaultApi.choose.mockRejectedValueOnce(new VaultError('The Vault is busy.'))
    render(<WorkspaceDialog agents={[]} onClose={onClose} onSaved={onSaved} />)

    fireEvent.change(screen.getByLabelText('Name'), { target: { value: 'Lending' } })
    await waitFor(() => tick('Till password'))
    fireEvent.click(tick('Till password'))
    fireEvent.click(screen.getByRole('button', { name: 'Create' }))

    const said = await screen.findByRole('alert')

    expect(said.textContent).toContain('Lending was made, but its names from the Vault could not be saved. The Vault is busy.')
    expect(onSaved).toHaveBeenCalledTimes(1)
    expect(screen.queryByRole('button', { name: 'Create' })).toBeNull()

    fireEvent.click(screen.getByRole('button', { name: 'Try the names again' }))

    await waitFor(() => expect(onClose).toHaveBeenCalledTimes(1))
    expect(brain.createWorkspace).toHaveBeenCalledTimes(1)
    expect(vaultApi.choose).toHaveBeenLastCalledWith(7, ['Till password'])
  })

  it('closes on the Workspace made, without its names, when the Owner leaves them', async () => {
    vaultApi.choose.mockRejectedValueOnce(new VaultError(null))
    render(<WorkspaceDialog agents={[]} onClose={onClose} onSaved={onSaved} />)

    fireEvent.change(screen.getByLabelText('Name'), { target: { value: 'Lending' } })
    await waitFor(() => tick('Till password'))
    fireEvent.click(tick('Till password'))
    fireEvent.click(screen.getByRole('button', { name: 'Create' }))
    fireEvent.click(await screen.findByRole('button', { name: 'Close' }))

    expect(onClose).toHaveBeenCalledTimes(1)
    expect(brain.createWorkspace).toHaveBeenCalledTimes(1)
  })

  it('keeps a name chosen for this Workspace since the dialog opened', async () => {
    vaultApi.list
      .mockResolvedValueOnce([entry('Delivery service key', [2]), entry('Till password', [3])])
      .mockResolvedValueOnce([entry('Delivery service key', [2]), entry('Till password', [3]), entry('New key', [2, 3]), entry('Other key', [3])])
    render(<WorkspaceDialog agents={[]} onClose={onClose} onSaved={onSaved} workspace={BAKERY} />)

    await waitFor(() => tick('Till password'))
    fireEvent.click(tick('Till password'))
    fireEvent.click(screen.getByRole('button', { name: 'Save' }))

    await waitFor(() => expect(vaultApi.choose).toHaveBeenCalledWith(2, ['Delivery service key', 'Till password', 'New key']))
  })

  it('draws a placeholder for a name that holds signs that cannot be shown', async () => {
    vaultApi.list.mockResolvedValue([entry('Shop‮gnp.exe', [])])
    const { container } = render(<WorkspaceDialog agents={[]} onClose={onClose} onSaved={onSaved} workspace={BAKERY} />)

    expect(await screen.findByText('[not shown: it holds signs that cannot be shown safely]')).toBeTruthy()
    expect(container.ownerDocument.body.textContent).not.toContain('‮')
  })
})
