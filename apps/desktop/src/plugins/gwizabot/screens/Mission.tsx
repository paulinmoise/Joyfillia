import { type ReactNode, useState } from 'react'

import { faceOf, type GwizaAgent } from '../agents'
import { useNow } from '../clock'
import { decideMission, goTo, openAgentChat, useAgents, useMissionId } from '../hermes'
import { t } from '../i18n'
import { type MissionPage, missionsApi, type MissionTask, saidWhy, type Verdict } from '../missions/api'
import {
  canDecide,
  canStop,
  costLabel,
  handedBack,
  lineLabel,
  pageLine,
  planningStopped,
  planOverdue,
  taskLabel,
  verdictLabel
} from '../missions/model'
import { useMission } from '../missions/useMissions'
import { cn } from '../ui/cn'
import { SectionLabel, Tag, type TagTone } from '../ui/components/Badge'
import { Button } from '../ui/components/Button'
import { Glass } from '../ui/components/Glass'
import { Mascot } from '../ui/mascots/Mascot'

const text = t.missions
const HOME = '/mission-control'
const SETTINGS = '/gwizabot-settings'

type Who = Pick<GwizaAgent, 'mascot' | 'name'>

/** An Agent as the Owner knows it. One that has left is shown by its id. */
function who(agentId: string, agents: GwizaAgent[]): Who {
  const agent = agents.find(candidate => candidate.id === agentId)

  return { name: agent?.name ?? agentId, mascot: agent?.mascot ?? faceOf(agentId) }
}

/** The last part of a path, whichever way its slashes lean. */
function fileName(path: string): string {
  return path.split(/[\\/]/).filter(Boolean).at(-1) ?? path
}

function taskTone(task: MissionTask): TagTone {
  switch (task.now?.status) {
    case 'done':
      return 'ok'

    case 'running':
      return 'info'

    case 'failed':
      return 'ink'

    case 'paused':
      return 'signal'

    default:
      return 'quiet'
  }
}

/** One Mission: what was asked, its Plan, each Task with what it handed back, the Review, the
 *  Owner's call, and what it cost so far. */
export function Mission() {
  const id = useMissionId()
  const { page, missing, unreachable, refresh, show } = useMission(id)
  const { agents } = useAgents()
  // Ticks, so a Mission left open says by itself when its Plan is taking too long.
  const now = useNow()

  if (!page) {
    return (
      <Frame>
        <Glass className="self-start px-6 py-5" role="status">
          <p className="text-body-lg text-ink-soft">{missing ? text.missing : unreachable ? text.unknown : text.loading}</p>
        </Glass>
      </Frame>
    )
  }

  const { mission } = page
  const names = Object.fromEntries(agents.map(agent => [agent.id, agent.name]))
  const lead = who(mission.lead, agents)
  const stoppedPlanning = planningStopped(mission)
  const overdue = planOverdue(mission, now)

  return (
    <Frame>
      {unreachable && <Notice>{text.stale}</Notice>}
      {!page.board && <Notice>{text.boardAway}</Notice>}

      <Glass className={cn('flex flex-col gap-3.5 px-6 pt-[22px] pb-5', unreachable && 'opacity-60')} level="hero">
        <div className="flex flex-wrap items-center gap-2.5">
          <SectionLabel className="text-ink-soft">{text.number(mission.id)}</SectionLabel>
          <Tag data-testid="mission-state" tone={mission.state === 'for_owner' || page.waitingReason ? 'signal' : 'ink'}>
            {lineLabel(pageLine(page), names, now)}
          </Tag>
        </div>
        <h1 className="font-display text-heading font-semibold tracking-title break-words">{mission.sentence}</h1>
        <dl className="flex flex-col">
          {mission.finishLine && <Fact label={text.page.finishLine}>{mission.finishLine}</Fact>}
          <Fact label={text.page.cost}>
            {/* Only what was counted. A call with no amount is named, never shown as $0.00. */}
            <span className="tabular-nums" data-testid="mission-cost">
              {costLabel(page.cost, mission.state)}
            </span>
          </Fact>
        </dl>
        <p className="flex items-center gap-2 text-body text-ink-soft">
          <Mascot name={lead.mascot} size={24} />
          {text.page.lead(lead.name)}
        </p>

        {page.waitingReason === 'budget' && (
          <div className="flex flex-wrap items-center gap-3 rounded-row bg-signal/40 px-3.5 py-2.5">
            <p className="min-w-0 flex-1 text-body font-semibold">{text.page.budget}</p>
            <Button onClick={() => goTo(SETTINGS)}>{text.page.changeBudgets}</Button>
          </div>
        )}
        {mission.state === 'failed' && <p className="text-body font-semibold">{text.page.failed}</p>}
        {mission.state === 'accepted' && <p className="text-body font-semibold">{text.page.accepted(lead.name)}</p>}
        {/* A Mission that was sent back still shows its earlier Tasks below, so what its new Plan is doing is said here. */}
        {mission.state === 'sent_back' && (
          <div className="flex flex-col gap-1.5">
            <p className="text-body font-semibold">{stoppedPlanning ? text.page.planningStopped(lead.name) : text.page.sentBack(lead.name)}</p>
            {mission.planRefusal && <p className="text-body break-words">{text.page.refused(mission.planRefusal)}</p>}
          </div>
        )}

        <Actions
          leadName={lead.name}
          onChanged={refresh}
          onStopped={show}
          page={page}
          reviewerName={who(mission.reviewer, agents).name}
        />
      </Glass>

      <div className={cn('flex flex-col gap-2.5', unreachable && 'opacity-60')}>
        <SectionLabel className="px-1 text-ink-soft">{text.page.tasks}</SectionLabel>
        {page.tasks.length === 0 ? (
          <Glass className="flex flex-col gap-2 px-5 py-4">
            {/* Only a Mission that is being planned has a Lead writing its Plan: never one that was stopped. */}
            <p className="text-body-lg text-ink-soft">
              {mission.state !== 'planning'
                ? text.page.neverPlanned
                : stoppedPlanning
                  ? text.page.planningStopped(lead.name)
                  : overdue
                    ? text.page.noPlanYet(lead.name)
                    : text.page.noPlan(lead.name)}
            </p>
            {mission.planRefusal && <p className="text-body font-semibold break-words">{text.page.refused(mission.planRefusal)}</p>}
            {overdue && (
              <Button className="self-start" onClick={() => void openAgentChat(mission.lead).catch(() => {})} variant="outline">
                {text.page.openConversation(lead.name)}
              </Button>
            )}
          </Glass>
        ) : (
          <ul aria-label={text.page.tasks} className="flex flex-col gap-2.5">
            {page.tasks.map(task => (
              <TaskRow by={who(task.agent, agents)} key={task.position} task={task} />
            ))}
          </ul>
        )}
      </div>

      {page.review && <Review by={who(page.review.agent, agents)} review={page.review} verdict={page.verdict} />}

      {/* What a Mission that was sent back did before: kept, and never counted as the work going on now. */}
      {page.earlier.map(before => (
        <section aria-label={text.page.earlier(before.round)} className="flex flex-col gap-2.5 opacity-80" key={before.round} role="region">
          <SectionLabel className="px-1 text-ink-soft">{text.page.earlier(before.round)}</SectionLabel>
          <ul className="flex flex-col gap-2.5">
            {before.tasks.map(task => (
              <TaskRow by={who(task.agent, agents)} key={task.position} task={task} />
            ))}
          </ul>
          {before.review && <Review by={who(before.review.agent, agents)} review={before.review} verdict={before.verdict} />}
        </section>
      ))}
    </Frame>
  )
}

function Frame({ children }: { children: ReactNode }) {
  return (
    <div className="canvas-paper flex h-full min-h-0 flex-col gap-3.5 overflow-y-auto p-3 pl-1.5 text-ink">
      <div className="shrink-0 px-1 pt-1">
        <button className="text-body font-bold underline decoration-1" onClick={() => goTo(HOME)} type="button">
          {text.back}
        </button>
      </div>
      {children}
    </div>
  )
}

function Notice({ children }: { children: ReactNode }) {
  return (
    <p className="shrink-0 px-2 text-body font-semibold text-ink-soft" role="status">
      {children}
    </p>
  )
}

function Fact({ children, label }: { children: ReactNode; label: string }) {
  return (
    <div className="flex gap-3 border-t border-ink/12 py-[9px] last:pb-0">
      <dt className="w-24 shrink-0 text-body text-ink-soft">{label}</dt>
      <dd className="min-w-0 flex-1 text-body break-words">{children}</dd>
    </div>
  )
}

/** Accept and Send back while it is the Owner's to decide; Stop until the Mission is finished.
 *  Each is asked of the engine once, and Stop only after the Owner said so a second time. */
function Actions({
  leadName,
  onChanged,
  onStopped,
  page,
  reviewerName
}: {
  leadName: string
  onChanged: () => void
  onStopped: (page: MissionPage) => void
  page: MissionPage
  reviewerName: string
}) {
  const [busy, setBusy] = useState<'accept' | 'send-back' | 'stop' | null>(null)
  const [confirming, setConfirming] = useState<'send-back' | 'stop' | null>(null)
  const [error, setError] = useState<null | string>(null)
  const decidable = canDecide(page)
  const stoppable = canStop(page)

  if (!decidable && !stoppable) {
    return null
  }

  const decide = (call: 'accept' | 'send-back') => {
    if (busy) {
      return
    }

    setError(null)
    setBusy(call)
    void decideMission(page.mission, call, leadName)
      .then(done => {
        if (!done.ok) {
          setError(done.refused ?? text.actions.failed)
        } else if (!done.delivered) {
          // The decision is kept. Still on this page means the Lead's conversation never opened.
          setError(text.actions.notDelivered(leadName))
        }
      })
      // Whatever happened, the page is read again: another window may have decided meanwhile.
      .finally(() => {
        setBusy(null)
        setConfirming(null)
        onChanged()
      })
  }

  const stop = () => {
    if (busy) {
      return
    }

    setError(null)
    setBusy('stop')
    missionsApi
      .stop(page.mission.id)
      .then(onStopped)
      .catch(failure => setError(saidWhy(failure) ?? text.actions.failed))
      .finally(() => {
        setBusy(null)
        setConfirming(null)
      })
  }

  return (
    <div className="flex flex-col gap-2.5 border-t border-ink/12 pt-3.5">
      {confirming === 'stop' ? (
        <div className="flex flex-col gap-2.5">
          <p className="text-body font-semibold">{text.actions.confirmStop}</p>
          <div className="flex flex-wrap items-center gap-2.5">
            <Button disabled={busy !== null} onClick={stop} size="md">
              {busy === 'stop' ? text.actions.working : text.actions.stopNow}
            </Button>
            <Button disabled={busy !== null} onClick={() => setConfirming(null)} size="md" variant="outline">
              {text.actions.keep}
            </Button>
          </div>
        </div>
      ) : confirming === 'send-back' ? (
        // Asked first: a new Plan means new Tasks, and those are paid for.
        <div className="flex flex-col gap-2.5">
          <p className="text-body font-semibold">{text.actions.confirmSendBack(leadName)}</p>
          <div className="flex flex-wrap items-center gap-2.5">
            <Button disabled={busy !== null} onClick={() => decide('send-back')} size="md">
              {busy === 'send-back' ? text.actions.working : text.actions.sendBackNow}
            </Button>
            <Button disabled={busy !== null} onClick={() => setConfirming(null)} size="md" variant="outline">
              {text.actions.notNow}
            </Button>
          </div>
        </div>
      ) : (
        // What the reviewer said sits right above the Owner's call: it is what the call is about.
        <div aria-label={decidable ? text.page.reviewOf(reviewerName) : undefined} className="flex flex-col gap-3" role={decidable ? 'group' : undefined}>
          {decidable && page.verdict && (
            <div className="flex flex-col gap-1.5">
              <div className="flex flex-wrap items-center gap-2">
                <SectionLabel>{text.page.reviewOf(reviewerName)}</SectionLabel>
                <Tag tone={page.verdict.passes ? 'ok' : page.verdict.passes === false ? 'signal' : 'quiet'}>{verdictLabel(page.verdict)}</Tag>
              </div>
              <p className={cn('max-h-[110px] overflow-y-auto text-body break-words whitespace-pre-wrap', !page.verdict.reasons && 'text-ink-soft')}>
                {page.verdict.reasons || text.page.noReasons}
              </p>
            </div>
          )}
          <div className="flex flex-wrap items-center gap-2.5">
            {decidable && (
              <>
                <Button disabled={busy !== null} onClick={() => decide('accept')} size="lg">
                  {busy === 'accept' ? text.actions.working : text.actions.accept}
                </Button>
                <Button disabled={busy !== null} onClick={() => setConfirming('send-back')} size="lg" variant="outline">
                  {text.actions.sendBack}
                </Button>
              </>
            )}
            {stoppable && (
              <Button className="ml-auto" disabled={busy !== null} onClick={() => setConfirming('stop')} size="md" variant="outline">
                {text.actions.stop}
              </Button>
            )}
          </div>
        </div>
      )}
      {error && (
        <p className="text-small font-semibold text-stop-ink" role="alert">
          {error}
        </p>
      )}
    </div>
  )
}

function TaskRow({ by, task }: { by: Who; task: MissionTask }) {
  const handed = handedBack(task)
  const files = task.now?.files ?? []

  return (
    <li aria-label={task.title}>
      <Glass className="flex items-start gap-3.5 px-5 py-4">
        <Mascot name={by.mascot} size={42} />
        <div className="flex min-w-0 flex-1 flex-col gap-2">
          <div className="flex flex-wrap items-center gap-2">
            <SectionLabel>{text.page.task(task.position)}</SectionLabel>
            <Tag tone={taskTone(task)}>{taskLabel(task)}</Tag>
            {task.after.length > 0 && <span className="text-small text-ink-quiet">{text.page.after(task.after)}</span>}
          </div>
          <div className="flex flex-col gap-0.5">
            <h3 className="text-body-lg leading-[21px] font-bold break-words">{task.title}</h3>
            <p className="text-small text-ink-soft">{by.name}</p>
          </div>
          <dl className="flex flex-col">
            <Fact label={text.page.what}>
              <span className="block max-h-[120px] overflow-y-auto whitespace-pre-wrap">{task.what}</span>
            </Fact>
            <Fact label={text.page.finishLine}>{task.finishLine}</Fact>
            {task.now?.status === 'done' && (
              <Fact label={text.page.handedBack}>
                {handed ? (
                  <span className="block max-h-[220px] overflow-y-auto whitespace-pre-wrap">{handed}</span>
                ) : (
                  <span className="text-ink-soft">{text.page.nothingHandedBack}</span>
                )}
              </Fact>
            )}
            {/* What a failed or paused Task said for itself, when it said anything. */}
            {task.now && task.now.status !== 'done' && handed && (
              <Fact label={text.page.handedBack}>
                <span className="block max-h-[120px] overflow-y-auto whitespace-pre-wrap">{handed}</span>
              </Fact>
            )}
            {files.length > 0 && (
              <Fact label={text.page.files}>
                <span className="flex flex-col gap-0.5">
                  {files.map(path => (
                    <span className="font-semibold break-all" key={path} title={path}>
                      {fileName(path)}
                    </span>
                  ))}
                </span>
              </Fact>
            )}
          </dl>
        </div>
      </Glass>
    </li>
  )
}

/** The Review: who does it, and once it has ended, the verdict and the reasons. A verdict
 *  nobody can read is said to be that, never shown as a pass. */
function Review({ by, review, verdict }: { by: Who; review: MissionTask; verdict: null | Verdict }) {

  return (
    <section aria-label={text.page.reviewBy(by.name)} className="flex flex-col gap-2.5" role="region">
      <SectionLabel className="px-1 text-ink-soft">{text.page.review}</SectionLabel>
      <Glass className="flex items-start gap-3.5 px-5 py-4">
        <Mascot name={by.mascot} size={42} />
        <div className="flex min-w-0 flex-1 flex-col gap-2">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="text-body-lg leading-[21px] font-bold">{text.page.reviewBy(by.name)}</h3>
            {verdict ? (
              <Tag tone={verdict.passes ? 'ok' : verdict.passes === false ? 'signal' : 'quiet'}>{verdictLabel(verdict)}</Tag>
            ) : (
              <Tag tone={taskTone(review)}>{taskLabel(review)}</Tag>
            )}
          </div>
          {verdict && (
            <p className={cn('max-h-[260px] overflow-y-auto text-body break-words whitespace-pre-wrap', !verdict.reasons && 'text-ink-soft')}>
              {verdict.reasons || text.page.noReasons}
            </p>
          )}
        </div>
      </Glass>
    </section>
  )
}
