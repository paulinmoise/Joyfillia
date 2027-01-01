// The part "Copies" of Save and share (brief 365): every copy of the folder, whose it is, what it holds, and its two ways out.
import { host } from '@hermes/plugin-sdk'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, type MockInstance, vi } from 'vitest'

import type * as BrainApi from '../brain/api'

const call = vi.hoisted(() => vi.fn())

const engine = vi.hoisted(() => ({
  rows: [] as { id: string; profile: string; title: string }[],
  closedConversations: vi.fn(),
  storedConversation: vi.fn(),
  openSession: vi.fn(),
  reopenSession: vi.fn(),
  closeSession: vi.fn(),
  startSession: vi.fn(),
  goHome: vi.fn(),
  onScreen: vi.fn()
}))

vi.mock('../brain/api', async original => ({ ...(await original<typeof BrainApi>()), call }))
vi.mock('../hermes', () => ({
  ...engine,
  useConversationRows: () => engine.rows,
  useAgents: () => ({ agents: ['frank', 'shema', 'teta'].map(id => ({ id, name: id[0].toUpperCase() + id.slice(1) })), reach: 'ready' })
}))
vi.mock('../brain/useBrain', () => ({ useWorkspaces: () => [{ id: 4, name: 'MenyaAI', folder: 'D:\\Work\\MenyaAI' }] }))
vi.mock('../face', () => ({ AgentFace: ({ id }: { id: string }) => <i data-testid={`face-${id}`} /> }))

import { Copies } from './Copies'

const LIST = '/folders/history/copies/list'
const made = '2026-01-12T12:00:00+00:00'
const day = new Date(made).toLocaleDateString([], { day: 'numeric', month: 'short' })
const base = { path: 'p', unmerged: 0, unsaved: false, usable: true, left_out: false, made_at: made, size: { bytes: 48 * 1024 ** 2, more: false } }
const birthday = { ...base, name: 'session-1', unmerged: 2, unsaved: true, whose: { kind: 'session', session_id: 'c-1' } }
const prices = { ...base, name: 'mission-3-1', whose: { kind: 'worker', mission_id: 3, position: 1, agent: 'shema', title: 'June prices', lead: 'frank', session_id: 'c-boss' } }
const orphan = { ...base, name: 'session-2', unmerged: 1, size: { bytes: 1.2 * 1024 ** 3, more: false }, whose: { kind: 'session', session_id: 'c-gone' } }
const photos = { id: 'a1', name: 'session-3', unmerged: 1, unsaved: false, archived_at: made, whose: { kind: 'session', session_id: 'c-3' } }

let answer: { copies: Record<string, unknown>[]; archived?: Record<string, unknown>[] }

const show = () =>
  render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <Copies workspaceId={4} />
    </QueryClientProvider>
  )

const row = async (title: string) => {
  const found = (await screen.findByText(title)).closest('li')

  if (!found) {
    throw new Error(`"${title}" is not in a row`)
  }

  return within(found)
}

let notify: MockInstance

const doors = () => call.mock.calls.map(([door]) => door as string).filter(door => door !== LIST)

beforeEach(() => {
  answer = { copies: [birthday, prices, orphan], archived: [photos] }
  call.mockImplementation(async (door: string) => (door === LIST ? answer : {}))
  engine.rows = [
    { id: 'c-1', profile: 'frank', title: 'Birthday page' },
    { id: 'c-boss', profile: 'frank', title: 'The June page' }
  ]
  engine.closedConversations.mockResolvedValue([{ id: 'c-3', profile: 'teta', title: 'Launch photos' }])
  engine.storedConversation.mockRejectedValue(new Error('404: {"detail":"Session not found"}'))
  engine.openSession.mockResolvedValue(undefined)
  engine.reopenSession.mockResolvedValue(undefined)
  engine.closeSession.mockResolvedValue(undefined)
  notify = vi.spyOn(host, 'notify')
})

afterEach(() => {
  cleanup()
  vi.resetAllMocks()
})

describe('the list', () => {
  it('shows each copy with whose it is, its age, its size and whether it holds work not in the folder', async () => {
    show()
    const first = await row('Birthday page')

    expect(screen.getByText('4 copies of this folder')).toBeTruthy()
    expect(first.getByText(`Session with Frank · made ${day} · 48 MB`)).toBeTruthy()
    expect(first.getByText('Not in the folder yet')).toBeTruthy()
    expect(first.getByTestId('face-frank')).toBeTruthy()

    const second = await row('June prices')
    expect(second.getByText(`Worker Shema · made ${day} · 48 MB`)).toBeTruthy()
    expect(second.getByText('Nothing new')).toBeTruthy()
    expect(second.getByTestId('face-shema')).toBeTruthy()

    const third = await row('A copy with no Session')
    expect(third.getByText(`Its Session is gone · made ${day} · 1.2 GB`)).toBeTruthy()
    expect(third.queryByText('Open the Session')).toBeNull()
    expect(third.getByText('Throw it away')).toBeTruthy()

    const last = await row('Launch photos')
    expect(last.getByText(`Session with Teta · put away ${day}`)).toBeTruthy()
    expect(last.getByText('Bring it back')).toBeTruthy()
    expect(last.queryByText('Throw it away')).toBeNull()
  })

  it('is not there when the folder has no copy', async () => {
    answer = { copies: [] }
    const { container } = show()

    await waitFor(() => expect(call).toHaveBeenCalled())
    await new Promise(done => setTimeout(done, 20))
    expect(container.textContent).toBe('')
  })

  it('says what is not known as not known: a size still counted, one cut short, a Session not read, files left out', async () => {
    engine.closedConversations.mockRejectedValue(new Error('the engine is starting'))
    answer = {
      copies: [
        { ...orphan, size: null, unsaved: null, unmerged: 0 },
        { ...base, name: 'b', whose: null, size: { bytes: 3 * 1024 ** 3, more: true }, left_out: true }
      ]
    }
    show()
    const unread = await row('A copy of a Session')

    expect(await unread.findByText(`Its Session could not be read · made ${day} · counting its size…`)).toBeTruthy()
    expect(unread.getByText('Not known')).toBeTruthy()
    expect(screen.queryByText(/is gone/)).toBeNull()

    const nobodys = await row('A copy with no Session')
    expect(nobodys.getByText(`Nobody works in it · made ${day} · more than 3 GB`)).toBeTruthy()
    expect(nobodys.getByText('Nothing to merge')).toBeTruthy()
  })

  it('lists a copy the history no longer knows, with the reason and no way to throw it away', async () => {
    answer = { copies: [{ ...birthday, usable: false, unsaved: null, left_out: null, made_at: null, size: null }] }
    show()
    const only = await row('Birthday page')

    expect(only.getByText(/no longer belongs to the folder’s history/)).toBeTruthy()
    expect(only.queryByText('Throw it away')).toBeNull()
    expect(screen.getByText('1 copy of this folder')).toBeTruthy()
  })

  it('says so when the copies cannot be read, in the add-on’s words when it gave them', async () => {
    call.mockRejectedValue(new Error('422: {"detail":"This folder has settings Joyfillia will not run."}'))
    show()
    expect(await screen.findByText('This folder has settings Joyfillia will not run.')).toBeTruthy()
    cleanup()

    call.mockRejectedValue(new Error('socket hang up'))
    show()
    expect(await screen.findByText('The copies of this folder could not be read. Joyfillia tries again.')).toBeTruthy()
  })
})

describe('opening the Session', () => {
  it('opens the Session of the copy, and for a worker the Session of its Boss', async () => {
    show()
    fireEvent.click((await row('Birthday page')).getByText('Open the Session'))
    await waitFor(() => expect(engine.openSession).toHaveBeenCalledWith('c-1', 'frank'))

    fireEvent.click((await row('June prices')).getByText('Open the Session'))
    await waitFor(() => expect(engine.openSession).toHaveBeenCalledWith('c-boss', 'frank'))
  })

  it('opens a closed one again', async () => {
    engine.rows = []
    engine.closedConversations.mockResolvedValue([{ id: 'c-1', profile: 'frank', title: 'Birthday page' }])
    answer = { copies: [birthday] }
    show()
    fireEvent.click((await row('Birthday page')).getByText('Open the Session'))
    await waitFor(() => expect(engine.reopenSession).toHaveBeenCalledWith('c-1', 'frank'))
    expect(engine.openSession).not.toHaveBeenCalled()
  })
})

describe('throwing away', () => {
  it('asks first, naming the copy and what it holds, and does nothing on "Keep it"', async () => {
    show()
    fireEvent.click((await row('Birthday page')).getByText('Throw it away'))
    const asked = within(await screen.findByRole('dialog', { name: 'Throw away the copy of “Birthday page”?' }))

    expect(
      asked.getByText('It holds work that is not in the folder: 2 saves and changes not saved yet. That work cannot be brought back. The folder stays as it is.')
    ).toBeTruthy()
    fireEvent.click(asked.getByText('Keep it'))
    expect(screen.queryByRole('dialog')).toBeNull()
    expect(doors()).toEqual([])
  })

  it('asks on what the copy holds now, not on what the list said', async () => {
    show()
    const prior = await row('June prices')
    answer = { copies: [birthday, { ...prices, unmerged: 1 }] }
    fireEvent.click(prior.getByText('Throw it away'))
    expect(await screen.findByText(/It holds work that is not in the folder: 1 save\. /)).toBeTruthy()
  })

  it('says that it holds nothing only when all of it is known', async () => {
    const said = async (over: Record<string, unknown>) => {
      answer = { copies: [{ ...birthday, unmerged: 0, unsaved: false, ...over }] }
      show()
      fireEvent.click((await row('Birthday page')).getByText('Throw it away'))
      const words = (await screen.findByRole('dialog')).querySelector('p')?.textContent
      cleanup()

      return words
    }

    expect(await said({})).toBe('It holds nothing that is not in the folder. The folder stays as it is.')
    expect(await said({ left_out: true })).toBe(
      'It holds files the history leaves out, and those cannot be brought back. It holds no saves or changes that are not in the folder. The folder stays as it is.'
    )
    expect(await said({ left_out: null })).toBe(
      'Joyfillia could not tell all that it holds, and what it holds cannot be brought back. The folder stays as it is.'
    )
    expect(await said({ unmerged: 1, unsaved: null })).toBe(
      'It holds work that is not in the folder: 1 save. Joyfillia could not tell all that it holds, so there may be more. That work cannot be brought back. The folder stays as it is.'
    )
  })

  it('names a folder with a history of its own in the question, and says when the copy left its branch', async () => {
    answer = { copies: [{ ...prices, own_history: ['app'], left_its_branch: true }] }
    show()
    const found = await row('June prices')
    expect(found.getByText('Not in the folder yet')).toBeTruthy()
    expect(found.getByText('It left the line of saves it began on. Merging brings in what it holds now.')).toBeTruthy()
    fireEvent.click(found.getByText('Throw it away'))
    expect((await screen.findByRole('dialog')).querySelector('p')?.textContent).toBe(
      'It holds work that is not in the folder: the folder app, with a history of its own. That work cannot be brought back. The folder stays as it is.'
    )
  })

  it('says why a merge would refuse a copy that left its branch, and nothing of a merge when that is not known', async () => {
    const why = 'This copy left the line of saves it began on, and 2 of the saves it would bring in were not made in it.'
    answer = { copies: [{ ...prices, left_its_branch: true, not_merged: why }, { ...prices, name: 'other', whose: null, left_its_branch: true, unsaved: null }] }
    show()
    expect((await row('June prices')).getByText(why)).toBeTruthy()
    expect(screen.getByText('It left the line of saves it began on.')).toBeTruthy()
    expect(screen.queryByText(/Merging brings in/)).toBeNull()
  })

  it("throws a Session's copy away through its own door, then closes the Session and reads the list again", async () => {
    show()
    fireEvent.click((await row('Birthday page')).getByText('Throw it away'))
    await screen.findByRole('dialog')
    answer = { copies: [prices] }
    fireEvent.click(screen.getByText('Yes, throw it away'))
    await waitFor(() => expect(screen.queryByText('Birthday page')).toBeNull())
    expect(doors()).toEqual(['/sessions/copies/throw-away'])
    expect(engine.closeSession).toHaveBeenCalledWith('c-1')
    // One message, in Joyfillia's words (brief 402).
    await waitFor(() => expect(notify.mock.calls).toEqual([[{ kind: 'success', message: 'Closed. You find it under Closed in the list.' }]]))
  })

  it('lands in a new Session in the folder when the copy thrown away was of the Session on screen', async () => {
    engine.onScreen.mockImplementation((id: string) => id === 'c-1')
    show()
    fireEvent.click((await row('Birthday page')).getByText('Throw it away'))
    fireEvent.click(await screen.findByText('Yes, throw it away'))

    const line = 'The copy was thrown away. MenyaAI’s folder stays as it is.'
    await waitFor(() => expect(notify.mock.calls).toEqual([[{ kind: 'success', message: line, persistent: true }]]))
    expect(engine.startSession).toHaveBeenCalledWith('frank', 'D:\\Work\\MenyaAI')
  })

  it("leaves the Boss's Session open when a worker's copy goes", async () => {
    show()
    fireEvent.click((await row('June prices')).getByText('Throw it away'))
    fireEvent.click(await screen.findByText('Yes, throw it away'))
    await waitFor(() => expect(doors()).toEqual(['/teams/3/throw-away']))
    expect(engine.closeSession).not.toHaveBeenCalled()
  })

  it('shows the refusal while work runs in it, and keeps the copy and its Session', async () => {
    call.mockImplementation(async (door: string) => {
      if (door !== LIST) {
        throw new Error('422: {"detail":"An Agent is still working in this copy. Stop it first."}')
      }

      return answer
    })
    show()
    fireEvent.click((await row('Birthday page')).getByText('Throw it away'))
    fireEvent.click(await screen.findByText('Yes, throw it away'))
    expect((await screen.findByRole('alert')).textContent).toBe('An Agent is still working in this copy. Stop it first.')
    expect(screen.getByText('Birthday page')).toBeTruthy()
    expect(engine.closeSession).not.toHaveBeenCalled()
  })

  it('says that the copy is gone when only its Session did not close, also when it was the last copy', async () => {
    engine.closeSession.mockRejectedValue(new Error('no'))
    show()
    fireEvent.click((await row('Birthday page')).getByText('Throw it away'))
    await screen.findByRole('dialog')
    answer = { copies: [] }
    fireEvent.click(screen.getByText('Yes, throw it away'))
    expect(await screen.findByText('The copy is thrown away. Its Session could not be closed.')).toBeTruthy()
  })

  it('asks of a copy with no Session without giving it a name it does not have', async () => {
    show()
    fireEvent.click((await row('A copy with no Session')).getByText('Throw it away'))
    fireEvent.click(within(await screen.findByRole('dialog', { name: 'Throw away this copy?' })).getByText('Yes, throw it away'))
    await waitFor(() => expect(doors()).toEqual(['/sessions/copies/throw-away']))
    expect(engine.closeSession).not.toHaveBeenCalled()
  })

  it('asks nothing when the copy is not there any more', async () => {
    show()
    const first = await row('Birthday page')
    answer = { copies: [prices] }
    fireEvent.click(first.getByText('Throw it away'))
    expect(await screen.findByText('This copy is not there any more.')).toBeTruthy()
    expect(screen.queryByRole('dialog')).toBeNull()
  })
})

describe('bringing back', () => {
  it('brings a copy that was put away back, and shows it among the others', async () => {
    show()
    const away = await row('Launch photos')
    answer = { copies: [{ ...birthday, name: 'session-3', whose: photos.whose }] }
    fireEvent.click(away.getByText('Bring it back'))
    expect(await screen.findByText('Open the Session')).toBeTruthy()
    expect(screen.getByText('Launch photos')).toBeTruthy()
    expect(screen.queryByText('Bring it back')).toBeNull()
    expect(doors()).toEqual(['/folders/history/copies/bring-back'])
  })

  it('shows the add-on’s sentence when it cannot', async () => {
    call.mockImplementation(async (door: string) => {
      if (door !== LIST) {
        throw new Error('422: {"detail":"There is already a copy of that name."}')
      }

      return answer
    })
    show()
    fireEvent.click((await row('Launch photos')).getByText('Bring it back'))
    expect((await screen.findByRole('alert')).textContent).toBe('There is already a copy of that name.')
  })
})
