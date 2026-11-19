import { type ReactNode, useState } from 'react'

import { Tag } from '@/components/Badge'
import { Button } from '@/components/Button'
import { Toggle } from '@/components/Controls'
import { Glass } from '@/components/Glass'
import { type ApprovalRuleId, type ModelProvider, settings as data } from '@/data'
import { t } from '@/i18n'
import { money } from '@/i18n/format'
import { cn } from '@/lib/cn'
import { Page, PageTitle } from '@/shell/Page'
import { useSample } from '@/shell/sample'

const text = t.settings

type SectionId = keyof Omit<typeof text.sections, 'label'>

const SECTIONS: SectionId[] = ['models', 'budgets', 'approvals', 'brain', 'email', 'pc', 'about']

// Only these sections have been designed; the rest are not built yet.
const BUILT: SectionId[] = ['models', 'budgets', 'approvals', 'pc']

export function Settings() {
  return (
    <Page header={<PageTitle title={text.title} subtitle={text.subtitle} />} className="gap-3.5">
      <SectionNav />
      <div className="flex min-h-0 min-w-0 flex-1 basis-0 flex-col gap-3.5 overflow-y-auto">
        <ModelsCard />
        <ClaudeCodeCard />
        <ThisPcCard />
      </div>
      <div className="flex min-h-0 w-[372px] shrink-0 flex-col gap-3.5 overflow-y-auto">
        <BudgetsCard />
        <ApprovalRulesCard />
      </div>
    </Page>
  )
}

function CardTitle({ children, className }: { children: ReactNode; className?: string }) {
  return <h2 className={cn('font-display text-title font-semibold', className)}>{children}</h2>
}

function SectionNav() {
  const { notConnected } = useSample()
  const [active, setActive] = useState<SectionId>('models')

  const open = (id: SectionId) => {
    if (BUILT.includes(id)) {
      setActive(id)

      return
    }

    notConnected(text.actions.section(text.sections[id]))
  }

  return (
    <Glass className="flex w-[196px] shrink-0 flex-col p-2">
      <nav aria-label={text.sections.label}>
        <ul className="flex flex-col gap-0.5">
          {SECTIONS.map(id => {
            const current = id === active

            return (
              <li key={id}>
                <button
                  type="button"
                  aria-current={current ? 'true' : undefined}
                  onClick={() => open(id)}
                  className={cn(
                    'w-full rounded-field px-3.5 py-[9px] text-left text-body',
                    current ? 'bg-ink font-bold text-on-ink' : 'font-semibold text-ink hover:bg-ink/6'
                  )}
                >
                  {text.sections[id]}
                </button>
              </li>
            )
          })}
        </ul>
      </nav>
    </Glass>
  )
}

function ModelsCard() {
  return (
    <Glass level="hero" className="flex shrink-0 flex-col px-[22px] pt-5 pb-4">
      <div className="flex items-baseline justify-between pb-2.5">
        <CardTitle className="text-title-lg">{text.models.title}</CardTitle>
        <span className="text-small text-ink-soft">{text.models.aside}</span>
      </div>
      <ul>
        {data.models.map(model => (
          <ModelRow key={model.id} model={model} />
        ))}
      </ul>
      <p className="border-t border-ink/12 pt-2.5 text-small text-ink-soft">{text.models.vault}</p>
    </Glass>
  )
}

function ModelRow({ model }: { model: ModelProvider }) {
  const { notConnected } = useSample()
  const unavailable = model.status === 'unavailable'

  const keyState = model.isDefault
    ? text.models.usedByDefault
    : model.key.saved && model.key.endsIn
      ? text.models.endsIn(model.key.endsIn)
      : text.models.notAdded

  return (
    <li className="flex items-center gap-3 border-t border-ink/12 py-3">
      <ModelMark model={model} />
      <div className="flex min-w-0 flex-1 flex-col gap-px">
        <div className={cn('text-body-lg font-bold', unavailable ? 'text-ink-mid' : 'text-ink')}>{model.name}</div>
        <div className="text-small text-ink-soft">
          {unavailable ? model.note : `${text.models.apiKey} · ${keyState}`}
        </div>
      </div>
      {model.status === 'connected' && (
        <Tag tone="ok" className="rounded-full px-[11px] py-[3px]">
          {text.models.connected}
        </Tag>
      )}
      {model.status === 'notAdded' && (
        <Button variant="outline" className="h-[30px] px-3.5" onClick={() => notConnected(text.actions.addKey(model.name))}>
          {text.models.addKey}
        </Button>
      )}
    </li>
  )
}

/** The ring before each model: filled for the default, dashed when it cannot be used yet. */
function ModelMark({ model }: { model: ModelProvider }) {
  if (model.isDefault) {
    return (
      <span aria-hidden className="flex size-5 shrink-0 items-center justify-center rounded-full border-2 border-ink">
        <span className="size-2.5 rounded-full bg-ink" />
      </span>
    )
  }

  return (
    <span
      aria-hidden
      className={cn(
        'size-5 shrink-0 rounded-full border-2',
        model.status === 'unavailable' ? 'border-dashed border-ink/30' : 'border-ink/40'
      )}
    />
  )
}

function ClaudeCodeCard() {
  const [on, setOn] = useState(data.claudeCode.on)

  return (
    <Glass className="flex shrink-0 items-center gap-4 px-[22px] py-[18px]">
      <div className="flex flex-1 flex-col gap-[3px]">
        <CardTitle>{text.claudeCode.title}</CardTitle>
        <p className="text-body text-ink-soft">{text.claudeCode.detail(data.claudeCode.maxAtOnce)}</p>
      </div>
      <Toggle checked={on} onChange={setOn} label={text.claudeCode.title} size="lg" />
    </Glass>
  )
}

function ThisPcCard() {
  const pc = data.thisPc
  const [lightMode, setLightMode] = useState(pc.lightMode)

  return (
    <Glass className="flex shrink-0 items-center gap-4 px-[22px] py-[18px]">
      <div className="flex flex-1 flex-col gap-[3px]">
        <CardTitle>{text.thisPc.title}</CardTitle>
        <p className="text-body text-ink-soft">{text.thisPc.detail(pc.memoryGb, pc.agentsAtOnce, pc.lightModeForGb)}</p>
      </div>
      <div className="flex items-center gap-2.5">
        <span className="text-body font-semibold">{text.thisPc.lightMode}</span>
        <Toggle checked={lightMode} onChange={setLightMode} label={text.thisPc.lightMode} size="lg" />
      </div>
    </Glass>
  )
}

function BudgetsCard() {
  const { notConnected } = useSample()

  return (
    <Glass className="flex shrink-0 flex-col px-5 pt-[18px] pb-3">
      <CardTitle className="pb-2">{text.budgets.title}</CardTitle>
      <ul>
        {data.budgets.map(budget => {
          const label = text.budgets[budget.id]

          return (
            <li key={budget.id} className="flex items-center justify-between border-t border-ink/12 py-2.5">
              <span className="text-body">{label}</span>
              <button
                type="button"
                aria-label={text.budgets.change(label)}
                onClick={() => notConnected(text.actions.changeBudget(label))}
                className="rounded-chip bg-white/70 px-3 py-1 text-body font-bold hover:bg-white"
              >
                {money(budget.amount)}
              </button>
            </li>
          )
        })}
      </ul>
      <p className="border-t border-ink/12 pt-2 pb-1 text-small text-ink-soft">{text.budgets.footer}</p>
    </Glass>
  )
}

function ApprovalRulesCard() {
  // Only the switches the Owner has flipped; the rest keep their saved position.
  const [changed, setChanged] = useState<Partial<Record<ApprovalRuleId, boolean>>>({})

  const set = (id: ApprovalRuleId, on: boolean) => setChanged(current => ({ ...current, [id]: on }))

  return (
    <Glass className="flex shrink-0 flex-col px-5 pt-[18px] pb-3">
      <div className="flex items-baseline justify-between pb-2">
        <CardTitle>{text.approvals.title}</CardTitle>
        <span className="text-small text-ink-soft">{text.approvals.aside}</span>
      </div>
      <ul>
        {data.approvalRules.map(rule => {
          const label = text.approvals.rules[rule.id]

          return (
            <li
              key={rule.id}
              className="flex items-center justify-between gap-3 border-t border-ink/12 py-2.5 last:pb-1.5"
            >
              <span className="text-body">{label}</span>
              <Toggle
                checked={rule.locked || (changed[rule.id] ?? rule.on)}
                onChange={on => set(rule.id, on)}
                label={label}
                disabled={rule.locked}
              />
            </li>
          )
        })}
      </ul>
    </Glass>
  )
}
