// The part "Saved" of Save and share, and bringing an older save back (brief 385).
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import type * as History from '../history'

const api = vi.hoisted(() => ({ backTo: vi.fn(), lookBack: vi.fn() }))

vi.mock('../history', async original => ({ ...(await original<typeof History>()), historyApi: api }))

import type { Press } from './press'
import { Saved } from './Saved'

const save = (id: string, line: string, back = true): History.FolderSave => ({ id, line, by: 'Frank', at: '2026-12-29T10:00:00Z', shared: false, back })
const THREE = [save('c', 'Price list for June', false), save('b', 'Three cakes'), save('a', 'Logo')]

const press: Press = work =>
  work().then(
    () => null,
    (error: Error) => error.message
  )

const part = (saves = THREE, older = false) => <Saved busy={false} older={older} press={press} saves={saves} workspaceId={4} />
const button = (name: string) => screen.getByRole('button', { name })

afterEach(() => {
  cleanup()
  vi.resetAllMocks()
})

describe('an older save', () => {
  it('can be brought back from every row but the newest', () => {
    render(part())
    expect(screen.getAllByRole('button').map(one => one.getAttribute('aria-label'))).toEqual(['Bring it back: Three cakes', 'Bring it back: Logo'])
  })

  it('made inside a copy keeps its row and is not offered, for the folder was never like it', () => {
    render(part([THREE[0], save('x', 'Step of a worker', false), { ...save('y', 'Not told'), back: undefined }, THREE[1]]))
    expect(screen.getAllByRole('listitem')).toHaveLength(4)
    expect(screen.getByText('Step of a worker')).toBeTruthy()
    expect(screen.getAllByRole('button').map(one => one.getAttribute('aria-label'))).toEqual(['Bring it back: Three cakes'])
  })

  it.each([
    [['.env'], 1, 'At this save the folder did not leave out .env. It will show under Not saved yet, and your next Save would take it in.'],
    [
      ['.env', 'a', 'b', 'c', 'd'],
      1204,
      'At this save the folder did not leave out 1,204 files it leaves out today: .env, a, b, c, d and 1,199 more. They will show under Not saved yet, and your next Save would take them in.'
    ]
  ])('says before the yes which files its older rules would let in: %s', async (names, count, sentence) => {
    api.lookBack.mockResolvedValue({ files: 2, letIn: { names, count }, own: [], seen: 'c' })
    render(part())
    fireEvent.click(button('Bring it back: Logo'))
    expect(await screen.findByText(sentence)).toBeTruthy()
  })

  it('says nothing of rules when no file would be let in', async () => {
    api.lookBack.mockResolvedValue({ files: 2, own: [], seen: 'c' })
    render(part())
    fireEvent.click(button('Bring it back: Logo'))
    await screen.findByRole('dialog')
    expect(screen.queryByText(/did not leave out/)).toBeNull()
  })

  it('writes out the hidden signs of the files the question names', async () => {
    api.lookBack.mockResolvedValue({ files: 4, letIn: { names: ['k\u202eey'], count: 1 }, own: ['a\u202epp'], seen: 'c' })
    render(part())
    fireEvent.click(button('Bring it back: Three cakes'))

    const question = await screen.findByRole('dialog')
    expect(question.textContent).toContain('k[U+202E]ey')
    expect(question.textContent).toContain('a[U+202E]pp')
    expect(question.textContent).not.toContain('\u202e')
  })

  it('comes back after one question that says how many files change and that the newer saves stay', async () => {
    api.lookBack.mockResolvedValue({ files: 4, own: ['app'], seen: 'c' })
    const { rerender } = render(part())
    fireEvent.click(button('Bring it back: Three cakes'))

    const question = await screen.findByRole('dialog', { name: 'Bring back “Three cakes”?' })
    expect(api.lookBack).toHaveBeenCalledWith(4, 'b')
    expect(within(question).getByText('4 files in the folder change to what they were at this save. Every newer save stays in the list.')).toBeTruthy()
    expect(within(question).getByText('They come back as changes not saved yet: save them to keep them, or undo them.')).toBeTruthy()
    expect(within(question).getByText('app has a history of its own, so it stays as it is.')).toBeTruthy()
    expect(api.backTo).not.toHaveBeenCalled()

    // Another window saves, and the list is read again: the question stays about the save it was opened about.
    rerender(part([save('d', 'Newer'), ...THREE]))
    fireEvent.click(within(screen.getByRole('dialog', { name: 'Bring back “Three cakes”?' })).getByRole('button', { name: 'Yes, bring it back' }))
    await waitFor(() => expect(api.backTo).toHaveBeenCalledWith(4, 'b', 'c'))
    expect(screen.queryByRole('dialog')).toBeNull()
  })

  it('is left where it is when the person says so', async () => {
    api.lookBack.mockResolvedValue({ files: 1, own: [], seen: 'c' })
    render(part())
    fireEvent.click(button('Bring it back: Logo'))
    await screen.findByText('1 file in the folder changes to what it was at this save. Every newer save stays in the list.')
    fireEvent.click(button('Leave it'))

    expect(screen.queryByRole('dialog')).toBeNull()
    expect(api.backTo).not.toHaveBeenCalled()
  })

  it('is refused before the question, in this part, while something is not saved', async () => {
    api.lookBack.mockRejectedValue(new Error('Save or undo what changed first, then bring this back.'))
    render(part())
    fireEvent.click(button('Bring it back: Logo'))

    const why = await within(screen.getByRole('region', { name: 'Saved' })).findByRole('alert')
    expect(why.textContent).toBe('Save or undo what changed first, then bring this back.')
    expect(screen.queryByRole('dialog')).toBeNull()
  })

  it('is asked again with the new number when a newer save was made since', async () => {
    const NEWER = 'A newer save was made since you were asked, so nothing was changed.'
    api.lookBack.mockResolvedValueOnce({ files: 4, own: [], seen: 'c' })
    api.lookBack.mockResolvedValue({ files: 6, own: [], seen: 'd' })
    api.backTo.mockRejectedValueOnce(new Error(NEWER))
    render(part())
    fireEvent.click(button('Bring it back: Three cakes'))
    fireEvent.click(await screen.findByRole('button', { name: 'Yes, bring it back' }))

    expect(await screen.findByText(/^6 files in the folder change/)).toBeTruthy()
    expect(within(screen.getByRole('dialog')).getByRole('alert').textContent).toBe(NEWER)
    fireEvent.click(button('Yes, bring it back'))
    await waitFor(() => expect(api.backTo).toHaveBeenLastCalledWith(4, 'b', 'd'))
  })

  it('says why, and asks nothing, when it stopped part-way', async () => {
    const PART = 'It stopped part-way. Nothing is lost: what came back is under Not saved yet.'
    api.lookBack.mockResolvedValueOnce({ files: 4, own: [], seen: 'c' })
    api.lookBack.mockRejectedValue(new Error('Save or undo what changed first, then bring this back.'))
    api.backTo.mockRejectedValue(new Error(PART))
    render(part())
    fireEvent.click(button('Bring it back: Three cakes'))
    fireEvent.click(await screen.findByRole('button', { name: 'Yes, bring it back' }))

    expect((await screen.findByRole('alert')).textContent).toBe(PART)
    expect(screen.queryByRole('dialog')).toBeNull()
  })
})

describe('the list', () => {
  it('says that older saves are kept only when there are some it leaves out', () => {
    const { rerender } = render(part())
    expect(screen.queryByText('Older saves are kept, but not listed here.')).toBeNull()
    rerender(part(THREE, true))
    expect(screen.getByText('Older saves are kept, but not listed here.')).toBeTruthy()
  })
})
