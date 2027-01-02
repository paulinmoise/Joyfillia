import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { useState } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type * as BrainApi from '../brain/api'
import type * as History from '../history'

const api = vi.hoisted(() => ({ changes: vi.fn(), saves: vi.fn(), save: vi.fn(), undoAll: vi.fn(), bringBack: vi.fn(), start: vi.fn(), undone: vi.fn() }))

// Each list is asked for when shown and again on refetch, as the app's data layer does.
vi.mock('@hermes/plugin-sdk', async () => {
  const { useCallback, useEffect, useState } = await import('react')

  return {
    useQuery: ({ queryFn }: { queryFn: () => Promise<unknown> }) => {
      const [answer, setAnswer] = useState<{ data?: unknown; error?: unknown; isError: boolean }>({ isError: false })

      const refetch = useCallback(
        () =>
          queryFn().then(
            data => setAnswer({ data, isError: false }),
            (error: unknown) => setAnswer(now => ({ ...now, error, isError: true }))
          ),
        // eslint-disable-next-line react-hooks/exhaustive-deps -- one query per mount, as the test means it
        []
      )

      useEffect(() => {
        void refetch()
      }, [refetch])

      return { ...answer, refetch }
    }
  }
})
vi.mock('../history', async original => ({ ...(await original<typeof History>()), historyApi: api }))
// The part "Copies" reaches the engine's app through here; these tests have no copy (`SaveAndShare.copies.test.tsx` does).
vi.mock('../hermes', () => ({}))

import { NoAnswer } from '../history'

import { PanelPlaces, SaveAndShare } from './SaveAndShare'

const CAKES: BrainApi.Workspace = { id: 4, name: 'Kigali Cakes', memberIds: ['frank'], readerIds: [], memoryCount: 0, folder: 'D:\\cakes', tint: null }

const FOUR: History.FolderChange[] = [
  { path: 'site/index.html', kind: 'changed' },
  { path: 'site/cake.svg', kind: 'new' },
  { path: 'old.txt', kind: 'removed' },
  { path: 'notes/Price list.md', kind: 'renamed', was: 'notes/prices.md' }
]

const SAVES: History.FolderSave[] = [
  { id: 'b', line: 'Price list for June', by: 'Shema', at: new Date().toISOString(), shared: false },
  { id: 'a', line: 'Logo and colours', by: 'Moses', at: '2026-11-17T10:00:00Z', shared: true }
]

const onBack = vi.fn()
const show = () => render(<SaveAndShare onBack={onBack} workspace={CAKES} />)
const changesList = () => screen.findByRole('list', { name: 'What changed since the last save' })

beforeEach(() => {
  api.changes.mockResolvedValue({ history: true, changes: FOUR })
  api.saves.mockResolvedValue({ history: true, online: true, saves: SAVES })
  api.save.mockResolvedValue(SAVES[0])
  api.undoAll.mockResolvedValue('kept1')
  api.bringBack.mockResolvedValue(undefined)
  api.start.mockResolvedValue(undefined)
  api.undone.mockResolvedValue({ seen: 'b', undone: [] })
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('what no save takes in', () => {
  it('writes out the hidden signs of what it names', async () => {
    api.changes.mockResolvedValue({ history: true, changes: [], ownHistory: ['a\u202epp'] })
    show()
    expect(await screen.findByText('Not in your saves: a[U+202E]pp. It has a history of its own.')).toBeTruthy()
  })

  it('names a folder with a history of its own, and a file it may not look at, under the save box', async () => {
    api.changes.mockResolvedValue({ history: true, changes: [], ownHistory: ['app'], notLookedAt: ['prices.md'] })
    show()
    expect(await screen.findByText('Not in your saves: app. It has a history of its own.')).toBeTruthy()
    expect(screen.getByText('Not in your saves: what changed in prices.md. The folder’s history was told not to look at it.')).toBeTruthy()
  })

  it('names a file that stands where the saves have a folder with a history of its own', async () => {
    api.changes.mockResolvedValue({ history: true, changes: [], inItsPlace: ['app'] })
    show()
    expect(await screen.findByText('Not in your saves: app. They have a folder with a history of its own there.')).toBeTruthy()
  })

  it('counts the names past the first five', async () => {
    api.changes.mockResolvedValue({ history: true, changes: [], ownHistory: ['a', 'b', 'c', 'd', 'e', 'f', 'g'] })
    show()
    expect(await screen.findByText('Not in your saves: a, b, c, d, e and 2 more. They have a history of their own.')).toBeTruthy()
  })

  it('says nothing of it when every change goes into the save', async () => {
    show()
    await changesList()
    expect(screen.queryByText(/Not in your saves/)).toBeNull()
  })
})

describe('what changed', () => {
  it('lists each change with its file and its kind, and no made-up sentence', async () => {
    show()
    const rows = within(await changesList()).getAllByRole('listitem')

    expect(rows).toHaveLength(4)
    expect(screen.getByText('4 changes since your last save')).toBeTruthy()
    expect(within(rows[0]).getByText('index.html')).toBeTruthy()
    expect(within(rows[0]).getByText('site/index.html')).toBeTruthy()
    expect(within(rows[0]).getByText('Changed')).toBeTruthy()
    expect(within(rows[1]).getByText('New')).toBeTruthy()
    expect(within(rows[2]).getByText('Removed')).toBeTruthy()
    expect(within(rows[3]).getByText('Renamed')).toBeTruthy()
    expect(within(rows[3]).getByText('was notes/prices.md')).toBeTruthy()
    expect(api.changes).toHaveBeenCalledWith(4)
  })

  it('says a change in the Agent’s sentence where there is one, and shows every change', async () => {
    api.changes.mockResolvedValue({ history: true, changes: [{ ...FOUR[0], said: { sentence: 'The order button is bigger and pink', by: 'Frank' } }, ...FOUR.slice(1)] })
    show()
    const rows = within(await changesList()).getAllByRole('listitem')

    expect(rows).toHaveLength(4)
    expect(rows[0].textContent).toBe('The order button is bigger and pinksite/index.htmlFrankChanged')
    expect(rows[1].textContent).toBe('cake.svgsite/cake.svgNew')
  })

  it('says so when nothing changed', async () => {
    api.changes.mockResolvedValue({ history: true, changes: [] })
    show()

    expect(await screen.findByText('Nothing has changed since your last save.')).toBeTruthy()
    expect(screen.queryByRole('button', { name: 'Undo all' })).toBeNull()
  })
})

describe('a save', () => {
  it('stays off until there is a line', async () => {
    show()
    await changesList()
    const box = screen.getByRole('textbox', { name: 'What this save is about' })
    const save = screen.getByRole('button', { name: 'Save' }) as HTMLButtonElement

    expect((box as HTMLInputElement).value).toBe('')
    expect(box.getAttribute('placeholder')).toBe('Say in a few words what changed')
    expect(save.disabled).toBe(true)

    fireEvent.change(box, { target: { value: '   ' } })
    expect(save.disabled).toBe(true)

    fireEvent.change(box, { target: { value: 'June prices' } })
    expect(save.disabled).toBe(false)
  })

  it('proposes the line an Agent wrote, and saves it only when the Owner presses Save', async () => {
    api.changes.mockResolvedValue({ history: true, changes: FOUR, proposed: { line: 'A bigger pink order button', by: 'Frank' } })
    show()
    await changesList()
    const box = screen.getByRole('textbox', { name: 'What this save is about' }) as HTMLInputElement

    expect(box.value).toBe('A bigger pink order button')
    expect(screen.getByText('Frank wrote this from the conversation. Change it if you like. A save can always be brought back.')).toBeTruthy()
    expect(api.save).not.toHaveBeenCalled()

    fireEvent.change(box, { target: { value: 'June prices' } })
    expect(screen.queryByText(/wrote this/)).toBeNull()
    expect(screen.getByText('A save can always be brought back.')).toBeTruthy()

    fireEvent.click(screen.getByRole('button', { name: 'Save' }))
    await waitFor(() => expect(api.save).toHaveBeenCalledWith(4, 'June prices'))
  })

  it('saves the proposed line as it stands', async () => {
    api.changes.mockResolvedValue({ history: true, changes: FOUR, proposed: { line: 'A bigger pink order button', by: 'Frank' } })
    show()
    await changesList()
    api.changes.mockResolvedValue({ history: true, changes: [] })
    fireEvent.click(screen.getByRole('button', { name: 'Save' }))

    await waitFor(() => expect(api.save).toHaveBeenCalledWith(4, 'A bigger pink order button'))
    await waitFor(() => expect((screen.getByRole('textbox', { name: 'What this save is about' }) as HTMLInputElement).value).toBe(''))
  })

  it('calls its door with the line, then reads the lists again', async () => {
    show()
    await changesList()
    fireEvent.change(screen.getByRole('textbox', { name: 'What this save is about' }), { target: { value: 'June prices' } })
    api.changes.mockResolvedValue({ history: true, changes: [] })
    fireEvent.click(screen.getByRole('button', { name: 'Save' }))

    await waitFor(() => expect(api.save).toHaveBeenCalledWith(4, 'June prices'))
    expect(await screen.findByText('Nothing has changed since your last save.')).toBeTruthy()
    expect((screen.getByRole('textbox', { name: 'What this save is about' }) as HTMLInputElement).value).toBe('')
    expect(api.saves).toHaveBeenCalledTimes(2)
  })
})

describe('undo all', () => {
  it('asks first, and does nothing when the Owner keeps the changes', async () => {
    show()
    await changesList()
    fireEvent.click(screen.getByRole('button', { name: 'Undo all' }))

    const ask = screen.getByRole('dialog', { name: 'Undo all' })

    expect(within(ask).getByText('Undo every change since the last save? You can bring them back.')).toBeTruthy()
    fireEvent.click(within(ask).getByRole('button', { name: 'Keep them' }))

    expect(screen.queryByRole('dialog')).toBeNull()
    expect(api.undoAll).not.toHaveBeenCalled()
  })

  it('then lists what it took away, as the add-on keeps it, and brings it back', async () => {
    show()
    await changesList()
    fireEvent.click(screen.getByRole('button', { name: 'Undo all' }))
    api.changes.mockResolvedValue({ history: true, changes: [] })
    api.undone.mockResolvedValue({ seen: 'b', undone: [{ kept: 'kept1', at: new Date().toISOString(), files: 4, again: 0 }] })
    fireEvent.click(within(screen.getByRole('dialog', { name: 'Undo all' })).getByRole('button', { name: 'Undo all' }))

    await waitFor(() => expect(api.undoAll).toHaveBeenCalledWith(4))
    const back = await screen.findByRole('button', { name: 'Bring them back' })

    api.bringBack.mockImplementation(async () => {
      api.changes.mockResolvedValue({ history: true, changes: FOUR })
      api.undone.mockResolvedValue({ seen: 'b', undone: [] })
    })
    fireEvent.click(back)

    await waitFor(() => expect(api.bringBack).toHaveBeenCalledWith(4, 'kept1', 'b'))
    expect(await screen.findByText('4 changes since your last save')).toBeTruthy()
    await waitFor(() => expect(screen.queryByRole('button', { name: 'Bring them back' })).toBeNull())
  })

  it('still lists it after a new change, after a save, and when the view was closed and opened', async () => {
    api.undone.mockResolvedValue({ seen: 'b', undone: [{ kept: 'kept1', at: '2026-12-29T10:00:00Z', files: 4, again: 1 }] })
    show()
    await changesList()
    expect(await screen.findByRole('button', { name: 'Bring them back' })).toBeTruthy()

    fireEvent.change(screen.getByRole('textbox', { name: 'What this save is about' }), { target: { value: 'One more' } })
    fireEvent.click(screen.getByRole('button', { name: 'Save' }))
    await waitFor(() => expect(api.undone).toHaveBeenCalledTimes(2))
    expect(screen.getByRole('button', { name: 'Bring them back' })).toBeTruthy()

    cleanup()
    show()
    expect(await screen.findByRole('button', { name: 'Bring them back' })).toBeTruthy()
  })
})

describe('a press no answer came to', () => {
  it('says that it is not known whether it was done, and reads the lists again', async () => {
    api.undone.mockResolvedValue({ seen: 'b', undone: [{ kept: 'kept1', at: '2026-12-29T10:00:00Z', files: 4, again: 0 }] })
    api.bringBack.mockRejectedValue(new NoAnswer(new Error("Error invoking remote method 'hermes:api': Error: Timed out")))
    show()
    await changesList()
    fireEvent.click(await screen.findByRole('button', { name: 'Bring them back' }))

    expect((await screen.findByRole('alert')).textContent).toBe(
      'No answer came, so Joyfillia cannot say whether it was done. The lists show what is there now.'
    )
    expect(api.undone).toHaveBeenCalledTimes(3)
    expect(api.changes).toHaveBeenCalledTimes(2)
  })
})

describe('a folder with no history', () => {
  it('says so, explains once, and starts one only when asked', async () => {
    api.changes.mockResolvedValue({ history: false, changes: [] })
    api.saves.mockResolvedValue({ history: false, online: false, saves: [] })
    show()

    expect(await screen.findByText('This folder has no history yet.')).toBeTruthy()
    expect(screen.getAllByText('Joyfillia keeps a history of this folder in a hidden folder inside it.')).toHaveLength(1)
    expect(screen.queryByRole('textbox', { name: 'What this save is about' })).toBeNull()
    expect(api.start).not.toHaveBeenCalled()

    api.changes.mockResolvedValue({ history: true, changes: [] })
    api.saves.mockResolvedValue({ history: true, online: false, saves: [{ ...SAVES[0], line: 'Joyfillia started keeping this folder’s history' }] })
    fireEvent.click(screen.getByRole('button', { name: 'Start keeping its history' }))

    await waitFor(() => expect(api.start).toHaveBeenCalledWith(4))
    expect(await screen.findByText('Joyfillia started keeping this folder’s history')).toBeTruthy()
    expect(screen.queryByText('This folder has no history yet.')).toBeNull()
  })
})

describe('a refusal', () => {
  it('is shown in its own words', async () => {
    api.save.mockRejectedValue(new Error('Something else is changing this folder’s history right now. Try again in a moment.'))
    show()
    await changesList()
    fireEvent.change(screen.getByRole('textbox', { name: 'What this save is about' }), { target: { value: 'June prices' } })
    fireEvent.click(screen.getByRole('button', { name: 'Save' }))

    expect((await screen.findByRole('alert')).textContent).toBe('Something else is changing this folder’s history right now. Try again in a moment.')
  })

  it('of the list itself is shown in its words too', async () => {
    api.changes.mockRejectedValue(new Error('This folder is part of a larger history, kept for a folder around it.'))
    show()

    expect((await screen.findByRole('alert')).textContent).toBe('This folder is part of a larger history, kept for a folder around it.')
  })
})

describe('the saves', () => {
  it('are listed newest first, each only here or shared, with the count at the foot', async () => {
    show()
    const list = await screen.findByRole('list', { name: 'Saved' })
    const rows = within(list).getAllByRole('listitem')

    expect(within(rows[0]).getByText('Price list for June')).toBeTruthy()
    expect(within(rows[0]).getByText('Only here')).toBeTruthy()
    expect(within(rows[0]).getByText(/^Shema · /)).toBeTruthy()
    expect(within(rows[1]).getByText('Logo and colours')).toBeTruthy()
    expect(within(rows[1]).getByText('Shared')).toBeTruthy()
    expect(screen.getByText('Newest first')).toBeTruthy()
    expect(screen.getByText('1 save is only on this computer.')).toBeTruthy()
  })

  it('never offer to get the latest, share or ask for a review in this job', async () => {
    show()
    await changesList()

    expect(screen.queryByRole('button', { name: /Get the latest|Share them|Ask for a review/ })).toBeNull()
  })

  it('go back to the files', async () => {
    show()
    await changesList()
    fireEvent.click(screen.getByRole('button', { name: 'Back to the files' }))

    expect(onBack).toHaveBeenCalled()
  })
})

describe('the online copy', () => {
  const online = { onlineStatus: vi.fn(), getLatest: vi.fn(), share: vi.fn() }
  const NEWER = 'The online copy has newer saves. Get the latest first.'

  beforeEach(() => {
    Object.assign(api, online)
    online.onlineStatus.mockResolvedValue({ online: true })
    online.getLatest.mockResolvedValue({ brought_in: 1, saved: false, clash: [] })
    online.share.mockResolvedValue({ shared: 1 })
  })

  it('offers neither Get the latest nor Share them when the folder has none', async () => {
    online.onlineStatus.mockResolvedValue({ online: false })
    show()
    await changesList()
    await waitFor(() => expect(online.onlineStatus).toHaveBeenCalledWith(4))

    expect(screen.queryByRole('button', { name: /Get the latest|Share them/ })).toBeNull()
    expect(screen.queryByText(/online/i)).toBeNull()
  })

  it('shares when Share them is pressed, then reads the saves again', async () => {
    show()
    fireEvent.click(await screen.findByRole('button', { name: 'Share them' }))

    await waitFor(() => expect(online.share).toHaveBeenCalledWith(4))
    await waitFor(() => expect(api.saves).toHaveBeenCalledTimes(2))
    expect(screen.queryByRole('alert')).toBeNull()
  })

  it('does not offer Share them when every save is already shared', async () => {
    api.saves.mockResolvedValue({ history: true, online: true, saves: [SAVES[1]] })
    show()

    expect(await screen.findByRole('button', { name: 'Get the latest' })).toBeTruthy()
    expect(screen.queryByRole('button', { name: 'Share them' })).toBeNull()
  })

  it('says "Get the latest first" when the online copy has newer saves', async () => {
    online.share.mockRejectedValue(new Error(NEWER))
    show()
    fireEvent.click(await screen.findByRole('button', { name: 'Share them' }))

    expect((await screen.findByRole('alert')).textContent).toBe(NEWER)
  })

  it('gets the latest, then reads the changes and the saves again', async () => {
    show()
    fireEvent.click(await screen.findByRole('button', { name: 'Get the latest' }))

    await waitFor(() => expect(online.getLatest).toHaveBeenCalledWith(4))
    await waitFor(() => expect(api.changes).toHaveBeenCalledTimes(2))
    expect(api.saves).toHaveBeenCalledTimes(2)
  })

  it('names the clashing files in one sentence when Get the latest meets a clash, and opens nothing', async () => {
    const both = { here: { is: 'text', text: 'Carrot 15' }, online: { is: 'text', text: 'Carrot 13' } }
    online.getLatest.mockResolvedValue({ brought_in: 0, saved: false, clash: [{ path: 'prices.md', ...both }, { path: 'notes/June.md', ...both }] })
    show()
    fireEvent.click(await screen.findByRole('button', { name: 'Get the latest' }))

    expect((await screen.findByRole('alert')).textContent).toBe(
      'This computer and the online copy changed the same lines, so nothing was brought in: prices.md, notes/June.md.'
    )
    expect(screen.queryByRole('dialog')).toBeNull()
    expect(screen.queryByText('Carrot 13')).toBeNull()
  })

  it('puts its foot below the card and Get the latest in the heading, where the panel gives them places', async () => {
    function Placed() {
      const [heading, setHeading] = useState<HTMLElement | null>(null)
      const [foot, setFoot] = useState<HTMLElement | null>(null)

      return (
        <>
          <div data-testid="heading" ref={setHeading} />
          <div data-testid="card">
            <PanelPlaces.Provider value={{ heading, foot }}>
              <SaveAndShare onBack={onBack} workspace={CAKES} />
            </PanelPlaces.Provider>
          </div>
          <div data-testid="foot" ref={setFoot} />
        </>
      )
    }

    render(<Placed />)
    const foot = screen.getByTestId('foot')
    const card = screen.getByTestId('card')

    expect(await within(foot).findByRole('button', { name: 'Share them' })).toBeTruthy()
    expect(within(foot).getByText('1 save is only on this computer.')).toBeTruthy()
    expect(within(foot).getByRole('button', { name: 'Back to the files' })).toBeTruthy()
    expect(within(screen.getByTestId('heading')).getByRole('button', { name: 'Get the latest' })).toBeTruthy()
    expect(within(card).queryByText('1 save is only on this computer.')).toBeNull()
    expect(within(card).queryByRole('button', { name: /Share them|Get the latest|Back to the files/ })).toBeNull()
  })
})

describe('while the online copy is asked', () => {
  const online = { onlineStatus: vi.fn(), getLatest: vi.fn(), share: vi.fn() }
  const NO_ANSWER = 'The online copy did not answer. Your saves are still on this computer. Try again in a moment.'
  const button = (name: string) => screen.getByRole('button', { name }) as HTMLButtonElement

  beforeEach(() => {
    Object.assign(api, online)
    online.onlineStatus.mockResolvedValue({ online: true })
  })

  for (const [pressed, door] of [
    ['Share them', 'share'],
    ['Get the latest', 'getLatest']
  ] as const) {
    it(`shows one plain sentence, never the raw text, when ${pressed} gets no answer`, async () => {
      online[door].mockRejectedValue(new NoAnswer(new Error("Error invoking remote method 'hermes:api': Error: Timed out connecting to Joyfillia backend after 30000ms")))
      show()
      fireEvent.click(await screen.findByRole('button', { name: pressed }))

      expect((await screen.findByRole('alert')).textContent).toBe(NO_ANSWER)
    })
  }

  for (const [pressed, door, busyWord, answer] of [
    ['Share them', 'share', 'Sharing…', { shared: 1 }],
    ['Get the latest', 'getLatest', 'Getting the latest…', { brought_in: 0, saved: false, clash: [] }]
  ] as const) {
    it(`shows only ${pressed} as busy, keeps Save's word, and lets nothing else be pressed`, async () => {
      let answered = (_: unknown) => {}
      online[door].mockReturnValue(new Promise(resolve => (answered = resolve)))
      show()
      await changesList()
      fireEvent.change(screen.getByRole('textbox', { name: 'What this save is about' }), { target: { value: 'June prices' } })
      fireEvent.click(await screen.findByRole('button', { name: pressed }))

      expect(button(busyWord).disabled).toBe(true)
      expect(screen.queryByText('Saving…')).toBeNull()
      expect(button('Save').disabled).toBe(true)
      expect(button('Undo all').disabled).toBe(true)
      expect(button('Back to the files').disabled).toBe(true)
      expect(button(pressed === 'Share them' ? 'Get the latest' : 'Share them').disabled).toBe(true)

      answered(answer)

      expect(await screen.findByRole('button', { name: pressed })).toBeTruthy()
      await waitFor(() => expect(button('Save').disabled).toBe(false))
      expect(button('Back to the files').disabled).toBe(false)
    })
  }
})

describe('ask for a review', () => {
  const online = { onlineStatus: vi.fn(), reviewAddress: vi.fn(), share: vi.fn() }
  const openExternal = vi.fn()
  const PAGE = 'https://github.com/acme/cakes/compare/main?expand=1'

  beforeEach(() => {
    Object.assign(api, online)
    online.onlineStatus.mockResolvedValue({ online: true })
    online.reviewAddress.mockResolvedValue({ address: PAGE })
    openExternal.mockResolvedValue(undefined)
    ;(window as unknown as { hermesDesktop: unknown }).hermesDesktop = { openExternal }
    api.saves.mockResolvedValue({ history: true, online: true, saves: [SAVES[1]] })
  })

  it('is offered once every save is shared, and opens the page in the Owner’s browser', async () => {
    show()
    fireEvent.click(await screen.findByRole('button', { name: 'Ask for a review' }))

    await waitFor(() => expect(openExternal).toHaveBeenCalledWith(PAGE))
    expect(online.reviewAddress).toHaveBeenCalledWith(4)
    expect(screen.queryByRole('alert')).toBeNull()
  })

  it('is asked for again whenever the saves are read again, so it never names an old branch', async () => {
    api.saves.mockResolvedValue({ history: true, online: true, saves: SAVES })
    online.share.mockResolvedValue({ shared: 1 })
    show()
    fireEvent.click(await screen.findByRole('button', { name: 'Share them' }))

    await waitFor(() => expect(online.reviewAddress.mock.calls.length).toBeGreaterThanOrEqual(2))
  })

  it('is not offered while saves are only on this computer', async () => {
    api.saves.mockResolvedValue({ history: true, online: true, saves: SAVES })
    show()
    await screen.findByRole('button', { name: 'Share them' })

    expect(screen.queryByRole('button', { name: 'Ask for a review' })).toBeNull()
  })

  it('is hidden when there is no address for the online copy', async () => {
    online.reviewAddress.mockResolvedValue({ address: null })
    show()
    await screen.findByRole('button', { name: 'Get the latest' })
    await waitFor(() => expect(online.reviewAddress).toHaveBeenCalled())

    expect(screen.queryByRole('button', { name: 'Ask for a review' })).toBeNull()
  })

  it('is hidden when the folder has no online copy', async () => {
    online.onlineStatus.mockResolvedValue({ online: false })
    show()
    await changesList()

    expect(screen.queryByRole('button', { name: 'Ask for a review' })).toBeNull()
  })

  it('never opens an address that is not https', async () => {
    online.reviewAddress.mockResolvedValue({ address: 'file:///C:/Windows/System32/calc.exe' })
    show()
    await screen.findByRole('button', { name: 'Get the latest' })
    await waitFor(() => expect(online.reviewAddress).toHaveBeenCalled())

    expect(screen.queryByRole('button', { name: 'Ask for a review' })).toBeNull()
    expect(openExternal).not.toHaveBeenCalled()
  })
})
