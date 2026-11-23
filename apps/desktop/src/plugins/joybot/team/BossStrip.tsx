import { host, useValue } from '@hermes/plugin-sdk'
import { useState } from 'react'

import { useWorkspaces } from '../brain/useBrain'
import { useSpeaker } from '../conversations'
import { useAgents, useConversationRows } from '../hermes'
import { t } from '../i18n'
import { isFinished } from '../missions/model'
import { useMissions } from '../missions/useMissions'
import { SplitDialog } from '../screens/SplitDialog'
import { workspaceOfFolder } from '../sessions'

import { teamApi } from './api'
import { setClash, useClash } from './clash'
import { ClashCard } from './ClashCard'
import { lastProposal } from './proposal'
import { deliverReport, reportsOfSession, teamWatcher, useTeamReports } from './reports'
import { ReportStrip } from './ReportStrip'
import { appReportDeps } from './watchReports'

/** The replies whose split was already shown, so a closed dialog does not open again by itself. */
const handled = new Set<string>()

/** For tests: every reply as if none had been shown. */
export function forgetHandledReplies(): void {
  handled.clear()
}

/**
 * Above the message box of a Session (brief 016). When the Session's Agent ends a reply with the split
 * the Owner asked for, the dialog "Split this into workers" opens by itself, filled in, once for that
 * reply. A proposal only fills the dialog: nothing starts until the Owner presses Start in it.
 */
export function BossStrip() {
  const conversationId = useValue(host.state.focusedStoredSessionId)
  const messages = useValue(host.state.messages) as readonly unknown[]
  const speaker = useSpeaker(conversationId)
  const rows = useConversationRows()
  const workspaces = useWorkspaces()
  const { agents } = useAgents()
  const { lines, refresh } = useMissions()
  // The reply closed in this Session view. (The set above is for the next time the Session is opened:
  // the compiled render does not see it change.)
  const [closedId, setClosedId] = useState<null | string>(null)

  const found = conversationId ? lastProposal(messages ?? []) : null
  const row = rows.find(one => one.id === conversationId)
  const workspace = workspaceOfFolder(row?.cwd, workspaces)
  const live = conversationId ? lines.find(line => line.team?.bossSession === conversationId && !isFinished(line.mission.state)) : undefined
  const clash = useClash(live?.mission.id)
  const reports = reportsOfSession(useTeamReports(), live ? conversationId : null)

  // A Session that leads a team at work shows its workers' reports (brief 039) and the clash its last
  // merge stopped at, and never the dialog again.
  if (live) {
    const missionId = live.mission.id
    const nameOf = (id: string) => agents.find(agent => agent.id === id)?.name || id

    const strip = reports && (
      <ReportStrip
        boss={nameOf(reports.boss)}
        nameOf={nameOf}
        onActs={async on => {
          await teamApi.setActs(missionId, on)
          void teamWatcher().tick()
        }}
        onSend={async report => {
          const went = await deliverReport(reports, report, 'owner', appReportDeps)
          void teamWatcher().tick()

          return went
        }}
        reports={reports}
      />
    )

    if (clash && clash !== 'kept') {
      return (
        <>
          {strip}
          <ClashCard
            files={clash.files}
            key={`${missionId}:${clash.position}`}
            name={agents.find(agent => agent.id === clash.agent)?.name || clash.agent}
            onKeep={async paths => {
              await teamApi.keepFolders(missionId, clash.position, paths)
              setClash(missionId, 'kept')
            }}
          />
        </>
      )
    }

    return clash === 'kept' ? (
      <>
        {strip}
        <p className="mx-auto mb-2 w-full max-w-[720px] rounded-row bg-white/70 px-4 py-2.5 text-small text-ink-soft" role="status">
          {t.team.clash.kept}
        </p>
      </>
    ) : (
      strip || null
    )
  }

  if (!conversationId || !found || found.id === closedId || handled.has(found.id) || !speaker || !workspace) {
    return null
  }

  const close = () => {
    handled.add(found.id)
    setClosedId(found.id)
  }

  return (
    <SplitDialog
      boss={{ id: speaker.id, name: speaker.name || agents.find(agent => agent.id === speaker.id)?.name || speaker.id }}
      onClose={close}
      onStarted={() => {
        close()
        refresh()
      }}
      proposal={found.proposal}
      sessionId={conversationId}
      staff={agents}
      workspace={workspace}
    />
  )
}
