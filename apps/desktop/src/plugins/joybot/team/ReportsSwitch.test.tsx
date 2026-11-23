import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

const calls = vi.hoisted(() => ({ teamApi: { reports: vi.fn(), setReports: vi.fn() } }))

vi.mock('./api', async original => ({ ...(await original<object>()), teamApi: calls.teamApi }))

import type { TeamReports } from './api'
import { teamWatcher } from './reports'
import { ReportsSwitch } from './ReportsSwitch'

const TEAM: TeamReports = {
  missionId: 4,
  boss: 'default',
  bossSession: 'boss-1',
  actsByItself: true,
  budgetReached: false,
  cap: { used: 0, most: 6, freeAt: null },
  reports: [],
  workers: [
    { position: 1, reports: true },
    { position: 2, reports: false }
  ]
}

afterEach(cleanup)

const show = (position: number) =>
  render(<ReportsSwitch boss="Stella" bossSession="boss-1" missionId={4} name="Frank" position={position} />)

describe('a worker’s switch in its pane', () => {
  it('shows nothing before the watcher has seen the team, then the switch as it is kept', async () => {
    calls.teamApi.reports.mockResolvedValue([TEAM])
    show(2)
    expect(screen.queryByRole('switch')).toBeNull()

    await act(() => teamWatcher().tick())

    expect(screen.getByText('Reports to Stella')).toBeTruthy()
    expect(screen.getByRole('switch', { name: 'Frank reports to Stella' }).getAttribute('aria-checked')).toBe('false')
  })

  it('changes only through the Owner’s door, for that worker', async () => {
    calls.teamApi.reports.mockResolvedValue([TEAM])
    calls.teamApi.setReports.mockResolvedValue(undefined)
    await act(() => teamWatcher().tick())
    show(1)

    fireEvent.click(screen.getByRole('switch', { name: 'Frank reports to Stella' }))

    await waitFor(() => expect(calls.teamApi.setReports).toHaveBeenCalledWith(4, 1, false))
  })
})
