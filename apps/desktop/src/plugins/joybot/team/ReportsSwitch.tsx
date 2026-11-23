import { useState } from 'react'

import { t } from '../i18n'
import { Toggle } from '../ui/components/Controls'

import { teamApi } from './api'
import { reportsOfSession, teamWatcher, useTeamReports } from './reports'

/**
 * "Reports to <Boss>" with its switch, in a worker's own pane of the Terminal tool (brief 039; not drawn,
 * the smallest thing the orchestrator approved, from the plugin's own switch). Off: the worker sends its
 * Boss no report, by itself or by the Owner's click. Shown once the watcher has seen the team.
 */
export function ReportsSwitch({ boss, bossSession, missionId, name, position }: {
  boss: string
  bossSession: string
  missionId: number
  name: string
  position: number
}) {
  const kept = reportsOfSession(useTeamReports(), bossSession)?.workers?.find(worker => worker.position === position)
  const [on, setOn] = useState<null | boolean>(null)
  const [failed, setFailed] = useState(false)

  if (!kept) {
    return null
  }

  const now = on ?? kept.reports

  const turn = (next: boolean) => {
    setOn(next)
    setFailed(false)
    teamApi
      .setReports(missionId, position, next)
      .then(() => void teamWatcher().tick())
      .catch(() => {
        setOn(null)
        setFailed(true)
      })
  }

  return (
    <div className="flex items-center gap-2 pt-3 font-sans">
      <span className="text-small text-on-ink-muted">{t.team.reports.reportsTo(boss)}</span>
      <Toggle
        checked={now}
        className={now ? 'bg-on-ink/80' : 'bg-white/20'}
        label={t.team.reports.reportsLabel(name, boss)}
        onChange={turn}
      />
      {failed && (
        <span className="text-small font-semibold text-signal" role="alert">
          {t.team.reports.switchFailed}
        </span>
      )}
    </div>
  )
}
