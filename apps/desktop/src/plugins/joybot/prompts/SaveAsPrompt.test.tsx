import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

const h = vi.hoisted(() => ({ save: vi.fn(), list: vi.fn(), remove: vi.fn(), workspaceOfOpenSession: vi.fn() }))

vi.mock('./api', () => ({ promptsApi: { save: h.save, list: h.list, remove: h.remove } }))
vi.mock('./usePrompts', () => ({ workspaceOfOpenSession: h.workspaceOfOpenSession }))

import { SaveAsPrompt } from './SaveAsPrompt'

const WORDS = 'Write the weekly order for the bakery.\nOne line for each supplier.'
const nameField = () => screen.getByRole('textbox', { name: 'Name of the prompt' }) as HTMLInputElement
const open = () => fireEvent.click(screen.getByRole('button', { name: 'Save as a prompt' }))
const press = () => fireEvent.click(screen.getByRole('button', { name: 'Save' }))

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('"Save as a prompt" over a message of the Owner', () => {
  it('offers a name from the first line, and nothing is saved until the Owner says so', () => {
    render(<SaveAsPrompt words={WORDS} />)
    open()

    expect(nameField().value).toBe('Write the weekly order for the bakery.')
    expect(h.save).not.toHaveBeenCalled()
  })

  it("saves the message's exact words in the Workspace of the Session, under the name the Owner chose", async () => {
    h.workspaceOfOpenSession.mockResolvedValue({ id: 3 })
    h.save.mockResolvedValue({ id: 9 })
    render(<SaveAsPrompt words={WORDS} />)
    open()
    fireEvent.change(nameField(), { target: { value: 'Weekly order' } })
    press()

    await waitFor(() => expect(screen.getByRole('status').textContent).toBe('Saved as a prompt'))
    expect(h.save).toHaveBeenCalledWith(3, 'Weekly order', WORDS)
  })

  it('saves from the keyboard, and Escape puts it away without saving', async () => {
    h.workspaceOfOpenSession.mockResolvedValue({ id: 3 })
    h.save.mockResolvedValue({ id: 9 })
    render(<SaveAsPrompt words="Hello there" />)
    open()
    fireEvent.keyDown(nameField(), { key: 'Escape' })

    expect(screen.getByRole('button', { name: 'Save as a prompt' })).toBeTruthy()
    expect(h.save).not.toHaveBeenCalled()

    open()
    fireEvent.keyDown(nameField(), { key: 'Enter' })
    await waitFor(() => expect(h.save).toHaveBeenCalledWith(3, 'Hello there', 'Hello there'))
  })

  it('does not save with an empty name', () => {
    render(<SaveAsPrompt words="Hello there" />)
    open()
    fireEvent.change(nameField(), { target: { value: '   ' } })

    expect((screen.getByRole('button', { name: 'Save' }) as HTMLButtonElement).disabled).toBe(true)
  })

  it("says the engine's own words when it refuses, for example the 51st, and keeps the name to try again", async () => {
    h.workspaceOfOpenSession.mockResolvedValue({ id: 3 })

    h.save.mockRejectedValue(
      new Error('422: {"detail":"This Workspace already has 50 saved prompts, the most it keeps. Delete one to save another."}')
    )

    render(<SaveAsPrompt words="Hello there" />)
    open()
    press()

    await waitFor(() => expect(screen.getByRole('alert').textContent).toMatch(/already has 50 saved prompts/))
    expect(nameField().value).toBe('Hello there')
  })

  it('says so when the Session is in no Workspace, and saves nothing', async () => {
    h.workspaceOfOpenSession.mockResolvedValue(undefined)
    render(<SaveAsPrompt words="Hello there" />)
    open()
    press()

    await waitFor(() => expect(screen.getByRole('alert').textContent).toMatch(/not in a Workspace/))
    expect(h.save).not.toHaveBeenCalled()
  })

  it('says a plain "try again" when the engine cannot be reached', async () => {
    h.workspaceOfOpenSession.mockRejectedValue(new Error('unreachable'))
    render(<SaveAsPrompt words="Hello there" />)
    open()
    press()

    await waitFor(() => expect(screen.getByRole('alert').textContent).toBe("That didn't work. Try again."))
  })
})

describe('the way from a refused save to deleting a prompt', () => {
  const FULL = 'This Workspace already has 50 saved prompts, the most it keeps. Delete one to save another.'
  const held = { id: 4, workspaceId: 3, name: 'Old order', words: 'w', createdAt: '', updatedAt: '' }
  const show = () => screen.queryByRole('button', { name: 'Show saved prompts' })

  const refused = async (error = `422: {"detail":"${FULL}"}`) => {
    h.workspaceOfOpenSession.mockResolvedValue({ id: 3, name: 'MenyaAI' })
    h.save.mockRejectedValueOnce(new Error(error))
    render(<SaveAsPrompt words="Hello there" />)
    open()
    press()
    await waitFor(() => expect(screen.getByRole('alert')).toBeTruthy())
  }

  it('is one press: the card of that Workspace, delete one, close it, and save', async () => {
    h.list.mockResolvedValue([held])
    h.remove.mockResolvedValue(undefined)
    h.save.mockResolvedValue({ id: 9 })
    await refused()
    fireEvent.click(await screen.findByRole('button', { name: 'Show saved prompts' }))

    expect(screen.getByRole('dialog', { name: 'Saved prompts in MenyaAI' })).toBeTruthy()
    fireEvent.click(await screen.findByRole('button', { name: 'Delete Old order' }))
    fireEvent.click(screen.getByRole('button', { name: 'Delete for good' }))
    await waitFor(() => expect(h.remove).toHaveBeenCalledWith(4))
    fireEvent.click(screen.getByRole('button', { name: 'Close' }))

    expect(screen.queryByRole('dialog')).toBeNull()
    expect(screen.queryByRole('alert')).toBeNull()
    expect(document.activeElement).toBe(nameField())
    press()
    await waitFor(() => expect(screen.getByRole('status').textContent).toBe('Saved as a prompt'))
  })

  it('is offered for any refusal of the engine while the Workspace has prompts, whatever their number', async () => {
    h.list.mockResolvedValue([held])
    await refused('422: {"detail":"A prompt\'s words is at most 8000 characters."}')

    expect(await screen.findByRole('button', { name: 'Show saved prompts' })).toBeTruthy()
  })

  it.each([
    ['the Workspace has none', () => h.list.mockResolvedValue([])],
    ['they cannot be read', () => h.list.mockRejectedValue(new Error('unreachable'))]
  ])('is not offered when %s', async (_, given) => {
    given()
    await refused()

    await waitFor(() => expect(h.list).toHaveBeenCalledWith(3))
    expect(show()).toBeNull()
  })

  it('is not offered when the engine did not refuse but failed', async () => {
    h.list.mockResolvedValue([held])
    await refused('unreachable')

    expect(h.list).not.toHaveBeenCalled()
    expect(show()).toBeNull()
  })
})
