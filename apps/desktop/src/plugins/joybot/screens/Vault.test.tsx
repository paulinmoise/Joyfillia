import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { KeysFromBefore, VaultEntry } from '../settings/vault'

const api = vi.hoisted(() => ({
  list: vi.fn(),
  add: vi.fn(),
  change: vi.fn(),
  remove: vi.fn(),
  takeBack: vi.fn(),
  keysFromBefore: vi.fn(),
  moveKeys: vi.fn(),
  putKeysBack: vi.fn()
}))

const hermes = vi.hoisted(() => ({ useAgents: vi.fn() }))
const places = vi.hoisted(() => ({ useAllWorkspaces: vi.fn() }))

vi.mock('../settings/vault', async importOriginal => ({ ...(await importOriginal<object>()), vaultApi: api }))
vi.mock('../hermes', () => hermes)
vi.mock('../shell/workspaces', () => places)

import { Vault } from './Vault'

/** A made-up value. It must reach the add-on's door and nowhere else. */
const PLANTED = 'zz-planted-71e2c4-not-a-real-key'

const entry = (over: Partial<VaultEntry>): VaultEntry => ({
  name: 'Delivery service key',
  kind: 'key',
  host: 'api.delivery.example',
  commandName: 'VAULT_DELIVERY_SERVICE_KEY',
  workspaceIds: [2],
  yesAgents: [],
  addedAt: '',
  changedAt: '',
  ...over
})

const DELIVERY = entry({})
const SHOP = entry({ name: 'Shop admin password', kind: 'login', host: 'shop.example', workspaceIds: [], yesAgents: ['teta'] })
const TILL = entry({ name: 'Till password', kind: 'password', host: null, workspaceIds: [] })
const ANY = entry({ name: 'Search key', host: null, workspaceIds: [2, 3] })

/** Every string React keeps for the tree under `root`: each hook's state and each element's props. */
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

const logged: unknown[][] = []

function traces(root: HTMLElement): string {
  const page = root.ownerDocument
  const fields = [...page.querySelectorAll('input, textarea')].map(field => (field as HTMLInputElement).value)

  return [page.body.innerHTML, ...fields, reactKept(root), JSON.stringify(logged)].join('\n')
}

const card = (title: string) => screen.getByRole('region', { name: title })

beforeEach(() => {
  for (const level of ['log', 'info', 'warn', 'error', 'debug'] as const) {
    vi.spyOn(console, level).mockImplementation((...args: unknown[]) => void logged.push(args))
  }

  Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: vi.fn(), write: vi.fn() } })
  hermes.useAgents.mockReturnValue({ agents: [{ id: 'teta', name: 'Teta' }], reach: 'reached' })
  places.useAllWorkspaces.mockReturnValue([
    { id: 2, name: 'MenyaAI', memberIds: [], readerIds: [], memoryCount: 0 },
    { id: 3, name: 'Bakery', memberIds: [], readerIds: [], memoryCount: 0 }
  ])
  api.list.mockResolvedValue([DELIVERY, SHOP, TILL, ANY])
  api.keysFromBefore.mockResolvedValue({ state: 'left', count: 3 } satisfies KeysFromBefore)
  api.add.mockResolvedValue(DELIVERY)
  api.moveKeys.mockResolvedValue(undefined)
  api.putKeysBack.mockResolvedValue(undefined)
})

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
  vi.clearAllMocks()
  logged.length = 0
})

describe('Vault', () => {
  it('lists each name with what it is and where it may be used, and never a value', async () => {
    render(<Vault />)

    const list = card('In the Vault')

    expect(await within(list).findByText('Delivery service key')).toBeTruthy()
    expect(within(list).getByText('Only for api.delivery.example · used by name in MenyaAI')).toBeTruthy()
    expect(within(list).getByText('A saved login for shop.example · Teta may use it · not chosen for any Workspace yet')).toBeTruthy()
    expect(within(list).getByText('A password · not chosen for any Workspace yet')).toBeTruthy()
    expect(within(list).getByText('A key for any site · used by name in MenyaAI and Bakery')).toBeTruthy()
    expect(within(list).getAllByRole('button', { name: /^Change / })).toHaveLength(4)
    expect(within(list).getByText('How your Agents use them')).toBeTruthy()
  })

  it('says a saved login with no yes yet asks first the first time', async () => {
    api.list.mockResolvedValue([{ ...SHOP, yesAgents: [], workspaceIds: [3] }])
    render(<Vault />)

    expect(await screen.findByText('A saved login for shop.example · asks first the first time · used by name in Bakery')).toBeTruthy()
  })

  it('says so when nothing is in the Vault', async () => {
    api.list.mockResolvedValue([])
    render(<Vault />)

    expect(await screen.findByText('Nothing is in the Vault yet. Add a key, a password or a login for a site.')).toBeTruthy()
  })

  it('says the Vault cannot be read, and shows no list, when the door fails', async () => {
    api.list.mockRejectedValue(new Error('no'))
    render(<Vault />)

    expect(await screen.findByText('The Vault cannot be read right now.')).toBeTruthy()
    expect(screen.queryByRole('button', { name: /^Change / })).toBeNull()
  })

  it('adds a key from "Add", reads the list again, and keeps nothing of the value anywhere on the page', async () => {
    const { container } = render(<Vault />)

    await screen.findByText('Delivery service key')
    fireEvent.click(within(card('Add to the Vault')).getByRole('button', { name: 'Add' }))
    fireEvent.change(screen.getByLabelText('Name'), { target: { value: 'New key' } })
    fireEvent.change(screen.getByLabelText('The key'), { target: { value: PLANTED } })
    fireEvent.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Add' }))

    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    expect(api.add).toHaveBeenCalledWith(expect.objectContaining({ name: 'New key', value: PLANTED }))
    expect(api.list).toHaveBeenCalledTimes(2)
    expect(traces(container)).not.toContain(PLANTED)
    expect(navigator.clipboard.writeText).not.toHaveBeenCalled()
  })

  it('opens "Change" on that entry with its value field empty', async () => {
    render(<Vault />)

    fireEvent.click(await screen.findByRole('button', { name: 'Change Shop admin password' }))

    const dialog = screen.getByRole('dialog')

    expect(within(dialog).getByRole('heading', { name: 'Change Shop admin password' })).toBeTruthy()
    expect((within(dialog).getByLabelText('The password') as HTMLInputElement).value).toBe('')
    expect(within(dialog).getByText('Teta may use it without asking')).toBeTruthy()
  })

  describe('Keys from before', () => {
    const MOVED = { ok: true, refreshed: true, steps: [{ agent: 'default', key: 'OPENROUTER_API_KEY', moved: true, why: '' }] }

    it('counts the keys still in the older file, and moves them on a press', async () => {
      render(<Vault />)

      const before = card('Keys from before')

      expect(await within(before).findByText('3 keys are still in an older file that any program on this computer can read.')).toBeTruthy()
      api.keysFromBefore.mockResolvedValue({ state: 'moved' })
      api.moveKeys.mockResolvedValue(MOVED)
      fireEvent.click(within(before).getByRole('button', { name: 'Move them into the Vault' }))

      await waitFor(() => expect(api.moveKeys).toHaveBeenCalledTimes(1))
      expect(await within(before).findByText('All keys are in the Vault')).toBeTruthy()
      expect(api.list).toHaveBeenCalledTimes(2)
    })

    it('names each key that did not move, with the add-on’s words', async () => {
      api.moveKeys.mockResolvedValue({
        ok: false,
        refreshed: true,
        steps: [
          { agent: 'default', key: 'OPENROUTER_API_KEY', moved: true, why: '' },
          { agent: 'frank', key: 'AGENTMAIL_API_KEY', moved: false, why: 'The Vault did not give the same key back.' }
        ]
      })
      render(<Vault />)

      const before = card('Keys from before')

      fireEvent.click(await within(before).findByRole('button', { name: 'Move them into the Vault' }))

      const alert = await within(before).findByRole('alert')

      expect(alert.textContent).toContain('AGENTMAIL_API_KEY of frank did not move: The Vault did not give the same key back.')
      expect(alert.textContent).not.toContain('OPENROUTER_API_KEY')
    })

    it('says when the running engine did not take the change yet', async () => {
      api.moveKeys.mockResolvedValue({ ...MOVED, refreshed: false })
      render(<Vault />)

      fireEvent.click(await within(card('Keys from before')).findByRole('button', { name: 'Move them into the Vault' }))

      expect(await screen.findByText('Your Agents use them after Joyfillia starts again.')).toBeTruthy()
    })

    it('asks once before putting them back, and puts them back only on the yes', async () => {
      api.keysFromBefore.mockResolvedValue({ state: 'moved' })
      api.putKeysBack.mockResolvedValue({ ...MOVED })
      render(<Vault />)

      fireEvent.click(await within(card('Keys from before')).findByRole('button', { name: 'Put them back' }))

      const ask = screen.getByRole('dialog', { name: 'Put the keys back?' })

      expect(api.putKeysBack).not.toHaveBeenCalled()
      fireEvent.click(within(ask).getByRole('button', { name: 'Put them back' }))

      await waitFor(() => expect(api.putKeysBack).toHaveBeenCalledTimes(1))
      expect(screen.queryByRole('dialog')).toBeNull()
    })

    it('does nothing when the Owner keeps them in the Vault', async () => {
      api.keysFromBefore.mockResolvedValue({ state: 'moved' })
      render(<Vault />)

      fireEvent.click(await within(card('Keys from before')).findByRole('button', { name: 'Put them back' }))
      fireEvent.click(within(screen.getByRole('dialog', { name: 'Put the keys back?' })).getByRole('button', { name: 'Keep them in the Vault' }))

      expect(screen.queryByRole('dialog')).toBeNull()
      expect(api.putKeysBack).not.toHaveBeenCalled()
    })

    it('says nothing was found, and offers nothing, when neither place holds a key', async () => {
      api.keysFromBefore.mockResolvedValue({ state: 'none' })
      render(<Vault />)

      const before = card('Keys from before')

      expect(await within(before).findByText('No keys were found, in the older file or in the Vault.')).toBeTruthy()
      expect(within(before).queryByRole('button')).toBeNull()
    })

    it('offers nothing to press when it cannot tell', async () => {
      api.keysFromBefore.mockResolvedValue({ state: 'unknown' })
      render(<Vault />)

      const before = card('Keys from before')

      expect(await within(before).findByText('Whether keys are still in the older file cannot be told right now.')).toBeTruthy()
      expect(within(before).queryByRole('button')).toBeNull()
    })

    it('says a move that failed, and presses only once', async () => {
      let fail: (error: Error) => void = () => undefined
      api.moveKeys.mockReturnValue(new Promise((_resolve, reject) => (fail = reject)))
      render(<Vault />)

      const before = card('Keys from before')
      const move = await within(before).findByRole('button', { name: 'Move them into the Vault' })

      fireEvent.click(move)
      fireEvent.click(move)
      expect(api.moveKeys).toHaveBeenCalledTimes(1)
      await act(async () => fail(new Error('no')))
      expect((await within(before).findByRole('alert')).textContent).toContain("That didn't work. Try again.")
    })
  })

  // Text from the add-on that turns around, hides or holds controls is never drawn as it is.
  describe('text from the add-on', () => {
    const TURNS = 'Shop\u202Egnp.exe'

    it('draws a placeholder for a name, a host, an Agent and a step that hold such signs, and markup only as text', async () => {
      api.list.mockResolvedValue([
        entry({ name: TURNS, host: 'api\u200B.example' }),
        entry({ name: '<img src=x onerror=alert(1)>', kind: 'login', host: 'shop.example', yesAgents: ['te\u202Eta'], workspaceIds: [] })
      ])
      hermes.useAgents.mockReturnValue({ agents: [], reach: 'reached' })
      api.moveKeys.mockResolvedValue({ ok: false, refreshed: true, steps: [{ agent: 'fr\u202Eank', key: 'K\u200B', moved: false, why: 'no \u202Eway' }] })
      const { container } = render(<Vault />)

      expect(await screen.findByText('<img src=x onerror=alert(1)>')).toBeTruthy()
      fireEvent.click(within(card('Keys from before')).getByRole('button', { name: 'Move them into the Vault' }))
      await within(card('Keys from before')).findByRole('alert')

      const page = container.ownerDocument.body

      expect(page.querySelector('img')).toBeNull()
      expect(page.textContent).not.toMatch(/[\u202E\u200B]/)
      expect(page.textContent).toContain('[not shown: it holds signs that cannot be shown safely]')
      expect(screen.getByRole('button', { name: 'Change [not shown: it holds signs that cannot be shown safely]' })).toBeTruthy()
    })

    it('draws a placeholder for an Agent and a name in the Change dialog', async () => {
      api.list.mockResolvedValue([entry({ name: TURNS, kind: 'login', host: 'shop.example', yesAgents: ['te\u202Eta'] })])
      hermes.useAgents.mockReturnValue({ agents: [], reach: 'reached' })
      render(<Vault />)

      fireEvent.click(await screen.findByRole('button', { name: /^Change / }))

      const dialog = screen.getByRole('dialog')

      expect(dialog.textContent).not.toMatch(/[\u202E\u200B]/)
      expect(within(dialog).getByRole('heading').textContent).toBe('Change [not shown: it holds signs that cannot be shown safely]')
    })
  })
})
