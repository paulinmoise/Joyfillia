import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import type { Workspace } from '../brain/api'

const BAKERY: Workspace = {
  id: 1,
  name: 'Bakery',
  memberIds: ['frank'],
  readerIds: [],
  memoryCount: 0,
  folder: 'C:\\Bakery'
}

vi.mock('../hermes', () => ({ startSession: vi.fn(), useAgents: () => ({ agents: [] }) }))
vi.mock('../library/useLibrary', () => ({
  useLibrary: () => ({ shelf: { items: [], added: [], states: {} }, unreachable: false, refresh: vi.fn() })
}))
vi.mock('../shell/place', () => ({ usePlace: () => 1 }))
vi.mock('../shell/workspaces', () => ({ useAllWorkspaces: () => [BAKERY] }))
vi.mock('../library/StoreShelf', () => ({
  StoreShelf: ({ query, target }: { query: string; target: null | Workspace }) => (
    <p>{`the store, for ${target?.name ?? 'nobody'}, searching "${query}"`}</p>
  )
}))

import { Library } from './Library'

afterEach(() => cleanup())

describe("the Library's two shelves (JF-29)", () => {
  it("opens on Joyfillia's own, and From other people shows the store for the same Workspace and search", () => {
    render(<Library />)

    expect(screen.getByRole('button', { name: "Joyfillia's own", pressed: true })).toBeTruthy()
    expect(screen.queryByText(/the store/)).toBeNull()

    fireEvent.change(screen.getByRole('searchbox'), { target: { value: 'calendar' } })
    fireEvent.click(screen.getByRole('button', { name: 'From other people' }))

    expect(screen.getByText('the store, for Bakery, searching "calendar"')).toBeTruthy()
    expect(screen.queryByRole('button', { name: 'Skills' })).toBeNull()
  })
})
