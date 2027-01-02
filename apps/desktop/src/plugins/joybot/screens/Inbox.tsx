import { type ReactNode, useId, useState } from 'react'

import { faceOf, type JoyAgent } from '../agents'
import type { ApprovalRequest, Outcome } from '../books/api'
import { inboxApi, type InboxItem, type InboxSection, isInsideLink, useInbox } from '../books/inbox'
import { agoLabel, outcomeLabel, tagLabel } from '../books/model'
import { useAnswers } from '../books/useAnswers'
import { useApprovals } from '../books/useBooks'
import { useNow } from '../clock'
import { goTo, missionPath, openAgentChat, useAgents } from '../hermes'
import { needsYou } from '../home'
import { t } from '../i18n'
import { cn } from '../ui/cn'
import { CountBadge } from '../ui/components/Badge'
import { Button } from '../ui/components/Button'
import { WIDE_COLUMN } from '../ui/components/columns'
import { Glass } from '../ui/components/Glass'
import { Mascot } from '../ui/mascots/Mascot'
import type { MascotName } from '../ui/mascots/names'

import { Detail, OutcomeMark } from './Approvals'

const text = t.inbox
const SETTINGS = '/joybot-settings'
const TABS = ['needsYou', 'forYourInfo', 'done'] as const
type Tab = (typeof TABS)[number]

type Who = { mascot: MascotName; name: string }

/** Who an item is about, as the Owner knows them. The Company's own items speak with the Chief of Staff's face. */
function whoOf(item: InboxItem, agents: JoyAgent[]): Who {
  if (!item.agentId) {
    const chief = agents.find(agent => agent.id === 'default')

    return { mascot: chief?.mascot ?? 'stella', name: '' }
  }

  const agent = agents.find(candidate => candidate.id === item.agentId)

  return { mascot: agent?.mascot ?? faceOf(item.agentId), name: agent?.name ?? item.agentId }
}

/** The time at the right of a card: "now", "4 min", "2 h", "3 d". */
function shortAgo(at: string, now: number): string {
  const minutes = Math.floor((now - new Date(at).getTime()) / 60_000)

  if (!Number.isFinite(minutes) || minutes < 1) {
    return text.ago.now
  }

  if (minutes < 60) {
    return text.ago.minutes(minutes)
  }

  return minutes < 24 * 60 ? text.ago.hours(Math.floor(minutes / 60)) : text.ago.days(Math.floor(minutes / (24 * 60)))
}

/** The Mission an item is about: '12', or '12:3' for one of its workers. */
function missionOf(item: InboxItem): null | number {
  const id = Number(item.ref.split(':')[0])

  return Number.isInteger(id) && id > 0 ? id : null
}

/** What a card says under its line. */
function kindWords(item: InboxItem, request: ApprovalRequest | undefined, missing: boolean): string {
  if (item.kind === 'request') {
    return missing ? text.missing.card : request ? tagLabel(request) : ''
  }

  if (item.kind === 'note') {
    return item.note ? text.notes[item.note] : ''
  }

  return text.kinds[item.kind]
}

/** What became of an item in Done. */
function doneLine(item: InboxItem, now: number): string {
  if (item.kind === 'note') {
    return text.done.read(agoLabel(item.at, now))
  }

  if (item.kind === 'request') {
    const ended = { outcome: (item.outcome || null) as null | Outcome, askedAt: item.at, decidedAt: item.at }

    return outcomeLabel(ended as ApprovalRequest, now)
  }

  return item.outcome === 'accepted' ? text.done.finished : text.done.stopped
}

function doneMark(item: InboxItem): ApprovalRequest['outcome'] {
  if (item.kind === 'note' || item.outcome === 'accepted') {
    return 'approved'
  }

  if (item.kind === 'request') {
    return (item.outcome || null) as null | Outcome
  }

  return item.outcome === 'failed' || item.outcome === 'stopped' ? 'declined' : 'cancelled'
}

/** What waits on the Owner, what needs no answer, and what was done, in three tabs, with the chosen item at the right. */
export function Inbox() {
  const { agents } = useAgents()
  const { inbox, unreachable, refresh } = useInbox(needsYou(agents).map(agent => agent.id))
  const approvals = useApprovals()

  const refreshBoth = () => {
    refresh()
    approvals.refresh()
  }

  const answers = useAnswers(refreshBoth)
  const now = useNow()
  const [tab, setTab] = useState<Tab>('needsYou')
  const [chosen, setChosen] = useState<Partial<Record<Tab, string>>>({})
  const [read, setRead] = useState<Set<string>>(new Set())

  if (!inbox) {
    return (
      <Frame>
        <Glass className="self-start px-6 py-5" role="status">
          <p className="text-body-lg text-ink-soft">{unreachable ? text.states.unreachable : text.states.loading}</p>
        </Glass>
      </Frame>
    )
  }

  // What was answered or read here leaves at once; the engine's list catches up at its next refresh.
  const gone = (item: InboxItem) => (item.kind === 'request' && answers.isAnswered(item.ref)) || read.has(item.id)

  const sections: Record<Tab, InboxSection> = {
    needsYou: inbox.needsYou,
    forYourInfo: inbox.forYourInfo,
    done: inbox.done
  }

  const requestOf = (item: InboxItem) => (item.kind === 'request' ? approvals.waiting.find(request => request.id === item.ref) : undefined)
  // A request the Inbox lists that is no longer among those waiting: said plainly, never answered, not counted.
  const missing = (item: InboxItem) => item.kind === 'request' && approvals.known && !requestOf(item)
  const uncounted = (item: InboxItem) => gone(item) || missing(item)

  const shown = sections[tab].items.filter(item => tab === 'done' || !gone(item))
  // The item at the right never changes under the Owner: once shown it stays until they pick another,
  // or it is answered. At first it is the oldest request that waits, as Approvals chose (newer ones are
  // listed above it, so an arrival does not move it); else the first card.
  const oldestRequest = tab === 'needsYou' ? shown.findLast(item => item.kind === 'request' && !missing(item)) : undefined
  const selected = shown.find(item => item.id === chosen[tab]) ?? oldestRequest ?? shown[0]

  if (selected && chosen[tab] !== selected.id) {
    setChosen(was => ({ ...was, [tab]: selected.id }))
  }

  const counts: Record<Tab, number> = {
    needsYou: Math.max(0, inbox.needsYou.count - inbox.needsYou.items.filter(uncounted).length),
    forYourInfo: Math.max(0, inbox.forYourInfo.count - inbox.forYourInfo.items.filter(uncounted).length),
    done: inbox.done.count
  }

  return (
    <Frame>
      {unreachable && (
        <p className="shrink-0 px-2 text-body font-semibold text-ink-soft" role="status">
          {text.states.stale}
        </p>
      )}
      {inbox.unreadable.length > 0 && <p className="shrink-0 px-2 text-body font-semibold text-ink-soft">{text.states.partial}</p>}
      <div className={cn('flex min-h-0 flex-1 flex-wrap items-start gap-3.5', unreachable && 'opacity-60')} data-stale={unreachable}>
        <Glass className="flex w-[392px] max-w-full shrink-0 flex-col gap-2.5 p-3">
          <div aria-label={text.tabs.label} className="flex items-center gap-1" role="tablist">
            {TABS.map(name => (
              <TabButton count={name === 'done' ? 0 : counts[name]} key={name} name={name} onSelect={() => setTab(name)} selected={tab === name} />
            ))}
          </div>

          {shown.length === 0 ? (
            <p className="px-2 py-3 text-body text-ink-soft">{text.none[tab]}</p>
          ) : tab === 'done' ? (
            <ul aria-label={text.lists.done} className="flex flex-col px-1">
              {shown.map(item => (
                <li className="flex items-center gap-2.5 border-ink/12 py-2.5 not-first:border-t" key={item.id}>
                  <OutcomeMark outcome={doneMark(item)} />
                  <div className="flex min-w-0 flex-1 flex-col">
                    <div className="truncate text-body font-semibold">{item.line}</div>
                    <div className="text-small text-ink-soft">{doneLine(item, now)}</div>
                  </div>
                </li>
              ))}
            </ul>
          ) : (
            <ul aria-label={text.lists[tab]} className="flex flex-col gap-2.5">
              {shown.map(item => (
                <li key={item.id}>
                  <Card
                    item={item}
                    missing={missing(item)}
                    now={now}
                    onSelect={() => setChosen(was => ({ ...was, [tab]: item.id }))}
                    request={requestOf(item)}
                    selected={item.id === selected?.id}
                    who={whoOf(item, agents)}
                  />
                </li>
              ))}
            </ul>
          )}
        </Glass>

        {selected && tab !== 'done' && (() => {
          const request = requestOf(selected)

          if (request) {
            return <Detail answers={answers} from={whoOf(selected, agents)} key={selected.id} request={request} />
          }

          return (
            <ItemDetail
              item={selected}
              key={selected.id}
              missing={missing(selected)}
              onRead={() => {
                setRead(was => new Set(was).add(selected.id))
                refresh()
              }}
              who={whoOf(selected, agents)}
            />
          )
        })()}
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

function TabButton({ count, name, onSelect, selected }: { count: number; name: Tab; onSelect: () => void; selected: boolean }) {
  return (
    <button
      aria-selected={selected}
      className={cn(
        'flex h-10 items-center gap-2 rounded-full px-4 text-body-lg font-bold',
        selected ? 'bg-ink text-on-ink' : 'text-ink hover:bg-ink/6'
      )}
      onClick={onSelect}
      role="tab"
      type="button"
    >
      {text.tabs[name]}
      {count > 0 && (
        // Yellow means "this needs the Owner", and nothing else: For your info's count is grey.
        <CountBadge className={name === 'needsYou' ? undefined : 'bg-ink/10 text-ink'} size={22}>
          {count}
        </CountBadge>
      )}
    </button>
  )
}

function Card({
  item,
  missing,
  now,
  onSelect,
  request,
  selected,
  who
}: {
  item: InboxItem
  missing: boolean
  now: number
  onSelect: () => void
  request: ApprovalRequest | undefined
  selected: boolean
  who: Who
}) {
  const soft = [kindWords(item, request, missing), who.name].filter(Boolean).join(' · ')

  return (
    <button
      aria-pressed={selected}
      className={cn(
        'flex w-full items-start gap-3 rounded-card py-3.5 pr-4 pl-3.5 text-left',
        // The border is always there, so picking a card does not move the ones around it.
        selected ? 'border-2 border-ink bg-white/80 backdrop-blur-hero' : 'border-2 border-transparent bg-white/40 hover:bg-white/60'
      )}
      onClick={onSelect}
      type="button"
    >
      <Mascot name={who.mascot} size={42} />
      <span className="flex min-w-0 flex-1 flex-col gap-[3px]">
        <span className="line-clamp-2 text-body-lg leading-[21px] font-bold break-words">{item.line}</span>
        {soft && <span className="truncate text-body text-ink-soft">{soft}</span>}
      </span>
      <span className="shrink-0 text-body text-ink-soft">{shortAgo(item.at, now)}</span>
    </button>
  )
}

/** An item that is not a request: where it is answered, or a note to read. */
function ItemDetail({ item, missing, onRead, who }: { item: InboxItem; missing: boolean; onRead: () => void; who: Who }) {
  const headingId = useId()
  const [busy, setBusy] = useState(false)
  const [failed, setFailed] = useState<'' | 'open' | 'read'>('')

  const markRead = () => {
    setBusy(true)
    setFailed('')
    inboxApi
      .markRead(item.ref)
      .then(onRead)
      .catch(() => setFailed('read'))
      .finally(() => setBusy(false))
  }

  const openConversation = () => {
    setFailed('')
    openAgentChat(item.agentId).catch(() => setFailed('open'))
  }

  const mission = missionOf(item)
  const opensAt = item.kind === 'note' && item.note && isInsideLink(item.link) ? item.link : ''

  return (
    <Glass
      aria-labelledby={headingId}
      className={cn('flex flex-col gap-4 px-6 pt-[22px] pb-5', WIDE_COLUMN)}
      level="hero"
      role="region"
    >
      <div className="flex items-center gap-3.5">
        <Mascot mood={item.kind === 'note' ? undefined : 'waiting'} name={who.mascot} size={66} />
        <h2 className="min-w-0 font-display text-heading font-semibold tracking-title break-words" id={headingId}>
          {item.line}
        </h2>
      </div>

      {missing && <p className="text-body-lg text-ink-soft">{text.missing.detail}</p>}

      <div className="flex flex-col gap-2.5 border-t border-ink/12 pt-3.5">
        <div className="flex flex-wrap items-center gap-2.5">
          {item.kind === 'budget' && (
            <Button onClick={() => goTo(SETTINGS)} size="lg">
              {text.actions.budget}
            </Button>
          )}
          {item.kind === 'agent_waiting' && (
            <Button onClick={openConversation} size="lg">
              {text.actions.agent_waiting}
            </Button>
          )}
          {(item.kind === 'mission' || item.kind === 'mission_budget' || item.kind === 'worker_stopped') && mission !== null && (
            <Button onClick={() => goTo(missionPath(mission))} size="lg">
              {text.actions.mission}
            </Button>
          )}
          {opensAt && item.note && (
            <Button
              disabled={busy}
              onClick={() => {
                markRead()
                goTo(opensAt)
              }}
              size="lg"
            >
              {text.actions.open[item.note]}
            </Button>
          )}
          {item.kind === 'note' && (
            <Button disabled={busy} onClick={markRead} size="lg" variant="outline">
              {text.actions.markRead}
            </Button>
          )}
        </div>
        {busy && (
          <p className="text-small font-semibold text-ink-soft" role="status">
            {text.actions.reading}
          </p>
        )}
        {failed && (
          <p className="text-small font-semibold text-stop-ink" role="alert">
            {failed === 'read' ? text.actions.readFailed : text.actions.openFailed}
          </p>
        )}
      </div>
    </Glass>
  )
}
