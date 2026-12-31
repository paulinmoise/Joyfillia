import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { JoyAgent } from '../agents'
import type * as History from '../history'
import { TeamFoot } from '../shell/TeamPanes'

import type * as TeamApi from './api'
import type { TeamAtWork } from './useTeams'

const api = vi.hoisted(() => ({ close: vi.fn(), changes: vi.fn(), refreshTeams: vi.fn() }))

vi.mock('./api', async original => ({ ...(await original<typeof TeamApi>()), teamApi: { close: api.close } }))
vi.mock('../history', async original => ({ ...(await original<typeof History>()), historyApi: { changes: api.changes } }))
vi.mock('./useTeams', async original => ({ ...(await original<object>()), refreshTeams: api.refreshTeams }))

const agent = (id: string, name: string): JoyAgent => ({
  id, name, role: '', mascot: 'frank', workspace: null, status: '', state: 'idle', lastActive: '', chatSessionId: null
})

const STAFF = [agent('default', 'Stella'), agent('frank', 'Frank'), agent('shema', 'Shema'), agent('teta', 'Teta')]

const worker = (position: number, agentId: string, over: Partial<TeamAtWork['team']['workers'][number]> = {}) => ({
  position, agent: agentId, title: 'A page', copy: `mission-7-${position}`, copyEnded: null, status: 'done' as const, failedReason: null, ...over
})

const TEAM: TeamAtWork = {
  missionId: 7,
  workspaceId: 4,
  lead: 'default',
  sentence: 'Launch week',
  team: { bossSession: 'launch', workers: [worker(1, 'frank', { copyEnded: 'merged' }), worker(2, 'shema'), worker(3, 'teta')] }
}

const NAME = 'Save, merge and close all'
const changed = (count: number) => ({ history: true, changes: Array.from({ length: count }, (_, at) => ({ path: `${at}.md`, kind: 'new' })) })
const refusal = (detail: string) => new Error(`Error invoking remote method: 422: ${JSON.stringify({ detail })}`)

const ask = async () => {
  const shown = render(<TeamFoot staff={STAFF} team={TEAM} />)
  fireEvent.click(screen.getByRole('button', { name: NAME }))
  const dialog = await screen.findByRole('dialog', { name: NAME })

  return { ...shown, dialog, press: () => fireEvent.click(within(dialog).getByRole('button', { name: NAME })) }
}

const line = () => screen.queryByLabelText<HTMLInputElement>('What this save is about')

beforeEach(() => {
  api.changes.mockResolvedValue(changed(2))
  api.close.mockResolvedValue('run-1')
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('Save, merge and close all, in the team’s foot', () => {
  it('asks first: what is saved, whose work is merged and which Session is closed; Cancel does nothing', async () => {
    const { dialog } = await ask()

    await within(dialog).findByText('2 changes since your last save')
    expect(api.changes).toHaveBeenCalledWith(4)
    expect(within(dialog).getByText('Merge 2 workers’ work, one at a time')).toBeTruthy()
    expect(within(dialog).getByText('Shema, Teta')).toBeTruthy()
    expect(within(dialog).getByText('Close Stella’s Session')).toBeTruthy()

    fireEvent.click(within(dialog).getByRole('button', { name: 'Cancel' }))
    expect(screen.queryByRole('dialog')).toBeNull()
    expect(api.close).not.toHaveBeenCalled()
  })

  it('sends the line as the person left it, once, and both buttons then rest', async () => {
    const { press } = await ask()

    await waitFor(() => expect(line()?.value).toBe('Saved before the team’s work was merged'))
    fireEvent.change(line()!, { target: { value: ' June prices ' } })
    press()
    press()

    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    expect(api.close.mock.calls).toEqual([[7, 'June prices']])
    expect(api.refreshTeams).toHaveBeenCalled()
    expect(screen.getByRole<HTMLButtonElement>('button', { name: NAME }).disabled).toBe(true)
    expect(screen.getByRole<HTMLButtonElement>('button', { name: 'Merging…' }).disabled).toBe(true)
  })

  it('cannot be pressed with an empty line while something is not saved', async () => {
    const { dialog, press } = await ask()

    await waitFor(() => expect(line()).toBeTruthy())
    fireEvent.change(line()!, { target: { value: '   ' } })
    press()

    expect(within(dialog).getByRole<HTMLButtonElement>('button', { name: NAME }).disabled).toBe(true)
    expect(api.close).not.toHaveBeenCalled()
  })

  it('shows no line, and sends none, when nothing is unsaved', async () => {
    api.changes.mockResolvedValue(changed(0))
    const { dialog, press } = await ask()

    await within(dialog).findByText('Nothing has changed since your last save.')
    expect(line()).toBeNull()
    press()

    await waitFor(() => expect(api.close).toHaveBeenCalledWith(7, null))
  })

  it('says why it was refused, keeps the typed line, and looks at the folder again', async () => {
    api.close.mockRejectedValue(refusal('Shema is still working. Nothing was done.'))
    const { dialog, press } = await ask()

    await waitFor(() => expect(line()).toBeTruthy())
    fireEvent.change(line()!, { target: { value: 'June prices' } })
    press()

    expect((await within(dialog).findByRole('alert')).textContent).toBe('Shema is still working. Nothing was done.')
    expect(line()!.value).toBe('June prices')
    await waitFor(() => expect(api.changes).toHaveBeenCalledTimes(2))
    await waitFor(() => expect(within(dialog).getByRole<HTMLButtonElement>('button', { name: NAME }).disabled).toBe(false))
  })

  it('shows the line when a change came after it was opened and the add-on refused for it', async () => {
    api.changes.mockResolvedValueOnce(changed(0)).mockResolvedValue(changed(1))
    api.close.mockRejectedValue(refusal('Say in a line what the save is about.'))
    const { dialog, press } = await ask()

    await within(dialog).findByText('Nothing has changed since your last save.')
    press()

    await waitFor(() => expect(line()?.value).toBe('Saved before the team’s work was merged'))
  })

  it('cannot be pressed when the folder cannot be read, and says so', async () => {
    api.changes.mockRejectedValue(new Error('The folder’s history could not be read or changed.'))
    const { dialog } = await ask()

    expect((await within(dialog).findByRole('alert')).textContent).toBe('The folder’s history could not be read or changed.')
    expect(within(dialog).getByRole<HTMLButtonElement>('button', { name: NAME }).disabled).toBe(true)
  })
})
