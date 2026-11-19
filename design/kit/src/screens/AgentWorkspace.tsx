import { type FormEvent, type ReactNode, useState } from 'react'
import { Navigate, useParams } from 'react-router'

import { AGENT_BG } from '@/components/agentColor'
import { SectionLabel, StatusDot } from '@/components/Badge'
import { Button } from '@/components/Button'
import { PillTabs } from '@/components/Controls'
import { Glass } from '@/components/Glass'
import { IconArrowUp, IconCheck, IconSparkle } from '@/components/icons'
import { Monitor } from '@/components/Monitor'
import { Meter, type Segment, SegmentBar } from '@/components/Progress'
import { SampleScreen } from '@/components/SampleScreen'
import { type Agent, type AgentWorkspaceData, agentWorkspaces, company } from '@/data'
import { t } from '@/i18n'
import { money } from '@/i18n/format'
import { Mascot } from '@/mascots/Mascot'
import { Page } from '@/shell/Page'
import { useSample } from '@/shell/sample'

const text = t.agentWorkspace

type Tab = 'work' | 'notes' | 'skills' | 'permissions' | 'history'

const TABS: { id: Tab; label: string }[] = [
  { id: 'work', label: text.tabs.work },
  { id: 'notes', label: text.tabs.notes },
  { id: 'skills', label: text.tabs.skills },
  { id: 'permissions', label: text.tabs.permissions },
  { id: 'history', label: text.tabs.history }
]

export function AgentWorkspace() {
  const { agentId = '' } = useParams()
  const { notConnected } = useSample()
  const [tab, setTab] = useState<Tab>('work')
  const agent = company.agents[agentId] as Agent | undefined

  if (!agent) {
    return <Navigate to="/agents/frank" replace />
  }

  const data = agentWorkspaces[agent.id] as AgentWorkspaceData | undefined
  const openTab = TABS.find(item => item.id === tab) ?? TABS[0]

  return (
    <Page
      header={<AgentHeader agent={agent} doing={data?.doing ?? agent.status} />}
      actions={
        <>
          <Button variant="outline" size="md" onClick={() => notConnected(text.actions.pause(agent.name))}>
            {text.header.pause}
          </Button>
          <Button variant="outline" size="md" onClick={() => notConnected(text.actions.edit(agent.name))}>
            {text.header.edit}
          </Button>
        </>
      }
      className="flex-col gap-3.5"
      // The task card, the talk box and three side cards need this much to stand without overlapping.
      minHeight={840}
    >
      {data ? (
        <>
          <div className="flex shrink-0">
            <Glass className="rounded-row p-1">
              <PillTabs label={text.tabs.label} items={TABS} value={tab} onChange={setTab} />
            </Glass>
          </div>
          {tab === 'work' ? (
            <div className="flex min-h-0 flex-1 gap-3.5">
              <div className="flex min-w-0 flex-1 basis-0 flex-col gap-3.5">
                <CurrentTask agent={agent} data={data} />
                <TalkBox agent={agent} suggestions={data.suggestions} />
              </div>
              <div className="flex w-[336px] shrink-0 flex-col gap-3.5">
                <About agent={agent} about={data.about} />
                <Skills skills={data.skills} />
                <Finished items={data.finished} />
              </div>
            </div>
          ) : (
            <Notice>{text.tabs.notBuilt(openTab.label)}</Notice>
          )}
        </>
      ) : (
        <Notice>{text.noWork(agent.name)}</Notice>
      )}
    </Page>
  )
}

function AgentHeader({ agent, doing }: { agent: Agent; doing: string }) {
  const workspace =
    company.workspaces.find(w => w.kind === 'workspace' && w.agentIds.includes(agent.id)) ??
    company.workspaces.find(w => w.agentIds.includes(agent.id))

  const state = agent.working
    ? { label: text.header.state.working, dot: 'bg-info-deep' }
    : agent.needsOwner
      ? { label: text.header.state.waiting, dot: 'bg-signal' }
      : { label: text.header.state.idle, dot: 'bg-muted' }

  return (
    <div className="flex min-w-0 items-center gap-4">
      <Mascot name={agent.mascot} size={86} />
      <div className="flex min-w-0 flex-col gap-1">
        <div className="flex items-baseline gap-3">
          <h1 className="font-display text-hero font-semibold tracking-display">{agent.name}</h1>
          <p className="truncate text-strong text-ink-soft">
            {workspace ? text.header.role(agent.role, workspace.name) : agent.role}
          </p>
        </div>
        <div className="flex min-w-0 items-center gap-2">
          <span className="flex shrink-0 items-center gap-1.5 rounded-full bg-white/70 py-1 pr-3 pl-2.5 text-small font-bold">
            <StatusDot className={state.dot} />
            {state.label}
          </span>
          <p className="truncate text-body text-ink-soft">{doing}</p>
        </div>
      </div>
    </div>
  )
}

function Notice({ children }: { children: ReactNode }) {
  return (
    <div className="flex shrink-0">
      <Glass className="px-5 py-[18px] text-body text-ink-soft">{children}</Glass>
    </div>
  )
}

function CardTitle({ children }: { children: ReactNode }) {
  return <h2 className="font-display text-title font-semibold">{children}</h2>
}

/** One label-and-value line in the About card. */
function Fact({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex justify-between gap-3 border-t border-ink/12 py-[9px]">
      <dt className="text-body text-ink-soft">{label}</dt>
      <dd className="text-right text-body font-bold">{children}</dd>
    </div>
  )
}

function CurrentTask({ agent, data }: { agent: Agent; data: AgentWorkspaceData }) {
  const { notConnected } = useSample()
  const { task, activity } = data
  const lead = company.agents[task.missionLeadId]

  const segments: Segment[] = Array.from({ length: task.tasksTotal }, (_, i) =>
    i < task.taskNumber - 1 ? 'done' : i === task.taskNumber - 1 ? { active: AGENT_BG[agent.mascot] } : 'todo'
  )

  return (
    <Glass level="hero" className="flex min-h-0 flex-1 basis-0 flex-col gap-3.5 px-[22px] py-5">
      <div className="flex shrink-0 flex-col gap-1.5">
        <div className="flex items-center justify-between gap-3">
          <SectionLabel className="text-ink-soft">{text.task.workingOn(task.taskNumber, task.tasksTotal)}</SectionLabel>
          <div className="text-small text-ink-soft">{text.task.spent(money(task.spent))}</div>
        </div>
        <h2 className="font-display text-heading leading-[30px] font-semibold tracking-title">{task.title}</h2>
        <p className="text-body text-ink-soft">{text.task.mission(task.missionName, lead?.name ?? '')}</p>
        <SegmentBar segments={segments} label={text.task.progressLabel(task.missionName)} className="gap-1 pt-1" />
      </div>

      <div className="flex min-h-0 gap-[22px] pt-1.5">
        <div className="flex w-[310px] shrink-0 flex-col gap-2.5">
          <Monitor>
            <SampleScreen shot={task.live.shot} agent={agent} />
          </Monitor>
          <div className="flex items-center justify-between">
            <span className="text-small text-ink-soft">{text.task.page(task.live.page, task.live.pagesTotal)}</span>
            <Button onClick={() => notConnected(text.actions.watch)}>{text.task.watch}</Button>
          </div>
        </div>

        <div className="flex min-h-0 min-w-0 flex-1 basis-0 flex-col">
          <SectionLabel className="shrink-0 pb-1.5 text-ink-soft">{text.task.justDid(agent.name)}</SectionLabel>
          <ul className="min-h-0 overflow-y-auto">
            {activity.map(entry => (
              <li key={entry.id} className="flex gap-3 border-t border-ink/12 py-[9px] last:pb-0">
                <span className="w-10 shrink-0 text-small leading-5 text-ink-soft">{entry.time}</span>
                <span className="min-w-0 flex-1 text-body">
                  {entry.text}
                  {entry.emphasis && <span className="font-bold"> {entry.emphasis}</span>}
                </span>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </Glass>
  )
}

function TalkBox({ agent, suggestions }: { agent: Agent; suggestions: string[] }) {
  const { notConnected } = useSample()
  const [message, setMessage] = useState('')

  const send = (event: FormEvent) => {
    event.preventDefault()

    if (message.trim()) {
      notConnected(text.actions.send(agent.name))
    }
  }

  return (
    <Glass className="flex shrink-0 flex-col gap-2.5 rounded-dock p-3.5">
      <form
        onSubmit={send}
        className="glass-field flex h-[92px] shrink-0 flex-col justify-between rounded-group pt-4 pr-2.5 pb-2.5 pl-[18px]"
      >
        <input
          value={message}
          onChange={event => setMessage(event.target.value)}
          placeholder={text.talk.placeholder(agent.name)}
          aria-label={text.talk.label(agent.name)}
          className="w-full bg-transparent pr-2 text-body-lg leading-[22px] outline-none"
        />
        <div className="flex items-center justify-between">
          <span className="flex items-center gap-1.5 rounded-field bg-ink/6 py-[3px] pr-2.5 pl-1">
            <Mascot name={agent.mascot} size={24} />
            <span className="text-small font-bold">{agent.name}</span>
          </span>
          <button
            type="submit"
            aria-label={text.talk.send}
            disabled={!message.trim()}
            className="flex size-8 shrink-0 items-center justify-center rounded-full bg-ink text-on-ink hover:bg-ink-soft disabled:cursor-default"
          >
            <IconArrowUp size={16} />
          </button>
        </div>
      </form>
      <ul aria-label={text.talk.suggestions} className="flex flex-wrap gap-2">
        {suggestions.map(suggestion => (
          <li key={suggestion}>
            <button
              type="button"
              onClick={() => notConnected(text.actions.suggestion(suggestion, agent.name))}
              className="glass-chip rounded-field px-3.5 py-2 text-body font-semibold whitespace-nowrap hover:bg-white/50"
            >
              {suggestion}
            </button>
          </li>
        ))}
      </ul>
    </Glass>
  )
}

function About({ agent, about }: { agent: Agent; about: AgentWorkspaceData['about'] }) {
  const { budget } = about

  return (
    <Glass className="flex shrink-0 flex-col px-5 pt-[18px] pb-3">
      <div className="pb-2">
        <CardTitle>{text.about.title(agent.name)}</CardTitle>
      </div>
      <dl className="flex flex-col">
        <Fact label={text.about.model}>{about.model}</Fact>
        <div className="flex flex-col gap-[7px] border-t border-ink/12 pt-[9px] pb-2.5">
          <div className="flex justify-between gap-3">
            <dt className="text-body text-ink-soft">{text.about.budget}</dt>
            <dd className="text-body">
              <span className="font-bold">{money(budget.spentToday)}</span> {text.about.of(money(budget.dailyCap))}
            </dd>
          </div>
          <Meter
            value={budget.spentToday}
            max={budget.dailyCap}
            label={text.about.budgetLabel}
            className="h-1.5 bg-ink/12"
          />
        </div>
        <Fact label={text.about.memberOf}>{about.memberOf.join(' · ')}</Fact>
        <Fact label={text.about.readerOf}>{about.readerOf.join(' · ')}</Fact>
        <Fact label={text.about.tools}>{about.tools.join(' · ')}</Fact>
      </dl>
    </Glass>
  )
}

function Skills({ skills }: { skills: AgentWorkspaceData['skills'] }) {
  const sharer = skills.newSkill && company.agents[skills.newSkill.sharedById]

  return (
    <Glass className="flex shrink-0 flex-col gap-2.5 px-5 pt-[18px] pb-4">
      <div className="flex items-baseline justify-between gap-3">
        <CardTitle>{text.skills.title}</CardTitle>
        <span className="text-small text-ink-soft">{text.skills.count(skills.own.length, skills.sharedCount)}</span>
      </div>
      <ul className="flex flex-wrap gap-1.5">
        {skills.own.map(skill => (
          <li key={skill} className="rounded-[13px] bg-white/60 px-3 py-[5px] text-small font-semibold">
            {skill}
          </li>
        ))}
      </ul>
      {skills.newSkill && (
        <div className="flex items-start gap-2 border-t border-ink/12 pt-2.5">
          <IconSparkle size={16} className="text-signal-deep" />
          <p className="min-w-0 flex-1 text-body">
            <span className="font-bold">{text.skills.newSkill}</span>{' '}
            {text.skills.sharedBy(skills.newSkill.skill, sharer?.name ?? '')}
          </p>
        </div>
      )}
    </Glass>
  )
}

function Finished({ items }: { items: AgentWorkspaceData['finished'] }) {
  return (
    <Glass className="flex min-h-0 flex-1 basis-0 flex-col px-5 pt-[18px] pb-3">
      <div className="shrink-0 pb-2">
        <CardTitle>{text.finished.title}</CardTitle>
      </div>
      <ul className="min-h-0 overflow-y-auto">
        {items.map(item => (
          <li key={item.id} className="flex items-center gap-2.5 border-t border-ink/12 py-[9px]">
            <span className="flex size-6 shrink-0 items-center justify-center rounded-full bg-ink text-on-ink">
              <IconCheck size={13} strokeWidth={2.6} />
            </span>
            <span className="min-w-0 flex-1 text-body font-semibold">{item.name}</span>
            <span className="text-small leading-5 text-ink-soft">{item.when}</span>
          </li>
        ))}
      </ul>
    </Glass>
  )
}
