import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

const licence = vi.hoisted(() => ({ useLicence: vi.fn() }))
const getPro = vi.hoisted(() => ({ openGetPro: vi.fn() }))

vi.mock('../licence/useLicence', () => licence)
vi.mock('../licence/proDialog', () => getPro)
vi.mock('../shell/place', () => ({ showPlace: vi.fn() }))

import type { WorkspaceRow } from '../home'
import { toLicence } from '../licence/model'

import { HomeWorkspaces } from './HomeWorkspaces'

const answer = (used: number | null, limit: number | null, may = true, sentence: null | string = null) => ({ used, limit, may, sentence })

const FULL = 'On Free, you can have 3 Workspaces. Get Pro for more.'

const free = (used: number, may = true) =>
  toLicence({
    pro: false,
    workspaces: answer(used, 3, may, may ? null : FULL),
    agents: answer(1, 4),
    sessions: answer(null, 5),
    workers: answer(null, 3)
  })

const rows = (n: number): WorkspaceRow[] =>
  Array.from({ length: n }, (_, index) => ({ id: index + 1, name: `Place ${index + 1}`, members: 1, spent: null, about: null }))

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe("the Free line under Home's Workspaces", () => {
  it('says where the Owner stands, with no button while another Workspace may be made', () => {
    licence.useLicence.mockReturnValue(free(2))
    render(<HomeWorkspaces rows={rows(2)} />)

    expect(screen.getByText('2 of 3 Workspaces on Free')).toBeTruthy()
    expect(screen.queryByRole('button', { name: 'See Pro' })).toBeNull()
  })

  it('offers Pro at the limit, and asks for Get Pro with the add-on\'s sentence when pressed', () => {
    licence.useLicence.mockReturnValue(free(3, false))
    render(<HomeWorkspaces rows={rows(3)} />)

    expect(screen.getByText('3 of 3 Workspaces on Free')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'See Pro' }))
    expect(getPro.openGetPro).toHaveBeenCalledWith(FULL)
  })

  it('watches the number of Workspaces, so the line moves when one is made', () => {
    licence.useLicence.mockReturnValue(free(2))
    render(<HomeWorkspaces rows={rows(2)} />)

    expect(licence.useLicence).toHaveBeenCalledWith(2)
  })

  it('shows nothing on Pro, and nothing before the add-on has answered', () => {
    licence.useLicence.mockReturnValue(
      toLicence({ pro: true, workspaces: answer(5, null), agents: answer(1, 100), sessions: answer(null, null), workers: answer(null, null) })
    )
    render(<HomeWorkspaces rows={rows(5)} />)
    expect(screen.queryByText(/on Free/)).toBeNull()
    cleanup()

    licence.useLicence.mockReturnValue(null)
    render(<HomeWorkspaces rows={rows(1)} />)
    expect(screen.queryByText(/on Free/)).toBeNull()
  })
})
