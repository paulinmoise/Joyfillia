import { type ReactNode, useEffect, useState } from 'react'

import type { JoyAgent } from '../agents'
import { dollars } from '../books/model'
import { timedOut, type Workspace } from '../brain/api'
import { startOfToday } from '../brain/model'
import { AgentFace } from '../face'
import { historyApi } from '../history'
import { t } from '../i18n'
import { limitSentence } from '../licence/model'
import { openGetPro } from '../licence/proDialog'
import { refusalBefore } from '../licence/useLicence'
import { saidWhy } from '../missions/api'
import { plansApi, type ThinksOn } from '../plans/api'
import { teamApi } from '../team/api'
import { DEFAULT_MISSION_BUDGET, MISSION_BUDGETS } from '../team/budget'
import { type Effort, MOST_WORKERS, type Proposal } from '../team/proposal'
import { cn } from '../ui/cn'
import { SectionLabel } from '../ui/components/Badge'
import { Button } from '../ui/components/Button'
import { Toggle } from '../ui/components/Controls'
import { Dialog } from '../ui/components/Dialog'
import { IconChevronDown, IconClose, IconPlus } from '../ui/components/icons'

const text = t.team.dialog
const EFFORTS: readonly Effort[] = ['quickly', 'through', 'hard']
const ON: readonly ThinksOn[] = ['plan', 'key']
/** As the add-on takes a worker's job (`JOB_MAX` in teams.py). */
const JOB_MAX = 120
/** As the add-on takes the whole job (`SENTENCE_MAX` in teams.py). Every worker is told it. */
const SENTENCE_MAX = 200

interface Row {
  agent: string
  job: string
  effort: Effort
  /** Unknown until the Agents' settings are read. */
  on: null | ThinksOn
}

type Folder = 'clean' | 'no-history' | 'unknown' | 'unsaved'

/** The folder's history as it is now: what a start does to it first is said from this. */
const folderNow = (workspaceId: number): Promise<Folder> =>
  historyApi.changes(workspaceId).then(
    found => (!found.history ? 'no-history' : found.changes.length > 0 ? 'unsaved' : 'clean'),
    () => 'unknown'
  )

/**
 * "Split this into workers" (JF-12): the split the Session's Agent proposed, for the Owner to change
 * and start. Each row is a worker: its Agent, its job, how it thinks (the Agent's own setting, set the
 * way the chip under the message box sets it) and how hard. Nothing starts until "Start N workers".
 * The Mission's Budget is the drawing's row, $2.00 unless changed (brief 027), under the switch
 * "<Boss> acts on reports by itself", on unless changed (brief 039).
 */
export function SplitDialog({
  boss,
  onClose,
  onStarted,
  proposal,
  sessionId,
  staff,
  workspace
}: {
  boss: { id: string; name: string }
  onClose: () => void
  onStarted: (missionId: number) => void
  proposal: Proposal
  sessionId: string
  staff: JoyAgent[]
  workspace: Workspace
}) {
  const named = (id: string) => staff.find(agent => agent.id === id)?.name ?? id
  // Only a Member of the Workspace other than the Boss can be a worker: the engine refuses anyone else.
  const may = (id: string) => id !== boss.id && workspace.memberIds.includes(id) && staff.some(agent => agent.id === id)

  // An Agent writes the split with the names it knows: a worker is taken by its id or its name,
  // without regard to capitals (brief 016c). A name that matches no Agent stays as it was written.
  const proposed = proposal.workers.map(worker => {
    const written = worker.agent.trim().toLowerCase()

    const found =
      staff.find(agent => agent.id.toLowerCase() === written) ?? staff.find(agent => agent.name.trim().toLowerCase() === written)

    return { ...worker, agent: found?.id ?? worker.agent, known: Boolean(found) }
  })

  const [rows, setRows] = useState<Row[]>(() =>
    proposed
      .filter(worker => may(worker.agent))
      .map(({ agent, job, effort }) => ({ agent, job: job.slice(0, JOB_MAX), effort, on: null }))
  )

  // The whole job is told to every worker: the Owner sees it and can change it (review 018).
  const [sentence, setSentence] = useState(() => proposal.job.slice(0, SENTENCE_MAX))
  const leftOut = proposed.filter(worker => worker.known && !may(worker.agent) && worker.agent !== boss.id).map(worker => named(worker.agent))
  const nobodyCalled = [...new Set(proposed.filter(worker => !worker.known).map(worker => worker.agent.trim()))]
  const bossProposed = proposed.some(worker => worker.agent === boss.id)
  const [kept, setKept] = useState<Record<string, ThinksOn>>({})
  const [planUsable, setPlanUsable] = useState(true)
  const [folder, setFolder] = useState<Folder>('unknown')
  const [adding, setAdding] = useState(false)
  const [starting, setStarting] = useState(false)
  // JOYBOT: brief 304, slice 4. Main waits for an answer in Joyfillia's own window before workers go on the plan.
  const [waiting, setWaiting] = useState(false)
  const [error, setError] = useState<null | string>(null)
  // Free's own sentence when it has no room for this many workers.
  const [limit, setLimit] = useState<null | string>(null)
  const [budget, setBudget] = useState<number>(DEFAULT_MISSION_BUDGET)
  // "<Boss> acts on reports by itself", on as drawn (brief 039).
  const [acts, setActs] = useState(true)

  useEffect(() => {
    let current = true

    plansApi
      .plans(startOfToday(new Date()))
      .then(plans => {
        if (!current) {
          return
        }

        const settings = Object.fromEntries(Object.entries(plans.agents).map(([id, thinking]) => [id, thinking.on]))
        setKept(settings)
        setPlanUsable(plans.chat.installed && plans.chat.signedIn === true && !plans.chat.off)
        setRows(now => now.map(row => ({ ...row, on: row.on ?? settings[row.agent] ?? null })))
      })
      .catch(() => {
        // Not known: each worker thinks as its Agent's own setting says, and no chip is shown.
      })
    void folderNow(workspace.id).then(found => current && setFolder(found))

    return () => {
      current = false
    }
  }, [workspace.id])

  const change = (agent: string, next: Partial<Row>) => setRows(now => now.map(row => (row.agent === agent ? { ...row, ...next } : row)))
  const others = workspace.memberIds.filter(id => may(id) && !rows.some(row => row.agent === id))

  const ready =
    rows.length > 0 && rows.every(row => row.job.trim().length > 0) && sentence.trim().length > 0 && !starting

  const start = async () => {
    if (!ready) {
      return
    }

    setError(null)
    setLimit(null)
    setStarting(true)

    let asked = false

    try {
      // Free's limit on a team's workers: asked before anything is written, so a refusal leaves nothing changed.
      const full = await refusalBefore('workers', { workers: rows.length })

      if (full) {
        setLimit(full)
        setStarting(false)

        return
      }

      // How an Agent thinks is its own setting: only what the Owner changed here is written. Back on a key is written
      // here; onto the plan is one ask of main for the whole start (brief 304, slice 4): main puts on the plan with no
      // question a worker that only takes what its lead has, and asks once for the rest.
      const changed = rows.filter(row => row.on && kept[row.agent] && row.on !== kept[row.agent])

      for (const row of changed.filter(row => row.on === 'key')) {
        await plansApi.setThinks(row.agent, 'key')
      }

      const toPlan = changed.filter(row => row.on === 'plan').map(row => row.agent)

      if (toPlan.length) {
        setWaiting(true)
        const answer = await plansApi.putTeamOnPlan(boss.id, toPlan).finally(() => setWaiting(false))

        // The person said no: nothing is started, and the rows stay as chosen.
        if (answer === 'kept') {
          setStarting(false)

          return
        }
      }

      asked = true

      const started = await teamApi.start({
        workspaceId: workspace.id,
        sessionId,
        lead: boss.id,
        sentence: sentence.trim(),
        workers: rows.map(row => ({ agent: row.agent, job: row.job.trim(), effort: row.effort })),
        ...(folder === 'unsaved' ? { line: text.unsavedLine } : {}),
        // Only when the sentence about it was on screen: the add-on refuses a folder with no history without it.
        ...(folder === 'no-history' ? { firstSave: true } : {}),
        ...(budget !== DEFAULT_MISSION_BUDGET ? { budget } : {}),
        // As the Budget: sent only when changed from the drawing's default, on.
        ...(acts ? {} : { actsByItself: false })
      })

      onStarted(started.missionId)
    } catch (failed) {
      // The add-on's own door says the same when the check could not be had.
      const full = limitSentence(failed)

      setLimit(full)
      setError(full ? null : (saidWhy(failed) ?? (asked && timedOut(failed) ? text.noAnswer : text.failed)))
      // It may be another folder now than the one the dialog spoke of, or one it could not read before.
      setFolder(await folderNow(workspace.id))
      setStarting(false)
    }
  }

  return (
    <Dialog className="w-[680px] gap-5 p-8" onClose={onClose} title={text.title}>
      <p className="-mt-2 text-body-lg leading-[24px] text-ink-soft">{text.lead(boss.name)}</p>

      <div className="flex flex-col gap-1.5">
        <SectionLabel>{text.sentence}</SectionLabel>
        <input
          aria-label={text.sentence}
          className="h-10 rounded-field border-[1.5px] border-white bg-white/80 px-4 text-body-lg font-bold outline-none focus-visible:ring-2 focus-visible:ring-ink"
          disabled={starting}
          maxLength={SENTENCE_MAX}
          onChange={event => setSentence(event.target.value)}
          value={sentence}
        />
      </div>

      <div className="flex flex-col gap-2.5">
        <SectionLabel>{text.workers}</SectionLabel>
        <ul className="flex flex-col gap-2.5">
          {rows.map(row => {
            const name = named(row.agent)

            return (
              <li className="flex items-center gap-3 rounded-group border-[1.5px] border-white bg-white/80 py-3 pr-3 pl-4" key={row.agent}>
                <AgentFace id={row.agent} size={44} />
                <div className="flex min-w-0 flex-1 flex-col">
                  <span className="text-body-lg font-bold">{name}</span>
                  <input
                    aria-label={text.job(name)}
                    className="min-w-0 rounded-[6px] bg-transparent text-body text-ink-soft outline-none focus-visible:bg-ink/6"
                    disabled={starting}
                    maxLength={JOB_MAX}
                    onChange={event => change(row.agent, { job: event.target.value })}
                    value={row.job}
                  />
                </div>
                {row.on && (
                  <Pick label={text.onLabel(name)} onChange={on => change(row.agent, { on: on as ThinksOn })} value={row.on}>
                    {ON.map(on => (
                      <option key={on} value={on}>
                        {text.on[on]}
                      </option>
                    ))}
                  </Pick>
                )}
                <Pick label={text.effortLabel(name)} onChange={effort => change(row.agent, { effort: effort as Effort })} value={row.effort}>
                  {EFFORTS.map(effort => (
                    <option key={effort} value={effort}>
                      {text.effort[effort]}
                    </option>
                  ))}
                </Pick>
                <button
                  aria-label={text.remove(name)}
                  className="flex size-8 shrink-0 items-center justify-center rounded-full text-ink-quiet hover:bg-ink/6 hover:text-ink"
                  disabled={starting}
                  onClick={() => setRows(now => now.filter(other => other.agent !== row.agent))}
                  type="button"
                >
                  <IconClose size={13} />
                </button>
              </li>
            )
          })}
        </ul>

        <div className="flex items-center gap-3">
        {rows.length < MOST_WORKERS && others.length > 0 && (
          <div className="relative">
            <button
              aria-expanded={adding}
              aria-haspopup="menu"
              className="flex h-9 items-center gap-2 rounded-field px-2 text-body font-bold hover:bg-ink/6"
              disabled={starting}
              onClick={() => setAdding(now => !now)}
              type="button"
            >
              <IconPlus size={15} />
              {text.add}
            </button>
            {adding && (
              <div
                aria-label={text.addTitle}
                className="absolute top-10 left-0 z-10 flex w-[240px] flex-col gap-0.5 rounded-group border-[1.5px] border-white bg-canvas p-1.5 shadow-hero"
                role="menu"
              >
                {others.map(id => (
                  <button
                    className="flex items-center gap-2 rounded-row px-2.5 py-2 text-left text-body font-bold hover:bg-ink/6"
                    key={id}
                    onClick={() => {
                      setAdding(false)
                      setRows(now => [...now, { agent: id, job: '', effort: 'through', on: kept[id] ?? null }])
                    }}
                    role="menuitem"
                    type="button"
                  >
                    {named(id)}
                  </button>
                ))}
              </div>
            )}
          </div>
        )}
          <p className="ml-auto pr-1 text-small text-ink-soft">{text.reportsTo(boss.name)}</p>
        </div>
      </div>

      <div className="flex flex-col rounded-group border-[1.5px] border-white bg-white/80">
      <div className="flex items-center gap-3 border-b border-ink/10 py-3 pr-3 pl-4">
        <div className="flex min-w-0 flex-1 flex-col">
          <span className="text-body-lg font-bold">{text.acts(boss.name)}</span>
          <span className="text-body text-ink-soft">{text.actsNote}</span>
        </div>
        <Toggle checked={acts} disabled={starting} label={text.acts(boss.name)} onChange={setActs} size="lg" />
      </div>
      <div className="flex items-center gap-3 py-3 pr-3 pl-4">
        <span className="min-w-0 flex-1 text-body-lg font-bold">{text.budget}</span>
        <Pick label={text.budget} onChange={value => setBudget(Number(value))} value={String(budget)}>
          {MISSION_BUDGETS.map(choice => (
            <option key={choice} value={String(choice)}>
              {dollars(choice)}
            </option>
          ))}
        </Pick>
      </div>
      </div>

      <Notes>
        {leftOut.length > 0 && <p>{text.leftOut(leftOut.join(', '), workspace.name)}</p>}
        {bossProposed && <p>{text.bossLeftOut(boss.name)}</p>}
        {nobodyCalled.map(name => (
          <p key={name}>{text.nobodyCalled(name, workspace.name)}</p>
        ))}
        {rows.length === 0 && <p>{text.noWorkers}</p>}
        {rows.some(row => row.on) && <p>{text.onNote}</p>}
        {!planUsable && rows.some(row => row.on === 'plan') && <p>{text.planOff}</p>}
        {folder === 'unsaved' && <p>{text.unsaved}</p>}
        {folder === 'no-history' && (
          <>
            <p className="font-bold text-ink">{text.noHistory}</p>
            <p>{text.noHistoryNote}</p>
          </>
        )}
      </Notes>

      {waiting && (
        <p className="text-small font-semibold text-ink-soft" role="status">
          {t.shell.asks.waiting}
        </p>
      )}
      {error && (
        <p className="text-small font-semibold text-stop-ink" role="alert">
          {error}
        </p>
      )}
      {limit && (
        <p className="flex items-baseline gap-3 text-small font-semibold text-ink" role="alert">
          {limit}
          <button className="shrink-0 font-bold underline decoration-1" onClick={() => openGetPro(limit)} type="button">
            {t.licence.getPro}
          </button>
        </p>
      )}

      <div className="flex items-center gap-3">
        <p className="min-w-0 flex-1 text-body text-ink-soft">{text.costs}</p>
        <Button onClick={onClose} size="md" variant="outline">
          {text.cancel}
        </Button>
        <Button disabled={!ready} onClick={() => void start()} size="md">
          {starting ? text.starting : text.start(rows.length)}
        </Button>
      </div>
    </Dialog>
  )
}

/** A choice on a worker's row, drawn as a chip with its arrow. */
function Pick({ children, label, onChange, value }: { children: ReactNode; label: string; onChange: (value: string) => void; value: string }) {
  return (
    <span className="relative flex shrink-0 items-center">
      <select
        aria-label={label}
        className="h-10 cursor-pointer appearance-none rounded-full bg-ink/6 pr-9 pl-4 text-body font-bold text-ink outline-none hover:bg-ink/10 focus-visible:ring-2 focus-visible:ring-ink"
        onChange={event => onChange(event.target.value)}
        value={value}
      >
        {children}
      </select>
      <IconChevronDown className="pointer-events-none absolute right-3.5" size={14} />
    </span>
  )
}

function Notes({ children }: { children: ReactNode }) {
  const shown = (Array.isArray(children) ? children : [children]).some(Boolean)

  return shown ? <div className={cn('flex flex-col gap-1.5 rounded-row bg-ink/6 px-4 py-3 text-small leading-[19px] text-ink-soft')}>{children}</div> : null
}
