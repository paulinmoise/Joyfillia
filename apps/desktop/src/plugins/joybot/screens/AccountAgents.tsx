import { useEffect, useState } from 'react'

import type { JoyAgent } from '../agents'
import { call } from '../brain/api'
import { t } from '../i18n'
import type { Plans, ThinksOn } from '../plans/api'
import { plansApi } from '../plans/api'
import { type ListPrice, type ModelChoice, offered, type OfferedProvider, pinKey, priceLine, readPins, shownModels, writePins } from '../plans/models'
import { keysApi } from '../settings/keys'
import { cn } from '../ui/cn'
import { Tag } from '../ui/components/Badge'
import { Segmented } from '../ui/components/Controls'
import { Dialog } from '../ui/components/Dialog'
import { IconCheck, IconSearch, IconStar } from '../ui/components/icons'
import { Mascot } from '../ui/mascots/Mascot'

import { Card, type CreditPrice, creditsApi, creditsLine } from './AccountCard'

const text = t.accounts.agents

/** JOYBOT: brief 304, slice 4. `waiting`: the line shown while main waits for an answer in Joyfillia's own window. */
type Change = (work: () => Promise<unknown>, done?: string, waiting?: string) => void

/** How each Agent thinks: on the plan or on a key, and with which model. Changed here for any Agent. */
export function AgentsCard({
  agents,
  busy,
  change,
  planUsable,
  plans
}: {
  agents: JoyAgent[]
  busy: boolean
  change: Change
  /** Whether an Agent can be put on the plan right now. */
  planUsable: boolean
  plans: Plans
}) {
  const [picking, setPicking] = useState<JoyAgent | null>(null)
  const rows = agents.filter(agent => plans.agents[agent.id])

  return (
    <Card note={text.note} title={text.title}>
      <ul className="flex flex-col">
        {rows.map(agent => {
          const how = plans.agents[agent.id]!
          const onPlan = how.on === 'plan'

          return (
            <li className="flex flex-wrap items-center gap-3 border-t border-line py-3 first:border-t-0 first:pt-0 last:pb-0" key={agent.id}>
              <Mascot name={agent.mascot} size={34} />
              <div className="flex min-w-[140px] flex-1 flex-col gap-0.5">
                <span className="flex items-center gap-2 text-body-lg font-bold">
                  {agent.name}
                  {agent.role && <span className="text-small font-normal text-ink-soft">{agent.role}</span>}
                </span>
                {onPlan ? (
                  <span className="text-small text-ink-soft">{text.onPlan}</span>
                ) : (
                  <button
                    className="self-start text-left text-small text-ink-soft underline underline-offset-2 hover:text-ink disabled:opacity-40"
                    disabled={busy}
                    onClick={() => setPicking(agent)}
                    type="button"
                  >
                    {how.model ? text.model(how.model) : text.noModel}
                  </button>
                )}
              </div>
              {onPlan && plans.chat.runsByAgent[agent.id] !== undefined && <Tag tone="quiet">{text.runs(plans.chat.runsByAgent[agent.id] ?? 0)}</Tag>}
              <Segmented<ThinksOn>
                items={[
                  { id: 'plan', label: text.plan },
                  { id: 'key', label: text.key }
                ]}
                label={text.choose(agent.name)}
                onChange={on =>
                  on !== how.on && !busy && change(() => plansApi.setThinks(agent.id, on), text.next(agent.name), on === 'plan' ? t.shell.asks.waiting : undefined)
                }
                value={how.on}
              />
            </li>
          )
        })}
      </ul>
      {!planUsable && <p className="text-small text-ink-soft">{text.planFirst}</p>}
      {picking && (
        <ModelDialog
          agent={picking}
          current={plans.agents[picking.id]}
          onClose={() => setPicking(null)}
          onPicked={choice => {
            setPicking(null)
            change(() => keysApi.setModel(picking.id, choice.provider, choice.model), text.next(picking.name))
          }}
        />
      )}
    </Card>
  )
}

/** The model picker for one Agent on a key: search, the models the Company's keys offer, the pinned
 *  ones first, and what each costs at its provider's list price. */
function ModelDialog({
  agent,
  current,
  onClose,
  onPicked
}: {
  agent: JoyAgent
  current: undefined | { model: string; provider: string }
  onClose: () => void
  onPicked: (choice: ModelChoice) => void
}) {
  const say = text.picker
  const [choices, setChoices] = useState<ModelChoice[] | null>(null)
  const [unreadable, setUnreadable] = useState(false)
  const [prices, setPrices] = useState<Record<string, ListPrice | null>>({})
  const [credits, setCredits] = useState<CreditPrice[]>([])
  const [typed, setTyped] = useState('')
  const [pins, setPins] = useState<string[]>(readPins)

  useEffect(() => {
    let alive = true

    // A model on Joyfillia credits shows its credits per usual turn (brief 123), not a list price.
    creditsApi
      .read()
      .then(found => alive && setCredits(found.prices))
      .catch(() => undefined)

    keysApi
      .modelOptions(agent.id)
      .then(async (providers: OfferedProvider[]) => {
        const found = offered(providers)

        if (!alive) {
          return
        }

        setChoices(found)

        // The prices come after the list: a provider's price list can take a moment.
        for (const provider of new Set(found.map(choice => choice.provider))) {
          const models = found.filter(choice => choice.provider === provider).map(choice => choice.model)

          const answer = await call<{ prices: Record<string, ListPrice | null> }>('/models/prices', {
            method: 'POST',
            body: { provider, models }
          }).catch(() => null)

          if (alive && answer) {
            setPrices(now => ({ ...now, ...Object.fromEntries(Object.entries(answer.prices).map(([model, price]) => [`${provider}:${model}`, price])) }))
          }
        }
      })
      .catch(() => alive && setUnreadable(true))

    return () => {
      alive = false
    }
  }, [agent.id])

  const pin = (choice: ModelChoice) => {
    const key = pinKey(choice)
    const next = pins.includes(key) ? pins.filter(one => one !== key) : [...pins, key]

    setPins(next)
    writePins(next)
  }

  const shown = choices ? shownModels(choices, typed, pins) : []

  return (
    <Dialog className="w-[560px]" onClose={onClose} title={say.title(agent.name)}>
      <p className="-mt-2 text-body-lg text-ink-soft">{say.lead}</p>
      <label className="glass-field flex h-10 shrink-0 items-center gap-2 rounded-field px-3.5">
        <IconSearch className="shrink-0 text-ink-quiet" size={15} />
        <span className="sr-only">{say.search}</span>
        <input
          autoFocus
          className="min-w-0 flex-1 bg-transparent text-body-lg font-semibold outline-none placeholder:font-normal placeholder:text-placeholder"
          onChange={event => setTyped(event.target.value)}
          placeholder={say.search}
          spellCheck={false}
          value={typed}
        />
      </label>
      {choices === null ? (
        <p className="text-body text-ink-soft" role="status">
          {unreadable ? say.unknown : t.accounts.loading}
        </p>
      ) : shown.length === 0 ? (
        <p className="text-body text-ink-soft">{choices.length === 0 ? say.noKey : say.none}</p>
      ) : (
        <ul aria-label={say.list} className="-mx-1.5 flex max-h-[380px] min-h-0 flex-col gap-0.5 overflow-y-auto px-1.5">
          {shown.map(choice => {
            const key = pinKey(choice)
            const chosen = current?.model === choice.model && current.provider === choice.provider
            const price = creditsLine(choice, credits) ?? priceLine(prices[key])

            return (
              <li className={cn('flex items-center gap-1 rounded-row', chosen ? 'bg-ink/6' : 'hover:bg-ink/6')} key={key}>
                <button
                  aria-current={chosen ? 'true' : undefined}
                  className="flex min-w-0 flex-1 flex-col gap-0.5 rounded-row px-2.5 py-2 text-left"
                  onClick={() => onPicked(choice)}
                  type="button"
                >
                  <span className="flex items-center gap-2 text-body font-bold">
                    <span className="truncate">{choice.model}</span>
                    {chosen && <IconCheck className="shrink-0" size={14} />}
                  </span>
                  <span className="text-small text-ink-soft">{price ? say.costs(choice.providerName, price) : choice.providerName}</span>
                </button>
                <button
                  aria-label={pins.includes(key) ? say.unpin(choice.model) : say.pin(choice.model)}
                  aria-pressed={pins.includes(key)}
                  className="flex size-8 shrink-0 items-center justify-center rounded-full hover:bg-ink/10"
                  onClick={() => pin(choice)}
                  type="button"
                >
                  <IconStar filled={pins.includes(key)} size={15} />
                </button>
              </li>
            )
          })}
        </ul>
      )}
      <p className="text-small text-ink-quiet">{say.note}</p>
    </Dialog>
  )
}
