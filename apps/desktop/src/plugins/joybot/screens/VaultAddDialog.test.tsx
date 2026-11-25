import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { VaultEntry } from '../settings/vault'

const api = vi.hoisted(() => ({ add: vi.fn(), change: vi.fn(), remove: vi.fn(), takeBack: vi.fn() }))

vi.mock('../settings/vault', async importOriginal => ({
  ...(await importOriginal<object>()),
  vaultApi: api
}))

import { VaultError } from '../settings/vault'

import { VaultAddDialog } from './VaultAddDialog'

/** A made-up value. It must reach the add-on's door and nowhere else. */
const PLANTED = 'zz-planted-4b7d0a-not-a-real-key'

const SHOP: VaultEntry = {
  name: 'Shop admin password',
  kind: 'login',
  host: 'shop.example',
  commandName: 'VAULT_SHOP_ADMIN_PASSWORD',
  workspaceIds: [],
  yesAgents: ['teta'],
  addedAt: '',
  changedAt: ''
}

const onClose = vi.fn()
const onSaved = vi.fn()
const logged: unknown[][] = []

/** Everything React keeps for the tree under `root`: every hook's state and every element's props. */
function reactKept(root: HTMLElement): string {
  const key = Object.keys(root).find(name => name.startsWith('__reactContainer$'))
  const seen = new WeakSet<object>()
  const out: string[] = []

  const walk = (value: unknown, depth: number): void => {
    if (typeof value === 'string') {
      out.push(value)

      return
    }

    if (depth > 12 || value === null || typeof value !== 'object' || seen.has(value) || value instanceof Node) {
      return
    }

    seen.add(value)

    for (const [name, inner] of Object.entries(value)) {
      if (name !== '_owner' && name !== 'return' && name !== 'stateNode' && name !== 'alternate') {
        walk(inner, depth + 1)
      }
    }
  }

  const fibers = (fiber: null | { child?: unknown; sibling?: unknown; memoizedState?: unknown; memoizedProps?: unknown }): void => {
    for (let at = fiber; at; at = at.sibling as typeof fiber) {
      walk(at.memoizedState, 0)
      walk(at.memoizedProps, 0)
      fibers(at.child as typeof fiber)
    }
  }

  if (!key) {
    throw new Error('React has no tree on this element: the search would find nothing')
  }

  // The container keeps the first root fiber it was given; the tree on screen now is its root's `current`.
  const first = (root as unknown as Record<string, { stateNode?: { current?: unknown } }>)[key]
  fibers((first.stateNode?.current ?? first) as Parameters<typeof fibers>[0])

  if (!out.length) {
    throw new Error('React kept nothing that could be searched: the search would find nothing')
  }

  return out.join('\n')
}

/** Every place on screen a value could still be: the page, every field, React's state, the console. */
function traces(root: HTMLElement): string {
  const page = root.ownerDocument
  const fields = [...page.querySelectorAll('input, textarea')].map(field => (field as HTMLInputElement).value)

  return [page.body.innerHTML, ...fields, reactKept(root), JSON.stringify(logged)].join('\n')
}

const field = (label: string) => screen.getByLabelText(label) as HTMLInputElement

beforeEach(() => {
  for (const level of ['log', 'info', 'warn', 'error', 'debug'] as const) {
    vi.spyOn(console, level).mockImplementation((...args: unknown[]) => void logged.push(args))
  }

  Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: vi.fn(), write: vi.fn() } })
  api.add.mockResolvedValue({ ...SHOP, kind: 'key', host: null, name: 'Delivery service key' })
  api.change.mockResolvedValue(SHOP)
  api.remove.mockResolvedValue(undefined)
  api.takeBack.mockResolvedValue(undefined)
})

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
  vi.clearAllMocks()
  logged.length = 0
})

describe('VaultAddDialog, adding', () => {
  it('sends a key with its host to the add door, then keeps nothing of the value', async () => {
    const { container } = render(<VaultAddDialog agentNames={{}} onClose={onClose} onSaved={onSaved} />)

    fireEvent.change(field('Name'), { target: { value: 'Delivery service key' } })
    fireEvent.change(field('The one site it is for'), { target: { value: 'api.delivery.example' } })
    fireEvent.change(field('The key'), { target: { value: PLANTED } })
    fireEvent.click(screen.getByRole('button', { name: 'Add' }))

    await waitFor(() => expect(onSaved).toHaveBeenCalledTimes(1))
    expect(api.add).toHaveBeenCalledWith({ name: 'Delivery service key', kind: 'key', value: PLANTED, host: 'api.delivery.example', username: '' })
    expect(traces(container)).not.toContain(PLANTED)
    expect(navigator.clipboard.writeText).not.toHaveBeenCalled()
  })

  it('empties the field at once, before the door has answered', async () => {
    let answer: (entry: VaultEntry) => void = () => undefined
    api.add.mockReturnValue(new Promise<VaultEntry>(resolve => (answer = resolve)))
    const { container } = render(<VaultAddDialog agentNames={{}} onClose={onClose} onSaved={onSaved} />)

    fireEvent.change(field('Name'), { target: { value: 'Delivery service key' } })
    fireEvent.change(field('The key'), { target: { value: PLANTED } })
    fireEvent.click(screen.getByRole('button', { name: 'Add' }))

    expect(api.add).toHaveBeenCalledTimes(1)
    expect(field('The key').value).toBe('')
    expect(traces(container)).not.toContain(PLANTED)
    await act(async () => answer(SHOP))
  })

  it('keeps nothing of the value when the door refuses it, and shows the refusal', async () => {
    api.add.mockRejectedValue(new VaultError('That name is already in the Vault.'))
    const { container } = render(<VaultAddDialog agentNames={{}} onClose={onClose} onSaved={onSaved} />)

    fireEvent.change(field('Name'), { target: { value: 'Delivery service key' } })
    fireEvent.change(field('The key'), { target: { value: PLANTED } })
    fireEvent.click(screen.getByRole('button', { name: 'Add' }))

    expect((await screen.findByRole('alert')).textContent).toContain('That name is already in the Vault.')
    expect(field('The key').value).toBe('')
    expect(onSaved).not.toHaveBeenCalled()
    expect(traces(container)).not.toContain(PLANTED)
  })

  it('keeps nothing of the value when the call fails with no sentence', async () => {
    api.add.mockRejectedValue(new VaultError(null))
    const { container } = render(<VaultAddDialog agentNames={{}} onClose={onClose} onSaved={onSaved} />)

    fireEvent.change(field('Name'), { target: { value: 'K' } })
    fireEvent.change(field('The key'), { target: { value: PLANTED } })
    fireEvent.click(screen.getByRole('button', { name: 'Add' }))

    expect((await screen.findByRole('alert')).textContent).toContain('It was not kept. Type it again.')
    expect(traces(container)).not.toContain(PLANTED)
  })

  it('types the value in a password field the browser does not fill or keep', () => {
    render(<VaultAddDialog agentNames={{}} onClose={onClose} onSaved={onSaved} />)

    const value = field('The key')

    expect(value.type).toBe('password')
    expect(value.autocomplete).toBe('new-password')
    expect(value.getAttribute('spellcheck')).toBe('false')
  })

  it('keeps nothing of a value typed and then given up with Cancel', () => {
    const { container } = render(<VaultAddDialog agentNames={{}} onClose={onClose} onSaved={onSaved} />)

    fireEvent.change(field('The key'), { target: { value: PLANTED } })
    fireEvent.click(screen.getByRole('button', { name: 'Cancel' }))

    expect(onClose).toHaveBeenCalledTimes(1)
    expect(field('The key').value).toBe('')
    expect(traces(container)).not.toContain(PLANTED)
  })

  it('sends a saved login with its site and the name signed in with', async () => {
    render(<VaultAddDialog agentNames={{}} onClose={onClose} onSaved={onSaved} />)

    fireEvent.click(screen.getByRole('radio', { name: 'A saved login' }))
    fireEvent.change(field('Name'), { target: { value: 'Shop admin password' } })
    fireEvent.change(field('The site'), { target: { value: 'shop.example' } })
    fireEvent.change(field('The name you sign in with'), { target: { value: 'moses' } })
    fireEvent.change(field('The password'), { target: { value: PLANTED } })
    fireEvent.click(screen.getByRole('button', { name: 'Add' }))

    await waitFor(() =>
      expect(api.add).toHaveBeenCalledWith({ name: 'Shop admin password', kind: 'login', value: PLANTED, host: 'shop.example', username: 'moses' })
    )
  })

  it('asks for a password with no site', async () => {
    render(<VaultAddDialog agentNames={{}} onClose={onClose} onSaved={onSaved} />)

    fireEvent.click(screen.getByRole('radio', { name: 'A password' }))

    expect(screen.queryByLabelText('The one site it is for')).toBeNull()
    expect(screen.queryByLabelText('The site')).toBeNull()
  })

  it.each([
    ['no name', { name: '', value: PLANTED }, 'Give it a name first.'],
    ['no value', { name: 'K', value: '' }, 'Type the value first.']
  ])('does not call the door with %s', (_case, typed, said) => {
    render(<VaultAddDialog agentNames={{}} onClose={onClose} onSaved={onSaved} />)

    fireEvent.change(field('Name'), { target: { value: typed.name } })
    fireEvent.change(field('The key'), { target: { value: typed.value } })
    fireEvent.click(screen.getByRole('button', { name: 'Add' }))

    expect(api.add).not.toHaveBeenCalled()
    expect(screen.getByRole('alert').textContent).toContain(said)
  })

  it('does not call the door for a saved login with no site', () => {
    render(<VaultAddDialog agentNames={{}} onClose={onClose} onSaved={onSaved} />)

    fireEvent.click(screen.getByRole('radio', { name: 'A saved login' }))
    fireEvent.change(field('Name'), { target: { value: 'Shop' } })
    fireEvent.change(field('The password'), { target: { value: PLANTED } })
    fireEvent.click(screen.getByRole('button', { name: 'Add' }))

    expect(api.add).not.toHaveBeenCalled()
    expect(screen.getByRole('alert').textContent).toContain('Say which site it is for.')
  })
})

describe('VaultAddDialog, changing', () => {
  it('opens with the value field empty: a value is never filled back', () => {
    render(<VaultAddDialog agentNames={{ teta: 'Teta' }} entry={SHOP} onClose={onClose} onSaved={onSaved} />)

    expect(screen.getByRole('heading', { name: 'Change Shop admin password' })).toBeTruthy()
    expect(field('The password').value).toBe('')
    expect(field('The site').value).toBe('shop.example')
    expect(screen.queryByLabelText('Name')).toBeNull()
  })

  it('sends the new value to the change door under its name, then keeps nothing of it', async () => {
    const { container } = render(<VaultAddDialog agentNames={{ teta: 'Teta' }} entry={SHOP} onClose={onClose} onSaved={onSaved} />)

    fireEvent.change(field('The name you sign in with'), { target: { value: 'moses' } })
    fireEvent.change(field('The password'), { target: { value: PLANTED } })
    fireEvent.click(screen.getByRole('button', { name: 'Save' }))

    expect(field('The password').value).toBe('')
    await waitFor(() => expect(onSaved).toHaveBeenCalledTimes(1))
    expect(api.change).toHaveBeenCalledWith('Shop admin password', 'login', { value: PLANTED, host: 'shop.example', username: 'moses' })
    expect(traces(container)).not.toContain(PLANTED)
  })

  it('takes back an Agent’s first-use yes', async () => {
    render(<VaultAddDialog agentNames={{ teta: 'Teta' }} entry={SHOP} onClose={onClose} onSaved={onSaved} />)

    expect(screen.getByText('Teta may use it without asking')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Take back' }))

    await waitFor(() => expect(api.takeBack).toHaveBeenCalledWith('Shop admin password', 'teta'))
    expect(onSaved).toHaveBeenCalledTimes(1)
  })

  it('removes the entry only after a second press', async () => {
    render(<VaultAddDialog agentNames={{}} entry={SHOP} onClose={onClose} onSaved={onSaved} />)

    fireEvent.click(screen.getByRole('button', { name: 'Remove from the Vault' }))
    expect(api.remove).not.toHaveBeenCalled()
    fireEvent.click(screen.getByRole('button', { name: 'Remove' }))

    await waitFor(() => expect(api.remove).toHaveBeenCalledWith('Shop admin password'))
    expect(onSaved).toHaveBeenCalledTimes(1)
  })
})

describe('VaultAddDialog, a key losing its host', () => {
  const DELIVERY: VaultEntry = { ...SHOP, name: 'Delivery service key', kind: 'key', host: 'api.delivery.example', yesAgents: [] }

  it('asks once before a key may go to any site, and sends nothing until the yes', async () => {
    const { container } = render(<VaultAddDialog agentNames={{}} entry={DELIVERY} onClose={onClose} onSaved={onSaved} />)

    fireEvent.change(field('The one site it is for'), { target: { value: '  ' } })
    fireEvent.change(field('The key'), { target: { value: PLANTED } })
    fireEvent.click(screen.getByRole('button', { name: 'Save' }))

    expect(api.change).not.toHaveBeenCalled()
    expect(screen.getByText('This key could then go to any site.')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Let it go to any site' }))

    await waitFor(() => expect(api.change).toHaveBeenCalledWith('Delivery service key', 'key', { value: PLANTED, host: '', username: '' }))
    expect(field('The key').value).toBe('')
    expect(traces(container)).not.toContain(PLANTED)
  })

  it('keeps the host when the Owner says so, and sends nothing', () => {
    render(<VaultAddDialog agentNames={{}} entry={DELIVERY} onClose={onClose} onSaved={onSaved} />)

    fireEvent.change(field('The one site it is for'), { target: { value: '' } })
    fireEvent.change(field('The key'), { target: { value: PLANTED } })
    fireEvent.click(screen.getByRole('button', { name: 'Save' }))
    fireEvent.click(screen.getByRole('button', { name: 'Keep its site' }))

    expect(api.change).not.toHaveBeenCalled()
    expect(field('The one site it is for').value).toBe('api.delivery.example')
  })

  it('sends no site when only the value is typed: the Vault keeps the one in its protected file (review 217)', async () => {
    render(<VaultAddDialog agentNames={{}} entry={DELIVERY} onClose={onClose} onSaved={onSaved} />)

    expect(field('The one site it is for').value).toBe('api.delivery.example')
    fireEvent.change(field('The key'), { target: { value: PLANTED } })
    fireEvent.click(screen.getByRole('button', { name: 'Save' }))

    await waitFor(() => expect(api.change).toHaveBeenCalledTimes(1))
    expect(api.change.mock.calls[0][2]).toStrictEqual({ value: PLANTED, username: '' })
  })

  it('opens a key whose protected file holds no site with an empty field, and sends no site', async () => {
    render(<VaultAddDialog agentNames={{}} entry={{ ...DELIVERY, host: null }} onClose={onClose} onSaved={onSaved} />)

    expect(field('The one site it is for').value).toBe('')
    fireEvent.change(field('The key'), { target: { value: PLANTED } })
    fireEvent.click(screen.getByRole('button', { name: 'Save' }))

    await waitFor(() => expect(api.change).toHaveBeenCalledTimes(1))
    expect(api.change.mock.calls[0][2]).toStrictEqual({ value: PLANTED, username: '' })
  })

  it('does not ask when the host only changes', async () => {
    render(<VaultAddDialog agentNames={{}} entry={DELIVERY} onClose={onClose} onSaved={onSaved} />)

    fireEvent.change(field('The one site it is for'), { target: { value: 'api2.delivery.example' } })
    fireEvent.change(field('The key'), { target: { value: PLANTED } })
    fireEvent.click(screen.getByRole('button', { name: 'Save' }))

    await waitFor(() => expect(api.change).toHaveBeenCalledTimes(1))
  })
})
