import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type * as BrainApi from '../brain/api'

const api = vi.hoisted(() => ({ files: vi.fn(), readFile: vi.fn(), writeFile: vi.fn() }))
const hermes = vi.hoisted(() => ({ openAsPage: vi.fn(), putInMessageBox: vi.fn() }))
const listed = vi.hoisted(() => ({ refetch: vi.fn() }))

// The list is asked for once and kept, as the app's data layer keeps it between its refreshes.
vi.mock('@hermes/plugin-sdk', async () => {
  const { useEffect, useState } = await import('react')

  return {
    useQuery: ({ queryFn }: { queryFn: () => Promise<unknown> }) => {
      const [answer, setAnswer] = useState<{ data?: unknown; isError: boolean }>({ isError: false })

      useEffect(() => {
        const load = () =>
          queryFn().then(
            data => setAnswer({ data, isError: false }),
            () => setAnswer({ isError: true })
          )

        listed.refetch.mockImplementation(load)
        void load()
        // eslint-disable-next-line react-hooks/exhaustive-deps -- asked once, as the test means it
      }, [])

      return { ...answer, refetch: listed.refetch }
    }
  }
})
vi.mock('../hermes', () => hermes)
vi.mock('../brain/api', async original => ({ ...(await original<typeof BrainApi>()), brainApi: api }))

import { FilesPanel } from './FilesPanel'

const CAKES: BrainApi.Workspace = { id: 4, name: 'Kigali Cakes', memberIds: ['frank'], readerIds: [], memoryCount: 0, folder: 'D:\\cakes', tint: null }
const today = new Date().toISOString()
const file = (path: string, changedAt = today) => ({ path, size: 1200, changedAt })

const read = (path: string, over: Partial<BrainApi.FileRead> = {}): BrainApi.FileRead => ({ ...file(path), kind: 'text', text: 'Prices for June', ...over })

const onPage = vi.fn()
const show = (changed: string[] = []) => render(<FilesPanel changed={changed} onPage={onPage} workspace={CAKES} />)
const fileButton = (name: string) => screen.findByRole('button', { name })

beforeEach(() => {
  api.files.mockResolvedValue({ folder: 'D:\\cakes', more: false, files: [file('site/index.html'), file('notes.md'), file('old.txt', '2020-01-01T00:00:00Z'), file('logo.png')] })
  api.readFile.mockImplementation(async (_id: number, path: string) => read(path))
  api.writeFile.mockImplementation(async (_id: number, path: string, text: string) => read(path, { text }))
  hermes.putInMessageBox.mockResolvedValue(true)
  hermes.openAsPage.mockResolvedValue(true)
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('the list of files', () => {
  it("shows the Workspace's folders and files, and marks a file the Agent changed in this conversation", async () => {
    show(['D:\\cakes\\site\\index.html'])

    expect(await fileButton('site, 1 file')).toBeTruthy()
    expect(screen.getByRole('button', { name: 'index.html, changed in this conversation' })).toBeTruthy()
    expect(screen.getByRole('button', { name: 'notes.md' })).toBeTruthy()
    expect(api.files).toHaveBeenCalledWith(4)
  })

  it('folds a folder away and opens it again', async () => {
    show()
    fireEvent.click(await fileButton('site, 1 file'))
    expect(screen.queryByRole('button', { name: 'index.html' })).toBeNull()

    fireEvent.click(screen.getByRole('button', { name: 'site, 1 file' }))
    expect(screen.getByRole('button', { name: 'index.html' })).toBeTruthy()
  })

  it('finds a file by a part of its name, in a folded folder too', async () => {
    show()
    fireEvent.click(await fileButton('site, 1 file'))
    fireEvent.change(screen.getByRole('textbox', { name: 'Find a file' }), { target: { value: 'index' } })

    expect(screen.getByRole('button', { name: 'index.html' })).toBeTruthy()
    expect(screen.queryByRole('button', { name: 'notes.md' })).toBeNull()

    fireEvent.change(screen.getByRole('textbox', { name: 'Find a file' }), { target: { value: 'zzz' } })
    expect(screen.getByText('No file by that name.')).toBeTruthy()
  })

  it('shows only what changed today when asked', async () => {
    show()
    await fileButton('old.txt')
    fireEvent.click(screen.getByRole('radio', { name: 'Changed today' }))

    expect(screen.queryByRole('button', { name: 'old.txt' })).toBeNull()
    expect(screen.getByRole('button', { name: 'notes.md' })).toBeTruthy()
  })

  it('says so for an empty folder, for a list that was cut, and when the files cannot be read', async () => {
    api.files.mockResolvedValue({ folder: 'D:\\cakes', more: true, files: [] })
    show()
    expect(await screen.findByText('This folder is empty.')).toBeTruthy()
    expect(screen.getByText('Only the first 2,000 files are listed.')).toBeTruthy()
    cleanup()

    api.files.mockRejectedValue(new Error('unreachable'))
    show()
    expect(await screen.findByText('The files could not be read. Trying again…')).toBeTruthy()
  })
})

describe('one file', () => {
  it('is read on the right when it is chosen', async () => {
    show()
    fireEvent.click(await fileButton('notes.md'))

    expect(await screen.findByText('Prices for June')).toBeTruthy()
    expect(screen.getByRole('heading', { name: 'notes.md' })).toBeTruthy()
    // Once as the choice over the list, once as the mark on this file.
    expect(screen.getAllByText('Changed today')).toHaveLength(2)
    expect(api.readFile).toHaveBeenCalledWith(4, 'notes.md')
  })

  it('is changed by the Owner and saved', async () => {
    show()
    fireEvent.click(await fileButton('notes.md'))
    fireEvent.click(await screen.findByRole('button', { name: 'Edit' }))
    fireEvent.change(screen.getByRole('textbox', { name: 'What is in notes.md' }), { target: { value: 'Prices for July' } })
    fireEvent.click(screen.getByRole('button', { name: 'Save' }))

    await waitFor(() => expect(api.writeFile).toHaveBeenCalledWith(4, 'notes.md', 'Prices for July'))
    expect(await screen.findByText('Prices for July')).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Edit' })).toBeTruthy()
  })

  it('keeps what was typed and says so when it does not save, and gives up a change with Cancel', async () => {
    api.writeFile.mockRejectedValue(new Error('no'))
    show()
    fireEvent.click(await fileButton('notes.md'))
    fireEvent.click(await screen.findByRole('button', { name: 'Edit' }))
    fireEvent.change(screen.getByRole('textbox', { name: 'What is in notes.md' }), { target: { value: 'Half a thought' } })
    fireEvent.click(screen.getByRole('button', { name: 'Save' }))

    expect((await screen.findByRole('alert')).textContent).toBe("That didn't save. Try again.")
    expect((screen.getByRole('textbox', { name: 'What is in notes.md' }) as HTMLTextAreaElement).value).toBe('Half a thought')

    fireEvent.click(screen.getByRole('button', { name: 'Cancel' }))
    expect(screen.getByText('Prices for June')).toBeTruthy()
  })

  it('is not shown as text when it is a picture, and can be opened as a page', async () => {
    api.readFile.mockResolvedValue(read('logo.png', { kind: 'picture', text: null }))
    show()
    fireEvent.click(await fileButton('logo.png'))

    expect(await screen.findByText('This is a picture. Open it as a page to see it.')).toBeTruthy()
    expect(screen.queryByRole('button', { name: 'Edit' })).toBeNull()

    fireEvent.click(screen.getByRole('button', { name: 'Open as a page' }))
    await waitFor(() => expect(onPage).toHaveBeenCalled())
    expect(hermes.openAsPage).toHaveBeenCalledWith('D:\\cakes/logo.png', 'D:\\cakes')
  })

  it('is handed to the conversation by its path, or with the start of a request to change it', async () => {
    show()
    fireEvent.click(await fileButton('site, 1 file').then(() => screen.getByRole('button', { name: 'index.html' })))
    fireEvent.click(await screen.findByRole('button', { name: 'Add to the conversation' }))
    fireEvent.click(screen.getByRole('button', { name: 'Suggest a change' }))

    expect(hermes.putInMessageBox.mock.calls).toEqual([['site/index.html'], ['In site/index.html, change ']])
  })

  it('says so when it cannot be read', async () => {
    api.readFile.mockRejectedValue(new Error('gone'))
    show()
    fireEvent.click(await fileButton('notes.md'))

    expect((await screen.findByRole('alert')).textContent).toBe('This file could not be read.')
  })
})

describe('a new file', () => {
  it('is made by its name, in a folder if one is named, and opens ready to type in', async () => {
    api.readFile.mockImplementation(async (_id: number, path: string) => read(path, { text: '' }))
    show()
    fireEvent.click(await screen.findByRole('button', { name: 'New file' }))
    fireEvent.change(screen.getByRole('textbox', { name: 'Name of the new file' }), { target: { value: ' notes \\ plan.md ' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create' }))

    await waitFor(() => expect(api.writeFile).toHaveBeenCalledWith(4, 'notes/plan.md', '', true))
    expect(await screen.findByRole('textbox', { name: 'What is in plan.md' })).toBeTruthy()
    expect(listed.refetch).toHaveBeenCalled()
  })

  it('is not made with a name that leads out of the folder, and says so', async () => {
    show()
    fireEvent.click(await screen.findByRole('button', { name: 'New file' }))
    fireEvent.change(screen.getByRole('textbox', { name: 'Name of the new file' }), { target: { value: '../outside.md' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create' }))

    expect(screen.getByRole('alert').textContent).toBe('That is not a name a file can have here.')
    expect(api.writeFile).not.toHaveBeenCalled()
  })

  it("says in the engine's own words why a file was not made, and is given up with Cancel", async () => {
    api.writeFile.mockRejectedValue(new Error('There is already a file by that name.'))
    show()
    fireEvent.click(await screen.findByRole('button', { name: 'New file' }))
    fireEvent.change(screen.getByRole('textbox', { name: 'Name of the new file' }), { target: { value: 'notes.md' } })
    fireEvent.click(screen.getByRole('button', { name: 'Create' }))

    expect((await screen.findByRole('alert')).textContent).toBe('There is already a file by that name.')
    fireEvent.click(screen.getByRole('button', { name: 'Cancel' }))
    expect(screen.queryByRole('textbox', { name: 'Name of the new file' })).toBeNull()
  })
})
