import { type FormEvent, type ReactNode, useEffect, useId, useState } from 'react'

import type { JoyAgent } from '../agents'
import { booksApi, type Spend } from '../books/api'
import { budgetReasons, dollars, parseBudget, spentLabel } from '../books/model'
import { useSpend } from '../books/useBooks'
import { refusal } from '../brain/api'
import { goTo, sendTestEmail, setFinishSound, tellEveryAgent, useAgents, useFinishSound } from '../hermes'
import { t } from '../i18n'
import { apps } from '../i18n/en/apps'
import { vault } from '../i18n/en/vault'
import { emailApi } from '../settings/email'
import { Help } from '../settings/Help'
import { keysApi } from '../settings/keys'
import { Light } from '../settings/Light'
import { type Company, staffApi } from '../staff/api'
import { cn } from '../ui/cn'
import { AGENT_BG } from '../ui/components/agentColor'
import { Tag } from '../ui/components/Badge'
import { Button } from '../ui/components/Button'
import { WIDE_COLUMN } from '../ui/components/columns'
import { Glass } from '../ui/components/Glass'
import { Meter } from '../ui/components/Progress'
import { Mascot } from '../ui/mascots/Mascot'

const text = t.settings

/** The engine's own settings, opened on the keys of model providers. (`?tab=keys` is its page for tool keys.) */
const ENGINE_KEYS = '/settings?tab=providers&pview=keys'
const AI_ACCOUNTS = '/ai-accounts'
const VAULT = '/vault'
const APPS = '/connected-apps'

const FIELD =
  'glass-field h-10 min-w-0 rounded-field px-3.5 text-body-lg font-semibold outline-none placeholder:font-normal placeholder:text-placeholder focus-visible:border-ink'

/** What the Company may spend in a day, and the keys the Agents use. */
export function Settings() {
  const { agents } = useAgents()
  const { spend, unreachable, refresh } = useSpend()
  const sound = useFinishSound()

  return (
    <div className="canvas-paper flex h-full min-h-0 flex-col gap-3.5 overflow-y-auto p-3 pl-1.5 text-ink">
      <header className="flex shrink-0 flex-col gap-0.5 px-2 pt-1">
        <h1 className="font-display text-page font-semibold tracking-display">{text.title}</h1>
        <p className="text-body-lg leading-[22px] text-ink-soft">{text.subtitle}</p>
      </header>
      <div className="flex min-h-0 flex-1 flex-wrap items-start gap-3.5">
        <div className={cn('flex flex-col gap-3.5', WIDE_COLUMN)}>
          <CompanyCard agents={agents} />
          <AgentEmail agents={agents} />
          <Card title={text.notice.title}>
            <p className="text-body text-ink-soft">{text.notice.note}</p>
            <label className="flex items-center gap-2.5 text-body-lg font-semibold">
              <input checked={sound} className="size-4 accent-ink" onChange={event => setFinishSound(event.target.checked)} type="checkbox" />
              {text.notice.sound}
            </label>
          </Card>
          <Card title={text.accounts.title}>
            <p className="text-body text-ink-soft">{text.accounts.note}</p>
            <Button className="self-start" onClick={() => goTo(AI_ACCOUNTS)} variant="outline">
              {text.accounts.open}
            </Button>
          </Card>
          {/* Stage 5, phase 9 (brief 159): the Vault, beside AI accounts. */}
          <Card title={vault.settings.title}>
            <p className="text-body text-ink-soft">{vault.settings.note}</p>
            <Button className="self-start" onClick={() => goTo(VAULT)} variant="outline">
              {vault.settings.open}
            </Button>
          </Card>
          {/* Stage 5, phase 10b (brief 204): Connected apps, beside the Vault. */}
          <Card title={apps.settings.title}>
            <p className="text-body text-ink-soft">{apps.settings.note}</p>
            <Button className="self-start" onClick={() => goTo(APPS)} variant="outline">
              {apps.settings.open}
            </Button>
          </Card>
          <Card title={text.hermes.title}>
            <p className="text-body text-ink-soft">{text.hermes.note}</p>
            <Button className="self-start" onClick={() => goTo(ENGINE_KEYS)} variant="outline">
              {text.hermes.open}
            </Button>
          </Card>
        </div>
        <div className="flex w-[392px] max-w-full shrink-0 flex-col gap-3.5">
          <BudgetsCard agents={agents} refresh={refresh} spend={spend} unreachable={unreachable} />
          <Light />
          <Help agents={agents} />
        </div>
      </div>
    </div>
  )
}

function Card({ children, hero, title }: { children: ReactNode; hero?: boolean; title: string }) {
  const id = useId()

  return (
    <Glass aria-labelledby={id} className="flex shrink-0 flex-col gap-3 px-[22px] pt-5 pb-[18px]" level={hero ? 'hero' : 'panel'} role="region">
      <h2 className="font-display text-title-lg font-semibold tracking-title" id={id}>
        {title}
      </h2>
      {children}
    </Glass>
  )
}

// ── the Company's names ──────────────────────────────────────────────────────

type CompanySave = { kind: 'error'; message: string } | { kind: 'idle' } | { kind: 'saved'; note: string } | { kind: 'saving' }

/** The Company's name, the Owner's name and where the Agents email the Owner. Every Agent is
 *  told the names after a save. */
function CompanyCard({ agents }: { agents: JoyAgent[] }) {
  const [names, setNames] = useState<Company | null>(null)
  const [unreadable, setUnreadable] = useState(false)
  const [save, setSave] = useState<CompanySave>({ kind: 'idle' })

  useEffect(() => {
    let alive = true

    staffApi
      .company()
      .then(company => alive && setNames(company))
      .catch(() => alive && setUnreadable(true))

    return () => {
      alive = false
    }
  }, [])

  if (names === null) {
    return (
      <Card title={text.company.title}>
        <p className="text-body text-ink-soft" role="status">
          {unreadable ? text.company.unknown : text.company.loading}
        </p>
      </Card>
    )
  }

  const submit = (event: FormEvent) => {
    event.preventDefault()

    if (save.kind === 'saving') {
      return
    }

    setSave({ kind: 'saving' })
    staffApi
      .setCompany(names)
      .then(async saved => {
        setNames(saved)

        const told = await tellEveryAgent(agents.map(agent => agent.id))
        const missed = agents.filter(agent => told[agent.id] === 'failed').map(agent => agent.name)

        setSave({ kind: 'saved', note: missed.length ? text.company.notTold(missed) : text.company.saved })
      })
      .catch((error: unknown) => setSave({ kind: 'error', message: refusal(error) ?? text.company.failed }))
  }

  const field = (key: keyof Company, label: string, extra: { placeholder?: string; type?: string } = {}) => (
    <label className="flex flex-col gap-1.5">
      <span className="text-small font-bold">{label}</span>
      <input
        className={FIELD}
        maxLength={key === 'ownerEmail' ? 254 : 80}
        onChange={event => {
          setNames({ ...names, [key]: event.target.value })
          setSave({ kind: 'idle' })
        }}
        value={names[key]}
        {...extra}
      />
    </label>
  )

  return (
    <Card title={text.company.title}>
      <p className="text-body text-ink-soft">{text.company.note}</p>
      <form className="flex flex-col gap-3" noValidate onSubmit={submit}>
        <div className="flex flex-wrap gap-3 *:min-w-[200px] *:flex-1">
          {field('name', text.company.name)}
          {field('owner', text.company.owner)}
        </div>
        {field('ownerEmail', text.company.email, { placeholder: text.company.emailPlaceholder, type: 'email' })}
        <div className="flex items-center gap-3">
          <Button disabled={save.kind === 'saving'} type="submit">
            {text.company.save}
          </Button>
          {save.kind === 'saved' && (
            <span className="text-small font-semibold text-ink-soft" role="status">
              {save.note}
            </span>
          )}
          {save.kind === 'error' && (
            <span className="text-small font-semibold text-stop-ink" role="alert">
              {save.message}
            </span>
          )}
        </div>
      </form>
    </Card>
  )
}

// ── Budgets ──────────────────────────────────────────────────────────────────

function BudgetsCard({
  agents,
  refresh,
  spend,
  unreachable
}: {
  agents: JoyAgent[]
  refresh: () => void
  spend: null | Spend
  unreachable: boolean
}) {
  if (spend === null) {
    // Nothing is known yet: no amount and no Budget is shown, rather than a zero that was never counted.
    return (
      <Card hero title={text.budgets.title}>
        <p className="text-body text-ink-soft" role="status">
          {unreachable ? text.budgets.unknown : text.budgets.loading}
        </p>
      </Card>
    )
  }

  const names = Object.fromEntries(agents.map(agent => [agent.id, agent.name]))
  // Every Agent the Owner knows, then anyone else the books name (an Agent that has since left).
  const rows = [...agents.map(agent => agent.id), ...Object.keys(spend.byAgent).filter(id => !(id in names))]
  const mascots = Object.fromEntries(agents.map(agent => [agent.id, agent.mascot]))

  return (
    <Card hero title={text.budgets.title}>
      <BudgetField amount={spend.budgets.companyPerDay} label={text.budgets.company} name="companyPerDay" onSaved={refresh} />
      <BudgetField amount={spend.budgets.agentPerDay} label={text.budgets.agent} name="agentPerDay" onSaved={refresh} />
      <p className="text-small text-ink-soft">{text.budgets.note}</p>
      {spend.budgets.planRunsPerDay !== undefined && (
        <>
          <BudgetField amount={spend.budgets.planRunsPerDay} label={text.budgets.planRuns} name="planRunsPerDay" onSaved={refresh} />
          <p className="text-small text-ink-soft">{text.budgets.planRunsNote(spend.planRunsUsed ?? 0)}</p>
        </>
      )}

      {budgetReasons(spend, names).map(reason => (
        <p className="rounded-row bg-signal/26 px-3.5 py-2.5 text-body font-bold" key={reason} role="status">
          {reason}
        </p>
      ))}

      <div className="flex flex-col gap-2.5 border-t border-ink/12 pt-3.5">
        <div className="text-label font-bold tracking-label text-ink-quiet uppercase">{text.budgets.today}</div>
        <SpendRow
          budget={spend.budgets.companyPerDay}
          label={text.budgets.companyRow}
          onPlan={spend.onPlanCalls}
          spent={spend.company}
          strong
          unpriced={spend.unpricedCalls}
        />
        <ul className="flex flex-col gap-2.5">
          {rows.map(id => (
            <li aria-label={names[id] ?? id} key={id}>
              <SpendRow
                budget={spend.budgets.agentPerDay}
                fill={mascots[id] ? AGENT_BG[mascots[id]] : undefined}
                label={names[id] ?? id}
                onPlan={spend.onPlanByAgent[id] ?? 0}
                spent={spend.byAgent[id] ?? 0}
                unpriced={spend.unpricedByAgent[id] ?? 0}
              />
            </li>
          ))}
        </ul>
      </div>

      {spend.onPlanCalls > 0 && <p className="text-small font-semibold text-ink">{text.budgets.onPlanNote(spend.onPlanCalls)}</p>}
      {spend.unpricedCalls > 0 && (
        <p className="text-small font-semibold text-ink">{text.budgets.unpriced(spend.unpricedCalls, spend.unpricedModels)}</p>
      )}
      <p className="text-small text-ink-soft">{text.budgets.estimate}</p>
    </Card>
  )
}

function shown(amount: null | number, runs = false): string {
  return amount === null ? '' : runs ? String(amount) : amount.toFixed(2)
}

/** One Budget: a money box that saves on Enter or Save, and a way to take the limit away.
 *  The limit of runs on the plan is kept the same way, as a whole number without the "$". */
function BudgetField({
  amount,
  label,
  name,
  onSaved
}: {
  amount: null | number
  label: string
  name: 'agentPerDay' | 'companyPerDay' | 'planRunsPerDay'
  onSaved: () => void
}) {
  const id = useId()
  const runs = name === 'planRunsPerDay'
  const [typed, setTyped] = useState(shown(amount, runs))
  // While the Owner is typing, a refresh must not put the old amount back.
  const [dirty, setDirty] = useState(false)
  const [busy, setBusy] = useState(false)
  const [note, setNote] = useState<null | { failed: boolean; words: string }>(null)

  useEffect(() => {
    if (!dirty) {
      setTyped(shown(amount, runs))
    }
  }, [amount, dirty, runs])

  const save = async (value: null | number | string) => {
    setBusy(true)
    setNote(null)

    try {
      const budgets = await booksApi.setBudgets({ [name]: value })

      setTyped(shown(budgets[name] ?? null, runs))
      setDirty(false)
      setNote({ failed: false, words: text.budgets.saved })
      onSaved()
    } catch (error) {
      // The engine's own sentence when it refused the amount. What was typed stays.
      setNote({ failed: true, words: refusal(error) ?? text.budgets.failed })
    } finally {
      setBusy(false)
    }
  }

  const submit = (event: FormEvent) => {
    event.preventDefault()
    void save(parseBudget(typed))
  }

  return (
    <form className="flex flex-col gap-1.5" onSubmit={submit}>
      <label className="text-body font-bold" htmlFor={id}>
        {label}
      </label>
      <div className="flex items-center gap-2">
        <span className={cn(FIELD, 'flex flex-1 items-center gap-1 focus-within:border-ink')}>
          {!runs && (
            <span aria-hidden className="text-ink-soft">
              $
            </span>
          )}
          <input
            autoComplete="off"
            className="min-w-0 flex-1 bg-transparent font-semibold outline-none placeholder:font-normal placeholder:text-placeholder"
            id={id}
            inputMode={runs ? 'numeric' : 'decimal'}
            onChange={event => {
              setTyped(event.target.value)
              setDirty(true)
              setNote(null)
            }}
            placeholder={text.budgets.placeholder}
            type="text"
            value={typed}
          />
        </span>
        <Button aria-label={`${text.budgets.save} ${label}`} disabled={busy} size="md" type="submit">
          {text.budgets.save}
        </Button>
        <Button
          aria-label={`${text.budgets.noLimit} for ${label}`}
          disabled={busy || (amount === null && !dirty)}
          onClick={() => void save(null)}
          size="md"
          variant="outline"
        >
          {text.budgets.noLimit}
        </Button>
      </div>
      {amount === null && !dirty && <p className="text-small text-ink-soft">{text.budgets.noLimitSet}</p>}
      {note && (
        <p className={cn('text-small font-semibold', note.failed ? 'text-stop-ink' : 'text-ink-soft')} role={note.failed ? 'alert' : 'status'}>
          {note.words}
        </p>
      )}
    </form>
  )
}

/** What one Agent, or the whole Company, spent today, as a bar against its Budget when it has one. */
function SpendRow({
  budget,
  fill,
  label,
  onPlan,
  spent,
  strong,
  unpriced
}: {
  budget: null | number
  fill?: string
  label: string
  /** Calls made on a subscription plan. They have no amount and are in no Budget. */
  onPlan: number
  spent: number
  strong?: boolean
  /** Calls whose price is not known. They are in no amount, and are never shown as $0.00. */
  unpriced: number
}) {
  const amount = spentLabel(spent, unpriced, onPlan)

  return (
    <div className="flex flex-col gap-1.5">
      <div className="flex items-baseline justify-between gap-3">
        <span className={cn('min-w-0 truncate text-body', strong ? 'font-bold' : 'font-semibold')}>{label}</span>
        <span className="shrink-0 text-body tabular-nums text-ink-soft">
          {budget === null ? text.budgets.spentOnly(amount) : text.budgets.of(amount, dollars(budget))}
        </span>
      </div>
      {budget !== null && <Meter fillClassName={fill} label={label} max={budget} value={spent} />}
    </div>
  )
}

// ── Agent email ──────────────────────────────────────────────────────────────

/** true: has a key. false: has none. null: the engine did not say. undefined: not asked yet. */
type KeyState = boolean | null | undefined

function AgentEmail({ agents }: { agents: JoyAgent[] }) {
  const [has, setHas] = useState<Record<string, KeyState>>({})
  const ids = agents.map(agent => agent.id).join(' ')

  useEffect(() => {
    let current = true

    for (const id of ids ? ids.split(' ') : []) {
      keysApi
        .agentMail(id)
        .catch(() => null)
        .then(state => current && setHas(known => ({ ...known, [id]: state })))
    }

    return () => {
      current = false
    }
  }, [ids])

  // An Agent that holds a key from before JoyBot gave email tools gets them now. Asked once per
  // list of Agents, and never while it cannot be told who has them already.
  const keyed = agents
    .filter(agent => has[agent.id] === true && !agent.hiring)
    .map(agent => agent.id)
    .join(' ')

  const settled = agents.every(agent => has[agent.id] !== undefined)

  useEffect(() => {
    if (!settled || !keyed) {
      return
    }

    void emailApi
      .connected()
      .then(connected => Promise.all(keyed.split(' ').filter(id => !connected.includes(id)).map(id => emailApi.setConnected(id, true))))
      .catch(() => {})
  }, [keyed, settled])

  return (
    <Card title={text.email.title}>
      <p className="text-body text-ink-soft">{text.email.note}</p>
      <ul className="flex flex-col">
        {agents.map(agent => (
          <KeyRow agent={agent} has={has[agent.id]} key={agent.id} onChange={state => setHas(known => ({ ...known, [agent.id]: state }))} />
        ))}
      </ul>
    </Card>
  )
}

function KeyRow({ agent, has, onChange }: { agent: JoyAgent; has: KeyState; onChange: (has: boolean) => void }) {
  const [typed, setTyped] = useState('')
  const [busy, setBusy] = useState(false)
  const [note, setNote] = useState<null | { failed: boolean; words: string }>(null)

  const run = async (work: () => Promise<void>, done: { has: boolean; words: string }, failed: string) => {
    setBusy(true)
    setNote(null)

    try {
      await work()
    } catch {
      setNote({ failed: true, words: failed })
      setBusy(false)

      return
    }

    // The key is gone from this screen the moment the engine has it.
    setTyped('')
    onChange(done.has)

    // The Agent's email tools follow its key. A key that is saved stays saved if they cannot be given.
    try {
      const changed = await emailApi.setConnected(agent.id, done.has)

      setNote({ failed: false, words: done.has && changed ? text.email.savedLater(agent.name) : done.words })
    } catch {
      setNote(done.has ? { failed: true, words: text.email.notConnected(agent.name) } : { failed: false, words: done.words })
    } finally {
      setBusy(false)
    }
  }

  const test = () => {
    setNote(null)
    // The Agent's conversation opens with the request in it; a failure is told there.
    sendTestEmail(agent.id).catch(() => setNote({ failed: true, words: text.email.testFailed }))
  }

  const save = (event: FormEvent) => {
    event.preventDefault()

    if (!typed.trim()) {
      setNote({ failed: true, words: text.email.empty })

      return
    }

    void run(() => keysApi.setAgentMail(agent.id, typed), { has: true, words: text.email.saved }, text.email.failed)
  }

  const remove = () =>
    void run(() => keysApi.removeAgentMail(agent.id), { has: false, words: text.email.removed }, text.email.removeFailed)

  return (
    <li aria-label={agent.name} className="flex flex-col gap-1.5 border-t border-ink/12 py-3 first:border-t-0 first:pt-1 last:pb-0">
      <div className="flex flex-wrap items-center gap-x-3 gap-y-2">
        <Mascot name={agent.mascot} size={38} />
        <div className="flex w-[124px] shrink-0 flex-col gap-0.5">
          <span className="truncate text-body-lg font-bold">{agent.name}</span>
          {has === undefined ? (
            <span className="text-small text-ink-quiet">&nbsp;</span>
          ) : has === null ? (
            <span className="text-small text-ink-soft">{text.email.unknown}</span>
          ) : (
            <Tag className="self-start" tone={has ? 'ok' : 'quiet'}>
              {has ? text.email.has : text.email.none}
            </Tag>
          )}
        </div>
        <form className="flex min-w-[min(240px,100%)] flex-1 items-center gap-2" onSubmit={save}>
          <input
            aria-label={text.email.label(agent.name)}
            autoComplete="off"
            className={cn(FIELD, 'flex-1')}
            onChange={event => {
              setTyped(event.target.value)
              setNote(null)
            }}
            placeholder={text.email.placeholder}
            spellCheck={false}
            type="password"
            value={typed}
          />
          <Button disabled={busy} size="md" type="submit">
            {has ? text.email.replace : text.email.save}
          </Button>
          {has && (
            <Button disabled={busy} onClick={remove} size="md" variant="outline">
              {text.email.remove}
            </Button>
          )}
        </form>
        {has && (
          <Button disabled={busy} onClick={test} size="md" variant="outline">
            {text.email.test}
          </Button>
        )}
      </div>
      {note && (
        <p className={cn('pl-[50px] text-small font-semibold', note.failed ? 'text-stop-ink' : 'text-ink-soft')} role={note.failed ? 'alert' : 'status'}>
          {note.words}
        </p>
      )}
    </li>
  )
}
