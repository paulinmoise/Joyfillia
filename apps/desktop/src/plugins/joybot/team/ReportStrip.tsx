import { useState } from 'react'

import { t } from '../i18n'
import { Button } from '../ui/components/Button'
import { Toggle } from '../ui/components/Controls'
import { IconCheck, IconCrown } from '../ui/components/icons'

import type { TeamReport, TeamReports } from './api'
import type { Sent } from './reports'

const words = t.team.reports

/**
 * Above a Boss's message box (brief 039, JF-02): the Boss bar with "Acts on its workers' reports by
 * itself" and its switch; the next report waiting its turn, marked NEXT, while the Boss acts by itself;
 * and each report that waits for the Owner's click, as the drawing's report line with "Send to <Boss>".
 * A report that cannot be read is said so, with nothing to send. A worker whose switch is off shows nothing.
 */
export function ReportStrip({
  boss,
  nameOf,
  onActs,
  onSend,
  reports
}: {
  boss: string
  nameOf: (agent: string) => string
  onActs: (on: boolean) => Promise<void>
  onSend: (report: TeamReport) => Promise<'refused' | Sent>
  reports: TeamReports
}) {
  const [acts, setActs] = useState<null | boolean>(null)
  const on = acts ?? reports.actsByItself
  const byItself = on && !reports.budgetReached
  const shown = reports.reports.filter(report => report.reports && report.state !== 'sent' && report.state !== 'sending')
  const waiting = shown.filter(report => report.state === 'waiting')
  const next = byItself ? waiting[0] : undefined
  const forClick = shown.filter(report => report.state === 'unsure' || (report.state === 'waiting' && !byItself))
  const unreadable = shown.filter(report => report.state === 'unreadable')

  const turn = (next: boolean) => {
    setActs(next)
    onActs(next).catch(() => setActs(null))
  }

  return (
    <div className="mx-auto mb-2 flex w-full max-w-[720px] flex-col gap-2">
      <div className="flex items-center gap-2.5 rounded-row border-[1.5px] border-white bg-white/70 py-2 pr-2.5 pl-4">
        <IconCrown size={18} />
        <span className="text-body font-bold">{words.boss}</span>
        <span className="min-w-0 flex-1 truncate text-body text-ink-soft">{words.acts}</span>
        <Toggle checked={on} label={words.actsLabel(boss)} onChange={turn} size="lg" />
      </div>

      {reports.budgetReached && forClick.length > 0 && <p className="px-1 text-small text-ink-soft">{words.budget}</p>}

      {forClick.map(report => (
        <ReportLine boss={boss} key={report.boardId} name={nameOf(report.agent)} onSend={onSend} report={report} />
      ))}

      {unreadable.map(report => (
        <p className="rounded-row bg-white/70 px-4 py-2.5 text-small text-ink-soft" key={report.boardId} role="status">
          {words.unreadable(nameOf(report.agent))}
        </p>
      ))}

      {next && (
        <div className="flex items-center gap-3 rounded-row border-[1.5px] border-white bg-white/70 px-4 py-2.5">
          <span className="text-caption font-bold tracking-wide text-ink-quiet">{t.shell.queue.next}</span>
          <span className="min-w-0 flex-1 truncate text-body">{words.next(nameOf(next.agent), next.title)}</span>
        </div>
      )}
    </div>
  )
}

function ReportLine({
  boss,
  name,
  onSend,
  report
}: {
  boss: string
  name: string
  onSend: (report: TeamReport) => Promise<'refused' | Sent>
  report: TeamReport
}) {
  const [sending, setSending] = useState(false)
  const [said, setSaid] = useState<null | string>(null)

  const send = async () => {
    setSending(true)
    setSaid(null)
    const went = await onSend(report).catch(() => 'refused' as const)
    setSending(false)

    if (went !== 'sent') {
      setSaid(went === 'not taken' ? words.notOnScreen : went === 'unsure' ? words.unsure : words.refused)
    }
  }

  return (
    <div className="flex flex-col gap-1 rounded-row border-[1.5px] border-white bg-white/70 py-2 pr-2.5 pl-4">
      <div className="flex items-center gap-3">
        <IconCheck className="shrink-0 text-ok-ink" size={16} />
        <span className="min-w-0 flex-1 truncate text-body">{words.line(report.title, name, report.files)}</span>
        <Button disabled={sending} onClick={() => void send()} size="sm" variant="outline">
          {sending ? words.sending : words.send(boss)}
        </Button>
      </div>
      {report.state === 'unsure' && !said && <p className="pl-7 text-small text-ink-soft">{words.unsure}</p>}
      {said && (
        <p className="pl-7 text-small font-semibold text-stop-ink" role="alert">
          {said}
        </p>
      )}
    </div>
  )
}
