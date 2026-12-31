import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

const h = vi.hoisted(() => ({ list: vi.fn(), rename: vi.fn(), remove: vi.fn() }))

vi.mock('./api', () => ({ promptsApi: { list: h.list, rename: h.rename, remove: h.remove } }))

import { SavedPrompts } from './SavedPrompts'

const prompt = (id: number, name: string, words = `words of ${name}`) => ({ id, workspaceId: 3, name, words, createdAt: '', updatedAt: '' })
const three = () => [prompt(3, 'Weekly order'), prompt(2, 'Price list'), prompt(1, 'Thank you note')]
const button = (name: string) => screen.getByRole('button', { name }) as HTMLButtonElement
const names = () => screen.queryAllByRole('listitem').map(row => row.querySelector('[data-name]')?.textContent)

const open = async (prompts = three(), onClose = vi.fn()) => {
  h.list.mockResolvedValue(prompts)
  render(<SavedPrompts onClose={onClose} workspace={{ id: 3, name: 'MenyaAI' }} />)
  await waitFor(() => expect(screen.queryByText('Opening your prompts…')).toBeNull())

  return onClose
}

afterEach(() => {
  cleanup()
  vi.resetAllMocks()
})

describe("the card of a Workspace's saved prompts", () => {
  it('lists every one, in the order the engine gives, each with Rename and Delete', async () => {
    await open()

    expect(screen.getByRole('dialog', { name: 'Saved prompts in MenyaAI' })).toBeTruthy()
    expect(h.list).toHaveBeenCalledWith(3)
    expect(names()).toEqual(['Weekly order', 'Price list', 'Thank you note'])
    expect(button('Rename Price list').textContent).toBe('Rename')
    expect(button('Delete Price list').textContent).toBe('Delete')
  })

  it('draws a name as text, with a sign nobody can see written out', async () => {
    await open([prompt(1, '<b>bold</b>\u202e', 'w')])

    expect(names()).toEqual(['<b>bold</b>[U+202E]'])
    expect(document.querySelector('b')).toBeNull()
  })

  it('says it is opening, and then that there are none', async () => {
    h.list.mockResolvedValue([])
    render(<SavedPrompts onClose={vi.fn()} workspace={{ id: 3, name: 'MenyaAI' }} />)

    expect(screen.getByRole('status').textContent).toBe('Opening your prompts…')
    await waitFor(() => expect(screen.getByRole('status').textContent).toBe('No saved prompts here.'))
  })

  it('says so when the prompts cannot be read', async () => {
    h.list.mockRejectedValue(new Error('unreachable'))
    render(<SavedPrompts onClose={vi.fn()} workspace={{ id: 3, name: 'MenyaAI' }} />)

    await waitFor(() => expect(screen.getByRole('alert').textContent).toBe("Your prompts can't be read. Close this and try again."))
  })

  it('takes the keyboard to the first prompt, and Escape and Close put it away', async () => {
    const onClose = await open()

    expect(document.activeElement).toBe(button('Rename Weekly order'))
    fireEvent.keyDown(document.activeElement as Element, { key: 'Escape' })
    fireEvent.click(button('Close'))
    expect(onClose).toHaveBeenCalledTimes(2)
  })
})

const field = () => screen.getByRole('textbox', { name: 'Name of the prompt' }) as HTMLInputElement
const type = (value: string) => fireEvent.change(field(), { target: { value } })
const enter = () => fireEvent.submit(field().closest('form') as HTMLFormElement)
const renaming = async (onClose = vi.fn()) => {
  await open(three(), onClose)
  fireEvent.click(button('Rename Price list'))
}

describe('renaming a saved prompt', () => {
  it('types in the place of the name, and Enter keeps it', async () => {
    h.rename.mockResolvedValue(prompt(2, 'Prices', 'words of Price list'))
    await renaming()

    expect(field().value).toBe('Price list')
    expect(document.activeElement).toBe(field())
    expect(field().maxLength).toBe(80)
    type('  Prices ')
    enter()

    await waitFor(() => expect(names()).toEqual(['Weekly order', 'Prices', 'Thank you note']))
    expect(h.rename).toHaveBeenCalledWith(2, 'Prices')
    expect(document.activeElement).toBe(button('Rename Prices'))
  })

  it('is saved by the tick too', async () => {
    h.rename.mockResolvedValue(prompt(2, 'Prices'))
    await renaming()
    type('Prices')
    fireEvent.click(button('Save the name'))

    await waitFor(() => expect(h.rename).toHaveBeenCalledWith(2, 'Prices'))
  })

  it('refuses an empty name in words, and keeps the box', async () => {
    await renaming()
    type('   ')
    enter()

    expect(screen.getByRole('alert').textContent).toBe('A prompt needs a name.')
    expect(field()).toBeTruthy()
    expect(h.rename).not.toHaveBeenCalled()
  })

  it('is left by Escape, which does not close the card, and asks nothing for the same name', async () => {
    const onClose = vi.fn()
    await renaming(onClose)
    fireEvent.keyDown(field(), { key: 'Escape' })

    expect(onClose).not.toHaveBeenCalled()
    expect(document.activeElement).toBe(button('Rename Price list'))

    fireEvent.click(button('Rename Price list'))
    enter()
    expect(screen.queryByRole('textbox')).toBeNull()
    expect(h.rename).not.toHaveBeenCalled()
  })

  it.each([
    ['the sentence of the engine when it refuses', '422: {"detail":"A prompt\'s name is at most 80 characters."}', "A prompt's name is at most 80 characters."],
    ['a plain "try again" for any other failure', 'unreachable', "That didn't work. Try again."]
  ])('says %s, keeping what was typed', async (_, error, said) => {
    h.rename.mockRejectedValue(new Error(error))
    await renaming()
    type('Prices')
    enter()

    await waitFor(() => expect(screen.getByRole('alert').textContent).toBe(said))
    expect(field().value).toBe('Prices')
  })
})
