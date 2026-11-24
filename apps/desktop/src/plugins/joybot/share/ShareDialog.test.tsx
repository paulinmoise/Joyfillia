import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type * as ShareApi from './api'

const api = vi.hoisted(() => ({
  check: vi.fn(),
  checkAgain: vi.fn(),
  publish: vi.fn(),
  update: vi.fn(),
  takeDown: vi.fn(),
  links: vi.fn()
}))

vi.mock('./api', async original => ({ ...(await original<typeof ShareApi>()), shareApi: api }))

import { ShareDialog } from './ShareDialog'

const refused = (words: string) => new Error(`POST /online/links/publish 422: ${JSON.stringify({ detail: words })}`)
const onClose = vi.fn()
const onOpenFile = vi.fn()

const clean = { check: 'c1', ok: true, files: 12, size: 2.4 * 1024 * 1024, leftOut: [], names: [], findings: [], sentence: '' }

const keyIn = (id: string, path: string, line: number, kind = 'key', waivable = true, sentence = 'Looks like a key.') => ({
  id,
  path,
  inside: '',
  line,
  kind,
  waivable,
  sentence
})

const blocked = {
  ...clean,
  check: 'c2',
  ok: false,
  findings: [keyIn('f1', 'config.js', 12, 'vault', false, 'A value held in the Vault. It must be removed.'), keyIn('f2', 'notes.md', 4)],
  sentence: 'Publish is off: the key check found something in these files. Nothing was sent.'
}

const LINK = { id: 'abc123', title: 'Launch week', url: 'http://127.0.0.1:5001/abc123/', files: 12, size: 2_516_582, workspaceId: 7 }

const show = (chosen: null | string[] = ['site']) =>
  render(<ShareDialog chosen={chosen} onClose={onClose} onOpenFile={onOpenFile} subtitle="Launch week · the pricing page" title="Launch week" workspaceId={7} />)

const button = (name: string) => screen.getByRole('button', { name }) as HTMLButtonElement

beforeEach(() => {
  api.check.mockResolvedValue(clean)
  api.checkAgain.mockResolvedValue({ ...clean, check: 'c-again' })
  api.links.mockResolvedValue({ links: [{ ...LINK, id: 'other', workspaceId: 2 }], publishedLimit: 3 })
  api.publish.mockResolvedValue(LINK)
  api.update.mockResolvedValue(LINK)
  api.takeDown.mockResolvedValue(undefined)
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('Share to the web: Publish a copy', () => {
  it('checks the chosen files when it opens, and says what is published, as drawn', async () => {
    show()

    expect(screen.getByText('Share to the web')).toBeTruthy()
    expect(screen.getByText('Launch week · the pricing page')).toBeTruthy()
    expect(screen.getByRole('tab', { name: 'Publish a copy' }).getAttribute('aria-selected')).toBe('true')
    expect(screen.getByText(/A copy of this goes online, at a link anyone can open\./)).toBeTruthy()
    expect(await screen.findByText('12 files, 2.4 MB')).toBeTruthy()
    expect(api.check).toHaveBeenCalledWith(7, ['site'])
    expect(await screen.findByText('1 of 3 links on Free')).toBeTruthy()
    expect(button('Publish').disabled).toBe(false)
  })

  // Brief 140: signed out (or with the service off), the dialog says so as it opens, and offers no Publish.
  it("says so as it opens when the add-on refuses the links because the Owner is signed out, and sends nothing", async () => {
    api.links.mockRejectedValue(new Error(`GET /online/links 422: ${JSON.stringify({ detail: 'You are signed out. Sign in again.' })}`))
    show()

    expect((await screen.findByRole('alert')).textContent).toBe('You are signed out. Sign in again.')
    await screen.findByText('12 files, 2.4 MB')
    expect(button('Publish').disabled).toBe(true)
    fireEvent.click(button('Publish'))
    expect(api.publish).not.toHaveBeenCalled()
  })

  it('cannot publish before the check has answered', () => {
    api.check.mockReturnValue(new Promise(() => {}))
    show()

    expect(screen.getByText('Checking the files for keys and passwords…')).toBeTruthy()
    expect(button('Publish').disabled).toBe(true)
  })

  it('publishes exactly the check it showed, then shows the link with Copy, Update and Take down', async () => {
    show()
    await screen.findByText('12 files, 2.4 MB')

    fireEvent.click(button('Publish'))

    await screen.findByText(LINK.url)
    expect(api.publish).toHaveBeenCalledWith('c1', 'Launch week')
    expect(button('Copy')).toBeTruthy()
    expect(button('Update')).toBeTruthy()
    expect(button('Take down')).toBeTruthy()
    // A pack is sent once: what Update sends is checked again, keeping what the Owner let through.
    await waitFor(() => expect(api.checkAgain).toHaveBeenCalledWith('c1'))
  })

  it("shows this Workspace's link at once, and Update sends a fresh check of the files", async () => {
    api.links.mockResolvedValue({ links: [LINK], publishedLimit: 3 })
    api.check.mockResolvedValueOnce(clean).mockResolvedValueOnce({ ...clean, check: 'c9' })
    show()

    await screen.findByText(LINK.url)
    fireEvent.click(button('Update'))

    await waitFor(() => expect(api.update).toHaveBeenCalledWith('abc123', 'c1'))
  })

  it('takes the copy down and says so', async () => {
    api.links.mockResolvedValue({ links: [LINK], publishedLimit: 3 })
    show()
    await screen.findByText(LINK.url)

    fireEvent.click(button('Take down'))

    expect(await screen.findByText('The copy is no longer online.')).toBeTruthy()
    expect(api.takeDown).toHaveBeenCalledWith('abc123')
    expect(screen.queryByText(LINK.url)).toBeNull()
  })

  it("shows the add-on's sentence when the service refuses, such as Free's fourth link", async () => {
    api.publish.mockRejectedValue(refused('On Free you have 3 published links. Take one down, or get Pro.'))
    show()
    await screen.findByText('12 files, 2.4 MB')

    fireEvent.click(button('Publish'))

    expect((await screen.findByRole('alert')).textContent).toBe('On Free you have 3 published links. Take one down, or get Pro.')
  })

  it('names what was left out', async () => {
    api.check.mockResolvedValue({ ...clean, leftOut: ['.git', 'Thumbs.db'] })
    show()

    expect(await screen.findByText('Left out, never sent: .git, Thumbs.db')).toBeTruthy()
  })

  it('says nothing of a limit on Pro', async () => {
    api.links.mockResolvedValue({ links: [], publishedLimit: null })
    show()
    await screen.findByText('12 files, 2.4 MB')

    await waitFor(() => expect(api.links).toHaveBeenCalled())
    expect(screen.queryByText(/links on Free/)).toBeNull()
  })

  it('leaves Show it live for later', async () => {
    show()
    await screen.findByText('12 files, 2.4 MB')

    fireEvent.click(screen.getByRole('tab', { name: 'Show it live' }))

    expect(screen.getByText('Not available yet.')).toBeTruthy()
    expect(screen.queryByRole('button', { name: 'Publish' })).toBeNull()
  })
})

describe('Share to the web: the key check found something (JF-28-b)', () => {
  it('turns Publish off and lists each finding by file and line, never a value', async () => {
    api.check.mockResolvedValue(blocked)
    show()

    expect(await screen.findByText('Publish is off: 2 things look like keys')).toBeTruthy()
    expect(screen.getByText('A key in a published copy can be read by anyone with the link.')).toBeTruthy()
    const rows = screen.getAllByRole('listitem')
    expect(rows.map(row => row.querySelector('p')?.textContent)).toEqual([
      'A value held in the Vault. It must be removed, in config.js, line 12',
      'Looks like a key, in notes.md, line 4'
    ])
    expect(button('Publish').disabled).toBe(true)
  })

  it('offers "This is not a secret" only for what only looks like one, never a Vault value', async () => {
    api.check.mockResolvedValue(blocked)
    show()
    await screen.findByText('Publish is off: 2 things look like keys')

    const [vault, looks] = screen.getAllByRole('listitem')
    expect(vault.textContent).toContain('The same as a key in your Vault')
    expect(vault.textContent).not.toContain('This is not a secret')
    expect(looks.textContent).toContain('This is not a secret')
  })

  it('lets one finding through per press: the add-on checks again with that one id', async () => {
    const two = { ...blocked, findings: [keyIn('f1', 'a.md', 1), keyIn('f2', 'b.md', 2)] }
    api.check.mockResolvedValueOnce(two)
    api.checkAgain
      .mockResolvedValueOnce({ ...two, check: 'c-one', findings: [keyIn('f2', 'b.md', 2)] })
      .mockResolvedValueOnce({ ...clean, check: 'c3' })
    show()
    await screen.findByText('Publish is off: 2 things look like keys')

    fireEvent.click(screen.getAllByRole('button', { name: 'This is not a secret' })[0])
    await screen.findByText('Publish is off: 1 thing looks like a key')
    expect(api.checkAgain).toHaveBeenLastCalledWith('c2', 'f1')

    fireEvent.click(button('This is not a secret'))
    await waitFor(() => expect(button('Publish').disabled).toBe(false))
    expect(api.checkAgain).toHaveBeenLastCalledWith('c-one', 'f2')
  })

  it('opens the file a finding is in', async () => {
    api.check.mockResolvedValue(blocked)
    show()
    await screen.findByText('Publish is off: 2 things look like keys')

    fireEvent.click(screen.getAllByRole('button', { name: 'Open the file' })[1])

    expect(onOpenFile).toHaveBeenCalledWith('notes.md')
  })

  it('names the files whose names cannot go on the web', async () => {
    api.check.mockResolvedValue({ ...clean, ok: false, names: ['price#list.html'], sentence: 'Some file names cannot go on the web as they are.' })
    show()

    expect(await screen.findByText('price#list.html')).toBeTruthy()
    expect(screen.getByText('Some file names cannot go on the web as they are.')).toBeTruthy()
    expect(button('Publish').disabled).toBe(true)
  })

  it('says another refusal plainly, with its count', async () => {
    api.check.mockResolvedValue({
      ...blocked,
      findings: [keyIn('u', 'movie.bin', 0, 'unreadable', false, 'Joyfillia cannot check this kind of file.')]
    })
    show()

    expect(await screen.findByText('Publish is off: 1 thing stands in the way')).toBeTruthy()
    expect(screen.getByRole('listitem').querySelector('p')?.textContent).toBe('Joyfillia cannot check this kind of file, in movie.bin')
  })
})
