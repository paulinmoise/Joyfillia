import { type ReactNode, useEffect, useState } from 'react'

import { groupByWorkspace, type GwizaAgent, placeInWorkspaces } from '../agents'
import { useApprovalReminders } from '../books/reminders'
import { useApprovals } from '../books/useBooks'
import { useWorkspaces } from '../brain/useBrain'
import {
  closeHireAgent,
  goTo,
  hireAgent,
  openAgentChat,
  openHireAgent,
  RosterKeeper,
  useAgents,
  useCurrentPath,
  useHiring,
  useOpenConversationId
} from '../hermes'
import { HireDialog } from '../hiring/HireDialog'
import { t } from '../i18n'
import { AgentLookDialog } from '../screens/AgentLookDialog'
import { useSetupDone } from '../setup/useSetup'
import { cn } from '../ui/cn'
import { AGENT_BG, AGENT_ON } from '../ui/components/agentColor'
import { AlertBadge, CountBadge, SectionLabel, StatusDot } from '../ui/components/Badge'
import { Button } from '../ui/components/Button'
import { Glass } from '../ui/components/Glass'
import { IconApprovals, IconBrain, IconGrid, IconHome, IconPencil, IconPlus, IconSettings } from '../ui/components/icons'
import { Mascot } from '../ui/mascots/Mascot'

const text = t.shell
const HOME = '/mission-control'
const BRAIN = '/brain'
const APPROVALS = '/approvals'
const SETTINGS = '/gwizabot-settings'
const WELCOME = '/welcome'
/** GwizaBot's own pages. Anything else in the main area is a conversation. */
const PAGES = [HOME, BRAIN, APPROVALS, SETTINGS, WELCOME]

/** GwizaBot's left side of the window: the logo, the main destinations, and every Agent by Workspace. */
export default function GwizaSidebar() {
  const { agents, reach } = useAgents()
  const hiring = useHiring()
  const path = useCurrentPath()
  const conversationId = useOpenConversationId()
  const requests = useApprovals().waiting
  const waiting = requests.length
  // An Agent with a request on the list is waiting for the Owner, whatever the engine reports
  // about its conversation: it lists only the first Agent's conversations as waiting.
  const asking = new Set(requests.map(request => request.agentId))

  const staff = agents.map(agent =>
    asking.has(agent.id) ? { ...agent, state: 'needs-owner' as const, status: text.roster.asking } : agent
  )

  const groups = groupByWorkspace(placeInWorkspaces(staff, useWorkspaces()))

  // Lives here because the sidebar is on screen whichever page is open.
  useApprovalReminders()

  // An Owner who has not been through the first run starts there, not on an empty Mission Control.
  // Only from Mission Control: the first run itself sends them to the engine's page for keys.
  const setUp = useSetupDone()

  useEffect(() => {
    if (setUp === false && path === HOME) {
      goTo(WELCOME)
    }
  }, [setUp, path])

  // Anything short of a live answer from the engine is an old list and must look like one.
  const stale = reach !== 'ready'
  // A conversation keeps its focus behind GwizaBot's own pages, so only mark a row while a conversation is the page.
  const openId = PAGES.includes(path) ? null : conversationId

  return (
    <div className="canvas-paper flex h-full min-h-0 w-full flex-col p-3 pr-1.5 text-ink">
      <Glass className="flex min-h-0 flex-1 flex-col gap-2.5 px-2.5 pt-3 pb-2.5">
        <button
          aria-label={text.product}
          className="flex items-center gap-2 rounded-field px-2 py-0.5 text-left"
          onClick={() => goTo(HOME)}
          type="button"
        >
          <Mascot name="gwiza" size={34} />
          <span className="font-display text-[21px] leading-7 font-semibold tracking-title">{text.product}</span>
        </button>

        <Glass className="rounded-dock p-1.5" level="group">
          <nav aria-label={text.nav.label} className="flex flex-col gap-0.5">
            <NavItem active={path === HOME} icon={<IconGrid size={16} />} label={text.nav.missionControl} onClick={() => goTo(HOME)} />
            <NavItem
              active={path === APPROVALS}
              icon={<IconApprovals size={16} />}
              label={text.nav.approvals}
              onClick={() => goTo(APPROVALS)}
              trailing={
                waiting > 0 && (
                  <span aria-label={text.nav.waiting(waiting)} role="img">
                    <CountBadge size={22}>{waiting}</CountBadge>
                  </span>
                )
              }
            />
            <NavItem active={path === BRAIN} icon={<IconBrain size={16} />} label={text.nav.brain} onClick={() => goTo(BRAIN)} />
          </nav>
        </Glass>

        {reach !== 'ready' && (
          <p className="px-2 text-small text-ink-soft" role="status">
            {reach === 'connecting' ? text.roster.starting : text.roster.lost}
          </p>
        )}

        <nav
          aria-label={text.roster.label}
          className={cn(
            '-mx-1 flex min-h-0 flex-1 flex-col gap-2 overflow-y-auto px-1 [scrollbar-width:none]',
            stale && 'opacity-50'
          )}
          data-stale={stale}
        >
          {groups.map(group => (
            <WorkspaceGroup agents={group.agents} key={group.workspace ?? ''} openId={openId} workspace={group.workspace} />
          ))}

          {reach === 'ready' && agents.length === 0 && (
            <Glass className="flex flex-col items-start gap-2.5 px-3 py-3" level="group">
              <p className="text-body font-semibold">{text.roster.none}</p>
              <Button onClick={openHireAgent}>{text.roster.hireFirst}</Button>
            </Glass>
          )}
        </nav>

        {reach === 'ready' && agents.length > 0 && (
          <button
            className="flex h-9 shrink-0 items-center gap-2 rounded-full px-3 text-small font-bold hover:bg-ink/6"
            onClick={openHireAgent}
            type="button"
          >
            <IconPlus size={16} />
            {text.roster.hire}
          </button>
        )}

        <button
          aria-current={path === SETTINGS ? 'page' : undefined}
          className={cn(
            'flex h-9 shrink-0 items-center gap-2 rounded-full px-3 text-small font-bold',
            path === SETTINGS ? 'bg-ink text-on-ink' : 'hover:bg-ink/6'
          )}
          onClick={() => goTo(SETTINGS)}
          type="button"
        >
          <IconSettings size={16} />
          {text.nav.settings}
        </button>
      </Glass>
      {hiring && <HireDialog onClose={closeHireAgent} />}
      <RosterKeeper />
    </div>
  )
}

function NavItem({
  active,
  icon,
  label,
  onClick,
  trailing
}: {
  active: boolean
  icon: ReactNode
  label: string
  onClick: () => void
  trailing?: ReactNode
}) {
  return (
    <button
      aria-current={active ? 'page' : undefined}
      className={cn(
        'flex h-10 shrink-0 items-center gap-2.5 rounded-full pr-3 pl-1.5 text-left',
        active ? 'bg-ink text-on-ink' : 'text-ink hover:bg-ink/6'
      )}
      onClick={onClick}
      type="button"
    >
      <span
        className={cn(
          'flex size-7 shrink-0 items-center justify-center text-ink',
          active ? 'rounded-full bg-signal' : 'rounded-tile bg-ink/6'
        )}
      >
        {icon}
      </span>
      <span className={cn('flex-1 text-body-lg', active ? 'font-bold' : 'font-semibold')}>{label}</span>
      {trailing}
    </button>
  )
}

function WorkspaceGroup({
  agents,
  openId,
  workspace
}: {
  agents: GwizaAgent[]
  openId: null | string
  workspace: null | string
}) {
  const working = agents.filter(agent => agent.state === 'working').length
  // A Workspace's badge borrows the colour of its first Agent in name order, so it stays put as states change.
  const badge = [...agents].sort((a, b) => a.name.localeCompare(b.name))[0]?.mascot

  return (
    <Glass className="flex shrink-0 flex-col gap-0.5 px-1 pt-1 pb-1.5" data-workspace={workspace ?? ''} level="group">
      <div className={cn('flex items-center gap-2 pr-3.5 pb-1 pl-2.5', workspace === null ? 'pt-1.5' : 'pt-2')}>
        <span
          aria-hidden
          className={cn(
            'flex size-[18px] shrink-0 items-center justify-center rounded-tag text-micro leading-3 font-extrabold',
            workspace === null || !badge ? 'bg-ink text-signal' : cn(AGENT_BG[badge], AGENT_ON[badge])
          )}
        >
          {workspace === null ? <IconHome size={11} /> : workspace.charAt(0).toUpperCase()}
        </span>
        <SectionLabel className="min-w-0 flex-1 truncate">{workspace ?? text.roster.company}</SectionLabel>
        {working > 0 && <span className="text-caption text-ink-quiet">{text.roster.working(working)}</span>}
      </div>
      {agents.map(agent => (
        <AgentRow agent={agent} key={agent.id} open={openId !== null && agent.chatSessionId === openId} />
      ))}
    </Glass>
  )
}

function AgentRow({ agent, open: isOpen }: { agent: GwizaAgent; open: boolean }) {
  const [failed, setFailed] = useState(false)
  const [customising, setCustomising] = useState(false)
  const [finishing, setFinishing] = useState<'failed' | 'idle' | 'running'>('idle')
  const needsOwner = agent.state === 'needs-owner'
  const working = agent.state === 'working'

  const open = () => {
    setFailed(false)
    openAgentChat(agent.id).catch(() => setFailed(true))
  }

  // A hire that broke off: every step after the Agent was created can be run again.
  const finish = () => {
    if (!agent.hiring || finishing === 'running') {
      return
    }

    setFinishing('running')
    hireAgent(
      { id: agent.id, name: agent.name, role: agent.role, mascot: agent.mascot, workspaceId: agent.hiring.workspaceId },
      { from: 'record' }
    )
      .then(hired => setFinishing(hired.ok ? 'idle' : 'failed'))
      .catch(() => setFinishing('failed'))
  }

  const hiringStatus = !agent.hiring
    ? null
    : finishing === 'failed'
      ? t.hiring.finishFailed
      : finishing === 'running'
        ? t.hiring.finishing
        : t.hiring.notFinished

  return (
    <div
      className={cn(
        'group/agent relative flex h-11 shrink-0 rounded-row',
        needsOwner ? 'bg-signal/26 hover:bg-signal/36' : isOpen ? 'bg-ink/6' : 'hover:bg-ink/6'
      )}
    >
    <button
      aria-current={isOpen ? 'true' : undefined}
      className={cn('flex min-w-0 flex-1 items-center gap-2.5 rounded-row pl-2 text-left', working ? 'pr-3.5' : 'pr-2.5')}
      onClick={open}
      type="button"
    >
      <Mascot mood={needsOwner ? 'waiting' : working ? 'working' : 'idle'} name={agent.mascot} size={38} />
      <span className="flex min-w-0 flex-1 flex-col gap-px">
        <span className="flex items-baseline gap-1.5">
          <span className="min-w-0 truncate text-body leading-[19px] font-bold">{agent.name}</span>
          <span className="min-w-0 flex-1 truncate text-small leading-[19px] text-ink-quiet">{agent.role}</span>
          {/* The time sits on the name line so the status below keeps the full width. */}
          {agent.state === 'idle' && agent.lastActive && (
            <span className="shrink-0 text-caption text-ink-quiet">{agent.lastActive}</span>
          )}
        </span>
        <span
          className={cn(
            'truncate text-small leading-[17px]',
            failed || needsOwner || hiringStatus ? 'font-bold text-ink' : 'text-ink-quiet'
          )}
        >
          {failed ? text.roster.openFailed : (hiringStatus ?? agent.status)}
        </span>
      </span>
      {needsOwner ? <AlertBadge label={text.roster.needsYou} /> : working && <StatusDot className={AGENT_BG[agent.mascot]} />}
    </button>
      {agent.hiring ? (
        <button
          aria-label={t.hiring.finishLabel(agent.name)}
          className="absolute top-1/2 right-1.5 flex h-7 -translate-y-1/2 items-center rounded-chip bg-ink px-2.5 text-caption font-bold text-on-ink disabled:opacity-60"
          disabled={finishing === 'running'}
          onClick={finish}
          type="button"
        >
          {t.hiring.finish}
        </button>
      ) : (
        <>
          {/* Shown on hover and to the keyboard; it sits over the row's right end, not inside the row's button. */}
          <button
            aria-label={text.look.open(agent.name)}
            className="absolute top-1/2 right-1.5 flex size-7 -translate-y-1/2 items-center justify-center rounded-chip bg-canvas text-ink opacity-0 shadow-sm group-hover/agent:opacity-100 focus-visible:opacity-100"
            onClick={() => setCustomising(true)}
            type="button"
          >
            <IconPencil size={15} />
          </button>
        </>
      )}
      {customising && <AgentLookDialog agent={agent} onClose={() => setCustomising(false)} />}
    </div>
  )
}
