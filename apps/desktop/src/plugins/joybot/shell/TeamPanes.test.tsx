import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { JoyAgent } from '../agents'
import type * as MissionsApi from '../missions/api'
import type * as TeamApi from '../team/api'
import { forgetClashes } from '../team/clash'
import type { TeamAtWork } from '../team/useTeams'

const api = vi.hoisted(() => ({ merge: vi.fn(), page: vi.fn(), refreshTeams: vi.fn(), throwAway: vi.fn() }))

vi.mock('../team/api', async original => ({ ...(await original<typeof TeamApi>()), teamApi: { merge: api.merge, throwAway: api.throwAway } }))
vi.mock('../missions/api', async original => ({ ...(await original<typeof MissionsApi>()), missionsApi: { page: api.page } }))
vi.mock('../team/useTeams', async original => ({ ...(await original<object>()), refreshTeams: api.refreshTeams }))

import { TeamFoot, TeamPanes } from './TeamPanes'

const agent = (id: string, name: string): JoyAgent => ({
  id,
  name,
  role: '',
  mascot: 'frank',
  workspace: null,
  status: '',
  state: 'idle',
  lastActive: '',
  chatSessionId: null
})

const STAFF = [agent('default', 'Stella'), agent('frank', 'Frank'), agent('shema', 'Shema'), agent('teta', 'Teta')]

const worker = (position: number, agentId: string, title: string, over: Partial<TeamAtWork['team']['workers'][number]> = {}) => ({
  position,
  agent: agentId,
  title,
  copy: `mission-7-${position}`,
  copyEnded: null,
  status: 'running' as const,
  failedReason: null,
  ...over
})

const TEAM: TeamAtWork = {
  missionId: 7,
  workspaceId: 4,
  lead: 'default',
  sentence: 'Launch week',
  team: {
    bossSession: 'launch',
    workers: [
      worker(1, 'frank', 'Pricing page', { copyEnded: 'merged', status: 'done' }),
      worker(2, 'shema', 'Questions page'),
      worker(3, 'teta', 'Words for the page', { status: 'failed', failedReason: 'crashed' })
    ]
  }
}

const task = (position: number, summary: string) => ({ position, title: '', agent: '', kind: 'task', what: '', finishLine: '', after: [], now: { summary } })

const panes = () => render(<TeamPanes boss={<p>the Boss’s commands</p>} bossDot="bg-agent-stella" bossName="Stella" staff={STAFF} team={TEAM} />)
const foot = (team: TeamAtWork = TEAM) => render(<TeamFoot staff={STAFF} team={team} />)

beforeEach(() => {
  api.page.mockResolvedValue({ tasks: [task(1, '3 cakes, 3 prices, 1 table.'), task(2, ''), task(3, '')] })
})

afterEach(() => {
  cleanup()
  forgetClashes()
  vi.clearAllMocks()
})

describe('the team’s Terminal panes', () => {
  it('shows the Boss in the main folder and one pane per worker in its own copy, with how far it is', async () => {
    panes()

    const boss = screen.getByRole('region', { name: 'Stella · Boss' })
    expect(within(boss).getByText('main folder')).toBeTruthy()
    expect(within(boss).getByText('the Boss’s commands')).toBeTruthy()

    expect(within(screen.getByRole('region', { name: 'Frank · Pricing page' })).getByText('Merged')).toBeTruthy()
    expect(within(screen.getByRole('region', { name: 'Shema · Questions page' })).getByText('its own copy')).toBeTruthy()
    expect(within(screen.getByRole('region', { name: 'Teta · Words for the page' })).getByText('Needs you')).toBeTruthy()
  })

  it('shows what each worker said when it finished', async () => {
    panes()

    const frank = screen.getByRole('region', { name: 'Frank · Pricing page' })
    await waitFor(() => expect(within(frank).getByText('3 cakes, 3 prices, 1 table.')).toBeTruthy())
    expect(api.page).toHaveBeenCalledWith(7)
    expect(within(screen.getByRole('region', { name: 'Shema · Questions page' })).getByText('It has not said anything yet.')).toBeTruthy()
  })
})

describe('the foot of the team', () => {
  it('counts the workers, the merged and those that need the Owner', () => {
    foot()

    expect(screen.getByText('3 workers in this team.')).toBeTruthy()
    expect(screen.getByText('1 merged · 1 needs you')).toBeTruthy()
  })

  it('merges what is done and says how many were merged', async () => {
    api.merge.mockResolvedValue({ merged: [1], clash: null, notes: [] })
    foot()

    fireEvent.click(screen.getByRole('button', { name: 'Merge what is done' }))

    await waitFor(() => expect(screen.getByText('1 worker’s work was merged.')).toBeTruthy())
    expect(api.merge).toHaveBeenCalledWith(7)
    expect(api.refreshTeams).toHaveBeenCalled()
  })

  it('says so when no worker has finished', async () => {
    api.merge.mockResolvedValue({ merged: [], clash: null, notes: [] })
    foot()

    fireEvent.click(screen.getByRole('button', { name: 'Merge what is done' }))

    await waitFor(() => expect(screen.getByText('No worker has finished yet.')).toBeTruthy())
  })

  it('marks a worker whose copy clashed as needing the Owner', async () => {
    const files = [{ path: 'prices.md', folder: { is: 'text', text: 'Sponge 11' }, copy: { is: 'text', text: 'Sponge 15' } }]
    api.merge.mockResolvedValue({ merged: [], clash: { position: 2, agent: 'shema', title: 'Questions page', files }, notes: [] })
    render(
      <>
        <TeamPanes boss={null} bossDot="bg-agent-stella" bossName="Stella" staff={STAFF} team={TEAM} />
        <TeamFoot staff={STAFF} team={TEAM} />
      </>
    )

    fireEvent.click(screen.getByRole('button', { name: 'Merge what is done' }))

    await waitFor(() => expect(within(screen.getByRole('region', { name: 'Shema · Questions page' })).getByText('Needs you')).toBeTruthy())
    expect(screen.getByText('1 merged · 2 needs you')).toBeTruthy()
  })

  it('says why a merge was refused', async () => {
    api.merge.mockRejectedValue(new Error('422: {"detail":"This folder has unsaved changes. Save or undo them first, then merge."}'))
    foot()

    fireEvent.click(screen.getByRole('button', { name: 'Merge what is done' }))

    expect((await screen.findByRole('alert')).textContent).toBe('This folder has unsaved changes. Save or undo them first, then merge.')
  })
})

describe('throwing a worker’s work away', () => {
  it('is offered only for a worker that stopped or did not finish', () => {
    panes()

    expect(within(screen.getByRole('region', { name: 'Teta · Words for the page' })).getByRole('button', { name: 'Throw this away' })).toBeTruthy()
    expect(within(screen.getByRole('region', { name: 'Shema · Questions page' })).queryByRole('button', { name: 'Throw this away' })).toBeNull()
    expect(within(screen.getByRole('region', { name: 'Frank · Pricing page' })).queryByRole('button', { name: 'Throw this away' })).toBeNull()
  })

  it('asks first, and keeps the work when the Owner says keep it', () => {
    panes()
    const teta = screen.getByRole('region', { name: 'Teta · Words for the page' })

    fireEvent.click(within(teta).getByRole('button', { name: 'Throw this away' }))
    expect(within(teta).getByText('Throw away Teta’s work? It cannot be brought back.')).toBeTruthy()
    fireEvent.click(within(teta).getByRole('button', { name: 'Keep it' }))

    expect(api.throwAway).not.toHaveBeenCalled()
    expect(within(teta).getByRole('button', { name: 'Throw this away' })).toBeTruthy()
  })

  it('throws it away on the Owner’s yes', async () => {
    api.throwAway.mockResolvedValue({ thrown_away: 3 })
    panes()
    const teta = screen.getByRole('region', { name: 'Teta · Words for the page' })

    fireEvent.click(within(teta).getByRole('button', { name: 'Throw this away' }))
    fireEvent.click(within(teta).getByRole('button', { name: 'Yes, throw it away' }))

    await waitFor(() => expect(api.refreshTeams).toHaveBeenCalled())
    expect(api.throwAway).toHaveBeenCalledWith(7, 3)
  })

  it('says why when it was refused', async () => {
    api.throwAway.mockRejectedValue(new Error('422: {"detail":"Teta is still on this job. Stop the team first, then throw its work away."}'))
    panes()
    const teta = screen.getByRole('region', { name: 'Teta · Words for the page' })

    fireEvent.click(within(teta).getByRole('button', { name: 'Throw this away' }))
    fireEvent.click(within(teta).getByRole('button', { name: 'Yes, throw it away' }))

    expect((await within(teta).findByRole('alert')).textContent).toBe('Teta is still on this job. Stop the team first, then throw its work away.')
  })
})

describe('a merged worker whose copy was kept', () => {
  const kept: TeamAtWork = {
    ...TEAM,
    team: { ...TEAM.team, workers: [worker(1, 'frank', 'Pricing page', { copyEnded: 'merged', keptFiles: ['.env', 'notes/draft.txt'], status: 'done' })] }
  }

  it('names the files its copy was kept for, and offers to throw it away', () => {
    render(<TeamPanes boss={<p>the Boss’s commands</p>} bossDot="bg-agent-stella" bossName="Stella" staff={STAFF} team={kept} />)
    const frank = screen.getByRole('region', { name: 'Frank · Pricing page' })

    expect(within(frank).getByText('Its copy was kept for files its history leaves out: .env, notes/draft.txt')).toBeTruthy()
    expect(within(frank).getByRole('button', { name: 'Throw this away' })).toBeTruthy()
  })

  it('throws the kept copy away on the Owner’s yes', async () => {
    api.throwAway.mockResolvedValue({ thrown_away: 1 })
    render(<TeamPanes boss={<p>the Boss’s commands</p>} bossDot="bg-agent-stella" bossName="Stella" staff={STAFF} team={kept} />)
    const frank = screen.getByRole('region', { name: 'Frank · Pricing page' })

    fireEvent.click(within(frank).getByRole('button', { name: 'Throw this away' }))
    fireEvent.click(within(frank).getByRole('button', { name: 'Yes, throw it away' }))

    await waitFor(() => expect(api.refreshTeams).toHaveBeenCalled())
    expect(api.throwAway).toHaveBeenCalledWith(7, 1)
  })
})
