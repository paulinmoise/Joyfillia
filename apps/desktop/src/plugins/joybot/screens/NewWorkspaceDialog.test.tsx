import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type * as BrainApi from '../brain/api'

const api = vi.hoisted(() => ({
  createWorkspace: vi.fn(),
  setWorkspaceFolder: vi.fn(),
  lookAtFolder: vi.fn(),
  newFolder: vi.fn()
}))

const hermes = vi.hoisted(() => ({ chooseFolder: vi.fn() }))

vi.mock('../hermes', () => hermes)
vi.mock('../brain/api', async original => ({ ...(await original<typeof BrainApi>()), brainApi: api }))

import { folderName, NewWorkspaceDialog } from './NewWorkspaceDialog'

const CAKES = 'D:\\Work\\Kigali Cakes'
const refused = (words: string) => new Error(`POST /folders/look 422: ${JSON.stringify({ detail: words })}`)
const onClose = vi.fn()
const onSaved = vi.fn()

const show = (workspace?: Parameters<typeof NewWorkspaceDialog>[0]['workspace']) =>
  render(<NewWorkspaceDialog onClose={onClose} onSaved={onSaved} workspace={workspace} />)

const create = () => screen.getByRole('button', { name: 'Create Workspace' }) as HTMLButtonElement
const nameBox = () => screen.getByRole('textbox', { name: 'Name of the Workspace' }) as HTMLInputElement

beforeEach(() => {
  hermes.chooseFolder.mockResolvedValue(CAKES)
  api.lookAtFolder.mockResolvedValue({ path: CAKES, files: 14, more: false })
  api.createWorkspace.mockResolvedValue({ id: 7, name: 'Kigali Cakes', memberIds: [], readerIds: [], memoryCount: 0, folder: CAKES, tint: 'frank' })
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('folderName', () => {
  it('takes the last part of a path on either kind of computer', () => {
    expect(folderName(CAKES)).toBe('Kigali Cakes')
    expect(folderName('/home/moses/cakes/')).toBe('cakes')
    expect(folderName('')).toBe('')
  })
})

describe('the New Workspace dialog', () => {
  it('says what holds an Agent to the folder, and what does not', () => {
    show()

    expect(screen.getByText('Agents change files in this folder only')).toBeTruthy()
    expect(screen.getByText(/you are asked\. That holds for its file tools, and for a command that names a place outside/)).toBeTruthy()
    expect(screen.getByText(/A program an Agent starts is not watched\./)).toBeTruthy()
  })

  it('cannot create anything before a folder is chosen', () => {
    show()

    expect(screen.getByText('No folder chosen yet')).toBeTruthy()
    expect(create().disabled).toBe(true)
  })

  it('shows the chosen folder, what is in it, and names the Workspace after it', async () => {
    show()
    fireEvent.click(screen.getByRole('button', { name: 'Choose a folder' }))

    await waitFor(() => expect(screen.getByText(CAKES)).toBeTruthy())
    expect(screen.getByText(/14 files are in it already\. Nothing is moved or copied\./)).toBeTruthy()
    expect(nameBox().value).toBe('Kigali Cakes')
    expect(create().disabled).toBe(false)
  })

  it('keeps a name the Owner already typed', async () => {
    show()
    fireEvent.change(nameBox(), { target: { value: 'Cakes' } })
    fireEvent.click(screen.getByRole('button', { name: 'Choose a folder' }))

    await waitFor(() => expect(screen.getByText(CAKES)).toBeTruthy())
    expect(nameBox().value).toBe('Cakes')
  })

  it('does nothing when the Owner closes the folder window without choosing', async () => {
    hermes.chooseFolder.mockResolvedValue(null)
    show()
    fireEvent.click(screen.getByRole('button', { name: 'Choose a folder' }))

    await waitFor(() => expect(hermes.chooseFolder).toHaveBeenCalled())
    expect(api.lookAtFolder).not.toHaveBeenCalled()
    expect(screen.getByText('No folder chosen yet')).toBeTruthy()
  })

  it("says the engine's own words when a folder cannot be a Workspace", async () => {
    api.lookAtFolder.mockRejectedValue(refused('That folder is where Joyfillia keeps its own files. Choose another.'))
    show()
    fireEvent.click(screen.getByRole('button', { name: 'Choose a folder' }))

    await waitFor(() =>
      expect(screen.getByRole('alert').textContent).toBe('That folder is where Joyfillia keeps its own files. Choose another.')
    )
    expect(create().disabled).toBe(true)
  })

  it('creates the Workspace with its folder and the colour that was picked, and hands it back', async () => {
    show()
    fireEvent.click(screen.getByRole('button', { name: 'Choose a folder' }))
    await waitFor(() => expect(create().disabled).toBe(false))

    fireEvent.click(screen.getByRole('radio', { name: 'Colour 4' }))
    expect(screen.getByRole('radio', { name: 'Colour 4' }).getAttribute('aria-checked')).toBe('true')
    fireEvent.click(create())

    await waitFor(() => expect(api.createWorkspace).toHaveBeenCalledWith('Kigali Cakes', { folder: CAKES, tint: 'teta' }))
    await waitFor(() => expect(onSaved).toHaveBeenCalledWith(expect.objectContaining({ id: 7 })))
    expect(onClose).toHaveBeenCalled()
  })

  it('stays open and says why when the Workspace is refused', async () => {
    api.createWorkspace.mockRejectedValue(refused('There is already a Workspace called "Kigali Cakes".'))
    show()
    fireEvent.click(screen.getByRole('button', { name: 'Choose a folder' }))
    await waitFor(() => expect(create().disabled).toBe(false))
    fireEvent.click(create())

    await waitFor(() => expect(screen.getByRole('alert').textContent).toBe('There is already a Workspace called "Kigali Cakes".'))
    expect(onClose).not.toHaveBeenCalled()
    expect(onSaved).not.toHaveBeenCalled()
  })

  it('starts with an empty folder named after the Workspace', async () => {
    api.newFolder.mockResolvedValue({ path: 'C:\\Users\\moses\\Joyfillia\\Cakes', files: 0, more: false })
    show()
    fireEvent.change(nameBox(), { target: { value: 'Cakes' } })
    fireEvent.click(screen.getByRole('button', { name: 'Start with an empty folder' }))

    await waitFor(() => expect(api.newFolder).toHaveBeenCalledWith('Cakes'))
    await waitFor(() => expect(screen.getByText(/This folder is empty\./)).toBeTruthy())
    expect(create().disabled).toBe(false)
  })

  it('asks for a name before it makes an empty folder', () => {
    show()
    fireEvent.click(screen.getByRole('button', { name: 'Start with an empty folder' }))

    expect(screen.getByRole('alert').textContent).toBe('Give the Workspace a name first.')
    expect(api.newFolder).not.toHaveBeenCalled()
  })

  it('says more than a thousand files as more than a thousand', async () => {
    api.lookAtFolder.mockResolvedValue({ path: CAKES, files: 1000, more: true })
    show()
    fireEvent.click(screen.getByRole('button', { name: 'Choose a folder' }))

    await waitFor(() => expect(screen.getByText(/More than 1000 files are in it already/)).toBeTruthy())
  })

  it('asks only for the folder of a Workspace that was made before folders, and keeps its name', async () => {
    const bakery = { id: 1, name: 'Bakery', memberIds: ['frank'], readerIds: [], memoryCount: 3, folder: null, tint: null }

    api.setWorkspaceFolder.mockResolvedValue({ ...bakery, folder: CAKES })
    show(bakery)

    expect(screen.getByRole('dialog', { name: 'A folder for Bakery' })).toBeTruthy()
    expect(screen.queryByRole('textbox')).toBeNull()
    expect(screen.queryByRole('button', { name: 'Start with an empty folder' })).toBeNull()

    fireEvent.click(screen.getByRole('button', { name: 'Choose a folder' }))
    await waitFor(() => expect((screen.getByRole('button', { name: 'Use this folder' }) as HTMLButtonElement).disabled).toBe(false))
    fireEvent.click(screen.getByRole('button', { name: 'Use this folder' }))

    await waitFor(() => expect(api.setWorkspaceFolder).toHaveBeenCalledWith(1, CAKES))
    expect(api.createWorkspace).not.toHaveBeenCalled()
    await waitFor(() => expect(onSaved).toHaveBeenCalledWith(expect.objectContaining({ folder: CAKES })))
  })
})
