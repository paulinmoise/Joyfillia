import { useOwnerName } from '../conversations'
import { t } from '../i18n'
import { textOfMessage } from '../prompts/model'
import { SaveAsPrompt } from '../prompts/SaveAsPrompt'
import { reportLine, sentFences, useTeamReports } from '../team/reports'
import { IconCheck } from '../ui/components/icons'

import { saidAt, useFromMessages } from './thread'

/**
 * Who is speaking, over what the Owner said: their initial on ink, and their name.
 * A conversation has no bubbles: every line starts with a face and a name.
 */
export function OwnerHeading({ messageId }: { messageId?: string }) {
  const name = useOwnerName() || t.shell.foot.owner
  const at = useFromMessages(list => (messageId ? saidAt(list, messageId) : ''))
  const words = useFromMessages(list => (messageId ? textOfMessage(list, messageId) : ''))
  // A worker's report the watcher sent for the Owner (brief 039): shown as JF-02's report line, so it
  // does not read as typed by the Owner. Only a message holding the fence line the add-on made for a
  // report it sent, never one that merely starts like a report (review 076).
  const fences = sentFences(useTeamReports())
  const report = words.split('\n').some(line => fences.has(line)) ? reportLine(words) : null

  if (report) {
    return (
      <div className="flex items-center gap-2 pb-1.5 pl-(--message-text-indent)" data-slot="joybot-owner-heading">
        <span aria-hidden className="flex size-7 shrink-0 items-center justify-center rounded-full bg-white/80 text-ok-ink">
          <IconCheck size={15} />
        </span>
        <span className="text-body font-bold text-ink">
          {report.files === null ? t.team.reports.done(report.title, report.name) : t.team.reports.line(report.title, report.name, report.files)}
        </span>
        <span className="text-small text-ink-quiet">{t.team.reports.sentForYou}</span>
        {at && <time className="text-small text-ink-quiet">{at}</time>}
      </div>
    )
  }

  return (
    <div className="flex items-center gap-2 pb-1.5 pl-(--message-text-indent)" data-slot="joybot-owner-heading">
      <span aria-hidden className="flex size-7 shrink-0 items-center justify-center rounded-full bg-ink text-caption font-bold text-on-ink">
        {name.charAt(0).toUpperCase()}
      </span>
      <span className="text-body font-bold text-ink">{name}</span>
      {at && <time className="text-small text-ink-quiet">{at}</time>}
      {words.trim() && <SaveAsPrompt words={words} />}
    </div>
  )
}
