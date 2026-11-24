import { type FormEvent, useId, useState } from 'react'

import { CHIEF_OF_STAFF_ID } from '../agents'
import { useAgents } from '../hermes'
import { t } from '../i18n'
import { DEFAULT_BUDGET, loopsApi, saidWhy } from '../loops/client'
import { usePlans } from '../plans/usePlans'
import { Button } from '../ui/components/Button'
import { ChoiceChips } from '../ui/components/Controls'
import { Dialog } from '../ui/components/Dialog'
import { Mascot } from '../ui/mascots/Mascot'

const text = t.loops.create
const words = t.loops
/** The add-on refuses a field longer than this (`loops.MOST_TEXT`); the box stops there first. */
const MOST_TEXT = 3000
/** The engine's efforts behind "Thinks quickly" and "Thinks carefully". Quickly is the default (design, choice 18). */
const EFFORTS = { quickly: 'low', carefully: 'high' } as const

type Effort = keyof typeof EFFORTS

/** New Loop, as New Mission: a sentence, an Agent, then When, Thinks on, Budget per run and Tell me. Every rule
 *  of what a Loop may hold is the door's (`loops.py`); what it refuses is shown in its own words. */
export function NewLoopDialog({ onClose, onMade }: { onClose: () => void; onMade: () => void }) {
  const { agents } = useAgents()
  const { plans } = usePlans()
  // An Agent whose hiring broke off is not ready to run anything.
  const runners = agents.filter(agent => !agent.hiring)
  const [sentence, setSentence] = useState('')
  const [agentId, setAgentId] = useState(CHIEF_OF_STAFF_ID)
  const [when, setWhen] = useState('')
  const [effort, setEffort] = useState<Effort>('quickly')
  const [budget, setBudget] = useState(DEFAULT_BUDGET.toFixed(2))
  const [error, setError] = useState<null | string>(null)
  const [making, setMaking] = useState(false)
  const helpId = useId()

  const amount = budget.trim() === '' ? Number.NaN : Number(budget)
  const ready = sentence.trim() !== '' && when.trim() !== '' && Number.isFinite(amount) && !making
  const on = plans?.agents[agentId]?.on ?? null

  const submit = (event: FormEvent) => {
    event.preventDefault()

    if (!ready) {
      return
    }

    setError(null)
    setMaking(true)
    loopsApi
      .make({ agentId, sentence, schedule: when, effort: EFFORTS[effort], budget: amount })
      .then(onMade)
      .catch((failed: unknown) => setError(saidWhy(failed) ?? words.failed))
      .finally(() => setMaking(false))
  }

  return (
    <Dialog className="w-[560px]" onClose={onClose} title={text.title}>
      <form className="flex flex-col gap-4" onSubmit={submit}>
        <label className="flex flex-col gap-1.5">
          <span className="text-small font-bold">{text.sentence}</span>
          <textarea
            autoFocus
            className="glass-field min-h-[88px] resize-y rounded-field px-3.5 py-2.5 text-body-lg leading-[22px] outline-none placeholder:text-placeholder focus-visible:border-ink"
            disabled={making}
            maxLength={MOST_TEXT}
            onChange={event => setSentence(event.target.value)}
            value={sentence}
          />
        </label>

        <ChoiceChips
          disabled={making}
          items={runners.map(option => ({ id: option.id, label: option.name, icon: <Mascot name={option.mascot} size={26} /> }))}
          label={text.agent}
          name="loop-agent"
          onChange={setAgentId}
          value={agentId}
        />

        <div className="flex flex-col gap-1.5">
          <label className="flex flex-col gap-1.5">
            <span className="text-small font-bold">{text.when}</span>
            <input
              aria-describedby={helpId}
              className="glass-field h-11 rounded-field px-3.5 text-body-lg outline-none focus-visible:border-ink"
              disabled={making}
              maxLength={MOST_TEXT}
              onChange={event => setWhen(event.target.value)}
              value={when}
            />
          </label>
          <span className="text-small text-ink-soft" id={helpId}>
            {text.whenHelp}
          </span>
        </div>

        <ChoiceChips
          disabled={making}
          items={(Object.keys(EFFORTS) as Effort[]).map(id => ({ id, label: words.thinks(id, on) }))}
          label={text.thinksOn}
          name="loop-effort"
          onChange={setEffort}
          value={effort}
        />

        <label className="flex flex-col gap-1.5">
          <span className="text-small font-bold">{text.budget}</span>
          <input
            className="glass-field h-11 w-[140px] rounded-field px-3.5 text-body-lg outline-none focus-visible:border-ink"
            disabled={making}
            inputMode="decimal"
            min="0"
            onChange={event => setBudget(event.target.value)}
            step="0.01"
            type="number"
            value={budget}
          />
        </label>

        <ChoiceChips
          disabled={making}
          items={[{ id: 'quiet', label: text.quietly }]}
          label={text.tellMe}
          name="loop-tell"
          onChange={() => undefined}
          value="quiet"
        />

        {error && (
          <p className="text-small font-semibold text-stop-ink" role="alert">
            {error}
          </p>
        )}

        <div className="flex justify-end gap-2">
          <Button onClick={onClose} size="md" variant="outline">
            {text.cancel}
          </Button>
          <Button disabled={!ready} size="md" type="submit">
            {making ? text.making : text.make}
          </Button>
        </div>
      </form>
    </Dialog>
  )
}
