import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { GwizaAgent } from '../agents'

const hermes = vi.hoisted(() => ({
  useAgents: vi.fn(),
  openAgentChat: vi.fn(),
  openHireAgent: vi.fn(),
  sendToChiefOfStaff: vi.fn()
}))

vi.mock('../hermes', () => hermes)

import { MissionControl } from './MissionControl'

const agent = (over: Partial<GwizaAgent> & { id: string }): GwizaAgent => ({
  name: over.id,
  role: '',
  mascot: 'keza',
  workspace: null,
  status: '',
  state: 'idle',
  lastActive: '',
  chatSessionId: null,
  ...over
})

const STAFF: GwizaAgent[] = [
  agent({ id: 'default', name: 'Gwiza', mascot: 'gwiza' }),
  agent({ id: 'keza', name: 'Keza', state: 'working', status: 'Reading seller pages' }),
  agent({ id: 'teta', name: 'Teta', state: 'needs-owner', status: 'May I send the report?' })
]

const field = () => screen.getByRole('textbox')

beforeEach(() => {
  hermes.useAgents.mockReturnValue({ agents: STAFF, reach: 'ready' })
  hermes.openAgentChat.mockResolvedValue(undefined)
  hermes.sendToChiefOfStaff.mockResolvedValue(undefined)
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('MissionControl', () => {
  it('greets the Owner and sums up the day', () => {
    render(<MissionControl />)

    expect(screen.getByRole('heading', { level: 1 }).textContent).toMatch(/^Good (morning|afternoon|evening)\.$/)
    expect(screen.getByText('One thing needs you. Everything else is moving.')).toBeTruthy()
  })

  it('lists each Agent waiting for the Owner with a way to answer it', () => {
    render(<MissionControl />)

    expect(screen.getByText('Teta is waiting for you')).toBeTruthy()
    expect(screen.getByText('May I send the report?')).toBeTruthy()

    fireEvent.click(screen.getByRole('button', { name: 'Open conversation' }))
    expect(hermes.openAgentChat).toHaveBeenCalledWith('teta')
  })

  it('says so on the card when a waiting conversation will not open', async () => {
    hermes.openAgentChat.mockRejectedValue(new Error('engine said no'))
    render(<MissionControl />)

    fireEvent.click(screen.getByRole('button', { name: 'Open conversation' }))

    await waitFor(() => expect(screen.getByText("Couldn't open this conversation")).toBeTruthy())
  })

  it('paints its own paper, so it stays readable whatever skin the rest of the app is in', () => {
    const { container } = render(<MissionControl />)

    expect((container.firstElementChild as HTMLElement).className).toContain('bg-canvas')
  })

  it('says so when nothing is waiting', () => {
    hermes.useAgents.mockReturnValue({ agents: [STAFF[0], STAFF[1]], reach: 'ready' })
    render(<MissionControl />)

    expect(screen.getByText('Nothing is waiting for you.')).toBeTruthy()
    expect(screen.queryByRole('button', { name: 'Open conversation' })).toBeNull()
  })

  it('is honest that Missions are not here yet and shows no numbers for them', () => {
    render(<MissionControl />)

    const card = screen.getByRole('heading', { name: 'Missions' }).closest('section')

    expect(card?.textContent).toContain('Missions arrive in a later version.')
    expect(card?.textContent).not.toMatch(/\d/)
  })

  it('shows what each working Agent is doing, with no picture of a screen', () => {
    const { container } = render(<MissionControl />)
    const card = screen.getByRole('heading', { name: 'Live' }).closest('section')

    expect(card?.textContent).toContain('Keza')
    expect(card?.textContent).toContain('Reading seller pages')
    expect(container.querySelector('[data-live-display]')).toBeNull()
  })

  it('says so when no Agent is working', () => {
    hermes.useAgents.mockReturnValue({ agents: [STAFF[0]], reach: 'ready' })
    render(<MissionControl />)

    expect(screen.getByText('Nothing is happening right now.')).toBeTruthy()
  })

  it('shows no spending figure, since Budgets are not built yet', () => {
    const { container } = render(<MissionControl />)

    expect(container.textContent ?? '').not.toMatch(/\$\d/)
  })

  it('sends what the Owner types to the Chief of Staff', async () => {
    render(<MissionControl />)

    fireEvent.change(field(), { target: { value: 'Find three cake sellers' } })
    fireEvent.submit(field().closest('form')!)

    expect(hermes.sendToChiefOfStaff).toHaveBeenCalledWith('Find three cake sellers')
    await waitFor(() => expect((field() as HTMLInputElement).value).toBe(''))
  })

  it('does not send an empty message', () => {
    render(<MissionControl />)

    fireEvent.change(field(), { target: { value: '   ' } })
    fireEvent.submit(field().closest('form')!)

    expect(hermes.sendToChiefOfStaff).not.toHaveBeenCalled()
    expect((screen.getByRole('button', { name: 'Send' }) as HTMLButtonElement).disabled).toBe(true)
  })

  it('keeps the text and says so when the message does not send', async () => {
    hermes.sendToChiefOfStaff.mockRejectedValue(new Error('engine said no'))
    render(<MissionControl />)

    fireEvent.change(field(), { target: { value: 'Find three cake sellers' } })
    fireEvent.submit(field().closest('form')!)

    await waitFor(() => expect(screen.getByText("That didn't send. Try again.")).toBeTruthy())
    expect((field() as HTMLInputElement).value).toBe('Find three cake sellers')
  })

  it('points a Company with no Agents at hiring the first one', () => {
    hermes.useAgents.mockReturnValue({ agents: [], reach: 'ready' })
    render(<MissionControl />)

    expect(screen.getByText('Hire your first Agent to get started.')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Hire your first Agent' }))
    expect(hermes.openHireAgent).toHaveBeenCalledTimes(1)
  })

  it.each([
    ['connecting', 'Starting your Agents…'],
    ['lost', "Can't reach your Agents. Trying again…"]
  ] as const)('replaces the cards with a plain notice while the engine is %s', (reach, notice) => {
    hermes.useAgents.mockReturnValue({ agents: STAFF, reach })
    render(<MissionControl />)

    expect(screen.getByText(notice)).toBeTruthy()
    expect(screen.queryByRole('heading', { name: 'Missions' })).toBeNull()
    expect(screen.queryByText('Teta is waiting for you')).toBeNull()
  })
})
