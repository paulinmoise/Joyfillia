import { type ReactNode, useEffect, useState } from 'react'

import type { JoyAgent } from '../agents'
import { t } from '../i18n'
import { missionsApi, saidWhy } from '../missions/api'
import { teamApi, type TeamWorker, workerState } from '../team/api'
import { useClash } from '../team/clash'
import { CloseAll } from '../team/CloseAll'
import { type MergeAct, type MergeWatch, saidOfMerge, showMergeEnd, watchMerge } from '../team/merging'
import { ReportsSwitch } from '../team/ReportsSwitch'
import { refreshTeams, type TeamAtWork } from '../team/useTeams'
import { cn } from '../ui/cn'
import { AGENT_BG } from '../ui/components/agentColor'
import { AlertBadge } from '../ui/components/Badge'

import { WorkerCommands } from './WorkerCommands'

const text = t.team.panes

/** A worker's state, with the clash the last merge stopped at: that worker needs the Owner. */
function stateOf(worker: TeamWorker, clashedAt: null | number) {
  return worker.position === clashedAt && !worker.copyEnded ? 'needsYou' : workerState(worker)
}

/**
 * The Terminal tool of a Boss's Session (brief 016, JF-02): the Boss's pane in the main folder, with its
 * own commands, and one pane per worker in its own copy, saying how far it is, what it said when it
 * finished and the commands it ran (`WorkerCommands`, brief 363).
 */
export function TeamPanes({
  boss,
  bossDot,
  bossName,
  staff,
  team
}: {
  /** The Boss's own commands. */
  boss: ReactNode
  /** The class that paints a dot in the Boss's colour. */
  bossDot: string
  bossName: string
  staff: JoyAgent[]
  team: TeamAtWork
}) {
  const clash = useClash(team.missionId)
  const [said, setSaid] = useState<Record<number, string>>({})
  // What each worker said is asked for again when any worker's state changes.
  const states = team.team.workers.map(worker => `${worker.position}:${worker.status}`).join(' ')

  useEffect(() => {
    let current = true

    missionsApi
      .page(team.missionId)
      .then(page => current && setSaid(Object.fromEntries(page.tasks.map(task => [task.position, task.now?.summary ?? '']))))
      .catch(() => {
        // Not known now: each pane says it has not said anything.
      })

    return () => {
      current = false
    }
  }, [team.missionId, states])

  return (
    <div className="grid min-h-0 flex-1 auto-rows-fr grid-cols-2 gap-2.5 overflow-y-auto bg-canvas/40 p-2.5">
      <Pane aside={text.mainFolder} dot={<span aria-hidden className={cn('size-2 shrink-0 rounded-full', bossDot)} />} title={text.boss(bossName)}>
        {boss}
      </Pane>
      {team.team.workers.map(worker => {
        const name = staff.find(agent => agent.id === worker.agent)?.name ?? worker.agent
        const mascot = staff.find(agent => agent.id === worker.agent)?.mascot ?? 'frank'
        const state = stateOf(worker, clash && clash !== 'kept' ? clash.position : null)
        const summary = said[worker.position]

        return (
          <Pane
            aside={state === 'needsYou' || state === 'merged' || state === 'thrownAway' ? text[state] : text.ownCopy}
            asideClass={state === 'needsYou' ? 'text-signal' : state === 'merged' ? 'text-ok' : undefined}
            dot={state === 'needsYou' ? <AlertBadge /> : <span aria-hidden className={cn('size-2 shrink-0 rounded-full', AGENT_BG[mascot])} />}
            key={worker.position}
            loud={state === 'needsYou'}
            title={text.worker(name, worker.title)}
          >
            <p className="font-sans text-caption font-bold text-on-ink-muted">{text.summary}</p>
            <p className="pb-2 font-sans whitespace-pre-wrap">{summary || text.noSummary}</p>
            <WorkerCommands key={team.missionId} missionId={team.missionId} name={name} poll={team} worker={worker} />
            {worker.keptFiles && (
              <p className="pt-3 font-sans">
                {worker.keptWhy ? text.keptBecause(worker.keptWhy) : worker.keptFiles.length > 0 ? text.keptFor(worker.keptFiles) : text.keptInUse}
              </p>
            )}
            {(worker.keptFiles || (!worker.copyEnded && (worker.status === 'failed' || worker.status === 'stopped'))) && (
              <ThrowAway missionId={team.missionId} name={name} position={worker.position} />
            )}
            {!worker.copyEnded && (
              <ReportsSwitch boss={bossName} bossSession={team.team.bossSession} missionId={team.missionId} name={name} position={worker.position} />
            )}
          </Pane>
        )
      })}
    </div>
  )
}

/** "Throw this away" for a worker that stopped or did not finish, or a merged copy that was kept: asked here,
 *  never in a browser dialog. The engine refuses a worker that may be set going again, and says why. */
function ThrowAway({ missionId, name, position }: { missionId: number; name: string; position: number }) {
  const [asking, setAsking] = useState(false)
  const [busy, setBusy] = useState(false)
  const [failed, setFailed] = useState<null | string>(null)

  const yes = async () => {
    setBusy(true)
    setFailed(null)

    try {
      await teamApi.throwAway(missionId, position)
      refreshTeams()
    } catch (refused) {
      setFailed(saidWhy(refused) ?? text.throwFailed)
      setBusy(false)
    }
  }

  const button = 'h-8 rounded-field px-3 font-sans text-small font-bold'

  return (
    <div className="flex flex-col gap-2 pt-3 font-sans">
      {asking ? (
        <>
          <p className="font-bold">{text.throwAsk(name)}</p>
          <div className="flex gap-2">
            <button className={cn(button, 'bg-on-ink text-ink')} disabled={busy} onClick={() => void yes()} type="button">
              {text.throwYes}
            </button>
            <button className={cn(button, 'bg-white/16 text-on-ink')} disabled={busy} onClick={() => setAsking(false)} type="button">
              {text.throwNo}
            </button>
          </div>
        </>
      ) : (
        <button className={cn(button, 'self-start bg-white/16 text-on-ink hover:bg-white/24')} onClick={() => setAsking(true)} type="button">
          {text.throwAway}
        </button>
      )}
      {failed && (
        <p className="text-small font-semibold text-signal" role="alert">
          {failed}
        </p>
      )}
    </div>
  )
}

function Pane({
  aside,
  asideClass,
  children,
  dot,
  loud,
  title
}: {
  aside: string
  asideClass?: string
  children: ReactNode
  dot: ReactNode
  loud?: boolean
  title: string
}) {
  return (
    <section aria-label={title} className={cn('flex min-h-[180px] flex-col overflow-hidden rounded-row bg-ink text-on-ink', loud && 'border-2 border-signal')}>
      <header className="flex h-9 shrink-0 items-center gap-2 px-3.5 text-small">
        {dot}
        <span className="min-w-0 flex-1 truncate font-bold">{title}</span>
        <span className={cn('shrink-0', asideClass ?? 'text-on-ink-muted')}>{aside}</span>
      </header>
      <div className="min-h-0 flex-1 overflow-y-auto px-3.5 pb-3 font-mono text-small leading-[19px]">{children}</div>
    </section>
  )
}

/** The foot of the team's Terminal tool: how many workers, how many merged or needing the Owner, and Merge what is done. */
export function TeamFoot({ staff, team }: { staff: JoyAgent[]; team: TeamAtWork }) {
  const clash = useClash(team.missionId)
  const [pressed, setPressed] = useState(false)
  const [said, setSaid] = useState<null | { words: string; failed?: boolean }>(null)
  const states = team.team.workers.map(worker => stateOf(worker, clash && clash !== 'kept' ? clash.position : null))
  const counts = text.counts(states.filter(state => state === 'merged').length, states.filter(state => state === 'needsYou').length)
  const lead = staff.find(agent => agent.id === team.lead)?.mascot ?? 'frank'
  // The merge followed from one answer of the list to the next (`watchMerge`), and the last one seen to end.
  const [seen, setSeen] = useState<null | TeamAtWork>(null)
  const [watch, setWatch] = useState<null | MergeWatch>(null)
  const [ended, setEnded] = useState<MergeAct | null>(null)

  if (team !== seen) {
    const step = watchMerge(watch, team.team.merge)

    setSeen(team)
    setWatch(step.watch)

    if (step.watch && step.watch.run !== watch?.run) {
      setSaid(null) // a merge going on: what was said before it is no longer the news
    }

    if (step.ended) {
      setEnded(step.ended)
      setSaid(saidOfMerge(step.ended))
    }
  }

  // An end is shown once. A clash comes in the list without its files: the page, read once, has them for the card.
  useEffect(
    () => (ended ? showMergeEnd(team.missionId, ended, id => missionsApi.page(id).then(page => page.team?.merge)) : undefined),
    [ended, team.missionId]
  )

  const merging = pressed || watch !== null || team.team.merge?.going === true

  const merge = async () => {
    setPressed(true)
    setSaid(null)

    try {
      setWatch({ run: await teamApi.merge(team.missionId), asks: 0 })
      refreshTeams()
    } catch (failed) {
      setSaid({ words: saidWhy(failed) ?? text.mergeFailed, failed: true })
    } finally {
      setPressed(false)
    }
  }

  return (
    <>
      <span aria-hidden className={cn('size-2 shrink-0 rounded-full', AGENT_BG[lead])} />
      <div className="flex min-w-0 flex-1 flex-col leading-[17px]">
        <p className="truncate font-bold">{text.count(team.team.workers.length)}</p>
        {said ? (
          <p className={cn('truncate', said.failed ? 'font-semibold text-stop-ink' : 'text-ink-soft')} role={said.failed ? 'alert' : 'status'} title={said.words}>
            {said.words}
          </p>
        ) : (
          counts && <p className="truncate text-ink-soft">{counts}</p>
        )}
      </div>
      <button className="h-9 shrink-0 rounded-field bg-ink/6 px-4 text-small font-bold hover:bg-ink/10 disabled:opacity-50" disabled={merging} onClick={() => void merge()} type="button">
        {merging ? text.merging : text.merge}
      </button>
      <CloseAll busy={merging} onStarted={run => setWatch({ run, asks: 0 })} staff={staff} team={team} />
    </>
  )
}
