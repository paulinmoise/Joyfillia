import { host, useValue } from '@hermes/plugin-sdk'
import { useState } from 'react'

import type { JoyAgent } from '../agents'
import { useWorkspaces } from '../brain/useBrain'
import { useSpeaker } from '../conversations'
import { useAgents, useConversationRows } from '../hermes'
import { t } from '../i18n'
import { isFinished } from '../missions/model'
import { useMissions } from '../missions/useMissions'
import { SplitDialog } from '../screens/SplitDialog'
import { workspaceOfFolder } from '../sessions'
import { AlertBadge } from '../ui/components/Badge'
import { Button } from '../ui/components/Button'

import { type ClashVersion, teamApi, type TeamClash } from './api'
import { setClash, useClash } from './clash'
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
          <ClashCard agents={agents} clash={clash} key={`${missionId}:${clash.position}`} missionId={missionId} />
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

const words = t.team.clash

/**
 * The clash card of JF-02: the worker whose copy "Merge what is done" stopped at, the files changed both
 * in the folder and in its copy, "Keep the folder's ..." and "Show me both". Keeping writes only into
 * the worker's copy; the Owner then merges again.
 */
function ClashCard({ agents, clash, missionId }: { agents: JoyAgent[]; clash: TeamClash; missionId: number }) {
  const [both, setBoth] = useState(false)
  const [keeping, setKeeping] = useState(false)
  const [failed, setFailed] = useState(false)
  const name = agents.find(agent => agent.id === clash.agent)?.name || clash.agent
  const paths = clash.files.map(file => file.path)

  const keep = async () => {
    setKeeping(true)
    setFailed(false)

    try {
      await teamApi.keepFolders(missionId, clash.position, paths)
      setClash(missionId, 'kept')
    } catch {
      setFailed(true)
      setKeeping(false)
    }
  }

  return (
    <section aria-label={words.title(name)} className="mx-auto mb-2 flex w-full max-w-[720px] flex-col gap-2 rounded-group bg-signal/26 px-5 py-4">
      <div className="flex items-start gap-3">
        <AlertBadge />
        <div className="flex min-w-0 flex-1 flex-col gap-0.5">
          <p className="text-body-lg font-bold">{words.title(name)}</p>
          <p className="text-body text-ink-soft">{words.files(paths.length, name)}</p>
          <ul className="flex flex-wrap gap-x-3 font-mono text-small">
            {paths.map(path => (
              <li key={path}>{path}</li>
            ))}
          </ul>
        </div>
      </div>

      {both && (
        <div className="flex flex-col gap-2">
          {clash.files.map(file => (
            <div className="grid grid-cols-2 gap-2" key={file.path}>
              <Version label={words.folder} path={file.path} version={file.folder} />
              <Version label={words.copy(name)} path={file.path} version={file.copy} />
            </div>
          ))}
        </div>
      )}

      {failed && (
        <p className="text-small font-semibold text-stop-ink" role="alert">
          {words.failed}
        </p>
      )}

      <div className="flex gap-2 pl-9">
        <Button disabled={keeping} onClick={() => void keep()} size="md">
          {keeping ? words.keeping : paths.length === 1 ? words.keep(paths[0]) : words.keepMany}
        </Button>
        <Button onClick={() => setBoth(now => !now)} size="md" variant="outline">
          {both ? words.hideBoth : words.showBoth}
        </Button>
      </div>
    </section>
  )
}

function Version({ label, path, version }: { label: string; path: string; version: ClashVersion }) {
  return (
    <section aria-label={label} className="flex min-w-0 flex-col overflow-hidden rounded-row bg-ink text-on-ink">
      <p className="truncate px-3 pt-2 text-caption font-bold text-on-ink-muted">
        {label} · {path}
      </p>
      <pre className="max-h-[220px] overflow-auto px-3 pt-1 pb-2.5 font-mono text-small leading-[19px] break-all whitespace-pre-wrap">
        {version.is === 'text' ? version.text : version.is === 'removed' ? words.removed : words.notShown}
      </pre>
    </section>
  )
}
