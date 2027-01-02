import { type ReactNode, useState } from 'react'

import { useAgents } from '../hermes'
import { t } from '../i18n'
import { saidWhy } from '../missions/api'
import type { ChatPlan, Plans, Program, ThinksOn } from '../plans/api'
import { plansApi } from '../plans/api'
import { usePlans } from '../plans/usePlans'
import { cn } from '../ui/cn'
import { Tag, type TagTone } from '../ui/components/Badge'
import { Button } from '../ui/components/Button'
import { WIDE_COLUMN } from '../ui/components/columns'
import { Toggle } from '../ui/components/Controls'

import { AgentsCard } from './AccountAgents'
import { Card, CreditsCard } from './AccountCard'
import { KeysCard } from './AccountKeys'

const text = t.accounts

type State = 'notInstalled' | 'notSignedIn' | 'off' | 'unknown' | 'waiting' | 'working'

const TONE: Record<State, TagTone> = {
  working: 'ok',
  off: 'quiet',
  notInstalled: 'quiet',
  notSignedIn: 'quiet',
  // Only this one waits for the Owner.
  waiting: 'signal',
  unknown: 'quiet'
}

/** The one thing to say about a program, the first that is true. */
export function stateOf(program: Program, signingIn: ChatPlan['signingIn'] = 'none'): State {
  if (!program.installed) {
    return 'notInstalled'
  }

  if (signingIn === 'waiting') {
    return 'waiting'
  }

  if (program.signedIn === null) {
    return 'unknown'
  }

  if (!program.signedIn) {
    return 'notSignedIn'
  }

  return program.off ? 'off' : 'working'
}

/** AI accounts: the plans the Owner already pays for, the keys, and how a new Agent starts. */
export function AiAccounts() {
  const { plans, unreachable, refresh } = usePlans()
  const { agents } = useAgents()
  const [problem, setProblem] = useState<null | string>(null)
  const [busy, setBusy] = useState(false)

  /** Runs one change, then reads the page again. What the engine said is shown as it is. */
  const change = (work: () => Promise<unknown>, done?: string, waiting?: string) => {
    if (busy) {
      return
    }

    setBusy(true)
    setProblem(waiting ?? null)
    work()
      // JOYBOT: brief 304, slice 4. 'kept': the person said no in Joyfillia's own window; nothing changed, nothing to say.
      .then(answer => setProblem(answer === 'kept' ? null : (done ?? null)))
      .catch((error: unknown) => setProblem(saidWhy(error) ?? text.failed))
      .then(() => refresh(true))
      .finally(() => setBusy(false))
  }

  return (
    <div className="canvas-paper flex h-full min-h-0 flex-col gap-3.5 overflow-y-auto p-3 pl-1.5 text-ink">
      {plans === null ? (
        <p className="px-2 text-body text-ink-soft" role="status">
          {unreachable ? text.unknown : text.loading}
        </p>
      ) : (
        <div className="flex min-h-0 flex-1 flex-wrap items-start gap-3.5">
          <div className={cn('flex flex-col gap-3.5', WIDE_COLUMN)}>
          <Card hero note={text.plan.note} title={text.plan.title}>
            <ChatRow busy={busy} change={change} plan={plans.chat} />
            <ClaudeRow busy={busy} change={change} program={plans.claude} />
            {problem && (
              <p className="text-body font-semibold" role="status">
                {problem}
              </p>
            )}
            <div className="flex flex-col gap-1.5 rounded-group bg-white/70 px-4 py-3.5">
              <h3 className="text-body font-bold">{text.may.title}</h3>
              <p className="text-body leading-5 text-ink-soft">{text.may.note}</p>
            </div>
          </Card>
          <AgentsCard agents={agents} busy={busy} change={change} plans={plans} planUsable={stateOf(plans.chat, plans.chat.signingIn) === 'working'} />
          </div>
          <div className="flex w-[392px] max-w-full shrink-0 flex-col gap-3.5">
            <KeysCard />
            <CreditsCard />
            <StartsCard busy={busy} change={change} plans={plans} />
          </div>
        </div>
      )}
    </div>
  )
}

/** JOYBOT: brief 304, slice 4. `waiting`: the line shown while main waits for an answer in Joyfillia's own window. */
type Change = (work: () => Promise<unknown>, done?: string, waiting?: string) => void

/** One plan: its letter, its name and state, a line on how it is reached, and its switch. */
function Row({
  children,
  how,
  letter,
  name,
  state,
  tag,
  toggle
}: {
  children?: ReactNode
  how: string
  letter: string
  name: string
  state: State
  /** What the plan is for, shown in the place of "Working". */
  tag?: string
  toggle?: ReactNode
}) {
  return (
    <div className="flex items-start gap-3.5 border-t border-line pt-4 first:border-t-0 first:pt-0">
      <span aria-hidden className="flex size-10 shrink-0 items-center justify-center rounded-field bg-ink text-strong font-bold text-on-ink">
        {letter}
      </span>
      <div className="flex min-w-0 flex-1 flex-col gap-1.5">
        <div className="flex flex-wrap items-center gap-2">
          <h3 className="text-strong font-bold">{name}</h3>
          <Tag tone={tag && state === 'working' ? 'quiet' : TONE[state]}>{tag && state === 'working' ? tag : text.plan.state[state]}</Tag>
        </div>
        <p className="text-body leading-5 text-ink-soft">{how}</p>
        {children}
      </div>
      {toggle}
    </div>
  )
}

function ChatRow({ busy, change, plan }: { busy: boolean; change: Change; plan: ChatPlan }) {
  const state = stateOf(plan, plan.signingIn)
  const usable = state === 'working' || state === 'off'

  const how =
    state === 'notInstalled'
      ? text.chat.notInstalled
      : state === 'notSignedIn'
        ? text.chat.notSignedIn
        : state === 'waiting'
          ? text.chat.waiting
          : text.chat.how

  return (
    <Row
      how={how}
      letter="C"
      name={text.chat.name}
      state={state}
      toggle={
        usable && (
          <Toggle
            checked={!plan.off}
            disabled={busy}
            label={text.plan.switchLabel(text.chat.name)}
            onChange={on => change(() => plansApi.switchOff('codex', !on))}
            size="lg"
          />
        )
      }
    >
      {plan.signingIn === 'failed' && state !== 'waiting' && <p className="text-body font-semibold">{text.chat.signInFailed}</p>}
      {state === 'working' && <p className="text-body font-bold">{text.chat.use(plan.agents.length, plan.runsToday)}</p>}
      <div className="flex flex-wrap items-center gap-2">
        {state === 'notSignedIn' && (
          <Button disabled={busy} onClick={() => change(() => plansApi.signIn())}>
            {text.chat.signIn}
          </Button>
        )}
        {state === 'waiting' && (
          <Button disabled={busy} onClick={() => change(() => plansApi.cancelSignIn())} variant="outline">
            {text.chat.cancel}
          </Button>
        )}
        {(state === 'notInstalled' || state === 'unknown') && (
          <Button disabled={busy} onClick={() => change(async () => {})} variant="outline">
            {text.plan.checkAgain}
          </Button>
        )}
        {usable && (
          <button
            className="text-small font-bold underline underline-offset-2 disabled:opacity-40"
            disabled={busy}
            onClick={() => change(() => plansApi.takeOut(), text.chat.takenOut)}
            type="button"
          >
            {text.chat.takeOut}
          </button>
        )}
      </div>
      {usable && <p className="text-small text-ink-quiet">{text.chat.takeOutNote}</p>}
    </Row>
  )
}

function ClaudeRow({ busy, change, program }: { busy: boolean; change: Change; program: Program }) {
  const state = stateOf(program)
  const usable = state === 'working' || state === 'off'
  const how = state === 'notInstalled' ? text.claude.notInstalled : state === 'notSignedIn' ? text.claude.notSignedIn : text.claude.how

  return (
    <Row
      how={how}
      letter="A"
      name={text.claude.name}
      state={state}
      tag={text.claude.tag}
      toggle={
        usable && (
          <Toggle
            checked={!program.off}
            disabled={busy}
            label={text.plan.switchLabel(text.claude.name)}
            onChange={on => change(() => plansApi.switchOff('claude', !on))}
            size="lg"
          />
        )
      }
    >
      {state === 'working' && <p className="text-body font-bold">{text.claude.use(program.handoffsToday)}</p>}
      {(state === 'notInstalled' || state === 'notSignedIn' || state === 'unknown') && (
        <Button className="self-start" disabled={busy} onClick={() => change(async () => {})} variant="outline">
          {text.plan.checkAgain}
        </Button>
      )}
    </Row>
  )
}

/** Whether a newly hired Agent thinks on the plan or on a key. */
function StartsCard({ busy, change, plans }: { busy: boolean; change: Change; plans: Plans }) {
  const planUsable = stateOf(plans.chat, plans.chat.signingIn) === 'working'

  return (
    <Card title={text.starts.title}>
      <label className="flex flex-col gap-1.5">
        <span className="sr-only">{text.starts.label}</span>
        <select
          className="glass-field h-11 rounded-field px-3.5 text-body-lg font-bold outline-none focus-visible:border-ink disabled:opacity-60"
          disabled={busy}
          onChange={event => {
            const on = event.target.value as ThinksOn

            change(() => plansApi.setNewAgents(on), undefined, on === 'plan' ? t.shell.asks.waiting : undefined)
          }}
          value={plans.newAgents}
        >
          <option disabled={!planUsable} value="plan">
            {text.starts.plan}
          </option>
          <option value="key">{text.starts.key}</option>
        </select>
        <span className="text-small text-ink-soft">{planUsable ? text.starts.note : text.starts.planFirst}</span>
      </label>
    </Card>
  )
}
