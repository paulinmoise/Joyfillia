import { type FormEvent, type ReactNode, useState } from 'react'

import { faceOf, type GwizaAgent } from '../agents'
import type { ApprovalRequest, Spend } from '../books/api'
import { budgetReasons, dollars, spentLabel, unpricedReason } from '../books/model'
import { type Answers, useAnswers } from '../books/useAnswers'
import { useApprovals, useSpend } from '../books/useBooks'
import { useNow } from '../clock'
import { goTo, missionPath, openAgentChat, openHireAgent, sendToChiefOfStaff, useAgents } from '../hermes'
import { t } from '../i18n'
import { greeting, liveNow, summaryLine, todayLine, waitingBesides } from '../missionControl'
import type { MissionLine } from '../missions/api'
import { lineLabel, needsOwner, planningStopped } from '../missions/model'
import { useMissions } from '../missions/useMissions'
import { cn } from '../ui/cn'
import { AGENT_BG } from '../ui/components/agentColor'
import { CountBadge, StatusDot } from '../ui/components/Badge'
import { Button } from '../ui/components/Button'
import { Glass } from '../ui/components/Glass'
import { IconArrowUp } from '../ui/components/icons'
import { Mascot } from '../ui/mascots/Mascot'

import { NewMissionDialog } from './NewMissionDialog'

const text = t.missionControl
const missionText = t.missions
const shell = t.shell
const APPROVALS = '/approvals'
const SETTINGS = '/gwizabot-settings'

/** "$0.42 of $2.00 today", or "$0.42 today" when the Company has no Budget. */
function spentLine(spend: Spend): string {
  const budget = spend.budgets.companyPerDay

  const spent = spentLabel(spend.company, spend.unpricedCalls, spend.onPlanCalls)

  return budget === null ? text.status.spentOnly(spent) : text.status.spent(spent, dollars(budget))
}

/** The Owner's home page: what needs them, what is moving, and a box to tell the Chief of Staff what they need. */
export function MissionControl() {
  const { agents, reach } = useAgents()
  // Ticks, so a window left open overnight greets the Owner with the right day.
  const now = new Date(useNow())
  const { waiting: asked, refresh } = useApprovals()
  const { spend } = useSpend()
  const answers = useAnswers(refresh)
  // A request answered here leaves at once; the engine's list catches up at its next refresh.
  const requests = asked.filter(request => !answers.isAnswered(request.id))
  // An Agent is not listed a second time for the request already shown.
  const waiting = waitingBesides(agents, requests)
  const names = Object.fromEntries(agents.map(agent => [agent.id, agent.name]))
  // A used-up Budget, and calls no Budget can count: both are the Owner's to settle in Settings.
  const unpriced = spend ? unpricedReason(spend) : null
  const paused = spend ? [...budgetReasons(spend, names), ...(unpriced ? [unpriced] : [])] : []
  const missions = useMissions()
  // A Mission only the Owner can move on: theirs to decide, failed, or one nobody could plan.
  const missionsNeeding = missions.lines.filter(line => needsOwner(line, now.getTime()))
  const needing = requests.length + waiting.length + paused.length + missionsNeeding.length
  const working = liveNow(agents)
  const chief = agents.find(agent => agent.mascot === 'gwiza')
  // With Agents to show, the greeting, the cards and the message box share the height as on the drawing.
  const staffed = reach === 'ready' && agents.length > 0

  return (
    <div className="canvas-paper flex h-full min-h-0 flex-col overflow-y-auto p-3 pl-1.5 text-ink">
      <header className="flex w-full shrink-0 items-center justify-between pt-1 pr-1 pl-2">
        <Glass className="flex h-[42px] items-center rounded-field px-3.5">
          <span className="text-body font-semibold whitespace-nowrap text-ink-quiet">{todayLine(now)}</span>
        </Glass>
        {reach === 'ready' && agents.length > 0 && (
          <Glass className="flex h-[42px] items-center gap-2 rounded-field pr-1.5 pl-3.5">
            <span className="pr-1 text-small font-semibold whitespace-nowrap text-ink-mid">{text.status.working(working.length)}</span>
            {/* Only an amount that was counted is shown. Until then there is no figure at all. */}
            {spend && (
              <span className="border-l border-ink/12 pr-1 pl-2.5 text-small font-semibold whitespace-nowrap text-ink-mid tabular-nums">
                {spentLine(spend)}
              </span>
            )}
            {needing > 0 && (
              <span className="flex items-center gap-1.5 rounded-tile bg-signal py-[5px] pr-2.5 pl-3 text-small font-bold">
                {text.status.needsYou}
                <CountBadge size={18} tone="ink">
                  {needing}
                </CountBadge>
              </span>
            )}
          </Glass>
        )}
      </header>

      <div
        className={cn(
          'flex w-full flex-1 flex-col items-center gap-6 pt-[34px] pr-1 pl-3',
          staffed ? 'justify-between' : 'justify-start'
        )}
      >
        <div className="flex shrink-0 flex-col items-center gap-1 text-center">
          {/* The Owner's name joins the greeting once setup has asked for it. */}
          <h1 className="font-display text-display font-semibold tracking-display">{greeting(now.getHours(), '')}</h1>
          {reach === 'ready' && <p className="text-lead text-ink-soft">{summaryLine(agents, needing)}</p>}
        </div>

        {reach !== 'ready' ? (
          <Glass className="px-6 py-5" role="status">
            <p className="text-body-lg text-ink-soft">{reach === 'connecting' ? shell.roster.starting : shell.roster.lost}</p>
          </Glass>
        ) : agents.length === 0 ? (
          <Glass className="flex flex-col items-center gap-3 px-8 py-6" level="hero">
            <Mascot mood="idle" name="gwiza" size={72} />
            <Button onClick={openHireAgent} size="md">
              {text.hireFirst}
            </Button>
          </Glass>
        ) : (
          <>
            <div className="flex w-full shrink-0 gap-3.5">
              <NeedsYou
                agents={agents}
                answers={answers}
                missions={missionsNeeding}
                paused={paused}
                requests={requests}
                waiting={waiting}
              />
              <Missions missions={missions} names={names} now={now.getTime()} />
              <Live working={working} />
            </div>
            <Composer chief={chief} />
          </>
        )}
      </div>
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

/** The Missions that are not finished, then today's finished ones, each in one line, and the
 *  button that starts a new one. A list that could not be read is never shown as "no Missions". */
function Missions({ missions, names, now }: { missions: ReturnType<typeof useMissions>; names: Record<string, string>; now: number }) {
  const [starting, setStarting] = useState(false)

  const closeDialog = () => {
    setStarting(false)
    // A Mission started a moment ago is on the list at once, not five seconds later.
    missions.refresh()
  }

  return (
    <Card title={missionText.title} trailing={<Button className="-my-1 ml-auto" onClick={() => setStarting(true)}>{missionText.start}</Button>}>
      {missions.unreachable && missions.known && <p className="text-small font-semibold text-ink-soft">{missionText.stale}</p>}
      {!missions.board && <p className="text-small font-semibold text-ink-soft">{missionText.boardAway}</p>}
      {!missions.known ? (
        missions.unreachable && <p className="border-t border-ink/12 pt-3 text-body text-ink-soft">{missionText.unknown}</p>
      ) : missions.lines.length === 0 ? (
        <p className="border-t border-ink/12 pt-3 text-body text-ink-soft">{missionText.none}</p>
      ) : (
        <ul className={cn('flex max-h-[320px] flex-col overflow-y-auto', missions.unreachable && 'opacity-60')}>
          {missions.lines.map(line => (
            <li className="border-t border-ink/12" key={line.mission.id}>
              <button
                aria-label={missionText.open(line.mission.id)}
                className="flex w-full flex-col gap-0.5 py-3 text-left hover:bg-ink/6"
                onClick={() => goTo(missionPath(line.mission.id))}
                type="button"
              >
                <span className="line-clamp-2 text-body font-bold break-words">{line.mission.sentence}</span>
                <span className={cn('text-small', needsOwner(line, now) || line.waitingReason ? 'font-bold text-ink' : 'text-ink-soft')}>
                  {missionText.line.numbered(line.mission.id, lineLabel(line, names, now))}
                </span>
              </button>
            </li>
          ))}
        </ul>
      )}
      {starting && <NewMissionDialog onClose={closeDialog} />}
    </Card>
  )
}

function NeedsYou({
  agents,
  answers,
  missions,
  paused,
  requests,
  waiting
}: {
  agents: GwizaAgent[]
  answers: Answers
  /** The Missions only the Owner can move on. */
  missions: MissionLine[]
  /** One line per Budget that is used up. */
  paused: string[]
  requests: ApprovalRequest[]
  waiting: GwizaAgent[]
}) {
  const count = paused.length + requests.length + waiting.length + missions.length

  return (
    <Card hero title={text.needsYou.title} trailing={count > 0 && <CountBadge>{count}</CountBadge>}>
      {count === 0 ? (
        <p className="border-t border-line pt-3 text-body text-ink-soft">{text.needsYou.none}</p>
      ) : (
        <ul className="flex flex-col">
          {paused.length > 0 && (
            <li className="flex flex-col items-start gap-2 border-t border-line py-3.5 last:pb-0">
              {paused.map(reason => (
                <p className="text-body-lg leading-[21px] font-bold" key={reason}>
                  {reason}
                </p>
              ))}
              <Button onClick={() => goTo(SETTINGS)}>{text.needsYou.changeBudgets}</Button>
            </li>
          )}
          {requests.map(request => (
            <WaitingRequest
              answers={answers}
              from={agents.find(agent => agent.id === request.agentId)}
              key={request.id}
              request={request}
            />
          ))}
          {waiting.map(agent => (
            <WaitingAgent agent={agent} key={agent.id} />
          ))}
          {missions.map(line => (
            <WaitingMission key={line.mission.id} line={line} />
          ))}
        </ul>
      )}
    </Card>
  )
}

/** Something an Agent wants to send outside the Company: answer it here, or read it in full first. */
function WaitingRequest({ answers, from, request }: { answers: Answers; from: GwizaAgent | undefined; request: ApprovalRequest }) {
  const busy = answers.isBusy(request.id)

  return (
    <li className="flex items-start gap-3 border-t border-line py-3.5 last:pb-0">
      <Mascot mood="waiting" name={from?.mascot ?? faceOf(request.agentId)} size={44} />
      <div className="flex min-w-0 flex-1 flex-col gap-2">
        <div className="flex flex-col gap-0.5">
          <div className="text-body-lg leading-[21px] font-bold">{text.needsYou.asks(from?.name ?? request.agentId)}</div>
          <div className="line-clamp-2 text-small break-words text-ink-quiet">{request.summary}</div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button disabled={busy} onClick={() => answers.answer(request, 'once')}>
            {text.needsYou.approve}
          </Button>
          <Button disabled={busy} onClick={() => answers.answer(request, 'deny')} variant="outline">
            {text.needsYou.decline}
          </Button>
          <button className="px-1 text-small font-bold underline decoration-1" onClick={() => goTo(APPROVALS)} type="button">
            {text.needsYou.read}
          </button>
        </div>
        {answers.hasFailed(request.id) && (
          <p className="text-small font-semibold text-stop-ink" role="alert">
            {t.approvals.detail.failed}
          </p>
        )}
      </div>
    </li>
  )
}

/** A Mission that is the Owner's to decide, or that cannot go on by itself. Its page is where the Owner acts. */
function WaitingMission({ line }: { line: MissionLine }) {
  const { mission } = line
  const words = missionText.needsYou

  return (
    <li className="flex flex-col items-start gap-2 border-t border-line py-3.5 last:pb-0">
      <div className="flex flex-col gap-0.5">
        <div className="text-body-lg leading-[21px] font-bold">
          {mission.state === 'for_owner'
            ? words.forOwner(mission.id)
            : planningStopped(mission)
              ? words.planningStopped(mission.id)
              : mission.state === 'failed'
                ? words.failed(mission.id)
                : words.noPlanYet(mission.id)}
        </div>
        <div className="line-clamp-2 text-small break-words text-ink-quiet">{mission.sentence}</div>
      </div>
      <Button onClick={() => goTo(missionPath(mission.id))}>{words.open}</Button>
    </li>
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
      <Mascot mood="waiting" name={agent.mascot} size={44} />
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
              <Mascot mood="working" name={agent.mascot} size={32} />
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
            className="flex size-8 shrink-0 items-center justify-center rounded-full bg-ink text-on-ink hover:bg-ink-soft disabled:cursor-default"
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
