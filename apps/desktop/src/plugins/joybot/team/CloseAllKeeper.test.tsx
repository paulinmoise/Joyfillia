import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { JoyAgent } from '../agents'
import type * as MissionsApi from '../missions/api'

import type { Merged } from './api'
import { forgetClashes, useClash } from './clash'
import { forgetCloses, type MergeAct, noteClosePressed, watchMerge } from './merging'
import type { TeamAtWork } from './useTeams'

const hermes = vi.hoisted(() => ({ closeSession: vi.fn(), closedConversations: vi.fn() }))
const missions = vi.hoisted(() => ({ page: vi.fn() }))
const landing = vi.hoisted(() => ({ closeAndLand: vi.fn() }))
const world = vi.hoisted(() => ({ onScreen: null as null | string, workspaces: [] as { id: number; folder: null | string }[] }))

vi.mock('../brain/useBrain', () => ({ useWorkspaces: () => world.workspaces }))
vi.mock('../hermes', () => hermes)
vi.mock('../landing', () => landing)
vi.mock('../missions/api', async original => ({ ...(await original<typeof MissionsApi>()), missionsApi: missions }))

import { CloseAllKeeper } from './CloseAllKeeper'

const agent = (id: string, name: string): JoyAgent => ({
  id, name, role: '', mascot: 'frank', workspace: null, status: '', state: 'idle', lastActive: '', chatSessionId: null
})

const STAFF = [agent('default', 'Stella'), agent('frank', 'Frank'), agent('shema', 'Shema')]

const act = (result: MergeAct['result'], over: Partial<MergeAct> = {}): MergeAct => ({ run: 'run-1', going: false, result, refused: null, failed: false, ...over })
const gave = (over: Partial<Merged> = {}): Merged => ({ merged: [1, 2], clash: null, notes: [], saved: true, ready: true, stopped: null, ...over })

const teamWith = (merge: MergeAct | null): TeamAtWork => ({
  missionId: 7,
  workspaceId: 4,
  lead: 'default',
  sentence: 'Launch week',
  team: {
    bossSession: 'launch',
    merge,
    workers: [1, 2].map(position => ({
      position, agent: position === 1 ? 'frank' : 'shema', title: '', copy: `c-${position}`, copyEnded: 'merged', status: 'done', failedReason: null
    }))
  }
})

const keeper = (merge: MergeAct | null) => <CloseAllKeeper onScreen={world.onScreen} staff={STAFF} teams={[teamWith(merge)]} />

beforeEach(() => {
  world.onScreen = 'another'
  world.workspaces = [{ id: 4, folder: 'D:\\Work\\MenyaAI' }]
  landing.closeAndLand.mockResolvedValue(undefined)
  hermes.closeSession.mockResolvedValue(undefined)
  hermes.closedConversations.mockResolvedValue([])
})

afterEach(() => {
  cleanup()
  forgetCloses()
  forgetClashes()
  vi.clearAllMocks()
})

describe('the end of Save, merge and close all', () => {
  it('closes the Boss’s Session once everything is in, once, and then says what was done', async () => {
    hermes.closedConversations.mockResolvedValue([{ id: 'launch' }])
    noteClosePressed('run-1')
    const { rerender } = render(keeper(act(null, { going: true })))
    expect(hermes.closeSession).not.toHaveBeenCalled()

    rerender(keeper(act(gave())))
    rerender(keeper(act(gave())))

    const dialog = await screen.findByRole('dialog', { name: 'Launch week is closed' })
    expect(hermes.closeSession.mock.calls).toEqual([['launch']])
    expect(within(dialog).getByText('The folder was saved')).toBeTruthy()
    expect(within(dialog).getByText('Frank, Shema')).toBeTruthy()
    expect(within(dialog).getByText('Stella’s Session was closed')).toBeTruthy()

    fireEvent.click(within(dialog).getByRole('button', { name: 'OK' }))
    rerender(keeper(act(gave())))
    expect(screen.queryByRole('dialog')).toBeNull()
  })

  it('lands on a new Session with the Boss in the folder when the closed Session is the one on screen', async () => {
    world.onScreen = 'launch'
    hermes.closedConversations.mockResolvedValue([{ id: 'launch' }])
    noteClosePressed('run-1')
    render(keeper(act(gave())))

    await screen.findByRole('dialog', { name: 'Launch week is closed' })
    expect(landing.closeAndLand.mock.calls).toEqual([
      [{ conversationId: 'launch', agentId: 'default', folder: 'D:\\Work\\MenyaAI', line: 'Everything is saved and merged.' }]
    ])
    expect(hermes.closeSession).not.toHaveBeenCalled()
  })

  it.each([['another Session', 'another'], ['a page of JoyBot’s own', null]])('leaves the Owner where they are when %s is on screen', async (_, onScreen) => {
    world.onScreen = onScreen
    hermes.closedConversations.mockResolvedValue([{ id: 'launch' }])
    noteClosePressed('run-1')
    render(keeper(act(gave())))

    await screen.findByRole('dialog', { name: 'Launch week is closed' })
    expect(hermes.closeSession.mock.calls).toEqual([['launch']])
    expect(landing.closeAndLand).not.toHaveBeenCalled()
  })

  it('never says closed when the landing did not close it, and closes it all the same with no folder to land in', async () => {
    world.onScreen = 'launch'
    noteClosePressed('run-1')
    const { rerender } = render(keeper(act(gave())))
    const dialog = await screen.findByRole('dialog', { name: 'Launch week is not closed yet' })
    expect(landing.closeAndLand).toHaveBeenCalledTimes(1)

    world.workspaces = []
    hermes.closedConversations.mockResolvedValue([{ id: 'launch' }])
    rerender(keeper(act(gave())))
    fireEvent.click(within(dialog).getByRole('button', { name: 'Close the Session' }))

    await screen.findByRole('dialog', { name: 'Launch week is closed' })
    expect(hermes.closeSession.mock.calls).toEqual([['launch']])
    expect(landing.closeAndLand).toHaveBeenCalledTimes(1)
  })

  it.each([
    ['is not in the closed list afterwards', () => undefined],
    ['is refused', () => hermes.closeSession.mockRejectedValue(new Error('no'))],
    ['cannot be looked up', () => hermes.closedConversations.mockRejectedValue(new Error('no'))]
  ])('never says closed when the close %s, and offers to close it', async (_, fails) => {
    fails()
    noteClosePressed('run-1')
    render(keeper(act(gave())))

    const dialog = await screen.findByRole('dialog', { name: 'Launch week is not closed yet' })
    expect(within(dialog).getByText('Everything is saved and merged. Stella’s Session is still open.')).toBeTruthy()

    hermes.closeSession.mockResolvedValue(undefined)
    hermes.closedConversations.mockResolvedValue([{ id: 'launch' }])
    fireEvent.click(within(dialog).getByRole('button', { name: 'Close the Session' }))
    await screen.findByRole('dialog', { name: 'Launch week is closed' })
  })

  it('stops with what was done and why, and closes nothing', async () => {
    noteClosePressed('run-1')
    render(keeper(act(gave({ merged: [1], ready: false, stopped: 'Shema did not finish its work.' }))))

    const dialog = await screen.findByRole('dialog', { name: 'Launch week is not closed yet' })
    expect(within(dialog).getByText('The folder was saved')).toBeTruthy()
    expect(within(dialog).getByText('Frank')).toBeTruthy()
    expect(within(dialog).getByText('Shema did not finish its work.')).toBeTruthy()
    expect(within(dialog).queryByRole('button', { name: 'Close the Session' })).toBeNull()
    expect(hermes.closeSession).not.toHaveBeenCalled()
  })

  it.each([
    ['refused', act(null, { refused: 'Shema is still working. Nothing was done.' }), 'Shema is still working. Nothing was done.'],
    ['failed', act(null, { failed: true }), 'Something went wrong, so this stopped. What was saved and merged stays.']
  ])('says why a pressed run was %s, and closes nothing', async (_, ended, words) => {
    noteClosePressed('run-1')
    render(keeper(ended))

    expect(within(await screen.findByRole('dialog', { name: 'Launch week is not closed yet' })).getByText(words)).toBeTruthy()
    expect(hermes.closeSession).not.toHaveBeenCalled()
  })

  it('shows a clash on today’s card, with its files, and no dialog over it', async () => {
    const clash = { position: 2, agent: 'shema', title: 'Questions', files: [] }
    const file = { path: 'prices.md', folder: { is: 'text' as const, text: 'a' }, copy: { is: 'text' as const, text: 'b' } }
    missions.page.mockResolvedValue({ team: { merge: act(gave({ ready: false, clash: { ...clash, files: [file] } })) } })

    const Card = () => {
      const now = useClash(7)

      return <p>{now && now !== 'kept' ? `clash ${now.agent} ${now.files.map(one => one.path).join()}` : 'none'}</p>
    }

    noteClosePressed('run-1')
    render(<>{keeper(act(gave({ merged: [1], ready: false, clash })))}<Card /></>)

    await screen.findByText('clash shema prices.md')
    expect(screen.queryByRole('dialog')).toBeNull()
    expect(hermes.closeSession).not.toHaveBeenCalled()
  })

  it('never closes a Session by itself for a run not pressed in this window: it says all is in, and asks', async () => {
    render(keeper(act(gave())))

    const dialog = await screen.findByRole('dialog', { name: 'Launch week is not closed yet' })
    expect(hermes.closeSession).not.toHaveBeenCalled()
    expect(within(dialog).getByRole('button', { name: 'Close the Session' })).toBeTruthy()
  })

  it('says why an old run stopped, while its Session is still open', async () => {
    render(keeper(act(gave({ ready: false, stopped: 'Shema did not finish its work.' }))))

    expect(within(await screen.findByRole('dialog')).getByText('Shema did not finish its work.')).toBeTruthy()
  })

  it.each([true, false])('stays quiet for an old run whose Session is closed already (ready: %s)', async ready => {
    hermes.closedConversations.mockResolvedValue([{ id: 'launch' }])
    render(keeper(act(gave({ ready, stopped: ready ? null : 'x' }))))

    await waitFor(() => expect(hermes.closedConversations).toHaveBeenCalled())
    await Promise.resolve()
    expect(screen.queryByRole('dialog')).toBeNull()
  })

  it('leaves the end of a plain Merge what is done to the foot, and takes its own from it', () => {
    const plain = act({ merged: [1], clash: null, notes: [] })
    render(keeper(plain))

    expect(screen.queryByRole('dialog')).toBeNull()
    expect(watchMerge({ run: 'run-1', asks: 0 }, plain, new Set()).ended).toBe(plain)
    expect(watchMerge({ run: 'run-1', asks: 0 }, act(gave()), new Set())).toEqual({ watch: null, ended: null })
    expect(hermes.closeSession).not.toHaveBeenCalled()
  })
})
