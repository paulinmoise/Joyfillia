import { type ReactNode, useId, useState } from 'react'

import { faceOf, type JoyAgent } from '../agents'
import { type ApprovalRequest, isHistoryHold } from '../books/api'
import { agoLabel, historyHead, outcomeLabel, tagLabel } from '../books/model'
import { type Answers, useAnswers } from '../books/useAnswers'
import { useApprovals } from '../books/useBooks'
import { useNow } from '../clock'
import { openAgentChat, useAgents } from '../hermes'
import { t } from '../i18n'
import { AskedInOwnWindow } from '../ui/AskedInOwnWindow'
import { cn } from '../ui/cn'
import { CountBadge, SectionLabel, Tag } from '../ui/components/Badge'
import { Button } from '../ui/components/Button'
import { WIDE_COLUMN } from '../ui/components/columns'
import { Glass } from '../ui/components/Glass'
import { IconCheck, IconClose } from '../ui/components/icons'
import { Mascot } from '../ui/mascots/Mascot'

import { SyncOffers } from './SyncOffers'

const text = t.approvals

/** Who the request is from, as the Owner knows them. An Agent that has left is shown by its id. */
function asker(request: ApprovalRequest, agents: JoyAgent[]): Pick<JoyAgent, 'mascot' | 'name'> {
  const agent = agents.find(candidate => candidate.id === request.agentId)

  return { name: agent?.name ?? request.agentId, mascot: agent?.mascot ?? faceOf(request.agentId) }
}

/** Everything an Agent wants to send outside the Company, waiting for the Owner's yes or no. */
export function Approvals() {
  const { agents } = useAgents()
  const { waiting, decided, known, unreachable, refresh } = useApprovals()
  const answers = useAnswers(refresh)
  const now = useNow()
  const [selectedId, setSelectedId] = useState<null | string>(null)

  if (!known) {
    return (
      <Frame>
        <Glass className="self-start px-6 py-5" role="status">
          <p className="text-body-lg text-ink-soft">{unreachable ? text.states.unreachable : text.states.loading}</p>
        </Glass>
      </Frame>
    )
  }

  // A request answered here leaves at once; the engine's list catches up at its next refresh.
  const open = waiting.filter(request => !answers.isAnswered(request.id))
  // The one the Owner picked while it still waits, else the oldest.
  const selected = open.find(request => request.id === selectedId) ?? open[0]

  return (
    <Frame>
      {unreachable && (
        <p className="shrink-0 px-2 text-body font-semibold text-ink-soft" role="status">
          {text.states.stale}
        </p>
      )}
      <div className={cn('flex min-h-0 flex-1 flex-wrap items-start gap-3.5', unreachable && 'opacity-60')} data-stale={unreachable}>
        <div className="flex w-[392px] max-w-full shrink-0 flex-col gap-2.5">
          <div className="flex items-center gap-2 px-1 pt-0.5">
            <SectionLabel className="text-ink-soft">{text.waiting.title}</SectionLabel>
            {open.length > 0 && (
              <span aria-label={text.waiting.count(open.length)} role="img">
                <CountBadge size={20}>{open.length}</CountBadge>
              </span>
            )}
          </div>
          {open.length === 0 ? (
            <Glass className="px-4 py-3.5">
              <p className="text-body text-ink-soft">{text.waiting.none}</p>
            </Glass>
          ) : (
            <ul aria-label={text.waiting.listLabel} className="flex flex-col gap-2.5">
              {open.map(request => (
                <li key={request.id}>
                  <WaitingCard
                    from={asker(request, agents)}
                    now={now}
                    onSelect={() => setSelectedId(request.id)}
                    request={request}
                    selected={request.id === selected?.id}
                  />
                </li>
              ))}
            </ul>
          )}

          <SyncOffers />

          <SectionLabel className="px-1 pt-3 text-ink-soft">{text.earlier.title}</SectionLabel>
          <Glass className="shrink-0 px-4 py-1.5">
            {decided.length === 0 ? (
              <p className="py-2 text-body text-ink-soft">{text.earlier.none}</p>
            ) : (
              <ul aria-label={text.earlier.title} className="flex flex-col">
                {decided.map(request => (
                  <li className="flex items-center gap-2.5 border-ink/12 py-2.5 not-first:border-t" key={request.id}>
                    <OutcomeMark outcome={request.outcome} />
                    <div className="flex min-w-0 flex-1 flex-col">
                      <div className="truncate text-body font-semibold">{request.summary}</div>
                      <div className="text-small text-ink-soft">{outcomeLabel(request, now)}</div>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </Glass>
        </div>

        {selected && <Detail answers={answers} from={asker(selected, agents)} key={selected.id} request={selected} />}
      </div>
    </Frame>
  )
}

function Frame({ children }: { children: ReactNode }) {
  return (
    <div className="canvas-paper flex h-full min-h-0 flex-col gap-3.5 overflow-y-auto p-3 pl-1.5 text-ink">
      <header className="flex shrink-0 flex-col gap-0.5 px-2 pt-1">
        <h1 className="font-display text-page font-semibold tracking-display">{text.title}</h1>
        <p className="text-body-lg leading-[22px] text-ink-soft">{text.subtitle}</p>
      </header>
      {children}
    </div>
  )
}

function WaitingCard({
  from,
  now,
  onSelect,
  request,
  selected
}: {
  from: Pick<JoyAgent, 'mascot' | 'name'>
  now: number
  onSelect: () => void
  request: ApprovalRequest
  selected: boolean
}) {
  return (
    <button
      aria-pressed={selected}
      className={cn(
        'flex w-full items-start gap-3 rounded-card py-3.5 pr-4 pl-3.5 text-left',
        // The border is always there, so picking a card does not move the ones around it.
        selected ? 'border-2 border-ink bg-white/60 backdrop-blur-hero' : 'glass border-2 border-transparent hover:bg-white/40'
      )}
      onClick={onSelect}
      type="button"
    >
      <Mascot name={from.mascot} size={42} />
      <span className="flex min-w-0 flex-1 flex-col gap-[5px]">
        <span className="line-clamp-2 text-body-lg leading-[21px] font-bold break-words">{request.summary}</span>
        <span className="flex items-center gap-2">
          <Tag>{tagLabel(request)}</Tag>
          <span className="truncate text-small text-ink-soft">{text.meta(from.name, agoLabel(request.askedAt, now))}</span>
        </span>
      </span>
    </button>
  )
}

export function OutcomeMark({ outcome }: { outcome: ApprovalRequest['outcome'] }) {
  if (outcome === 'approved') {
    return (
      <span className="flex size-6 shrink-0 items-center justify-center rounded-full bg-ink text-on-ink">
        <IconCheck size={13} strokeWidth={2.6} />
      </span>
    )
  }

  return (
    <span
      className={cn(
        'flex size-6 shrink-0 items-center justify-center rounded-full border-[1.5px]',
        outcome === 'declined' ? 'border-ink' : 'border-ink/40 text-ink-quiet'
      )}
    >
      {outcome === 'declined' ? <IconClose size={12} strokeWidth={2.6} /> : <span className="h-[1.5px] w-2 rounded-bar bg-current" />}
    </span>
  )
}

/** One request, in full: who it goes to, what it says, and exactly what will run. */
export function Detail({
  answers,
  from,
  request
}: {
  answers: Answers
  from: Pick<JoyAgent, 'mascot' | 'name'>
  request: ApprovalRequest
}) {
  const headingId = useId()
  const [openFailed, setOpenFailed] = useState(false)
  const busy = answers.isBusy(request.id)

  const openConversation = () => {
    setOpenFailed(false)
    openAgentChat(request.agentId).catch(() => setOpenFailed(true))
  }

  return (
    <Glass
      aria-labelledby={headingId}
      className={cn('flex flex-col gap-4 px-6 pt-[22px] pb-5', WIDE_COLUMN)}
      level="hero"
      role="region"
    >
      <div className="flex items-center gap-3.5">
        <Mascot mood="waiting" name={from.mascot} size={66} />
        <div className="flex min-w-0 flex-col gap-[3px]">
          <h2 className="font-display text-heading font-semibold tracking-title" id={headingId}>
            {historyHead(request, from.name) ?? (request.kind === 'folder' ? text.detail.asksChange(from.name) : text.detail.asks(from.name))}
          </h2>
          <p className="text-body break-words text-ink-soft">{tagLabel(request)}</p>
        </div>
      </div>

      <dl className="flex flex-col">
        <Fact label={request.kind === 'folder' ? text.detail.place : text.detail.to} strong={Boolean(request.to)}>
          {request.to || <span className="text-ink-soft">{text.detail.notKnown}</span>}
        </Fact>
        {request.subject && <Fact label={text.detail.subject}>{request.subject}</Fact>}
        {request.body && (
          <Fact label={request.kind === 'folder' ? text.detail.why : text.detail.text}>
            <span className="block max-h-[220px] overflow-y-auto whitespace-pre-wrap">{request.body}</span>
          </Fact>
        )}
      </dl>

      {request.command && (
        <details className="group rounded-row bg-white/60 px-3.5 py-2.5" open={!request.body}>
          <summary className="cursor-pointer list-none text-body font-bold marker:hidden">{text.detail.command}</summary>
          <pre className="mt-2 max-h-[180px] overflow-auto font-mono text-small break-all whitespace-pre-wrap text-ink">{request.command}</pre>
        </details>
      )}

      <div className="flex flex-col gap-2.5 border-t border-ink/12 pt-3.5">
        <div className="flex flex-wrap items-center gap-2.5">
          {/* Brief 282, slice 5: an Agent's request is answered only in Joyfillia's own window; a held card is the add-on's. */}
          {isHistoryHold(request) ? (
            <>
              <Button disabled={busy} onClick={() => answers.answer(request, 'once')} size="lg">
                {text.detail.approve}
              </Button>
              <Button disabled={busy} onClick={() => answers.answer(request, 'deny')} size="lg" variant="outline">
                {text.detail.decline}
              </Button>
            </>
          ) : (
            <AskedInOwnWindow size="lg" />
          )}
          <button className="ml-auto text-right text-body font-bold underline decoration-1" onClick={openConversation} type="button">
            {text.detail.open}
          </button>
        </div>
        {busy && (
          <p className="text-small font-semibold text-ink-soft" role="status">
            {text.detail.answering}
          </p>
        )}
        {answers.hasFailed(request.id) && (
          <p className="text-small font-semibold text-stop-ink" role="alert">
            {text.detail.failed}
          </p>
        )}
        {openFailed && (
          <p className="text-small font-semibold text-stop-ink" role="alert">
            {text.detail.openFailed}
          </p>
        )}
      </div>
    </Glass>
  )
}

function Fact({ children, label, strong }: { children: ReactNode; label: string; strong?: boolean }) {
  return (
    <div className="flex gap-3 border-t border-ink/12 py-[9px] last:pb-0">
      <dt className="w-20 shrink-0 text-body text-ink-soft">{label}</dt>
      <dd className={cn('min-w-0 flex-1 text-body break-words', strong && 'font-bold')}>{children}</dd>
    </div>
  )
}
