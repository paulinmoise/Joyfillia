// The part "Taken away by Undo all" of Save and share (brief 385): what each press asks, says and sends.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type * as History from '../history'

const api = vi.hoisted(() => ({ bringBack: vi.fn(), letGo: vi.fn(), undone: vi.fn() }))

vi.mock('../history', async original => ({ ...(await original<typeof History>()), historyApi: api }))

import type { Press } from './press'
import { Undone } from './Undone'

const row = (kept: string, more: Partial<History.UndoneFiles> = {}): History.UndoneFiles => ({ kept, at: new Date().toISOString(), files: 4, again: 0, ...more })

const press: Press = work =>
  work().then(
    () => null,
    (error: Error) => error.message
  )

const part = (undone: History.UndoneFiles[], more: { busy?: boolean; unread?: boolean } = {}) => (
  <Undone busy={more.busy ?? false} list={more.unread ? undefined : { seen: 'old', undone }} press={press} unread={more.unread ?? false} workspaceId={4} />
)

const button = (name: string) => screen.getByRole('button', { name })

beforeEach(() => {
  api.bringBack.mockResolvedValue(undefined)
  api.letGo.mockResolvedValue(undefined)
})

afterEach(() => {
  cleanup()
  vi.resetAllMocks()
})

describe('what Undo all took away', () => {
  it('is not there when nothing was undone, and says so when it could not be read', () => {
    const { container, rerender } = render(part([]))
    expect(container.textContent).toBe('')

    rerender(part([], { unread: true }))
    expect(screen.getByText('What Undo all took away could not be read. Joyfillia tries again.')).toBeTruthy()
  })

  it('has a row each with when and how many files, three until all are asked for', () => {
    render(part([row('a'), row('b', { files: 1, at: '2026-12-29T10:00:00Z' }), row('c'), row('d'), row('e')]))
    const rows = () => screen.getAllByRole('listitem')

    expect(rows()).toHaveLength(3)
    expect(rows()[0].textContent).toMatch(/^4 filesUndone at .+Bring them backLet them go$/)
    expect(rows()[1].textContent).toMatch(/^1 fileUndone on .*29/)
    fireEvent.click(button('Show all 5'))
    expect(rows()).toHaveLength(5)
    expect(screen.queryByRole('button', { name: /Show all/ })).toBeNull()
  })

  it('comes back at once when nothing was saved again since, judged at the press', async () => {
    api.undone.mockResolvedValue({ seen: 'now', undone: [row('a')] })
    render(part([row('a')]))
    fireEvent.click(button('Bring them back'))

    await waitFor(() => expect(api.bringBack).toHaveBeenCalledWith(4, 'a', 'now'))
    expect(screen.queryByRole('dialog')).toBeNull()
  })

  it('says first how many were saved again since, although the list did not know it yet', async () => {
    api.undone.mockResolvedValue({ seen: 'now', undone: [row('a', { again: 2 })] })
    const { rerender } = render(part([row('a')]))
    fireEvent.click(button('Bring them back'))

    const question = await screen.findByRole('dialog', { name: 'Bring these 4 files back?' })
    const sentence = '2 of them were saved again since; the older words come back as changes not saved yet.'
    expect(within(question).getByText(sentence)).toBeTruthy()
    expect(api.bringBack).not.toHaveBeenCalled()

    // The list is read again meanwhile: the question stays about what it was opened about.
    rerender(part([row('a', { again: 3, files: 9 })]))
    expect(within(screen.getByRole('dialog', { name: 'Bring these 4 files back?' })).getByText(sentence)).toBeTruthy()

    fireEvent.click(button('Yes, bring them back'))
    await waitFor(() => expect(api.bringBack).toHaveBeenCalledWith(4, 'a', 'now'))
  })

  it('does nothing when the person leaves them', async () => {
    api.undone.mockResolvedValue({ seen: 'now', undone: [row('a', { again: 1 })] })
    render(part([row('a')]))
    fireEvent.click(button('Bring them back'))
    await screen.findByText('1 of them was saved again since; the older words come back as changes not saved yet.')
    fireEvent.click(button('Leave them'))

    expect(screen.queryByRole('dialog')).toBeNull()
    expect(api.bringBack).not.toHaveBeenCalled()
  })

  it('asks again with what is true now when a newer save was made since the question', async () => {
    const NEWER = 'A newer save was made since you were asked, so nothing was changed.'
    api.undone.mockResolvedValueOnce({ seen: 'then', undone: [row('a', { again: 1 })] })
    api.undone.mockResolvedValue({ seen: 'now', undone: [row('a', { again: 3 })] })
    api.bringBack.mockRejectedValueOnce(new Error(NEWER))
    render(part([row('a')]))
    fireEvent.click(button('Bring them back'))
    fireEvent.click(await screen.findByRole('button', { name: 'Yes, bring them back' }))

    const question = within(await screen.findByRole('dialog'))
    expect(await question.findByText(/^3 of them were/)).toBeTruthy()
    expect(question.getByRole('alert').textContent).toBe(NEWER)
    fireEvent.click(button('Yes, bring them back'))
    await waitFor(() => expect(api.bringBack).toHaveBeenLastCalledWith(4, 'a', 'now'))
  })

  it('says why in its own part when it is refused, or when another window took it already', async () => {
    api.undone.mockResolvedValue({ seen: 'now', undone: [row('a')] })
    api.bringBack.mockRejectedValue(new Error('Save or undo what changed first, then bring this back.'))
    render(part([row('a')]))
    fireEvent.click(button('Bring them back'))
    expect((await screen.findByRole('alert')).textContent).toBe('Save or undo what changed first, then bring this back.')

    api.undone.mockResolvedValue({ seen: 'now', undone: [] })
    fireEvent.click(button('Bring them back'))
    await waitFor(() => expect(screen.getByRole('alert').textContent).toBe('These are not kept any more.'))
  })

  it('is let go only after a question that says it cannot be brought back', async () => {
    render(part([row('a', { at: '2026-12-29T10:00:00Z' })]))
    fireEvent.click(button('Let them go'))

    const question = screen.getByRole('dialog', { name: 'Let these 4 files go?' })
    expect(question.textContent).toMatch(/Undo all took them away on .*29.*they cannot be brought back\. The folder stays as it is\./)
    fireEvent.click(button('Keep them'))
    expect(api.letGo).not.toHaveBeenCalled()

    fireEvent.click(button('Let them go'))
    await act(async () => fireEvent.click(button('Yes, let them go')))
    expect(api.letGo).toHaveBeenCalledWith(4, 'a')
    expect(api.bringBack).not.toHaveBeenCalled()
  })

  it('cannot be pressed while another press goes on', () => {
    render(part([row('a')], { busy: true }))
    expect((button('Bring them back') as HTMLButtonElement).disabled).toBe(true)
    expect((button('Let them go') as HTMLButtonElement).disabled).toBe(true)
  })
})
