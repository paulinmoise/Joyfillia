import { describe, expect, it, vi } from 'vitest'

import { createWatcher, type WatchClock } from '../missions/watch'

import type { TeamReport, TeamReports } from './api'
import { createReportReactor, deliverReport, type ReportDeps, type SendDeps, sendReport } from './reports'

function report(position: number, changed: Partial<TeamReport> = {}): TeamReport {
  return { boardId: `t_${position}`, position, agent: `agent${position}`, title: `Job ${position}`, state: 'waiting', reports: true, files: 1, ...changed }
}

function team(changed: Partial<TeamReports> = {}): TeamReports {
  return {
    missionId: 4,
    boss: 'teta',
    bossSession: 'boss-1',
    actsByItself: true,
    budgetReached: false,
    cap: { used: 0, most: 6, freeAt: null },
    reports: [report(1)],
    ...changed
  }
}

/** The add-on as the watcher meets it: it keeps each report's state and the hour's claims, with a clock
 *  the test drives, and refuses as `reports.py` does. */
function addOn(start: TeamReports) {
  let now = 0
  const claims: number[] = []
  const state = new Map(start.reports.map(one => [one.boardId, one.state]))
  const HOUR = 3_600_000

  const used = () => claims.filter(at => at > now - HOUR).length

  return {
    wait: (ms: number) => (now += ms),
    look: async (): Promise<TeamReports[]> => [
      { ...start, cap: { used: used(), most: 6, freeAt: null }, reports: start.reports.map(one => ({ ...one, state: state.get(one.boardId)! })) }
    ],
    claim: vi.fn(async (_mission: number, boardId: string, by: 'boss' | 'owner') => {
      const found = start.reports.find(one => one.boardId === boardId)!

      if (state.get(boardId) !== 'waiting' && !(by === 'owner' && state.get(boardId) === 'unsure')) {
        throw new Error('This report was sent already.')
      }

      if (!found.reports) {
        throw new Error('does not report')
      }

      if (by === 'boss' && (!start.actsByItself || used() >= 6)) {
        throw new Error('waits')
      }

      if (by === 'boss') {
        claims.push(now)
      }

      state.set(boardId, 'sending')

      return `Report from ${found.agent}`
    }),
    sent: vi.fn(async (_mission: number, boardId: string) => void state.set(boardId, 'sent')),
    back: vi.fn(async (_mission: number, boardId: string) => void state.set(boardId, 'waiting')),
    state
  }
}

function deps(server: ReturnType<typeof addOn>, changed: Partial<ReportDeps> = {}): ReportDeps {
  return {
    shown: () => true,
    claim: server.claim,
    sent: server.sent,
    back: server.back,
    send: vi.fn(async () => 'sent' as const),
    ...changed
  }
}

const stillClock: WatchClock = { every: () => () => {} }

describe('the Boss acting on reports by itself', () => {
  it('sends the seventh report of an hour only when the hour has passed', async () => {
    const server = addOn(team({ reports: [1, 2, 3, 4, 5, 6, 7].map(n => report(n)) }))
    const used = deps(server)
    const watcher = createWatcher({ look: server.look, clock: stillClock })
    watcher.register(createReportReactor(used))

    for (let tick = 0; tick < 10; tick++) {
      await watcher.tick()
      server.wait(60_000)
    }

    expect(used.send).toHaveBeenCalledTimes(6)
    expect(server.state.get('t_7')).toBe('waiting')

    server.wait(3_600_000)
    await watcher.tick()
    expect(used.send).toHaveBeenCalledTimes(7)
    expect(server.state.get('t_7')).toBe('sent')
  })

  it('sends nothing with the Boss’s switch off', async () => {
    const server = addOn(team({ actsByItself: false, reports: [report(1), report(2)] }))
    const used = deps(server)

    await createReportReactor(used)((await server.look()))

    expect(server.claim).not.toHaveBeenCalled()
    expect(used.send).not.toHaveBeenCalled()
  })

  it('sends a report once across a restart of the watcher', async () => {
    const server = addOn(team())
    const first = deps(server)

    await createReportReactor(first)(await server.look())
    expect(first.send).toHaveBeenCalledTimes(1)

    // The app closed and opened again: a new watcher, the same add-on.
    const second = deps(server)
    const watcher = createWatcher({ look: server.look, clock: stillClock })
    watcher.register(createReportReactor(second))
    await watcher.tick()
    await watcher.tick()

    expect(second.send).not.toHaveBeenCalled()
    expect(server.claim).toHaveBeenCalledTimes(1)
  })

  it('sends none for a worker whose switch is off', async () => {
    const server = addOn(team({ reports: [report(1, { reports: false })] }))
    const used = deps(server)

    await createReportReactor(used)(await server.look())

    expect(server.claim).not.toHaveBeenCalled()
  })

  it('sends nothing while the Boss’s Session is not on screen, nor when its Budget is reached or a report is unreadable', async () => {
    const cases: Array<[Partial<TeamReports>, boolean]> = [
      [{}, false],
      [{ budgetReached: true }, true],
      [{ reports: [report(1, { state: 'unreadable' })] }, true],
      [{ reports: [report(1, { state: 'unsure' })] }, true]
    ]

    for (const [changed, shown] of cases) {
      const server = addOn(team(changed))

      await createReportReactor(deps(server, { shown: () => shown }))(await server.look())
      expect(server.claim).not.toHaveBeenCalled()
    }
  })

  it('gives a report back when it never reached the box, and leaves an unconfirmed one for the Owner', async () => {
    const server = addOn(team())

    await createReportReactor(deps(server, { send: async () => 'not taken' }))(await server.look())
    expect(server.back).toHaveBeenCalledWith(4, 't_1')
    expect(server.state.get('t_1')).toBe('waiting')

    await createReportReactor(deps(server, { send: async () => 'unsure' }))(await server.look())
    expect(server.sent).not.toHaveBeenCalled()
    expect(server.back).toHaveBeenCalledTimes(1)
  })
})

describe('the Owner’s click', () => {
  it('claims as the Owner and sends that one report', async () => {
    const server = addOn(team({ actsByItself: false }))
    const used = deps(server)

    expect(await deliverReport(team({ actsByItself: false }), report(1), 'owner', used)).toBe('sent')
    expect(server.claim).toHaveBeenCalledWith(4, 't_1', 'owner')
    expect(used.send).toHaveBeenCalledWith('boss-1', 'Report from agent1')
  })

  it('says it was refused and sends nothing when the add-on refuses', async () => {
    const server = addOn(team({ reports: [report(1, { reports: false })] }))
    const used = deps(server)

    expect(await deliverReport(team(), report(1, { reports: false }), 'owner', used)).toBe('refused')
    expect(used.send).not.toHaveBeenCalled()
  })
})

describe('sending one report into the Boss’s box', () => {
  function box(changed: Partial<SendDeps> = {}): SendDeps & { at: () => number } {
    let now = 0

    return {
      ready: () => true,
      submit: vi.fn(() => true),
      watch: () => ({ taken: () => true, stop: () => {} }),
      now: () => now,
      sleep: async ms => void (now += ms),
      at: () => now,
      ...changed
    }
  }

  it('is sent once the box shows it going out', async () => {
    const used = box()

    expect(await sendReport(used, 'boss-1', 'Report')).toBe('sent')
    expect(used.submit).toHaveBeenCalledTimes(1)
  })

  it('was not taken when the box never says yes', async () => {
    expect(await sendReport(box({ submit: () => false }), 'boss-1', 'Report')).toBe('not taken')
  })

  it('is unsure when the box said yes but nothing was seen going out, and is never asked twice', async () => {
    const used = box({ watch: () => ({ taken: () => false, stop: () => {} }) })

    expect(await sendReport(used, 'boss-1', 'Report')).toBe('unsure')
    expect(used.submit).toHaveBeenCalledTimes(1)
  })
})
