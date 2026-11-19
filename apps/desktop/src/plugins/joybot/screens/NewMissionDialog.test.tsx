import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { JoyAgent } from '../agents'

const hermes = vi.hoisted(() => ({
  startMission: vi.fn(),
  useAgents: vi.fn(),
  goTo: vi.fn(),
  missionPath: (id: number) => `/mission?id=${id}`
}))

const brain = vi.hoisted(() => ({ useWorkspaces: vi.fn() }))

vi.mock('../hermes', () => hermes)
vi.mock('../brain/useBrain', () => brain)
vi.mock('../ui/mascots/Mascot', () => ({ Mascot: ({ name }: { name: string }) => <span data-mascot={name} /> }))

import { NewMissionDialog } from './NewMissionDialog'

const agent = (id: string, name: string, over: Partial<JoyAgent> = {}): JoyAgent => ({
  id,
  name,
  role: '',
  mascot: 'frank',
  workspace: null,
  status: '',
  state: 'idle',
  lastActive: '',
  chatSessionId: null,
  ...over
})

const STAFF = [agent('default', 'Stella', { mascot: 'stella' }), agent('frank', 'Frank'), agent('ganza', 'Ganza', { hiring: { workspaceId: 3 } })]

const WORKSPACES = [
  { id: 3, name: 'Bakery', memberIds: ['frank'], readerIds: [], memoryCount: 0 },
  { id: 4, name: 'Lending', memberIds: [], readerIds: [], memoryCount: 0 }
]

const onClose = vi.fn()
const show = () => render(<NewMissionDialog onClose={onClose} />)
const sentence = () => screen.getByRole('textbox', { name: 'The Mission' }) as HTMLTextAreaElement
const choices = (group: string) => within(screen.getByRole('group', { name: group })).getAllByRole('radio') as HTMLInputElement[]
const choice = (group: string, name: string) => within(screen.getByRole('group', { name: group })).getByRole('radio', { name }) as HTMLInputElement
const startButton = () => screen.getByRole('button', { name: 'Start' }) as HTMLButtonElement
const type = (words: string) => fireEvent.change(sentence(), { target: { value: words } })

const started = (over: Record<string, unknown> = {}) => ({ ok: true, mission: { id: 7, lead: 'default' }, delivered: true, ...over })

beforeEach(() => {
  vi.clearAllMocks()
  hermes.useAgents.mockReturnValue({ agents: STAFF, reach: 'ready' })
  hermes.startMission.mockResolvedValue(started())
  brain.useWorkspaces.mockReturnValue(WORKSPACES)
})

afterEach(cleanup)

describe('NewMissionDialog', () => {
  it('asks for one sentence, a Workspace and a Boss, and says what a Mission costs', () => {
    show()

    expect(sentence().value).toBe('')
    expect(choices('Workspace').map(option => option.value)).toEqual(['3', '4'])
    expect(choice('Workspace', 'Bakery').checked).toBe(true)
    expect(choice('Workspace', 'Lending').checked).toBe(false)
    // The Chief of Staff leads unless the Owner picks another. An Agent whose hiring is not finished cannot.
    expect(choices('Boss').map(option => option.value)).toEqual(['default', 'frank'])
    expect(choice('Boss', 'Stella').checked).toBe(true)
    expect(screen.getByText(/costs more than one message/)).toBeTruthy()
    expect(screen.getByText(/Your Budgets still apply/)).toBeTruthy()
  })

  it('says before Start that a Boss from outside the Workspace becomes a Reader of it', () => {
    show()

    // Stella is neither a Member nor a Reader of Bakery.
    expect(screen.getByText(/Stella becomes a Reader of Bakery/)).toBeTruthy()

    // Frank is a Member of Bakery: nothing changes for it, so nothing is said.
    fireEvent.click(choice('Boss', 'Frank'))
    expect(screen.queryByText(/becomes a Reader/)).toBeNull()
  })

  it('says nothing of it for a Boss that reads the Workspace already', () => {
    brain.useWorkspaces.mockReturnValue([{ id: 3, name: 'Bakery', memberIds: ['frank'], readerIds: ['default'], memoryCount: 0 }])
    show()

    expect(screen.queryByText(/becomes a Reader/)).toBeNull()
  })

  it('cannot be started with nothing typed', () => {
    show()

    expect(startButton().disabled).toBe(true)
    type('   ')
    expect(startButton().disabled).toBe(true)
    fireEvent.submit(sentence().closest('form')!)

    expect(hermes.startMission).not.toHaveBeenCalled()
  })

  it('starts the Mission with what was typed and picked, then closes', async () => {
    show()
    type('Compare two cake-box suppliers and recommend one')
    fireEvent.click(choice('Workspace', 'Lending'))
    fireEvent.click(choice('Boss', 'Frank'))
    fireEvent.click(startButton())

    await waitFor(() => expect(onClose).toHaveBeenCalledTimes(1))
    expect(hermes.startMission).toHaveBeenCalledTimes(1)
    expect(hermes.startMission).toHaveBeenCalledWith({
      sentence: 'Compare two cake-box suppliers and recommend one',
      workspaceId: 4,
      lead: 'frank',
      leadName: 'Frank'
    })
  })

  it('cannot be started twice while the first start is on its way', async () => {
    let finish: (value: unknown) => void = () => {}

    hermes.startMission.mockReturnValue(new Promise(resolve => (finish = resolve)))
    show()
    type('Compare two suppliers')
    fireEvent.click(startButton())
    fireEvent.submit(sentence().closest('form')!)

    expect(screen.getByRole('button', { name: 'Starting…' })).toHaveProperty('disabled', true)
    expect(hermes.startMission).toHaveBeenCalledTimes(1)
    finish(started())
    await waitFor(() => expect(onClose).toHaveBeenCalled())
  })

  it("shows the engine's own sentence when it refuses the Mission, and keeps what was typed", async () => {
    hermes.startMission.mockResolvedValue({
      ok: false,
      refused: 'A Mission needs its Boss and at least one other Agent. Add a Member to Lending on the Brain screen first.'
    })
    show()
    type('Compare two suppliers')
    fireEvent.click(startButton())

    expect((await screen.findByRole('alert')).textContent).toBe(
      'A Mission needs its Boss and at least one other Agent. Add a Member to Lending on the Brain screen first.'
    )
    expect(sentence().value).toBe('Compare two suppliers')
    expect(onClose).not.toHaveBeenCalled()
    expect(startButton().disabled).toBe(false)
  })

  it('says so in its own words when the engine gave no reason', async () => {
    hermes.startMission.mockResolvedValue({ ok: false, refused: null })
    show()
    type('Compare two suppliers')
    fireEvent.click(startButton())

    expect((await screen.findByRole('alert')).textContent).toBe('The Mission could not be started. Try again.')
  })

  it('says when the Mission exists but its brief did not reach the Boss, and offers its page', async () => {
    hermes.startMission.mockResolvedValue(started({ delivered: false }))
    show()
    type('Compare two suppliers')
    fireEvent.click(startButton())

    expect((await screen.findByRole('alert')).textContent).toBe(
      "Mission 7 was created, but the request to plan it may not have reached Stella. Look in Stella's conversation first: if it is not there, it is waiting in the message box for you to send. Or stop the Mission."
    )
    // Not started a second time from here: the Mission exists.
    expect(screen.queryByRole('button', { name: 'Start' })).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Open the Mission' }))

    expect(hermes.goTo).toHaveBeenCalledWith('/mission?id=7')
    expect(onClose).toHaveBeenCalled()
  })

  it('says so when the Boss has no model to answer with, and leads to connecting one', async () => {
    hermes.startMission.mockResolvedValue({ ok: false, refused: null, noModel: true })
    show()
    type('Compare two suppliers')
    fireEvent.click(startButton())

    expect((await screen.findByRole('alert')).textContent).toBe(
      'Stella cannot answer yet: no model is connected. No Mission was started.'
    )
    fireEvent.click(screen.getByRole('button', { name: 'Connect a model' }))

    expect(hermes.goTo).toHaveBeenCalledWith('/settings?tab=providers&pview=keys')
    expect(onClose).toHaveBeenCalled()
  })

  it('with no Workspace says what to do first, and starts nothing', () => {
    brain.useWorkspaces.mockReturnValue([])
    show()

    expect(screen.getByText(/A Mission belongs to a Workspace/)).toBeTruthy()
    expect(screen.queryByRole('button', { name: 'Start' })).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Open the Brain' }))

    expect(hermes.goTo).toHaveBeenCalledWith('/brain')
    expect(onClose).toHaveBeenCalled()
  })

  it('closes on Cancel without starting anything', () => {
    show()
    type('Compare two suppliers')
    fireEvent.click(screen.getByRole('button', { name: 'Cancel' }))

    expect(onClose).toHaveBeenCalled()
    expect(hermes.startMission).not.toHaveBeenCalled()
  })
})
