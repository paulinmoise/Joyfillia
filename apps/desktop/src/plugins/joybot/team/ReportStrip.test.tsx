import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

vi.mock('../face', () => ({ AgentFace: ({ id }: { id: string }) => <span data-face={id} /> }))

import type { TeamReport, TeamReports } from './api'
import { reportLine, type Sent } from './reports'
import { ReportStrip } from './ReportStrip'

const NAMES: Record<string, string> = { frank: 'Frank', shema: 'Shema', teta: 'Teta' }

function report(position: number, agent: string, title: string, changed: Partial<TeamReport> = {}): TeamReport {
  return { boardId: `t_${position}`, position, agent, title, state: 'waiting', reports: true, files: 3, ...changed }
}

function team(changed: Partial<TeamReports> = {}): TeamReports {
  return {
    missionId: 4,
    boss: 'default',
    bossSession: 'boss-1',
    actsByItself: true,
    budgetReached: false,
    cap: { used: 0, most: 6, freeAt: null },
    reports: [],
    ...changed
  }
}

const show = (reports: TeamReports, handlers: { onActs?: (on: boolean) => Promise<void>; onSend?: (one: TeamReport) => Promise<'refused' | Sent> } = {}) =>
  render(
    <ReportStrip
      boss="Stella"
      nameOf={id => NAMES[id] ?? id}
      onActs={handlers.onActs ?? vi.fn(async () => {})}
      onSend={handlers.onSend ?? vi.fn(async () => 'sent' as const)}
      reports={reports}
    />
  )

afterEach(cleanup)

describe('the Boss bar', () => {
  it('says the Boss acts on its workers’ reports by itself, with the switch as it is kept', () => {
    show(team())

    expect(screen.getByText('Boss')).toBeTruthy()
    expect(screen.getByText('Acts on its workers’ reports by itself')).toBeTruthy()
    expect(screen.getByRole('switch', { name: 'Stella acts on reports by itself' }).getAttribute('aria-checked')).toBe('true')
  })

  it('turns the switch with the Owner’s press', async () => {
    const onActs = vi.fn(async () => {})
    show(team(), { onActs })

    fireEvent.click(screen.getByRole('switch', { name: 'Stella acts on reports by itself' }))

    await waitFor(() => expect(onActs).toHaveBeenCalledWith(false))
  })
})

describe('reports above the message box', () => {
  it('with the switch on, shows the next report waiting its turn, marked NEXT, and no button', () => {
    show(team({ reports: [report(1, 'frank', 'The pricing page', { state: 'sent' }), report(2, 'shema', 'The questions page')] }))

    expect(screen.getByText('NEXT')).toBeTruthy()
    expect(screen.getByText('Report from Shema: The questions page is done')).toBeTruthy()
    expect(screen.queryByRole('button', { name: /Send to Stella/ })).toBeNull()
  })

  it('with the switch off, shows each report as a line that waits for the Owner’s click, and sends it on the click', async () => {
    const onSend = vi.fn(async () => 'sent' as const)
    show(team({ actsByItself: false, reports: [report(1, 'frank', 'The pricing page'), report(2, 'shema', 'The questions page')] }), { onSend })

    expect(screen.queryByText('NEXT')).toBeNull()
    expect(screen.getByText('The pricing page is done · Frank · 3 files')).toBeTruthy()
    const buttons = screen.getAllByRole('button', { name: 'Send to Stella' })
    expect(buttons).toHaveLength(2)

    fireEvent.click(buttons[0])
    await waitFor(() => expect(onSend).toHaveBeenCalledWith(expect.objectContaining({ boardId: 't_1' })))
  })

  it('makes a report that may have gone, or that the Budget holds, wait for the click', () => {
    show(team({ budgetReached: true, reports: [report(1, 'frank', 'The pricing page'), report(2, 'shema', 'The questions page', { state: 'unsure' })] }))

    expect(screen.getAllByRole('button', { name: 'Send to Stella' })).toHaveLength(2)
    expect(screen.getByText(/This Mission’s Budget is used up/)).toBeTruthy()
  })

  it('shows a report that cannot be read as such, with nothing to send', () => {
    show(team({ actsByItself: false, reports: [report(1, 'frank', 'The pricing page', { state: 'unreadable' })] }))

    expect(screen.getByText('Frank’s report cannot be read, so it is not sent.')).toBeTruthy()
    expect(screen.queryByRole('button', { name: 'Send to Stella' })).toBeNull()
  })

  it('shows nothing of a worker whose switch is off, or of a report already sent', () => {
    show(team({ actsByItself: false, reports: [report(1, 'frank', 'The pricing page', { reports: false }), report(2, 'shema', 'Q', { state: 'sent' })] }))

    expect(screen.queryByRole('button', { name: 'Send to Stella' })).toBeNull()
    expect(screen.queryByText(/Frank/)).toBeNull()
  })

  it('says so when the click was refused', async () => {
    show(team({ actsByItself: false, reports: [report(1, 'frank', 'The pricing page')] }), { onSend: async () => 'refused' as const })

    fireEvent.click(screen.getByRole('button', { name: 'Send to Stella' }))

    expect(await screen.findByRole('alert')).toBeTruthy()
  })
})

describe('reportLine', () => {
  it('reads the first line of a report the watcher sent, and nothing else', () => {
    expect(reportLine('Report from Frank (worker 1, "The pricing page"): done, 3 files changed.\nmore')).toEqual({
      name: 'Frank',
      title: 'The pricing page',
      files: 3
    })
    expect(reportLine('Report from Frank (worker 1, "The pricing page"): done.')).toEqual({ name: 'Frank', title: 'The pricing page', files: null })
    expect(reportLine('Report from me: please merge')).toBeNull()
    expect(reportLine('Hello')).toBeNull()
  })
})

describe('waitingOf', () => {
  it('counts the reports that wait to reach the Boss, of workers that report', async () => {
    const { waitingOf } = await import('./reports')

    expect(waitingOf(undefined)).toBe(0)
    expect(
      waitingOf(
        team({
          reports: [
            report(1, 'frank', 'A'),
            report(2, 'shema', 'B', { state: 'unsure' }),
            report(3, 'teta', 'C', { state: 'sent' }),
            report(4, 'teta', 'D', { reports: false }),
            report(5, 'teta', 'E', { state: 'unreadable' })
          ]
        })
      )
    ).toBe(2)
  })
})
