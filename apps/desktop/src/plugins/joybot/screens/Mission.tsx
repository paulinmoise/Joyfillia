import { type ReactNode, useState } from 'react'

import { faceOf, type JoyAgent } from '../agents'
import { dollars } from '../books/model'
import { visible } from '../brain/notes'
import { useNow } from '../clock'
import { decideMission, goTo, openAgentChat, useAgents, useMissionId } from '../hermes'
import { t } from '../i18n'
import { type MissionPage, missionsApi, type MissionTask, saidWhy, type Verdict } from '../missions/api'
import {
  canDecide,
  canStop,
  costLabel,
  handedBack,
  isFinished,
  lineLabel,
  pageLine,
  planningStopped,
  planOverdue,
  taskLabel,
  verdictLabel
} from '../missions/model'
import { useMission } from '../missions/useMissions'
import { teamApi, type TeamBudget } from '../team/api'
import { nextBudget } from '../team/budget'
import { cn } from '../ui/cn'
import { AGENT_BG } from '../ui/components/agentColor'
import { SectionLabel, Tag, type TagTone } from '../ui/components/Badge'
import { Button } from '../ui/components/Button'
import { Glass } from '../ui/components/Glass'
import { IconArrowUp, IconDoc } from '../ui/components/icons'
import { type Segment, SegmentBar } from '../ui/components/Progress'
import { Mascot, type MascotMood } from '../ui/mascots/Mascot'

const text = t.missions
const HOME = '/home'
const SETTINGS = '/joybot-settings'

type Who = Pick<JoyAgent, 'mascot' | 'name'>

/** An Agent as the Owner knows it. One that has left is shown by its id. */
function who(agentId: string, agents: JoyAgent[]): Who {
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

/** How the Agent of a Task carries itself: at work, held up, or at rest. */
function taskMood(task: MissionTask): MascotMood {
  return task.now?.status === 'running' ? 'working' : task.now?.status === 'paused' ? 'waiting' : 'idle'
}

/** One segment per Task: ink when done, the Agent's colour while it works, yellow while it waits
 *  for a Budget, and the colour of a stop when it failed. */
function segmentsOf(tasks: MissionTask[], agents: JoyAgent[]): Segment[] {
  return tasks.map(task => {
    switch (task.now?.status) {
      case 'done':
        return 'done'

      case 'running':
        return { active: AGENT_BG[who(task.agent, agents).mascot] }

      case 'paused':
        return { active: 'bg-signal' }

      case 'failed':
        return { active: 'bg-stop-ink' }

      default:
        return 'todo'
    }
  })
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
  // The Boss is at work while a Plan is being written, and waits once the next move is the Owner's.
  const writingPlan = (mission.state === 'planning' || mission.state === 'sent_back') && !stoppedPlanning && !overdue
  const leadMood: MascotMood = writingPlan ? 'working' : mission.state === 'for_owner' || stoppedPlanning || overdue ? 'waiting' : 'idle'
  const tasksDone = page.tasks.filter(task => task.now?.status === 'done').length

  return (
    <Frame>
      {unreachable && <Notice>{text.stale}</Notice>}
      {!page.board && <Notice>{text.boardAway}</Notice>}

      <Glass className={cn('flex flex-col gap-5 px-7 pt-6 pb-6', unreachable && 'opacity-60')} level="hero">
        <div className="flex flex-col gap-5 @[860px]:flex-row @[860px]:gap-7">
          <div className="flex min-w-0 flex-1 flex-col gap-3">
            <div className="flex flex-wrap items-center gap-2.5">
              <SectionLabel className="text-ink-soft">{text.number(mission.id)}</SectionLabel>
              <Tag data-testid="mission-state" tone={mission.state === 'for_owner' || page.waitingReason ? 'signal' : 'ink'}>
                {lineLabel(pageLine(page), names, now)}
              </Tag>
            </div>
            <h1 className="font-display text-heading font-semibold tracking-title text-balance break-words">{mission.sentence}</h1>
            {mission.finishLine && (
              <dl className="flex flex-col gap-0.5">
                <dt className="text-small font-bold text-ink-quiet">{text.page.finishLine}</dt>
                <dd className="max-w-[68ch] text-body-lg leading-[22px] break-words text-ink-soft">{mission.finishLine}</dd>
              </dl>
            )}
          </div>

          <div className="flex shrink-0 flex-wrap items-start gap-x-9 gap-y-4 border-t border-ink/12 pt-4 @[860px]:w-[232px] @[860px]:flex-col @[860px]:flex-nowrap @[860px]:border-t-0 @[860px]:border-l @[860px]:pt-0 @[860px]:pl-7">
            <p className="flex items-center gap-2.5 text-body font-semibold">
              <Mascot mood={leadMood} name={lead.mascot} size={36} />
              {text.page.lead(lead.name)}
            </p>
            {page.tasks.length > 0 && (
              <div className="flex min-w-[168px] flex-col gap-1.5 @[860px]:w-full">
                <p className="text-small text-ink-quiet">{text.line.tasksDone(tasksDone, page.tasks.length)}</p>
                <SegmentBar label={text.page.tasks} segments={segmentsOf(page.tasks, agents)} />
              </div>
            )}
            <dl className="flex flex-col gap-0.5">
              <dt className="text-small text-ink-quiet">{text.page.cost}</dt>
              {/* Only what was counted. A call with no amount is named, never shown as $0.00. */}
              <dd className="text-strong font-bold tabular-nums" data-testid="mission-cost">
                {costLabel(page.cost, mission.state)}
              </dd>
            </dl>
          </div>
        </div>

        {page.team?.budget?.reached && !isFinished(mission.state) ? (
          <MissionBudgetAsks budget={page.team.budget} missionId={mission.id} onRaised={refresh} />
        ) : (
          page.waitingReason === 'budget' && (
            <div className="flex flex-wrap items-center gap-3 rounded-row bg-signal/40 px-4 py-3">
              <p className="min-w-0 flex-1 text-body font-semibold">{text.page.budget}</p>
              <Button onClick={() => goTo(SETTINGS)}>{text.page.changeBudgets}</Button>
            </div>
          )
        )}
        {page.team && !isFinished(mission.state) && <p className="max-w-[76ch] text-body font-semibold">{t.team.missionPage(lead.name)}</p>}
        {mission.state === 'failed' && <p className="text-body font-semibold">{text.page.failed}</p>}
        {mission.state === 'accepted' && <p className="max-w-[76ch] text-body font-semibold">{text.page.accepted(lead.name)}</p>}
        {/* A Mission that was sent back still shows its earlier Tasks below, so what its new Plan is doing is said here. */}
        {mission.state === 'sent_back' && (
          <div className="flex max-w-[76ch] flex-col gap-1.5">
            <p className="text-body font-semibold">{stoppedPlanning ? text.page.planningStopped(lead.name) : text.page.sentBack(lead.name)}</p>
            {mission.planRefusal && <p className="text-body break-words">{text.page.refused(mission.planRefusal)}</p>}
          </div>
        )}

        <Actions leadName={lead.name} onChanged={refresh} onStopped={show} page={page} reviewer={who(mission.reviewer, agents)} />
      </Glass>

      <Glass className={cn('flex flex-col px-7 pt-5 pb-1.5', unreachable && 'opacity-60')}>
        <h2 className="pb-4 font-display text-title font-semibold">{text.page.tasks}</h2>
        {page.tasks.length === 0 ? (
          <div className="flex items-center gap-4 border-t border-ink/12 pt-4 pb-4">
            <Mascot mood={leadMood} name={lead.mascot} size={40} />
            <div className="flex min-w-0 flex-1 flex-col gap-1.5">
              {/* Only a Mission that is being planned has a Boss writing its Plan: never one that was stopped. */}
              <p className="max-w-[72ch] text-body-lg leading-[22px] text-ink-soft">
                {mission.state !== 'planning'
                  ? text.page.neverPlanned
                  : stoppedPlanning
                    ? text.page.planningStopped(lead.name)
                    : overdue
                      ? text.page.noPlanYet(lead.name)
                      : text.page.noPlan(lead.name)}
              </p>
              {mission.planRefusal && <p className="max-w-[72ch] text-body font-semibold break-words">{text.page.refused(mission.planRefusal)}</p>}
              {overdue && (
                <Button className="mt-1 self-start" onClick={() => void openAgentChat(mission.lead).catch(() => {})} variant="outline">
                  {text.page.openConversation(lead.name)}
                </Button>
              )}
            </div>
          </div>
        ) : (
          <ul aria-label={text.page.tasks} className="flex flex-col">
            {page.tasks.map(task => (
              <TaskRow by={who(task.agent, agents)} key={task.position} task={task} />
            ))}
          </ul>
        )}
      </Glass>

      {page.review && (
        <div className={cn(unreachable && 'opacity-60')}>
          <Review by={who(page.review.agent, agents)} review={page.review} verdict={page.verdict} />
        </div>
      )}

      {/* What a Mission that was sent back did before: kept, and never counted as the work going on now. */}
      {page.earlier.map(before => (
        <section aria-label={text.page.earlier(before.round)} className="flex flex-col gap-2.5 pt-2 opacity-80" key={before.round} role="region">
          <SectionLabel className="px-2 text-ink-soft">{text.page.earlier(before.round)}</SectionLabel>
          <Glass className="flex flex-col px-7 py-1.5">
            <ul className="flex flex-col">
              {before.tasks.map((task, index) => (
                <TaskRow by={who(task.agent, agents)} first={index === 0} key={task.position} task={task} />
              ))}
            </ul>
          </Glass>
          {before.review && <Review by={who(before.review.agent, agents)} review={before.review} verdict={before.verdict} />}
        </section>
      ))}
    </Frame>
  )
}

/** The page: the way back on the paper, as on Home, then a column that stays readable
 *  however wide the window is. */
function Frame({ children }: { children: ReactNode }) {
  return (
    <div className="canvas-paper @container flex h-full min-h-0 flex-col overflow-y-auto p-3 pl-1.5 text-ink">
      <header className="flex w-full shrink-0 items-center pt-1 pr-1 pl-2">
        <button
          className="glass flex h-[42px] items-center gap-2 rounded-field pr-4 pl-3 text-body font-semibold text-ink-mid transition-colors hover:bg-white/45 hover:text-ink"
          onClick={() => goTo(HOME)}
          type="button"
        >
          <IconArrowUp className="-rotate-90" size={16} strokeWidth={2.4} />
          {text.back}
        </button>
      </header>
      <div className="mx-auto flex w-full max-w-[1120px] flex-col gap-3.5 pt-4 pr-1 pb-3 pl-3">{children}</div>
    </div>
  )
}

function Notice({ children }: { children: ReactNode }) {
  return (
    <p className="shrink-0 self-start rounded-field border border-white/70 bg-white/50 px-4 py-2.5 text-body font-semibold text-ink-soft" role="status">
      {children}
    </p>
  )
}

/** One line of what a Task was asked: a quiet name and what was said. */
function Asked({ children, label }: { children: ReactNode; label: string }) {
  return (
    <div className="flex flex-col gap-0.5">
      <dt className="text-small font-semibold text-ink-quiet">{label}</dt>
      <dd className="max-w-[72ch] text-body break-words text-ink-soft">{children}</dd>
    </div>
  )
}

function Files({ paths }: { paths: string[] }) {
  return (
    <span className="flex flex-wrap gap-1.5">
      {paths.map(path => (
        <span className="inline-flex items-center gap-1.5 rounded-chip bg-ink/6 px-2 py-1 text-small font-semibold break-all" key={path} title={visible(path)}>
          <IconDoc className="text-ink-quiet" size={14} />
          {visible(fileName(path))}
        </span>
      ))}
    </span>
  )
}

/** Accept and Send back while it is the Owner's to decide; Stop until the Mission is finished.
 *  Each is asked of the engine once, and Stop only after the Owner said so a second time. */
/** A team's own Budget, used up (brief 027): asked the way the Company's Budget asks, in the Mission's
 *  words. The Owner raises it one step here, or stops the Mission with Stop. */
function MissionBudgetAsks({ budget, missionId, onRaised }: { budget: TeamBudget; missionId: number; onRaised: () => void }) {
  const [raising, setRaising] = useState(false)
  const [failed, setFailed] = useState(false)
  const { limit, spent } = budget
  const next = limit === null ? null : nextBudget(limit)

  const raise = () => {
    if (next === null) {
      return
    }

    setRaising(true)
    setFailed(false)
    teamApi
      .setBudget(missionId, next)
      .then(onRaised)
      .catch(() => setFailed(true))
      .finally(() => setRaising(false))
  }

  return (
    <div className="flex flex-col gap-1.5">
      <div className="flex flex-wrap items-center gap-3 rounded-row bg-signal/40 px-4 py-3">
        <p className="min-w-0 flex-1 text-body font-semibold">
          {limit === null ? text.page.missionBudgetUnread : text.page.missionBudget(dollars(limit), dollars(spent ?? 0))}
        </p>
        {next !== null && (
          <Button disabled={raising} onClick={raise}>
            {text.page.raiseTo(dollars(next))}
          </Button>
        )}
      </div>
      {failed && (
        <p className="text-small font-semibold text-stop-ink" role="alert">
          {text.page.raiseFailed}
        </p>
      )}
    </div>
  )
}

function Actions({
  leadName,
  onChanged,
  onStopped,
  page,
  reviewer
}: {
  leadName: string
  onChanged: () => void
  onStopped: (page: MissionPage) => void
  page: MissionPage
  reviewer: Who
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
          // The decision is kept. Still on this page means the Boss's conversation never opened.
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
    <div className="flex flex-col gap-2.5 border-t border-ink/12 pt-4">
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
        <div aria-label={decidable ? text.page.reviewOf(reviewer.name) : undefined} className="flex flex-col gap-4" role={decidable ? 'group' : undefined}>
          {decidable && page.verdict && (
            <div className="flex items-start gap-3.5">
              <Mascot mood="waiting" name={reviewer.mascot} size={40} />
              <div className="flex min-w-0 flex-1 flex-col gap-1.5">
                <div className="flex flex-wrap items-center gap-2">
                  <SectionLabel>{text.page.reviewOf(reviewer.name)}</SectionLabel>
                  <Tag tone={page.verdict.passes ? 'ok' : page.verdict.passes === false ? 'signal' : 'quiet'}>{verdictLabel(page.verdict)}</Tag>
                </div>
                <p className={cn('max-h-[132px] max-w-[76ch] overflow-y-auto text-body break-words whitespace-pre-wrap', !page.verdict.reasons && 'text-ink-soft')}>
                  {page.verdict.reasons || text.page.noReasons}
                </p>
              </div>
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

function TaskRow({ by, first, task }: { by: Who; first?: boolean; task: MissionTask }) {
  const handed = handedBack(task)
  const files = task.now?.files ?? []
  const done = task.now?.status === 'done'
  // A finished Task always says what it handed back; a failed or paused one only if it said anything.
  const said = done || (Boolean(task.now) && handed !== '')

  return (
    <li aria-label={task.title} className={cn('flex items-start gap-4 py-5', !first && 'border-t border-ink/12')}>
      <Mascot mood={taskMood(task)} name={by.mascot} size={40} />
      <div className="flex min-w-0 flex-1 flex-col gap-3">
        <div className="flex flex-col gap-1">
          <div className="flex items-start gap-3">
            <h3 className="min-w-0 flex-1 text-strong font-bold break-words">{task.title}</h3>
            <Tag className="mt-px" tone={taskTone(task)}>
              {taskLabel(task)}
            </Tag>
          </div>
          <div className="flex flex-wrap items-center gap-x-2 gap-y-0.5 text-small text-ink-soft">
            <SectionLabel>{text.page.task(task.position)}</SectionLabel>
            <span aria-hidden className="text-ink-quiet">
              ·
            </span>
            <span className="font-semibold">{by.name}</span>
            {task.after.length > 0 && (
              <>
                <span aria-hidden className="text-ink-quiet">
                  ·
                </span>
                <span className="text-ink-quiet">{text.page.after(task.after)}</span>
              </>
            )}
          </div>
        </div>

        {/* Wide enough, and what was asked sits beside what came back. */}
        <div className={cn('grid gap-x-7 gap-y-3', said && '@[900px]:grid-cols-2')}>
          <dl className="flex flex-col gap-2.5">
            <Asked label={text.page.what}>
              <span className="block max-h-[120px] overflow-y-auto whitespace-pre-wrap">{task.what}</span>
            </Asked>
            <Asked label={text.page.finishLine}>{task.finishLine}</Asked>
            {!said && files.length > 0 && (
              <Asked label={text.page.files}>
                <Files paths={files} />
              </Asked>
            )}
          </dl>

          {/* What came back is the part the Owner reads, so it is set apart from what was asked. */}
          {said && (
            <dl className="glass-group flex flex-col gap-2.5 self-start rounded-row px-4 py-3">
              <div className="flex flex-col gap-1">
                <dt>
                  <SectionLabel>{text.page.handedBack}</SectionLabel>
                </dt>
                <dd className="max-w-[72ch] text-body break-words">
                  {handed ? (
                    <span className={cn('block overflow-y-auto whitespace-pre-wrap', done ? 'max-h-[220px]' : 'max-h-[120px]')}>{handed}</span>
                  ) : (
                    <span className="text-ink-soft">{text.page.nothingHandedBack}</span>
                  )}
                </dd>
              </div>
              {files.length > 0 && (
                <div className="flex flex-col gap-1.5">
                  <dt>
                    <SectionLabel>{text.page.files}</SectionLabel>
                  </dt>
                  <dd>
                    <Files paths={files} />
                  </dd>
                </div>
              )}
            </dl>
          )}
        </div>
      </div>
    </li>
  )
}

/** The Review: who does it, and once it has ended, the verdict and the reasons. A verdict
 *  nobody can read is said to be that, never shown as a pass. */
function Review({ by, review, verdict }: { by: Who; review: MissionTask; verdict: null | Verdict }) {
  return (
    <section aria-label={text.page.reviewBy(by.name)} role="region">
      <Glass className="flex items-start gap-4 px-7 py-5">
        <Mascot mood={verdict ? 'idle' : taskMood(review)} name={by.mascot} size={40} />
        <div className="flex min-w-0 flex-1 flex-col gap-2">
          <div className="flex items-start gap-3">
            <h2 className="min-w-0 flex-1 font-display text-title font-semibold">{text.page.reviewBy(by.name)}</h2>
            {verdict ? (
              <Tag className="mt-1" tone={verdict.passes ? 'ok' : verdict.passes === false ? 'signal' : 'quiet'}>
                {verdictLabel(verdict)}
              </Tag>
            ) : (
              <Tag className="mt-1" tone={taskTone(review)}>
                {taskLabel(review)}
              </Tag>
            )}
          </div>
          {verdict && (
            <p className={cn('max-h-[260px] max-w-[76ch] overflow-y-auto text-body break-words whitespace-pre-wrap', !verdict.reasons && 'text-ink-soft')}>
              {verdict.reasons || text.page.noReasons}
            </p>
          )}
        </div>
      </Glass>
    </section>
  )
}
