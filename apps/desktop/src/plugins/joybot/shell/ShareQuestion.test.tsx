// "Share them" when something that would go online may hold a key (brief 388): nothing was sent, and the person is asked.
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type * as BrainApi from '../brain/api'

const call = vi.hoisted(() => vi.fn())

vi.mock('../brain/api', async original => ({ ...(await original<typeof BrainApi>()), call }))
vi.mock('../hermes', () => ({ useConversationRows: () => [], useAgents: () => ({ agents: [], reach: 'ready' }) }))

import { SaveAndShare } from './SaveAndShare'

const SAVES = [{ id: 'b', line: 'Price list for June', by: 'Shema', at: '2027-01-01T10:00:00Z', shared: false }]
const save = { line: 'Price list for June', at: '2027-01-01T11:42:00Z' }

const row = (more: Record<string, unknown>) => ({
  what: 'file', kind: 'key', sentence: 'Looks like a key.', path: '', folder: '', inside: '', line: 0, places: 1, save, later: 0, gone: false, still: false, files: 0, ...more
})

const ENV = row({ path: '.env', kind: 'key-name', sentence: 'A file by this name usually holds keys or passwords.' })
const RAR = row({ path: 'photos/cakes.rar', kind: 'unreadable', sentence: 'Joyfillia cannot check this kind of file.' })
const HIDDEN = row({ path: 'invoice\u202egpj.txt', inside: 'a\u202eb' })
const question = (more: Record<string, unknown> = {}) => ({ shared: 0, ask: { id: 'q1', saves: 2, found: [ENV], unseen: [], rest: true, ...more } })

/** What each press of Share is answered, in turn. */
let answers: unknown[] = []
const shares = () => call.mock.calls.filter(([door]) => (door as string).endsWith('/online/share')).map(([, options]) => (options as { body: unknown }).body)

const page = (id: number, client: QueryClient) => (
  <QueryClientProvider client={client}>
    <SaveAndShare onBack={() => {}} workspace={{ id, name: 'Kigali Cakes', memberIds: [], readerIds: [], memoryCount: 0, folder: 'D:\\cakes' }} />
  </QueryClientProvider>
)

/** The page for Workspace 4; what it gives turns the same page to another Workspace. */
const show = () => {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  const shown = render(page(4, client))

  return (id: number) => shown.rerender(page(id, client))
}

const press = (name: string) => fireEvent.click(screen.getByRole('button', { name }))

const asked = async (...given: unknown[]) => {
  answers = given
  show()
  fireEvent.click(await screen.findByRole('button', { name: 'Share them' }))

  return screen.findByRole('dialog')
}

beforeEach(() => {
  call.mockImplementation(async (door: string) => {
    if (door.endsWith('/online/share')) {
      return answers.shift()
    }

    return door.endsWith('/changes')
      ? { history: true, changes: [] }
      : door.endsWith('/online/status')
        ? { online: true }
        : door.endsWith('/review-address')
          ? { address: null }
          : door.endsWith('/undone')
            ? { seen: 'b', undone: [] }
            : { history: true, online: true, saves: SAVES, copies: [] }
  })
})

afterEach(() => {
  cleanup()
  vi.resetAllMocks()
})

describe('the question before a key goes online', () => {
  it('is not there when nothing was found', async () => {
    answers = [{ shared: 1 }]
    show()
    fireEvent.click(await screen.findByRole('button', { name: 'Share them' }))
    await waitFor(() => expect(shares()).toEqual([{ workspace_id: 4 }]))
    expect(await screen.findByRole('button', { name: 'Share them' })).toBeTruthy()
    expect(screen.queryByRole('dialog')).toBeNull()
  })

  it('says each file, why, and in which save, and what was not looked at', async () => {
    const config = row({ path: 'site/config.js', line: 12, later: 2, places: 3 })
    const notes = row({ path: 'notes/shop.md', line: 4, sentence: "A secret's name with a value.", gone: true })
    const inside = row({ path: 'a.zip', inside: 'keys/.env' })
    const dialog = await asked(question({ found: [ENV, config, notes, inside], unseen: [RAR] }))

    expect(within(dialog).getByRole('heading', { level: 2 }).textContent).toBe('Look at these before they go online')
    expect(dialog.textContent).toContain('Nothing was sent.')
    expect(dialog.textContent).toContain('4 files may hold keys or passwords')
    expect(dialog.textContent).toContain('.envA file by this name usually holds keys or passwords. In the save “Price list for June”.')
    expect(dialog.textContent).toContain('site/config.js, line 12 and 2 more placesLooks like a key. In the save “Price list for June” and 2 later saves.')
    expect(dialog.textContent).toContain('It is no longer in the folder, but the save still holds it.')
    expect(dialog.textContent).toContain('a.zip (keys/.env)')
    expect(dialog.textContent).toContain('1 file was not looked at')
    expect(dialog.textContent).toContain('photos/cakes.rarJoyfillia cannot check this kind of file.')
  })

  it('says a key was taken out of a file that is still there, and never that the file is gone', async () => {
    const dialog = await asked(question({ found: [row({ path: 'site/config.js', line: 2, gone: true, still: true })] }))

    expect(dialog.textContent).toContain('It has been taken out since, but the save still holds it.')
    expect(dialog.textContent).not.toContain('no longer in the folder')
  })

  it('says a key where no file is, without the name or the line that holds it', async () => {
    const dialog = await asked(
      question({
        found: [
          row({ what: 'line', save: { line: '', at: '2027-01-01T11:42:00Z' } }),
          row({ what: 'name', folder: 'notes' }),
          row({ what: 'name', places: 3 }),
          row({ folder: 'notes' }),
          row({ what: 'branch', save: null })
        ]
      })
    )

    expect(dialog.textContent).toContain('5 things may hold keys or passwords')
    expect(dialog.textContent).toMatch(/What a save says it is aboutLooks like a key\. In the save of [^“]*\./)
    expect(dialog.textContent).toContain('A file’s name, in notes')
    expect(dialog.textContent).toContain('3 files’ names')
    expect(dialog.textContent).toContain('A file whose name is not shown, in notes')
    expect(dialog.textContent).toContain('The name of this line of work')
  })

  it('says no key was found in the rest only when the rest was read', async () => {
    const late = row({ what: 'files', kind: 'too-slow', sentence: 'There was not enough time to look at them.', save: null, files: 1204 })
    const dialog = await asked(question({ found: [], unseen: [RAR, late] }))

    expect(within(dialog).getByRole('heading', { level: 2 }).textContent).toBe('Joyfillia could not look at everything')
    expect(dialog.textContent).toContain('No key was found in the rest.')
    expect(dialog.textContent).toContain('1,205 files were not looked at')
    expect(dialog.textContent).toContain('1,204 more filesThere was not enough time to look at them.')
  })

  for (const found of [[], [ENV]]) {
    it(`says so when even the names and lines were not all read, with ${found.length} found`, async () => {
      const dialog = await asked(question({ found, rest: false }))

      expect(dialog.textContent).not.toContain('No key was found')
      expect(dialog.textContent).toContain('There was not enough time to look at all of these saves. What was not looked at may hold keys too.')
    })
  }

  it('sends nothing on "Do not share", which takes the focus, nor on Escape', async () => {
    await asked(question(), question())
    expect(document.activeElement).toBe(screen.getByRole('button', { name: 'Do not share' }))
    press('Do not share')
    expect(screen.queryByRole('dialog')).toBeNull()

    fireEvent.click(await screen.findByRole('button', { name: 'Share them' }))
    fireEvent.keyDown(await screen.findByRole('button', { name: 'Do not share' }), { key: 'Escape' })
    expect(screen.queryByRole('dialog')).toBeNull()
    expect(shares()).toEqual([{ workspace_id: 4 }, { workspace_id: 4 }])
  })

  it('sends the yes with the question it was given to', async () => {
    await asked(question(), { shared: 2 })
    press('Share anyway')
    await waitFor(() => expect(shares()).toEqual([{ workspace_id: 4 }, { workspace_id: 4, yes: 'q1' }]))
    expect(screen.queryByRole('dialog')).toBeNull()
  })

  it('asks again, with what is true now, when the yes did not serve', async () => {
    await asked(question(), question({ id: 'q2', found: [row({ path: 'new.md', line: 1 })] }), { shared: 2 })
    press('Share anyway')
    expect(await screen.findByText('new.md')).toBeTruthy()
    expect(screen.queryByText('.env')).toBeNull()
    press('Share anyway')
    await waitFor(() => expect(shares().at(-1)).toEqual({ workspace_id: 4, yes: 'q2' }))
  })

  it('shows a few rows first, and "Share anyway" only once the whole list was opened', async () => {
    const many = Array.from({ length: 9 }, (_, n) => row({ path: `f${n}.md`, line: 1 }))
    const dialog = await asked(question({ found: many, unseen: [RAR] }))
    const yes = screen.getByRole('button', { name: 'Share anyway' }) as HTMLButtonElement

    expect(within(dialog).getAllByRole('listitem').length).toBeLessThan(10)
    expect(yes.disabled).toBe(true)
    press('and 5 more')
    expect(within(dialog).getAllByRole('listitem')).toHaveLength(10)
    expect(yes.disabled).toBe(false)
  })

  it('goes to "Do not share" once the whole list was opened, so Escape still closes it and sends nothing', async () => {
    const many = Array.from({ length: 9 }, (_, n) => row({ path: `f${n}.md`, line: 1 }))

    await asked(question({ found: many }))
    screen.getByRole('button', { name: 'and 4 more' }).focus()
    press('and 4 more')
    expect(document.activeElement).toBe(screen.getByRole('button', { name: 'Do not share' }))
    fireEvent.keyDown(document.activeElement as Element, { key: 'Escape' })
    expect(screen.queryByRole('dialog')).toBeNull()
    expect(shares()).toEqual([{ workspace_id: 4 }])
  })

  it('belongs to the Workspace it was asked in: gone in another one, and still there on the way back', async () => {
    answers = [question()]
    const turnTo = show()

    fireEvent.click(await screen.findByRole('button', { name: 'Share them' }))
    await screen.findByRole('dialog')
    turnTo(5)
    expect(screen.queryByRole('dialog')).toBeNull()
    turnTo(4)
    expect(screen.getByRole('dialog')).toBeTruthy()
  })

  it('is gone as soon as it was answered, before the next answer is there', async () => {
    await asked(question(), new Promise(() => {}))
    press('Share anyway')
    await waitFor(() => expect(shares()).toHaveLength(2))
    expect(screen.queryByRole('dialog')).toBeNull()
  })

  it('is a new question, with its list closed again, when it comes with another id', async () => {
    const many = Array.from({ length: 9 }, (_, n) => row({ path: `f${n}.md`, line: 1 }))

    await asked(question({ found: many }), question({ id: 'q2', found: many }))
    press('and 4 more')
    press('Share anyway')
    await waitFor(() => expect(shares()).toHaveLength(2))
    expect(await screen.findByRole('button', { name: 'and 4 more' })).toBeTruthy()
    expect((screen.getByRole('button', { name: 'Share anyway' }) as HTMLButtonElement).disabled).toBe(true)
  })
})

describe('a file with a hidden sign in its name', () => {
  it('is named with the sign written out', async () => {
    const dialog = await asked(question({ found: [HIDDEN] }))

    expect(dialog.textContent).toContain('invoice[U+202E]gpj.txt (a[U+202E]b)')
    expect(dialog.textContent).not.toContain('\u202e')
  })
})
