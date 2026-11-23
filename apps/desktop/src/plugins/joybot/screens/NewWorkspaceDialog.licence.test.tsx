import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type * as BrainApi from '../brain/api'

const api = vi.hoisted(() => ({ createWorkspace: vi.fn(), setWorkspaceFolder: vi.fn(), lookAtFolder: vi.fn(), newFolder: vi.fn() }))
const hermes = vi.hoisted(() => ({ chooseFolder: vi.fn() }))
const licence = vi.hoisted(() => ({ useLicence: vi.fn() }))
const getPro = vi.hoisted(() => ({ openGetPro: vi.fn() }))

vi.mock('../hermes', () => hermes)
vi.mock('../brain/api', async original => ({ ...(await original<typeof BrainApi>()), brainApi: api }))
vi.mock('../licence/useLicence', () => licence)
vi.mock('../licence/proDialog', () => getPro)

import { toLicence } from '../licence/model'

import { NewWorkspaceDialog } from './NewWorkspaceDialog'

const FULL = 'On Free, you can have 3 Workspaces. Get Pro for more.'
const CAKES = String.raw`D:\Work\Kigali Cakes`

const answer = (used: number | null, limit: number | null, may = true, sentence: null | string = null) => ({ used, limit, may, sentence })

const free = (used: number, may = true) =>
  toLicence({
    pro: false,
    workspaces: answer(used, 3, may, may ? null : FULL),
    agents: answer(1, 4),
    sessions: answer(null, 5),
    workers: answer(null, 3)
  })

const show = (workspace?: Parameters<typeof NewWorkspaceDialog>[0]['workspace']) =>
  render(<NewWorkspaceDialog onClose={vi.fn()} onSaved={vi.fn()} workspace={workspace} />)

beforeEach(() => {
  hermes.chooseFolder.mockResolvedValue(CAKES)
  api.lookAtFolder.mockResolvedValue({ path: CAKES, files: 14, more: false })
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('Free in New Workspace', () => {
  it('says what the Workspace about to be made will count as, as drawn on JF-05', () => {
    licence.useLicence.mockReturnValue(free(2))
    show()

    expect(screen.getByText('This will be 3 of 3 Workspaces on Free')).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Create Workspace' })).toBeTruthy()
  })

  it('says nothing about Free on Pro, before an answer, or when a Workspace is only given its folder', () => {
    licence.useLicence.mockReturnValue(null)
    show()
    expect(screen.queryByText(/on Free/)).toBeNull()
    cleanup()

    licence.useLicence.mockReturnValue(free(3, false))
    show({ id: 1, name: 'Cakes', memberIds: [], readerIds: [], memoryCount: 0 })
    expect(screen.queryByText(/on Free/)).toBeNull()
    expect(screen.getByRole('button', { name: 'Use this folder' })).toBeTruthy()
  })

  it("at the limit, gives the add-on's sentence and Get Pro where the form would be", () => {
    licence.useLicence.mockReturnValue(free(3, false))
    show()

    expect(screen.getByText(FULL)).toBeTruthy()
    expect(screen.queryByRole('button', { name: 'Create Workspace' })).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Get Pro' }))
    expect(getPro.openGetPro).toHaveBeenCalledWith(FULL)
  })

  it('shows the same when the door refuses after the Owner filled the form (a second window made the third one)', async () => {
    licence.useLicence.mockReturnValue(free(2))
    api.createWorkspace.mockRejectedValue(new Error(`POST /workspaces 402: ${JSON.stringify({ detail: FULL })}`))
    show()

    fireEvent.click(screen.getByRole('button', { name: 'Choose a folder' }))
    await waitFor(() => expect(screen.getByText(CAKES)).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: 'Create Workspace' }))

    await waitFor(() => expect(screen.getByText(FULL)).toBeTruthy())
    expect(screen.queryByText("That didn't work. Try again.")).toBeNull()
    expect(screen.getByRole('button', { name: 'Get Pro' })).toBeTruthy()
  })
})
