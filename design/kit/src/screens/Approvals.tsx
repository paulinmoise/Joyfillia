import { useState } from 'react'

import { CountBadge, SectionLabel, Tag } from '@/components/Badge'
import { Button } from '@/components/Button'
import { Toggle } from '@/components/Controls'
import { Glass } from '@/components/Glass'
import { IconCheck, IconClose } from '@/components/icons'
import { type ApprovalDocument, type ApprovalReview, approvals as data, company, type WaitingApproval } from '@/data'
import { t } from '@/i18n'
import { cn } from '@/lib/cn'
import { Mascot } from '@/mascots/Mascot'
import { Page, PageTitle } from '@/shell/Page'
import { useSample } from '@/shell/sample'

const text = t.approvals

function workspaceName(id: string) {
  return company.workspaces.find(workspace => workspace.id === id)?.name ?? id
}

export function Approvals() {
  const [selectedId, setSelectedId] = useState(data.waiting[0]?.id)
  const [rules, setRules] = useState<Record<string, boolean>>({})
  const selected = data.waiting.find(approval => approval.id === selectedId)

  return (
    <Page header={<PageTitle title={text.title} subtitle={text.subtitle} />} className="gap-3.5">
      <div className="flex min-h-0 w-[392px] shrink-0 flex-col gap-2.5 overflow-y-auto">
        <div className="flex items-center gap-2 px-1 pt-0.5">
          <SectionLabel className="text-ink-soft">{text.waiting.title}</SectionLabel>
          <CountBadge size={20}>{data.waiting.length}</CountBadge>
        </div>
        <ul aria-label={text.waiting.listLabel} className="flex flex-col gap-2.5">
          {data.waiting.map(approval => (
            <li key={approval.id}>
              <WaitingCard
                approval={approval}
                selected={approval.id === selectedId}
                onSelect={() => setSelectedId(approval.id)}
              />
            </li>
          ))}
        </ul>

        <SectionLabel className="px-1 pt-3 text-ink-soft">{text.earlier.title}</SectionLabel>
        <Glass className="shrink-0 px-4 py-1.5">
          <ul className="flex flex-col">
            {data.decided.map(approval => (
              <li key={approval.id} className="flex items-center gap-2.5 border-ink/12 py-2.5 not-first:border-t">
                {approval.decision === 'approved' ? (
                  <span className="flex size-6 shrink-0 items-center justify-center rounded-full bg-ink text-on-ink">
                    <IconCheck size={13} strokeWidth={2.6} />
                  </span>
                ) : (
                  <span className="flex size-6 shrink-0 items-center justify-center rounded-full border-[1.5px] border-ink">
                    <IconClose size={12} strokeWidth={2.6} />
                  </span>
                )}
                <div className="flex min-w-0 flex-1 flex-col">
                  <div className="text-body font-semibold">{approval.title}</div>
                  <div className="text-small text-ink-soft">{text.decided[approval.decision](approval.decidedAt)}</div>
                </div>
              </li>
            ))}
          </ul>
        </Glass>
      </div>

      {selected && (
        <Detail
          approval={selected}
          ruleOn={rules[selected.id] ?? false}
          onRuleChange={on => setRules(current => ({ ...current, [selected.id]: on }))}
        />
      )}
    </Page>
  )
}

function WaitingCard({
  approval,
  selected,
  onSelect
}: {
  approval: WaitingApproval
  selected: boolean
  onSelect: () => void
}) {
  const agent = company.agents[approval.agentId]

  return (
    <button
      type="button"
      aria-pressed={selected}
      onClick={onSelect}
      className={cn(
        'flex w-full items-start gap-3 rounded-card py-3.5 pr-4 pl-3.5 text-left',
        selected ? 'border-2 border-ink bg-white/60 backdrop-blur-hero' : 'glass hover:bg-white/40'
      )}
    >
      <Mascot name={agent.mascot} size={42} />
      <span className="flex min-w-0 flex-1 flex-col gap-[5px]">
        <span className="text-body-lg leading-[21px] font-bold">{approval.title}</span>
        <span className="flex items-center gap-2">
          <Tag>{text.kinds[approval.kind]}</Tag>
          <span className="truncate text-small text-ink-soft">
            {text.meta(workspaceName(approval.workspaceId), approval.askedAgo)}
          </span>
        </span>
      </span>
    </button>
  )
}

function Detail({
  approval,
  ruleOn,
  onRuleChange
}: {
  approval: WaitingApproval
  ruleOn: boolean
  onRuleChange: (on: boolean) => void
}) {
  const { notConnected } = useSample()
  const agent = company.agents[approval.agentId]

  return (
    <Glass
      level="hero"
      className="flex min-w-0 flex-1 basis-0 flex-col justify-between gap-4 px-6 pt-[22px] pb-5"
    >
      <div className="flex min-h-0 flex-col gap-4 overflow-y-auto">
        <div className="flex items-center gap-3.5">
          <Mascot name={agent.mascot} size={66} />
          <div className="flex min-w-0 flex-col gap-[3px]">
            <h2 className="font-display text-heading font-semibold tracking-title">{approval.title}</h2>
            <p className="text-body text-ink-soft">
              {text.detail.where(approval.mission, workspaceName(approval.workspaceId))}
            </p>
          </div>
        </div>

        <div className="flex gap-[18px]">
          <div className="flex min-w-0 flex-1 flex-col">
            <SectionLabel className="pb-1.5 text-ink-soft">{text.detail.happens}</SectionLabel>
            <dl className="flex flex-col">
              <Fact label={text.detail.action} value={approval.action} strong />
              {approval.facts.map(fact => (
                <Fact key={fact.label} label={fact.label} value={fact.value} />
              ))}
            </dl>
          </div>
          {approval.document && <DocumentPreview document={approval.document} />}
        </div>

        {approval.review && <ReviewStrip review={approval.review} />}
      </div>

      <div className="flex shrink-0 flex-col gap-3.5">
        {approval.rule && (
          <div className="flex items-center gap-2.5 border-t border-ink/12 pt-3.5">
            <Toggle checked={ruleOn} onChange={onRuleChange} label={approval.rule} />
            <span className="text-body">{approval.rule}</span>
          </div>
        )}
        <div className="flex items-center gap-2.5">
          <Button size="lg" onClick={() => notConnected(text.actions.approve(approval.title))}>
            {text.detail.approve}
          </Button>
          <Button variant="outline" size="lg" onClick={() => notConnected(text.actions.readFirst(approval.title))}>
            {text.detail.readFirst}
          </Button>
          <Button variant="outline" size="lg" onClick={() => notConnected(text.actions.decline(approval.title))}>
            {text.detail.decline}
          </Button>
          <button
            type="button"
            onClick={() => notConnected(text.actions.ask(agent.name))}
            className="ml-auto text-right text-body font-bold underline decoration-1"
          >
            {text.detail.ask(agent.name)}
          </button>
        </div>
      </div>
    </Glass>
  )
}

function Fact({ label, value, strong }: { label: string; value: string; strong?: boolean }) {
  return (
    <div className="flex gap-3 border-t border-ink/12 py-[9px] last:pb-0">
      <dt className="w-24 shrink-0 text-body text-ink-soft">{label}</dt>
      <dd className={cn('min-w-0 flex-1 text-body', strong && 'font-bold')}>{value}</dd>
    </div>
  )
}

// An illustration of the document's first page, not its real content.
const PREVIEW_BARS = [
  { height: 'h-[18px]', tone: 'bg-info' },
  { height: 'h-[30px]', tone: 'bg-info' },
  { height: 'h-10', tone: 'bg-signal' },
  { height: 'h-6', tone: 'bg-info' }
]

function PreviewLine({ className }: { className?: string }) {
  return <div className={cn('h-[5px] shrink-0 rounded-bar bg-track-soft', className)} />
}

function DocumentPreview({ document }: { document: ApprovalDocument }) {
  return (
    <div className="flex w-[190px] shrink-0 flex-col gap-2 self-start rounded-[12px] bg-white px-4 pt-4 pb-3.5 shadow-float">
      <div className="font-display text-body leading-[18px] font-semibold">{document.title}</div>
      <div className="text-label leading-[14px] text-muted">{document.subtitle}</div>
      <PreviewLine />
      <PreviewLine className="w-[86%]" />
      <PreviewLine className="w-[92%]" />
      <div aria-hidden className="flex h-11 shrink-0 items-end gap-[5px] pt-1">
        {PREVIEW_BARS.map((bar, i) => (
          <div key={i} className={cn('flex-1 rounded-bar', bar.height, bar.tone)} />
        ))}
      </div>
      <PreviewLine />
      <PreviewLine className="w-[70%]" />
      <div className="pt-0.5 text-label leading-[14px] text-muted">{text.detail.page(1, document.pages)}</div>
    </div>
  )
}

function ReviewStrip({ review }: { review: ApprovalReview }) {
  const reviewer = company.agents[review.reviewerId]

  return (
    <div className="flex shrink-0 items-start gap-3.5 rounded-row bg-white/60 py-3.5 pr-4 pl-3.5">
      <Mascot name={reviewer.mascot} size={40} />
      <div className="flex min-w-0 flex-1 flex-col gap-1.5">
        <div className="text-body-lg font-bold">{text.detail.review[review.verdict](reviewer.name)}</div>
        <ul className="flex flex-wrap gap-x-[18px] gap-y-1">
          {review.checks.map(check => (
            <li key={check} className="flex items-center gap-1.5 text-small">
              <IconCheck size={14} strokeWidth={2.8} />
              {check}
            </li>
          ))}
        </ul>
      </div>
    </div>
  )
}
