import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { JoyAgent } from '../agents'
import type * as MissionsApi from '../missions/api'
import type * as TeamApi from '../team/api'
import { forgetClashes, useClash } from '../team/clash'
import { forgetShownMerges } from '../team/merging'
import type { TeamAtWork } from '../team/useTeams'

const api = vi.hoisted(() => ({ commands: vi.fn(), merge: vi.fn(), page: vi.fn(), refreshTeams: vi.fn(), throwAway: vi.fn() }))

vi.mock('../team/api', async original => ({ ...(await original<typeof TeamApi>()), teamApi: { commands: api.commands, merge: api.merge, throwAway: api.throwAway } }))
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

type Act = NonNullable<TeamAtWork['team']['merge']>

/** The team as the next ask of the list shows it: a new object, with its last Merge what is done. */
const asked = (merge: Act | null, team: TeamAtWork = TEAM): TeamAtWork => ({ ...team, team: { ...team.team, merge } })

const going = (run = 'run-1'): Act => ({ run, going: true, result: null, refused: null, failed: false })

const gave = (result: Act['result'], run = 'run-1'): Act => ({ run, going: false, result, refused: null, failed: false })

/** Press Merge what is done; the start answers at once with its run. */
const press = async () => {
  api.merge.mockResolvedValue('run-1')
  fireEvent.click(screen.getByRole('button', { name: 'Merge what is done' }))
  await waitFor(() => expect(api.merge).toHaveBeenCalledWith(7))
}

beforeEach(() => {
  api.commands.mockResolvedValue({ onPlan: false, commands: [] })
  api.page.mockResolvedValue({ tasks: [task(1, '3 cakes, 3 prices, 1 table.'), task(2, ''), task(3, '')] })
})

afterEach(() => {
  cleanup()
  forgetClashes()
  forgetShownMerges()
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

  it('shows in each worker’s pane its own commands, under what it said, and asks again when the team’s poll answers', async () => {
    api.commands.mockImplementation((_: number, position: number) =>
      Promise.resolve({ onPlan: false, commands: [{ id: 'a', command: `echo ${position}`, output: '', running: false, failed: false, refused: false }] })
    )
    const { rerender } = panes()

    for (const [name, position] of [['Frank · Pricing page', 1], ['Shema · Questions page', 2], ['Teta · Words for the page', 3]] as const) {
      await waitFor(() => expect(within(screen.getByRole('region', { name })).getByRole('log').textContent).toBe(`$ echo ${position}`))
    }

    expect(within(screen.getByRole('region', { name: 'Shema · Questions page' })).getByText('What it said')).toBeTruthy()
    expect(api.commands.mock.calls).toEqual([[7, 1], [7, 2], [7, 3]])

    rerender(<TeamPanes boss={<p>the Boss’s commands</p>} bossDot="bg-agent-stella" bossName="Stella" staff={STAFF} team={{ ...TEAM }} />)
    await waitFor(() => expect(api.commands).toHaveBeenCalledTimes(6))
  })

  it('keeps what a worker said when its commands cannot be read', async () => {
    api.commands.mockResolvedValue(null)
    panes()

    const frank = screen.getByRole('region', { name: 'Frank · Pricing page' })
    await waitFor(() => expect(within(frank).getByText('Its commands cannot be read now.')).toBeTruthy())
    expect(within(frank).getByText('3 cakes, 3 prices, 1 table.')).toBeTruthy()
  })

  it('starts a pane anew for another team, never with the commands of the one before', async () => {
    api.commands.mockResolvedValueOnce({ onPlan: false, commands: [{ id: 'a', command: 'echo first team', output: '', running: false, failed: false, refused: false }] })
    const { rerender } = panes()
    await waitFor(() => expect(screen.getByText('echo first team')).toBeTruthy())

    api.commands.mockReturnValue(new Promise(() => undefined))
    rerender(<TeamPanes boss={<p>the Boss’s commands</p>} bossDot="bg-agent-stella" bossName="Stella" staff={STAFF} team={{ ...TEAM, missionId: 8 }} />)
    expect(screen.queryByText('echo first team')).toBeNull()
  })
})

describe('the foot of the team', () => {
  it('counts the workers, the merged and those that need the Owner', () => {
    foot()

    expect(screen.getByText('3 workers in this team.')).toBeTruthy()
    expect(screen.getByText('1 merged · 1 needs you')).toBeTruthy()
  })

  it('merges what is done and says how many were merged', async () => {
    const { rerender } = foot()

    await press()
    expect(api.refreshTeams).toHaveBeenCalled()
    rerender(<TeamFoot staff={STAFF} team={asked(gave({ merged: [1], clash: null, notes: [] }))} />)

    await waitFor(() => expect(screen.getByText('1 worker’s work was merged.')).toBeTruthy())
  })

  it('says so when no worker has finished', async () => {
    const { rerender } = foot()

    await press()
    rerender(<TeamFoot staff={STAFF} team={asked(gave({ merged: [], clash: null, notes: [] }))} />)

    await waitFor(() => expect(screen.getByText('No worker has finished yet.')).toBeTruthy())
  })

  it('marks a worker whose copy clashed as needing the Owner', async () => {
    const files = [{ path: 'prices.md', folder: { is: 'text' as const, text: 'Sponge 11' }, copy: { is: 'text' as const, text: 'Sponge 15' } }]

    const both = (team: TeamAtWork) => (
      <>
        <TeamPanes boss={null} bossDot="bg-agent-stella" bossName="Stella" staff={STAFF} team={team} />
        <TeamFoot staff={STAFF} team={team} />
      </>
    )

    const { rerender } = render(both(TEAM))

    await press()
    rerender(both(asked(gave({ merged: [], clash: { position: 2, agent: 'shema', title: 'Questions page', files }, notes: [] }))))

    await waitFor(() => expect(within(screen.getByRole('region', { name: 'Shema · Questions page' })).getByText('Needs you')).toBeTruthy())
    expect(screen.getByText('1 merged · 2 needs you')).toBeTruthy()
  })

  it('shows a merge that outlasts the call’s wait as running, then merged, and never as failed (brief 330)', async () => {
    const { rerender } = foot()

    await press()
    expect(screen.getByRole('button', { name: 'Merging…' })).toHaveProperty('disabled', true)

    for (let ask = 0; ask < 8; ask += 1) {
      rerender(<TeamFoot staff={STAFF} team={asked(going())} />) // forty seconds of asks, every five
      expect(screen.getByRole('button', { name: 'Merging…' })).toBeTruthy()
    }

    rerender(<TeamFoot staff={STAFF} team={asked(gave({ merged: [1, 2], clash: null, notes: [] }))} />)

    await waitFor(() => expect(screen.getByText('2 workers’ work was merged.')).toBeTruthy())
    expect(screen.getByRole('button', { name: 'Merge what is done' })).toHaveProperty('disabled', false)
    expect(screen.queryByText('The merge did not work. Try again.')).toBeNull()
  })

  it('follows a merge whose start answer was lost, as the team’s state shows it, and never calls it failed', async () => {
    api.merge.mockRejectedValue(new Error('Timed out connecting to Joyfillia backend after 30000ms'))
    const { rerender } = foot()
    fireEvent.click(screen.getByRole('button', { name: 'Merge what is done' }))
    await screen.findByRole('alert')

    rerender(<TeamFoot staff={STAFF} team={asked(going('run-9'))} />)

    expect(screen.getByRole('button', { name: 'Merging…' })).toBeTruthy()
    expect(screen.queryByText('The merge did not work. Try again.')).toBeNull()
    rerender(<TeamFoot staff={STAFF} team={asked(gave({ merged: [1], clash: null, notes: [] }, 'run-9'))} />)
    await waitFor(() => expect(screen.getByText('1 worker’s work was merged.')).toBeTruthy())
  })

  it('shows a merge that is going when the foot opens, as running', () => {
    foot(asked(going()))

    expect(screen.getByRole('button', { name: 'Merging…' })).toHaveProperty('disabled', true)
  })

  it('does not show the end of an earlier merge as news', () => {
    foot(asked(gave({ merged: [1], clash: null, notes: [] }, 'run-0')))

    expect(screen.queryByText('1 worker’s work was merged.')).toBeNull()
    expect(screen.getByRole('button', { name: 'Merge what is done' })).toBeTruthy()
  })

  it('shows a clash that ended while nobody watched, once, with its files read from the page', async () => {
    const files = [{ path: 'prices.md', folder: { is: 'text' as const, text: 'Sponge 11' }, copy: { is: 'text' as const, text: 'Sponge 15' } }]
    const listed = gave({ merged: [1], clash: { position: 2, agent: 'shema', title: 'Questions page', files: [] }, notes: [] }, 'run-5')
    const paged = gave({ merged: [1], clash: { position: 2, agent: 'shema', title: 'Questions page', files }, notes: [] }, 'run-5')
    api.page.mockResolvedValue({ tasks: [], team: { ...TEAM.team, merge: paged } })

    const ClashFiles = () => {
      const clash = useClash(7)

      return <p>{clash && clash !== 'kept' ? `clash files: ${clash.files.map(file => file.path).join(',')}` : 'no clash'}</p>
    }

    const both = (team: TeamAtWork) => (
      <>
        <TeamPanes boss={null} bossDot="bg-agent-stella" bossName="Stella" staff={STAFF} team={team} />
        <TeamFoot staff={STAFF} team={team} />
        <ClashFiles />
      </>
    )

    render(both(asked(listed)))

    await waitFor(() => expect(screen.getByText('clash files: prices.md')).toBeTruthy())
    expect(within(screen.getByRole('region', { name: 'Shema · Questions page' })).getByText('Needs you')).toBeTruthy()
    expect(screen.getByText('1 worker’s work was merged.')).toBeTruthy()
  })

  it('shows a refusal that ended while nobody watched, once', async () => {
    const refused = { ...gave(null, 'run-6'), refused: 'This folder has unsaved changes. Save or undo them first, then merge.' }

    foot(asked(refused))

    expect((await screen.findByRole('alert')).textContent).toBe('This folder has unsaved changes. Save or undo them first, then merge.')
    cleanup()
    foot(asked(refused))
    expect(screen.queryByRole('alert')).toBeNull()
  })

  it('shows a failure that ended while nobody watched', async () => {
    foot(asked({ ...gave(null, 'run-7'), failed: true }))

    expect((await screen.findByRole('alert')).textContent).toBe('The merge did not work. Try again.')
  })

  it('does not show an end it already showed, when the foot opens again', async () => {
    const { rerender } = foot()

    await press()
    rerender(<TeamFoot staff={STAFF} team={asked({ ...gave(null), failed: true })} />)
    await screen.findByRole('alert')
    cleanup()

    foot(asked({ ...gave(null), failed: true }))

    expect(screen.queryByRole('alert')).toBeNull()
  })

  it('says why a merge was refused once it went', async () => {
    const { rerender } = foot()

    await press()
    rerender(<TeamFoot staff={STAFF} team={asked({ ...gave(null), refused: 'This folder has unsaved changes. Save or undo them first, then merge.' })} />)

    expect((await screen.findByRole('alert')).textContent).toBe('This folder has unsaved changes. Save or undo them first, then merge.')
  })

  it('says the merge did not work only when it failed', async () => {
    const { rerender } = foot()

    await press()
    rerender(<TeamFoot staff={STAFF} team={asked({ ...gave(null), failed: true })} />)

    expect((await screen.findByRole('alert')).textContent).toBe('The merge did not work. Try again.')
  })

  it('stops showing a merge the engine no longer knows, after two asks without it', async () => {
    const { rerender } = foot()

    await press()
    rerender(<TeamFoot staff={STAFF} team={asked(null)} />)
    expect(screen.getByRole('button', { name: 'Merging…' })).toBeTruthy()
    rerender(<TeamFoot staff={STAFF} team={asked(null)} />)

    expect(screen.getByRole('button', { name: 'Merge what is done' })).toHaveProperty('disabled', false)
    expect(screen.queryByRole('alert')).toBeNull()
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

  it('says why in the words of the history, when it gives them', () => {
    const why = '1 of its saves is not in the folder'
    const behind = { ...kept, team: { ...kept.team, workers: [{ ...kept.team.workers[0], keptFiles: [], keptWhy: why }] } }
    render(<TeamPanes boss={<p>the Boss’s commands</p>} bossDot="bg-agent-stella" bossName="Stella" staff={STAFF} team={behind} />)
    expect(screen.getByText('Its copy is still there, because 1 of its saves is not in the folder.')).toBeTruthy()
  })

  it('says its files may be in use, and names none, when the look finds nothing in it', () => {
    const inUse = { ...kept, team: { ...kept.team, workers: [{ ...kept.team.workers[0], keptFiles: [] }] } }
    render(<TeamPanes boss={<p>the Boss’s commands</p>} bossDot="bg-agent-stella" bossName="Stella" staff={STAFF} team={inUse} />)
    const frank = screen.getByRole('region', { name: 'Frank · Pricing page' })

    expect(within(frank).queryByText(/files its history leaves out/)).toBeNull()
    expect(within(frank).getByText('Its copy is still there, perhaps because something on this computer is using its files. Close what uses them.')).toBeTruthy()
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
