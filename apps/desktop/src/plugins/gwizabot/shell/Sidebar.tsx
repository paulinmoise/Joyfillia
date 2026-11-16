import { type ReactNode, useState } from 'react'

import { groupByWorkspace, type GwizaAgent, placeInWorkspaces } from '../agents'
import { useWorkspaces } from '../brain/useBrain'
import {
  goTo,
  HireAgentHost,
  openAgentChat,
  openHireAgent,
  RosterKeeper,
  useAgents,
  useCurrentPath,
  useOpenConversationId
} from '../hermes'
import { t } from '../i18n'
import { cn } from '../ui/cn'
import { AGENT_BG, AGENT_ON } from '../ui/components/agentColor'
import { AlertBadge, SectionLabel, StatusDot } from '../ui/components/Badge'
import { Button } from '../ui/components/Button'
import { Glass } from '../ui/components/Glass'
import { IconBrain, IconGrid, IconHome, IconPlus } from '../ui/components/icons'
import { Mascot } from '../ui/mascots/Mascot'

const text = t.shell
const HOME = '/mission-control'
const BRAIN = '/brain'
/** GwizaBot's own pages. Anything else in the main area is a conversation. */
const PAGES = [HOME, BRAIN]

/** GwizaBot's left side of the window: the logo, the main destinations, and every Agent by Workspace. */
export default function GwizaSidebar() {
  const { agents, reach } = useAgents()
  const path = useCurrentPath()
  const conversationId = useOpenConversationId()
  const groups = groupByWorkspace(placeInWorkspaces(agents, useWorkspaces()))
  // Anything short of a live answer from the engine is an old list and must look like one.
  const stale = reach !== 'ready'
  // A conversation keeps its focus behind GwizaBot's own pages, so only mark a row while a conversation is the page.
  const openId = PAGES.includes(path) ? null : conversationId

  return (
    <div className="flex h-full min-h-0 w-full flex-col bg-canvas p-3 pr-1.5 text-ink">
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
      </Glass>
      <HireAgentHost />
      <RosterKeeper />
    </div>
  )
}

function NavItem({ active, icon, label, onClick }: { active: boolean; icon: ReactNode; label: string; onClick: () => void }) {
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
  const needsOwner = agent.state === 'needs-owner'
  const working = agent.state === 'working'

  const open = () => {
    setFailed(false)
    openAgentChat(agent.id).catch(() => setFailed(true))
  }

  return (
    <button
      aria-current={isOpen ? 'true' : undefined}
      className={cn(
        'flex h-11 shrink-0 items-center gap-2.5 rounded-row pl-2 text-left',
        working ? 'pr-3.5' : 'pr-2.5',
        needsOwner ? 'bg-signal/26 hover:bg-signal/36' : isOpen ? 'bg-ink/6' : 'hover:bg-ink/6'
      )}
      onClick={open}
      type="button"
    >
      <Mascot name={agent.mascot} size={38} />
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
          className={cn('truncate text-small leading-[17px]', failed || needsOwner ? 'font-bold text-ink' : 'text-ink-quiet')}
        >
          {failed ? text.roster.openFailed : agent.status}
        </span>
      </span>
      {needsOwner ? <AlertBadge label={text.roster.needsYou} /> : working && <StatusDot className={AGENT_BG[agent.mascot]} />}
    </button>
  )
}
