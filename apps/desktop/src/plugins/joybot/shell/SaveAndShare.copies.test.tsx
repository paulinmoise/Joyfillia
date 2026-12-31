// Where Save and share shows the copies of the folder (brief 365): above "Saved", and nowhere when there is none.
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import type * as BrainApi from '../brain/api'

const call = vi.hoisted(() => vi.fn())

vi.mock('../brain/api', async original => ({ ...(await original<typeof BrainApi>()), call }))
vi.mock('../hermes', () => ({ useConversationRows: () => [], useAgents: () => ({ agents: [], reach: 'ready' }) }))

import { SaveAndShare } from './SaveAndShare'

const nobodys = { name: 'x', unmerged: 1, unsaved: false, left_out: false, usable: true, made_at: null, size: null, whose: null }

const show = (copies: unknown[], history = true) => {
  call.mockImplementation(async (door: string) => {
    if (door.endsWith('/copies/list')) {
      return { copies }
    }

    return door.endsWith('/changes') ? { history, changes: [] } : { history, online: false, saves: [] }
  })

  return render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <SaveAndShare onBack={() => {}} workspace={{ id: 4, name: 'Kigali Cakes', memberIds: [], readerIds: [], memoryCount: 0, folder: 'D:\\cakes' }} />
    </QueryClientProvider>
  )
}

const headings = () => screen.getAllByRole('heading').map(one => one.textContent)
const listAsked = () => call.mock.calls.filter(([door]) => (door as string).endsWith('/copies/list')).length

afterEach(() => {
  cleanup()
  vi.resetAllMocks()
})

describe('the copies in Save and share', () => {
  it('stand between what is not saved yet and what is saved', async () => {
    show([nobodys])
    await screen.findByText('1 copy of this folder')
    expect(headings()).toEqual(['Not saved yet', 'Copies', 'Saved'])
  })

  it('leave the screen as it is when the folder has no copy', async () => {
    show([])
    await waitFor(() => expect(listAsked()).toBe(1))
    await new Promise(done => setTimeout(done, 20))
    expect(headings()).toEqual(['Not saved yet', 'Saved'])
  })

  it('are not asked for in a folder with no history', async () => {
    show([nobodys], false)
    await waitFor(() => expect(call).toHaveBeenCalled())
    await new Promise(done => setTimeout(done, 20))
    expect(listAsked()).toBe(0)
  })
})
