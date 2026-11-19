import type { ReactNode } from 'react'
import { Link, NavLink } from 'react-router'

import { AGENT_BG, AGENT_ON } from '@/components/agentColor'
import { AlertBadge, CountBadge, SectionLabel, StatusDot } from '@/components/Badge'
import { Glass } from '@/components/Glass'
import { IconAgents, IconApprovals, IconBrain, IconGrid, IconHome, IconMore, IconRooms } from '@/components/icons'
import { Meter } from '@/components/Progress'
import { type Agent, company, type Workspace } from '@/data'
import { t } from '@/i18n'
import { money } from '@/i18n/format'
import { cn } from '@/lib/cn'
import { Mascot } from '@/mascots/Mascot'

export function Sidebar() {
  return (
    <Glass className="sticky top-3 flex h-[calc(100dvh-24px)] w-71 shrink-0 flex-col gap-2.5 self-start px-2.5 pt-3 pb-2.5">
      <div className="flex items-center justify-between px-2 py-0.5">
        <Link to="/" className="flex items-center gap-2 rounded-field">
          <Mascot name="stella" size={34} />
          <span className="font-display text-[21px] leading-7 font-semibold tracking-title">{t.shell.product}</span>
        </Link>
        <span className="text-small text-muted">{company.name}</span>
      </div>

      <MainNav />

      <nav aria-label={t.shell.roster.label} className="-mx-1 flex min-h-0 flex-1 flex-col gap-2 overflow-y-auto px-1 [scrollbar-width:none]">
        {company.workspaces.map(workspace => (
          <WorkspaceGroup key={workspace.id} workspace={workspace} />
        ))}
      </nav>

      <Foot />
    </Glass>
  )
}

function MainNav() {
  const { counts } = company

  return (
    <Glass level="group" className="rounded-dock p-1.5">
      <nav aria-label={t.shell.nav.label} className="flex flex-col gap-0.5">
        <NavItem to="/" end icon={<IconGrid size={16} />} label={t.shell.nav.missionControl} />
        <NavItem to="/agents" icon={<IconAgents size={17} />} label={t.shell.nav.agents} trailing={counts.agents} />
        <NavItem to="/rooms" icon={<IconRooms size={17} />} label={t.shell.nav.rooms} trailing={counts.rooms} />
        <NavItem
          to="/approvals"
          icon={<IconApprovals size={17} />}
          label={t.shell.nav.approvals}
          trailing={counts.approvalsWaiting > 0 && <CountBadge>{counts.approvalsWaiting}</CountBadge>}
          tightEnd
        />
        <NavItem
          to="/brain"
          icon={<IconBrain size={17} />}
          label={t.shell.nav.brain}
          trailing={t.shell.nav.brainNew(counts.brainNewToday)}
        />
      </nav>
    </Glass>
  )
}

function NavItem({
  to,
  end,
  icon,
  label,
  trailing,
  tightEnd
}: {
  to: string
  end?: boolean
  icon: ReactNode
  label: string
  trailing?: ReactNode
  /** A badge sits 2px closer to the edge than plain text does. */
  tightEnd?: boolean
}) {
  return (
    <NavLink
      to={to}
      end={end}
      className={({ isActive }) =>
        cn(
          'group flex h-10 shrink-0 items-center gap-2.5 rounded-full pl-1.5',
          tightEnd ? 'pr-2.5' : 'pr-3',
          isActive ? 'bg-ink text-on-ink' : 'text-ink hover:bg-ink/6'
        )
      }
    >
      {({ isActive }) => (
        <>
          <span
            className={cn(
              'flex size-7 shrink-0 items-center justify-center text-ink',
              isActive ? 'rounded-full bg-signal' : 'rounded-tile bg-ink/6'
            )}
          >
            {icon}
          </span>
          <span className={cn('flex-1 text-body-lg', isActive ? 'font-bold' : 'font-semibold')}>{label}</span>
          {trailing !== undefined && trailing !== false && (
            <span className={cn('text-small', isActive ? 'text-on-ink-muted' : 'text-muted')}>{trailing}</span>
          )}
        </>
      )}
    </NavLink>
  )
}

function WorkspaceGroup({ workspace }: { workspace: Workspace }) {
  const agents = workspace.agentIds.map(id => company.agents[id]).filter(Boolean)
  const working = agents.filter(agent => agent.working).length
  const isCompany = workspace.kind === 'company'

  return (
    <Glass level="group" className="flex shrink-0 flex-col gap-0.5 px-1 pt-1 pb-1.5">
      <div className={cn('flex items-center gap-2 pr-3.5 pb-1 pl-2.5', isCompany ? 'pt-1.5' : 'pt-2')}>
        <span
          className={cn(
            'flex size-[18px] shrink-0 items-center justify-center rounded-tag text-micro leading-3 font-extrabold',
            workspace.badge === 'ink' ? 'bg-ink text-signal' : cn(AGENT_BG[workspace.badge], AGENT_ON[workspace.badge])
          )}
          aria-hidden
        >
          {isCompany ? <IconHome size={11} /> : workspace.name.charAt(0)}
        </span>
        <SectionLabel className="flex-1">{workspace.name}</SectionLabel>
        {!isCompany && working > 0 && <span className="text-caption text-muted">{t.shell.roster.working(working)}</span>}
      </div>
      {agents.map(agent => (
        <AgentRow key={agent.id} agent={agent} />
      ))}
    </Glass>
  )
}

function AgentRow({ agent }: { agent: Agent }) {
  const dot = agent.working && !agent.needsOwner

  return (
    <NavLink
      to={`/agents/${agent.id}`}
      className={({ isActive }) =>
        cn(
          'flex h-11 shrink-0 items-center gap-2.5 rounded-row pl-2',
          dot ? 'pr-3.5' : 'pr-2.5',
          agent.needsOwner ? 'bg-signal/26 hover:bg-signal/36' : 'hover:bg-ink/6',
          isActive && !agent.needsOwner && 'bg-ink/6'
        )
      }
    >
      <Mascot name={agent.mascot} size={38} />
      <span className="flex min-w-0 flex-1 flex-col gap-px">
        <span className="flex items-baseline gap-1.5">
          <span className="text-body leading-[19px] font-bold">{agent.name}</span>
          <span className="flex-1 truncate text-small leading-[19px] text-muted">{agent.role}</span>
          {/* The time sits on the name line so the status below keeps the full width. */}
          {!agent.needsOwner && !dot && agent.lastActive && (
            <span className="shrink-0 text-caption text-muted">{agent.lastActive}</span>
          )}
        </span>
        <span className={cn('truncate text-small leading-[17px]', agent.needsOwner ? 'font-bold text-ink' : 'text-muted')}>
          {agent.status}
        </span>
      </span>
      {agent.needsOwner ? <AlertBadge label={t.shell.roster.needsYou} /> : dot && <StatusDot className={AGENT_BG[agent.mascot]} />}
    </NavLink>
  )
}

function Foot() {
  const { budget, owner } = company

  return (
    <Glass level="group" className="flex shrink-0 flex-col gap-3 px-3 pt-3 pb-2.5">
      <div className="flex flex-col gap-[7px]">
        <div className="flex items-baseline justify-between text-small text-muted">
          <span>{t.shell.foot.spentToday}</span>
          <span>
            <span className="font-bold text-ink">{money(budget.spentToday)}</span> {t.shell.foot.of(money(budget.dailyCap))}
          </span>
        </div>
        <Meter value={budget.spentToday} max={budget.dailyCap} label={t.shell.foot.budgetMeter} />
      </div>
      <div className="flex items-center gap-2.5">
        <span className="flex size-8 shrink-0 items-center justify-center rounded-full bg-ink text-small leading-4 font-bold text-on-ink" aria-hidden>
          {owner.name.charAt(0)}
        </span>
        <span className="flex-1 text-body-lg font-semibold">{owner.name}</span>
        <Link
          to="/settings"
          aria-label={t.shell.foot.settings}
          title={t.shell.foot.settings}
          className="flex size-7 items-center justify-center rounded-tile text-muted hover:bg-ink/6 hover:text-ink"
        >
          <IconMore size={18} />
        </Link>
      </div>
    </Glass>
  )
}
