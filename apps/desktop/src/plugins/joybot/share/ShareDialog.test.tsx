import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type * as ShareApi from './api'

const api = vi.hoisted(() => ({
  check: vi.fn(),
  checkAgain: vi.fn(),
  publish: vi.fn(),
  update: vi.fn(),
  takeDown: vi.fn(),
  links: vi.fn(),
  liveTarget: vi.fn(),
  liveStart: vi.fn(),
  liveStop: vi.fn(),
  liveRunning: vi.fn()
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

  it('writes out the hidden signs of the file a finding is in', async () => {
    api.check.mockResolvedValue({ ...blocked, findings: [keyIn('f1', 'invoice\u202egpj.txt', 2)] })
    show()

    expect(await screen.findByText('invoice[U+202E]gpj.txt')).toBeTruthy()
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

describe('Share to the web: Show it live (phase 11)', () => {
  const TARGET = { address: 'localhost:5173', port: 5173, program: 'node', path: 'C:\\Program Files\\nodejs\\node.exe', password: 'plum-river-42' }
  const inTwoHours = () => Math.floor(Date.now() / 1000) + 2 * 3600 - 90

  const RUNNING = {
    id: 'live1',
    url: 'http://127.0.0.1:5002/live1/',
    endsAt: 0,
    hours: 2,
    title: 'Launch week',
    address: 'localhost:5173',
    port: 5173,
    program: 'node',
    path: 'C:\\Program Files\\nodejs\\node.exe',
    by: '',
    password: 'plum-river-42'
  }

  const showLive = async (previewPort: null | number = 5173) => {
    render(
      <ShareDialog chosen={null} onClose={onClose} previewPort={previewPort} subtitle="Launch week · the pricing page" title="Launch week" workspaceId={7} />
    )
    fireEvent.click(screen.getByRole('tab', { name: 'Show it live' }))
  }

  beforeEach(() => {
    api.liveTarget.mockResolvedValue(TARGET)
    api.liveRunning.mockResolvedValue([])
    api.liveStart.mockResolvedValue({ ...RUNNING, endsAt: inTwoHours() })
    api.liveStop.mockResolvedValue(undefined)
  })

  it('names the port and the program listening on it before Start, read from this computer', async () => {
    await showLive()

    expect(await screen.findByText('localhost:5173, run by node')).toBeTruthy()
    expect(screen.getByText('C:\\Program Files\\nodejs\\node.exe')).toBeTruthy()
    expect(api.liveTarget).toHaveBeenCalledWith(5173)
    expect(screen.getByText(/People with the link and the password see what is running on this computer/)).toBeTruthy()
    expect((screen.getByRole('radio', { name: '2 hours' }) as HTMLInputElement).checked).toBe(true)
    expect((screen.getByLabelText('Password') as HTMLInputElement).value).toBe('plum-river-42')
    expect(button('Start').disabled).toBe(false)
  })

  it('starts with the program it showed, the hours and the password chosen, then shows the link, the password and the end', async () => {
    await showLive()
    await screen.findByText('localhost:5173, run by node')

    fireEvent.click(screen.getByRole('radio', { name: '4 hours' }))
    fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'my-own-password' } })
    fireEvent.click(button('Start'))

    await waitFor(() =>
      expect(api.liveStart).toHaveBeenCalledWith({
        port: 5173,
        program: 'node',
        path: 'C:\\Program Files\\nodejs\\node.exe',
        hours: 4,
        password: 'my-own-password',
        title: 'Launch week'
      })
    )
    expect(await screen.findByText('http://127.0.0.1:5002/live1/')).toBeTruthy()
    expect(screen.getByText('plum-river-42')).toBeTruthy()
    expect(screen.getByText('Ends in 1 h 59 min')).toBeTruthy()
    expect(button('Stop now')).toBeTruthy()
  })

  it('stops now', async () => {
    api.liveRunning.mockResolvedValue([{ ...RUNNING, endsAt: inTwoHours() }])
    await showLive()

    fireEvent.click(await screen.findByRole('button', { name: 'Stop now' }))

    await waitFor(() => expect(api.liveStop).toHaveBeenCalledWith('live1'))
    expect(await screen.findByText('The live link is stopped. Nobody can open it now.')).toBeTruthy()
    expect(screen.queryByRole('button', { name: 'Stop now' })).toBeNull()
  })

  it("shows the add-on's refusal of a port as it comes, and cannot start", async () => {
    api.liveTarget.mockRejectedValue(new Error(`GET /online/live/target 422: ${JSON.stringify({ detail: "That port is Joyfillia's own, so it cannot be shown live." })}`))
    await showLive(9119)

    expect((await screen.findByRole('alert')).textContent).toBe("That port is Joyfillia's own, so it cannot be shown live.")
    expect(button('Start').disabled).toBe(true)
    expect(api.liveStart).not.toHaveBeenCalled()
  })

  it("shows Free's limit in the add-on's words when the service refuses a second link", async () => {
    api.liveStart.mockRejectedValue(new Error(`POST /online/live/start 422: ${JSON.stringify({ detail: 'On Free one live link is open at a time. Stop it, or get Pro.' })}`))
    await showLive()
    await screen.findByText('localhost:5173, run by node')

    fireEvent.click(button('Start'))

    expect((await screen.findByRole('alert')).textContent).toBe('On Free one live link is open at a time. Stop it, or get Pro.')
    expect(screen.queryByRole('button', { name: 'Stop now' })).toBeNull()
  })

  it("lists a link an Agent opened, without its password, and stops it here", async () => {
    api.liveRunning.mockResolvedValue([{ ...RUNNING, endsAt: inTwoHours(), by: 'Frank', password: '' }])
    await showLive()

    expect(await screen.findByText('Opened by Frank. The password was given to Frank.')).toBeTruthy()
    expect(screen.queryByText('plum-river-42')).toBeNull()
    fireEvent.click(button('Stop now'))
    await waitFor(() => expect(api.liveStop).toHaveBeenCalledWith('live1'))
  })

  it('cannot start with a password shorter than the service takes', async () => {
    await showLive()
    await screen.findByText('localhost:5173, run by node')

    fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'short' } })

    expect(button('Start').disabled).toBe(true)
  })

  it('without a preview has nothing to show live yet, and asks nothing of this computer', async () => {
    await showLive(null)

    expect(screen.getByText('Not available yet.')).toBeTruthy()
    expect(screen.getByText(/Start the preview of this Session first/)).toBeTruthy()
    expect(api.liveTarget).not.toHaveBeenCalled()
  })
})
