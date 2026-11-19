import { type FormEvent, type ReactNode, useState } from 'react'

import { AGENT_BG } from '@/components/agentColor'
import { CountBadge, StatusDot } from '@/components/Badge'
import { Button } from '@/components/Button'
import { Segmented } from '@/components/Controls'
import { Glass } from '@/components/Glass'
import {
  IconArrowUp,
  IconCalendar,
  IconChevronDown,
  IconDoc,
  IconMail,
  IconMic,
  IconPlus,
  IconSearch,
  IconSparkle,
  IconSun
} from '@/components/icons'
import { Monitor } from '@/components/Monitor'
import { type Segment, SegmentBar } from '@/components/Progress'
import { SampleScreen } from '@/components/SampleScreen'
import { company, missionControl as data } from '@/data'
import { t } from '@/i18n'
import { money } from '@/i18n/format'
import { Mascot } from '@/mascots/Mascot'
import { StatusPill } from '@/shell/Page'
import { useSample } from '@/shell/sample'

const text = t.missionControl

type View = 'today' | 'plan'

export function MissionControl() {
  const [view, setView] = useState<View>('today')
  const { notConnected } = useSample()

  const changeView = (next: View) => {
    if (next === 'plan') {
      // The Plan view has not been designed yet.
      notConnected(text.actions.plan)

      return
    }

    setView(next)
  }

  return (
    // Taller than the other screens: the three cards carry a 16:9 live view.
    <div className="screen-frame flex flex-col items-center justify-between [--screen-min:800px]">
      <header className="flex w-full shrink-0 items-center justify-between pt-1 pr-1 pl-2">
        <Glass className="flex h-[42px] items-center gap-2.5 rounded-field pr-[5px] pl-3.5">
          <span className="text-body font-semibold whitespace-nowrap text-muted">{data.today}</span>
          <Segmented
            label={text.views.label}
            value={view}
            onChange={changeView}
            items={[
              { id: 'today', label: text.views.today, icon: <IconSun size={14} /> },
              { id: 'plan', label: text.views.plan, icon: <IconCalendar size={14} /> }
            ]}
          />
        </Glass>
        <StatusPill />
      </header>

      <div className="flex w-full flex-1 flex-col items-center justify-between pt-[34px] pr-1 pl-3">
        <div className="flex flex-col items-center gap-1">
          <h1 className="font-display text-display font-semibold tracking-display">{data.greeting}</h1>
          <p className="text-lead text-ink-soft">{data.summary}</p>
        </div>

        <div className="flex w-full gap-3.5">
          <NeedsYou />
          <Missions />
          <LiveAndBrain />
        </div>

        <Composer />
      </div>
    </div>
  )
}

function CardTitle({ children }: { children: ReactNode }) {
  return <h2 className="font-display text-title font-semibold">{children}</h2>
}

function NeedsYou() {
  const { notConnected } = useSample()

  return (
    <Glass level="hero" className="flex min-w-0 flex-1 basis-0 flex-col px-5 pt-[18px] pb-2">
      <div className="flex items-center gap-2 pb-2">
        <CardTitle>{text.needsYou.title}</CardTitle>
        <CountBadge>{data.needsYou.length}</CountBadge>
      </div>
      {data.needsYou.map(item => (
        <div key={item.id} className="flex items-start gap-3 border-t border-line py-3.5">
          <Mascot name={company.agents[item.agentId].mascot} size={44} />
          <div className="flex min-w-0 flex-1 flex-col gap-2">
            <div className="flex flex-col gap-0.5">
              <div className="text-body-lg leading-[21px] font-bold">{item.title}</div>
              <div className="text-small text-muted">{item.detail}</div>
            </div>
            <div className="flex gap-2">
              <Button onClick={() => notConnected(text.actions.approve(item.title))}>{text.needsYou.approve}</Button>
              <Button variant="outline" onClick={() => notConnected(text.actions.look(item.title))}>
                {item.lookLabel}
              </Button>
            </div>
          </div>
        </div>
      ))}
    </Glass>
  )
}

function Missions() {
  const { missions } = data

  return (
    <Glass className="flex min-w-0 flex-1 basis-0 flex-col gap-3 px-5 pt-[18px] pb-4">
      <div className="flex items-center justify-between">
        <CardTitle>{text.missions.title}</CardTitle>
        <div className="flex items-center gap-1.5 text-small font-semibold text-ink-soft">
          <StatusDot className="bg-ok" />
          {text.missions.working(missions.working)}
        </div>
      </div>

      <div className="flex shrink-0 flex-col gap-[9px] border-t border-ink/12 pt-3 pb-0.5">
        <div className="flex items-baseline justify-between">
          <div className="text-strong font-bold">{text.missions.running(missions.running.length)}</div>
          <div className="text-small text-muted">{money(missions.spent)}</div>
        </div>
        {missions.running.map(mission => {
          const segments: Segment[] = Array.from({ length: mission.tasksTotal }, (_, i) => {
            if (i < mission.tasksDone) {
              return 'done'
            }

            return i === mission.tasksDone && mission.activeAgentId
              ? { active: AGENT_BG[company.agents[mission.activeAgentId].mascot] }
              : 'todo'
          })

          return (
            <div key={mission.id} className="flex flex-col gap-[5px]">
              <div className="flex justify-between text-small">
                <span className="font-semibold">{mission.name}</span>
                <span className="text-muted">{text.missions.progress(mission.tasksDone, mission.tasksTotal)}</span>
              </div>
              <SegmentBar segments={segments} label={text.missions.progressLabel(mission.name)} />
            </div>
          )
        })}
      </div>

      <div className="flex flex-col gap-2 border-t border-ink/12 pt-3">
        <div className="flex items-baseline justify-between">
          <div className="text-body-lg font-bold">{text.missions.upNext}</div>
          <div className="text-small text-ink-soft">{text.missions.queued(missions.queued)}</div>
        </div>
        {missions.upNext.map(item => (
          <div key={item.id} className="flex justify-between">
            <span className="text-body">{item.name}</span>
            <span className="text-small leading-5 text-ink-soft">{item.when}</span>
          </div>
        ))}
      </div>
    </Glass>
  )
}

function LiveAndBrain() {
  const { notConnected } = useSample()
  const agent = company.agents[data.live.agentId]

  return (
    <Glass className="flex min-w-0 flex-1 basis-0 flex-col gap-3 px-5 pt-[18px] pb-4">
      <div className="flex items-center gap-2">
        <div className="flex-1">
          <CardTitle>{text.live.title}</CardTitle>
        </div>
        <button
          type="button"
          className="text-small font-bold underline decoration-1 underline-offset-2"
          onClick={() => notConnected(text.actions.watch)}
        >
          {text.live.watch}
        </button>
      </div>

      <Monitor>
        <SampleScreen shot={data.live.shot} agent={agent} />
      </Monitor>

      <div className="flex items-start gap-2">
        <StatusDot className="bg-info-deep" />
        <p className="flex-1 text-body">
          <span className="font-bold">{agent.name}</span> {data.live.doing}
        </p>
      </div>

      <div className="flex flex-col gap-2 border-t border-ink/12 pt-3">
        <div className="flex items-baseline justify-between">
          <div className="text-body-lg font-bold">{text.live.brainToday}</div>
          <div className="text-small text-ink-soft">
            {text.live.brainSummary(data.brainToday.newMemories, data.brainToday.conflicts)}
          </div>
        </div>
        <div className="flex items-start gap-2">
          <IconSparkle size={16} className="text-signal-deep" />
          <p className="flex-1 text-body">
            <span className="font-bold">{text.live.newSkill}</span> {data.brainToday.newSkill}
          </p>
        </div>
      </div>
    </Glass>
  )
}

function Composer() {
  const { notConnected } = useSample()
  const [message, setMessage] = useState('')
  const chief = company.agents[company.chiefOfStaffId]

  const send = (event: FormEvent) => {
    event.preventDefault()

    if (message.trim()) {
      notConnected(text.actions.send(chief.name))
    }
  }

  const shortcuts = [
    { label: text.composer.shortcuts.research, icon: <IconSearch /> },
    { label: text.composer.shortcuts.report, icon: <IconDoc /> },
    { label: text.composer.shortcuts.inbox, icon: <IconMail /> },
    { label: text.composer.shortcuts.hire, icon: <IconPlus /> }
  ]

  return (
    <Glass level="hero" className="flex w-[800px] max-w-full flex-col gap-2.5 rounded-dock p-3.5">
      <form
        onSubmit={send}
        className="glass-field flex h-[92px] shrink-0 flex-col justify-between rounded-group pt-4 pr-2.5 pb-2.5 pl-[18px]"
      >
        <input
          value={message}
          onChange={event => setMessage(event.target.value)}
          placeholder={text.composer.placeholder(chief.name)}
          aria-label={text.composer.label(chief.name)}
          className="w-full bg-transparent pr-2 text-body-lg leading-[22px] outline-none"
        />
        <div className="flex items-center justify-between">
          <button
            type="button"
            aria-label={text.composer.chooseAgent}
            onClick={() => notConnected(text.actions.pick)}
            className="flex items-center gap-1.5 rounded-field bg-ink/6 py-[3px] pr-2.5 pl-1 hover:bg-ink/12"
          >
            <Mascot name={chief.mascot} size={24} />
            <span className="text-small font-bold">{chief.name}</span>
            <IconChevronDown size={14} className="text-muted" />
          </button>
          <div className="flex items-center gap-2.5">
            <button
              type="button"
              aria-label={text.composer.chooseModel}
              onClick={() => notConnected(text.actions.pick)}
              className="flex items-center gap-1 rounded-tile bg-ink/6 py-[3px] pr-2 pl-2.5 text-caption leading-[18px] font-bold hover:bg-ink/12"
            >
              {data.composer.model}
              <IconChevronDown size={12} strokeWidth={2.4} className="text-muted" />
            </button>
            <button
              type="button"
              aria-label={text.composer.speak}
              onClick={() => notConnected(text.actions.pick)}
              className="rounded-tile text-ink-mid hover:text-ink"
            >
              <IconMic />
            </button>
            <button
              type="submit"
              aria-label={text.composer.send}
              disabled={!message.trim()}
              className="flex size-8 shrink-0 items-center justify-center rounded-full bg-ink text-on-ink hover:bg-ink-soft disabled:cursor-default"
            >
              <IconArrowUp size={16} />
            </button>
          </div>
        </div>
      </form>
      <div className="flex gap-2.5">
        {shortcuts.map(shortcut => (
          <button
            key={shortcut.label}
            type="button"
            onClick={() => notConnected(text.actions.shortcut(shortcut.label))}
            className="glass-chip flex items-center gap-2 rounded-field py-2.5 pr-4 pl-3 text-body font-semibold whitespace-nowrap hover:bg-white/50"
          >
            {shortcut.icon}
            {shortcut.label}
          </button>
        ))}
      </div>
    </Glass>
  )
}
