import { type FormEvent, type ReactNode, useState } from 'react'

import type { GwizaAgent } from '../agents'
import { useNow } from '../clock'
import { openAgentChat, openHireAgent, sendToChiefOfStaff, useAgents } from '../hermes'
import { t } from '../i18n'
import { greeting, liveNow, needsYou, summaryLine, todayLine } from '../missionControl'
import { cn } from '../ui/cn'
import { AGENT_BG } from '../ui/components/agentColor'
import { CountBadge, StatusDot } from '../ui/components/Badge'
import { Button } from '../ui/components/Button'
import { Glass } from '../ui/components/Glass'
import { IconArrowUp } from '../ui/components/icons'
import { Mascot } from '../ui/mascots/Mascot'

const text = t.missionControl
const shell = t.shell

/** The Owner's home page: what needs them, what is moving, and a box to tell the Chief of Staff what they need. */
export function MissionControl() {
  const { agents, reach } = useAgents()
  // Ticks, so a window left open overnight greets the Owner with the right day.
  const now = new Date(useNow())
  const waiting = needsYou(agents)
  const working = liveNow(agents)
  const chief = agents.find(agent => agent.mascot === 'gwiza')

  return (
    <div className="flex h-full min-h-0 flex-col items-center gap-6 overflow-y-auto bg-canvas p-3 pl-1.5 text-ink">
      <header className="flex w-full shrink-0 items-center justify-between">
        <Glass className="flex h-[42px] items-center rounded-field px-3.5">
          <span className="text-body font-semibold whitespace-nowrap text-ink-quiet">{todayLine(now)}</span>
        </Glass>
        {reach === 'ready' && agents.length > 0 && (
          <Glass className="flex h-[42px] items-center gap-2 rounded-field pr-1.5 pl-3.5">
            <span className="pr-1 text-small font-semibold whitespace-nowrap text-ink-mid">{text.status.working(working.length)}</span>
            {waiting.length > 0 && (
              <span className="flex items-center gap-1.5 rounded-tile bg-signal py-[5px] pr-2.5 pl-3 text-small font-bold">
                {text.status.needsYou}
                <CountBadge size={18} tone="ink">
                  {waiting.length}
                </CountBadge>
              </span>
            )}
          </Glass>
        )}
      </header>

      <div className="flex shrink-0 flex-col items-center gap-1 pt-2 text-center">
        {/* The Owner's name joins the greeting once setup has asked for it. */}
        <h1 className="font-display text-display font-semibold tracking-display">{greeting(now.getHours(), '')}</h1>
        {reach === 'ready' && <p className="text-lead text-ink-soft">{summaryLine(agents)}</p>}
      </div>

      {reach !== 'ready' ? (
        <Glass className="px-6 py-5" role="status">
          <p className="text-body-lg text-ink-soft">{reach === 'connecting' ? shell.roster.starting : shell.roster.lost}</p>
        </Glass>
      ) : agents.length === 0 ? (
        <Glass className="flex flex-col items-center gap-3 px-8 py-6" level="hero">
          <Mascot name="gwiza" size={72} />
          <Button onClick={openHireAgent} size="md">
            {text.hireFirst}
          </Button>
        </Glass>
      ) : (
        <>
          <div className="flex w-full shrink-0 gap-3.5">
            <NeedsYou waiting={waiting} />
            <Card title={text.missions.title}>
              <p className="border-t border-ink/12 pt-3 text-body text-ink-soft">{text.missions.later}</p>
            </Card>
            <Live working={working} />
          </div>
          <div className="min-h-0 flex-1" />
          <Composer chief={chief} />
        </>
      )}
    </div>
  )
}

function Card({ children, hero, title, trailing }: { children: ReactNode; hero?: boolean; title: string; trailing?: ReactNode }) {
  return (
    <Glass className="flex min-w-0 flex-1 basis-0 flex-col gap-3 px-5 pt-[18px] pb-4" level={hero ? 'hero' : 'panel'}>
      <section className="flex flex-col gap-3">
        <div className="flex items-center gap-2">
          <h2 className="font-display text-title font-semibold">{title}</h2>
          {trailing}
        </div>
        {children}
      </section>
    </Glass>
  )
}

function NeedsYou({ waiting }: { waiting: GwizaAgent[] }) {
  return (
    <Card hero title={text.needsYou.title} trailing={waiting.length > 0 && <CountBadge>{waiting.length}</CountBadge>}>
      {waiting.length === 0 ? (
        <p className="border-t border-line pt-3 text-body text-ink-soft">{text.needsYou.none}</p>
      ) : (
        <ul className="flex flex-col">
          {waiting.map(agent => (
            <WaitingAgent agent={agent} key={agent.id} />
          ))}
        </ul>
      )}
    </Card>
  )
}

function WaitingAgent({ agent }: { agent: GwizaAgent }) {
  const [failed, setFailed] = useState(false)

  const open = () => {
    setFailed(false)
    openAgentChat(agent.id).catch(() => setFailed(true))
  }

  return (
    <li className="flex items-start gap-3 border-t border-line py-3.5 last:pb-0">
      <Mascot name={agent.mascot} size={44} />
      <div className="flex min-w-0 flex-1 flex-col gap-2">
        <div className="flex flex-col gap-0.5">
          <div className="text-body-lg leading-[21px] font-bold">{text.needsYou.waiting(agent.name)}</div>
          {agent.status && <div className="line-clamp-2 text-small text-ink-quiet">{agent.status}</div>}
        </div>
        <div className="flex items-center gap-2.5">
          <Button onClick={open}>{text.needsYou.open}</Button>
          {failed && (
            <span className="text-small font-semibold text-stop-ink" role="alert">
              {shell.roster.openFailed}
            </span>
          )}
        </div>
      </div>
    </li>
  )
}

function Live({ working }: { working: GwizaAgent[] }) {
  return (
    <Card title={text.live.title}>
      {working.length === 0 ? (
        <p className="border-t border-ink/12 pt-3 text-body text-ink-soft">{text.live.none}</p>
      ) : (
        <ul className="flex flex-col">
          {working.map(agent => (
            <li className="flex items-start gap-2.5 border-t border-ink/12 py-3 last:pb-0" key={agent.id}>
              <Mascot name={agent.mascot} size={32} />
              <p className="min-w-0 flex-1 text-body">
                <span className="font-bold">{agent.name}</span>{' '}
                <span className="text-ink-soft">{agent.status || text.live.working}</span>
              </p>
              <StatusDot className={cn('mt-1.5', AGENT_BG[agent.mascot])} />
            </li>
          ))}
        </ul>
      )}
    </Card>
  )
}

function Composer({ chief }: { chief: GwizaAgent | undefined }) {
  const [message, setMessage] = useState('')
  const [failed, setFailed] = useState(false)
  const [sending, setSending] = useState(false)
  const name = chief?.name ?? shell.roster.chiefOfStaff.name
  const ready = message.trim().length > 0 && !sending

  const send = (event: FormEvent) => {
    event.preventDefault()

    if (!ready) {
      return
    }

    setFailed(false)
    setSending(true)
    sendToChiefOfStaff(message.trim())
      .then(() => setMessage(''))
      .catch(() => setFailed(true))
      .finally(() => setSending(false))
  }

  return (
    <Glass className="flex w-[800px] max-w-full shrink-0 flex-col gap-2 rounded-dock p-3.5" level="hero">
      <form
        className="glass-field flex h-[92px] shrink-0 flex-col justify-between rounded-group pt-4 pr-2.5 pb-2.5 pl-[18px]"
        onSubmit={send}
      >
        <input
          aria-label={text.composer.label(name)}
          className="w-full bg-transparent pr-2 text-body-lg leading-[22px] outline-none placeholder:text-placeholder"
          onChange={event => setMessage(event.target.value)}
          placeholder={text.composer.placeholder(name)}
          value={message}
        />
        <div className="flex items-center justify-between">
          <span className="flex items-center gap-1.5 rounded-field bg-ink/6 py-[3px] pr-2.5 pl-1">
            <Mascot name="gwiza" size={24} />
            <span className="text-small font-bold">{name}</span>
          </span>
          <button
            aria-label={text.composer.send}
            className="flex size-8 shrink-0 items-center justify-center rounded-full bg-ink text-on-ink hover:bg-ink-soft disabled:cursor-default disabled:opacity-40"
            disabled={!ready}
            type="submit"
          >
            <IconArrowUp size={16} />
          </button>
        </div>
      </form>
      {failed && (
        <p className="px-2 text-small font-semibold text-stop-ink" role="alert">
          {text.composer.failed}
        </p>
      )}
    </Glass>
  )
}
