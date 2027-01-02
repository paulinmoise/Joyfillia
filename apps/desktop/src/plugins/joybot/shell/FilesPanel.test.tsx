import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type * as BrainApi from '../brain/api'
import type * as History from '../history'

const api = vi.hoisted(() => ({ files: vi.fn(), readFile: vi.fn(), writeFile: vi.fn(), fileVersions: vi.fn(), fileVersion: vi.fn(), starFile: vi.fn() }))
const hermes = vi.hoisted(() => ({ openAsPage: vi.fn(), putInMessageBox: vi.fn() }))
const listed = vi.hoisted(() => ({ refetch: vi.fn() }))
const history = vi.hoisted(() => ({ changes: vi.fn(), saves: vi.fn(), save: vi.fn(), undoAll: vi.fn(), bringBack: vi.fn(), start: vi.fn() }))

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
vi.mock('../history', async original => ({ ...(await original<typeof History>()), historyApi: history }))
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
  api.fileVersions.mockResolvedValue([])
  api.starFile.mockImplementation(async (_id: number, path: string, on: boolean) => (on ? [path] : []))
  api.files.mockResolvedValue({ folder: 'D:\\cakes', more: false, starred: [], files: [file('site/index.html'), file('notes.md'), file('old.txt', '2020-01-01T00:00:00Z'), file('logo.png')] })
  api.readFile.mockImplementation(async (_id: number, path: string) => read(path))
  api.writeFile.mockImplementation(async (_id: number, path: string, text: string) => read(path, { text }))
  hermes.putInMessageBox.mockResolvedValue(true)
  hermes.openAsPage.mockResolvedValue(true)
  history.changes.mockResolvedValue({ history: true, changes: [] })
  history.saves.mockResolvedValue({ history: true, online: false, saves: [] })
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('a name with a hidden sign', () => {
  it('is drawn with the sign written out, and opened, starred and handed on by its true name', async () => {
    api.files.mockResolvedValue({ folder: 'D:\\cakes', more: false, starred: [], files: [file('a\u200bb/invoice\u202egpj.txt')] })
    const { container } = show()

    expect(await screen.findByRole('button', { name: /^a\[U\+200B\]b/ })).toBeTruthy()
    fireEvent.click(await fileButton('invoice[U+202E]gpj.txt'))
    expect(await screen.findByRole('heading', { name: 'invoice[U+202E]gpj.txt' })).toBeTruthy()
    expect(container.innerHTML).not.toMatch(/[\u200b\u202e]/)
    expect(api.readFile).toHaveBeenCalledWith(4, 'a\u200bb/invoice\u202egpj.txt')
    fireEvent.click(screen.getByRole('button', { name: 'Add to the conversation' }))
    expect(hermes.putInMessageBox).toHaveBeenCalledWith('a\u200bb/invoice\u202egpj.txt')
  })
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

describe('stars', () => {
  it('star a file from its heading, mark it in the list at once, and keep it', async () => {
    show()
    fireEvent.click(await fileButton('notes.md'))
    fireEvent.click(await screen.findByRole('button', { name: 'Star notes.md' }))

    expect(screen.getByRole('button', { name: 'notes.md, starred' })).toBeTruthy()
    expect(api.starFile).toHaveBeenCalledWith(4, 'notes.md', true)
    await waitFor(() => expect(screen.getByRole('button', { name: 'Take the star off notes.md' }).getAttribute('aria-pressed')).toBe('true'))
  })

  it('show only the starred files when asked, and say so when there are none', async () => {
    api.files.mockResolvedValue({ folder: 'D:\\cakes', more: false, starred: ['notes.md'], files: [file('site/index.html'), file('notes.md')] })
    show()
    await fileButton('notes.md, starred')
    fireEvent.click(screen.getByRole('radio', { name: 'Starred' }))

    expect(screen.queryByRole('button', { name: 'index.html' })).toBeNull()
    expect(screen.getByRole('button', { name: 'notes.md, starred' })).toBeTruthy()

    fireEvent.click(screen.getByRole('button', { name: 'notes.md, starred' }))
    fireEvent.click(await screen.findByRole('button', { name: 'Take the star off notes.md' }))
    expect(screen.getByText('No starred files yet. Star a file to keep it close.')).toBeTruthy()
  })

  it('take a star back off when it was not kept', async () => {
    api.starFile.mockRejectedValue(new Error('no'))
    show()
    fireEvent.click(await fileButton('notes.md'))
    fireEvent.click(await screen.findByRole('button', { name: 'Star notes.md' }))

    await waitFor(() => expect(screen.getByRole('button', { name: 'Star notes.md' })).toBeTruthy())
  })
})

describe('earlier versions', () => {
  const VERSIONS = [
    { id: 'v2', at: new Date().toISOString(), size: 900 },
    { id: 'v1', at: '2026-11-18T09:00:00Z', size: 400 }
  ]

  beforeEach(() => {
    api.fileVersions.mockResolvedValue(VERSIONS)
    api.fileVersion.mockImplementation(async (_id: number, _path: string, version: string) => ({ id: version, at: '2026-11-18T09:00:00Z', text: 'Prices for May' }))
  })

  it('are not offered for a file that has none', async () => {
    api.fileVersions.mockResolvedValue([])
    show()
    fireEvent.click(await fileButton('notes.md'))
    await screen.findByText('Prices for June')

    expect(screen.queryByRole('button', { name: /earlier version/ })).toBeNull()
  })

  it('are listed newest first, and one is read without changing the file', async () => {
    show()
    fireEvent.click(await fileButton('notes.md'))
    fireEvent.click(await screen.findByRole('button', { name: '2 earlier versions' }))

    const rows = screen.getByRole('list', { name: 'Earlier versions of notes.md' }).querySelectorAll('button')

    expect(rows).toHaveLength(2)
    fireEvent.click(rows[1])

    expect(await screen.findByText('Prices for May')).toBeTruthy()
    expect(api.fileVersion).toHaveBeenCalledWith(4, 'notes.md', 'v1')
    expect(screen.queryByText('Prices for June')).toBeNull()
    expect(screen.queryByRole('button', { name: 'Edit' })).toBeNull()
    expect(api.writeFile).not.toHaveBeenCalled()
  })

  it('go back to the file as it is now', async () => {
    show()
    fireEvent.click(await fileButton('notes.md'))
    fireEvent.click(await screen.findByRole('button', { name: '2 earlier versions' }))
    fireEvent.click(screen.getByRole('list', { name: 'Earlier versions of notes.md' }).querySelectorAll('button')[1])
    fireEvent.click(await screen.findByRole('button', { name: 'As it is now' }))

    expect(screen.getByText('Prices for June')).toBeTruthy()
  })

  it('bring a version back as the file, and say that what it replaced is kept', async () => {
    show()
    fireEvent.click(await fileButton('notes.md'))
    fireEvent.click(await screen.findByRole('button', { name: '2 earlier versions' }))
    fireEvent.click(screen.getByRole('list', { name: 'Earlier versions of notes.md' }).querySelectorAll('button')[1])
    fireEvent.click(await screen.findByRole('button', { name: 'Bring this version back' }))

    await waitFor(() => expect(api.writeFile).toHaveBeenCalledWith(4, 'notes.md', 'Prices for May'))
    expect((await screen.findByRole('status')).textContent).toMatch(/That version is back/)
    expect(screen.getByText('Prices for May')).toBeTruthy()
  })
})

describe('what changed, from the foot', () => {
  it('counts the changes since the last save and opens Save and share, then comes back', async () => {
    history.changes.mockResolvedValue({ history: true, changes: [{ path: 'site/index.html', kind: 'changed' }, { path: 'cake.svg', kind: 'new' }] })
    const onView = vi.fn()

    render(<FilesPanel changed={[]} onPage={onPage} onView={onView} workspace={CAKES} />)

    expect(await screen.findByText('2 files changed')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'See what changed' }))

    expect(await screen.findByRole('list', { name: 'What changed since the last save' })).toBeTruthy()
    expect(screen.queryByRole('textbox', { name: 'Find a file' })).toBeNull()
    expect(onView).toHaveBeenLastCalledWith(true)

    fireEvent.click(screen.getByRole('button', { name: 'Back to the files' }))

    expect(await screen.findByRole('textbox', { name: 'Find a file' })).toBeTruthy()
    expect(onView).toHaveBeenLastCalledWith(false)
  })

  it('shows no count when the history cannot be read, and still offers to look', async () => {
    history.changes.mockRejectedValue(new Error('no'))
    show()
    await fileButton('notes.md')

    expect(screen.queryByText(/files? changed$/)).toBeNull()
    expect(screen.getByRole('button', { name: 'See what changed' })).toBeTruthy()
  })
})
