import { type FormEvent, type ReactNode, useState } from 'react'
import { createPortal } from 'react-dom'

import { faceOf, type JoyAgent } from '../agents'
import type { Workspace } from '../brain/api'
import { openSession, startSession, useAgents } from '../hermes'
import { roadmap as text } from '../i18n/en/roadmap'
import { LimitMet } from '../licence/model'
import { type Card, type CardFields, type Column, COLUMNS, PRIORITIES, type Priority, roadmapApi } from '../roadmap/api'
import { byColumn, DONE_SHOWN, type Filter, needYou } from '../roadmap/model'
import { handToSession, tidy } from '../roadmap/session'
import { useRoadmap } from '../roadmap/useRoadmap'
import { useBarSlot } from '../shell/barSlot'
import { usePlace } from '../shell/place'
import { useAllWorkspaces } from '../shell/workspaces'
import { cn } from '../ui/cn'
import { Tag } from '../ui/components/Badge'
import { Button } from '../ui/components/Button'
import { ChoiceChips } from '../ui/components/Controls'
import { Dialog } from '../ui/components/Dialog'
import { Glass } from '../ui/components/Glass'
import { IconCheck, IconChevronDown, IconPlus } from '../ui/components/icons'
import { Mascot } from '../ui/mascots/Mascot'

type Who = Pick<JoyAgent, 'mascot' | 'name'>

/** An Agent as the Owner knows it. One that has left is shown by its id. */
function who(agentId: string, agents: JoyAgent[]): Who {
  const agent = agents.find(candidate => candidate.id === agentId)

  return { name: agent?.name ?? agentId, mascot: agent?.mascot ?? faceOf(agentId) }
}

const FIELD =
  'glass-field rounded-field px-3.5 py-2.5 text-body-lg leading-[22px] outline-none placeholder:text-placeholder focus-visible:border-ink'

export function Roadmap() {
  const place = usePlace()
  const workspaces = useAllWorkspaces()
  const workspace = place === 'home' ? null : (workspaces.find(candidate => candidate.id === place) ?? null)
  const { agents } = useAgents()
  const { cards, unreachable, refresh } = useRoadmap(workspace?.id ?? null)
  const [filter, setFilter] = useState<Filter>({ priority: 'any' })
  const [editing, setEditing] = useState<'new' | Card | null>(null)
  const [showAllDone, setShowAllDone] = useState(false)
  const [notice, setNotice] = useState('')

  if (!workspace) {
    return (
      <Frame>
        <Notice>{text.noWorkspace}</Notice>
      </Frame>
    )
  }

  const act = async (work: () => Promise<unknown>) => {
    setNotice('')

    try {
      await work()
    } catch {
      setNotice(text.failed)
    } finally {
      refresh()
    }
  }

  const askTidy = () =>
    void tidy(workspace.name).then(
      () => setNotice(text.tidySent),
      () => setNotice(text.tidyFailed)
    )

  const tryIt = (card: Card) => {
    if (card.sessionId && card.agent) {
      void openSession(card.sessionId, card.agent)
    } else if (workspace.folder) {
      startSession(card.agent || workspace.memberIds[0] || 'default', workspace.folder)
    }
  }

  const columns = byColumn(cards ?? [], filter)
  const waiting = needYou(cards ?? [])

  return (
    <Frame>
      <Controls>
        <label className="relative flex items-center">
          <span className="sr-only">{text.priorityFilter}</span>
          <select
            className="h-10 appearance-none rounded-field bg-ink/6 pr-9 pl-3.5 text-body font-bold outline-none hover:bg-ink/10"
            onChange={event => setFilter({ priority: event.target.value as Filter['priority'] })}
            value={filter.priority}
          >
            <option value="any">{text.anyPriority}</option>
            {PRIORITIES.map(priority => (
              <option key={priority} value={priority}>
                {text.priorities[priority]}
              </option>
            ))}
          </select>
          <IconChevronDown className="pointer-events-none absolute right-3" size={16} />
        </label>
        <Button onClick={askTidy} size="md" variant="outline">
          {text.tidy}
        </Button>
        <Button onClick={() => setEditing('new')} size="md">
          <IconPlus size={16} />
          {text.newCard}
        </Button>
      </Controls>

      {unreachable && cards !== null && <Notice>{text.stale}</Notice>}
      {notice && <Notice>{notice}</Notice>}

      {cards === null ? (
        <Notice>{unreachable ? text.unreachable : text.loading}</Notice>
      ) : (
        <>
          {cards.length === 0 && (
            <Glass className="flex flex-wrap items-center gap-4 self-start px-6 py-5">
              <p className="max-w-[60ch] text-body-lg text-ink-soft">{text.empty}</p>
              <Button onClick={() => setEditing('new')} size="md">
                <IconPlus size={16} />
                {text.newCard}
              </Button>
            </Glass>
          )}

          {/* Five columns do not fit a narrow page: they keep a width a card can be read in, and scroll here. */}
          <div className="grid min-h-0 flex-1 grid-cols-[1fr_1fr_1fr_1.4fr_1fr] gap-3.5 overflow-x-auto">
            {COLUMNS.map(column => (
              <ColumnPanel
                column={column}
                count={columns[column].length}
                key={column}
                waiting={column === 'testing' ? waiting : 0}
              >
                {columns[column].length === 0 && <p className="px-1 text-body text-ink-quiet">{text.emptyColumn}</p>}
                {column === 'done' ? (
                  <>
                    {(showAllDone ? columns.done : columns.done.slice(0, DONE_SHOWN)).map(card => (
                      <DoneRow card={card} key={card.id} onOpen={() => setEditing(card)} />
                    ))}
                    {!showAllDone && columns.done.length > DONE_SHOWN && (
                      <button
                        className="self-start px-3 text-body font-semibold text-ink-soft hover:text-ink"
                        onClick={() => setShowAllDone(true)}
                        type="button"
                      >
                        {text.more(columns.done.length - DONE_SHOWN)}
                      </button>
                    )}
                  </>
                ) : (
                  columns[column].map(card => (
                    <CardTile
                      agents={agents}
                      card={card}
                      key={card.id}
                      onOpen={() => setEditing(card)}
                      onSendBack={() => void act(() => roadmapApi.change(card.id, { column: 'progress' }))}
                      onTry={() => tryIt(card)}
                    />
                  ))
                )}
              </ColumnPanel>
            ))}
          </div>
        </>
      )}

      {editing && (
        <CardDialog
          agents={agents}
          card={editing === 'new' ? null : editing}
          onClose={() => setEditing(null)}
          onDone={() => {
            setEditing(null)
            refresh()
          }}
          workspace={workspace}
        />
      )}
    </Frame>
  )
}

function ColumnPanel({ column, count, waiting, children }: { column: Column; count: number; waiting: number; children: ReactNode }) {
  return (
    <Glass aria-label={text.columns[column]} className={cn('flex min-h-0 flex-col gap-3 overflow-y-auto px-3 pt-4 pb-3', column === 'testing' ? 'min-w-[238px]' : 'min-w-[170px]')} level="panel" role="region">
      <h2 className="flex items-center gap-2 px-1 font-display text-title font-semibold">
        {text.columns[column]}
        {waiting > 0 ? (
          <Tag tone="signal">{text.needYou(waiting)}</Tag>
        ) : (
          <span className="text-body-lg font-normal text-ink-quiet">{count}</span>
        )}
      </h2>
      {children}
    </Glass>
  )
}

function CardTile({
  card,
  agents,
  onOpen,
  onTry,
  onSendBack
}: {
  card: Card
  agents: JoyAgent[]
  onOpen: () => void
  onTry: () => void
  onSendBack: () => void
}) {
  const on = card.agent ? who(card.agent, agents) : null
  const must = card.priority === 'must'

  return (
    <article className="flex flex-col gap-2 rounded-card border border-white/70 bg-white/60 px-3.5 py-3">
      <button className="flex flex-col gap-1 text-left" onClick={onOpen} type="button">
        <h3 className="text-strong font-bold break-words">{card.title}</h3>
        <p className="text-body text-ink-soft">
          <span className={cn(must && 'font-bold text-ink')}>{text.priorities[card.priority]}</span>
          {card.area && ` · ${card.area}`}
        </p>
      </button>
      {on && (
        <p className="flex items-center gap-2 text-body font-semibold">
          <Mascot name={on.mascot} size={26} />
          {text.isOn(on.name)}
        </p>
      )}
      {card.column === 'testing' && (
        <div className="flex flex-nowrap gap-2 pt-1">
          <Button onClick={onTry} size="md">
            {text.tryIt}
          </Button>
          <Button onClick={onSendBack} size="md" variant="outline">
            {text.sendBack}
          </Button>
        </div>
      )}
    </article>
  )
}

function DoneRow({ card, onOpen }: { card: Card; onOpen: () => void }) {
  return (
    <button className="flex items-center gap-2.5 rounded-row bg-ink/6 px-3 py-2.5 text-left text-strong font-semibold" onClick={onOpen} type="button">
      <span className="flex size-[22px] shrink-0 items-center justify-center rounded-full bg-ok text-on-ink">
        <IconCheck size={13} strokeWidth={3} />
      </span>
      <span className="min-w-0 break-words">{card.title}</span>
    </button>
  )
}

function CardDialog({
  card,
  workspace,
  agents,
  onClose,
  onDone
}: {
  card: Card | null
  workspace: Workspace
  agents: JoyAgent[]
  onClose: () => void
  onDone: () => void
}) {
  const members = agents.filter(agent => workspace.memberIds.includes(agent.id))
  const [title, setTitle] = useState(card?.title ?? '')
  const [body, setBody] = useState(card?.text ?? '')
  const [column, setColumn] = useState<Column>(card?.column ?? 'idea')
  const [priority, setPriority] = useState<Priority>(card?.priority ?? 'considering')
  const [area, setArea] = useState(card?.area ?? '')
  const [agent, setAgent] = useState(card?.agent ?? '')
  const [handTo, setHandTo] = useState(card?.agent || members[0]?.id || '')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const run = async (work: () => Promise<unknown>) => {
    setBusy(true)
    setError('')

    try {
      await work()
      onDone()
    } catch (failure) {
      // Free's own sentence when there was no room for one more Session.
      setError(failure instanceof LimitMet ? failure.message : text.failed)
      setBusy(false)
    }
  }

  /** What the dialog holds now. */
  const fields = (): CardFields & { title: string } => ({ title: title.trim(), text: body, column, priority, area: area.trim(), agent })

  const save = (event: FormEvent) => {
    event.preventDefault()
    const now = fields()

    void run(() => (card ? roadmapApi.change(card.id, now) : roadmapApi.add(workspace.id, now)))
  }

  const hand = () => {
    if (!card || !workspace.folder || !handTo) {
      return
    }

    const folder = workspace.folder

    // What the dialog holds is saved first, so the Session is given the words on screen, not older ones.
    void (async () => {
      setBusy(true)
      setError('')
      let saved: Card

      try {
        saved = await roadmapApi.change(card.id, fields())
      } catch {
        setError(text.dialog.saveFirstFailed)
        setBusy(false)

        return
      }

      await run(() => handToSession(saved, handTo, folder))
    })()
  }

  return (
    <Dialog className="w-[560px]" onClose={onClose} title={card ? text.dialog.editTitle : text.dialog.newTitle}>
      <form className="flex flex-col gap-4" onSubmit={save}>
        <label className="flex flex-col gap-1.5">
          <span className="text-small font-bold">{text.dialog.title}</span>
          <input autoFocus className={FIELD} maxLength={200} onChange={event => setTitle(event.target.value)} value={title} />
        </label>
        <label className="flex flex-col gap-1.5">
          <span className="text-small font-bold">{text.dialog.text}</span>
          <textarea
            className={cn(FIELD, 'min-h-[88px] resize-y')}
            maxLength={4000}
            onChange={event => setBody(event.target.value)}
            placeholder={text.dialog.textPlaceholder}
            value={body}
          />
        </label>
        <ChoiceChips
          items={COLUMNS.map(id => ({ id, label: text.columns[id] }))}
          label={text.dialog.column}
          name="card-column"
          onChange={setColumn}
          value={column}
        />
        <ChoiceChips
          items={PRIORITIES.map(id => ({ id, label: text.priorities[id] }))}
          label={text.dialog.priority}
          name="card-priority"
          onChange={setPriority}
          value={priority}
        />
        <label className="flex flex-col gap-1.5">
          <span className="text-small font-bold">{text.dialog.area}</span>
          <input
            className={FIELD}
            maxLength={30}
            onChange={event => setArea(event.target.value)}
            placeholder={text.dialog.areaPlaceholder}
            value={area}
          />
        </label>
        <ChoiceChips
          items={[{ id: '', label: text.dialog.nobody }, ...members.map(member => ({ id: member.id, label: member.name, icon: <Mascot name={member.mascot} size={26} /> }))]}
          label={text.dialog.onIt}
          name="card-agent"
          onChange={setAgent}
          value={agent}
        />

        {card && (
          <div className="flex flex-col gap-3 rounded-row bg-ink/6 px-4 py-3">
            {!workspace.folder ? (
              <p className="text-small text-ink-soft">{text.dialog.noFolder}</p>
            ) : members.length === 0 ? (
              <p className="text-small text-ink-soft">{text.dialog.noMember}</p>
            ) : (
              <>
                <ChoiceChips
                  items={members.map(member => ({ id: member.id, label: member.name, icon: <Mascot name={member.mascot} size={26} /> }))}
                  label={text.dialog.handTo}
                  name="card-hand-to"
                  onChange={setHandTo}
                  value={handTo}
                />
                <Button className="self-start" disabled={busy || !handTo} onClick={hand} size="md">
                  {busy ? text.dialog.handing : text.dialog.hand}
                </Button>
              </>
            )}
          </div>
        )}

        {error && (
          <p className="text-small font-semibold text-stop-ink" role="alert">
            {error}
          </p>
        )}

        <div className="flex flex-wrap justify-end gap-2">
          {card && (
            <Button className="mr-auto" disabled={busy} onClick={() => void run(() => roadmapApi.remove(card.id))} size="md" variant="outline">
              {text.dialog.remove}
            </Button>
          )}
          <Button onClick={onClose} size="md" variant="outline">
            {text.dialog.cancel}
          </Button>
          <Button disabled={busy || !title.trim()} size="md" type="submit">
            {card ? text.dialog.save : text.dialog.add}
          </Button>
        </div>
      </form>
    </Dialog>
  )
}

/** The page's own controls. In the app's one bar, beside the page's name, as the drawing has them;
 *  in a row of their own when no bar is on screen. */
function Controls({ children }: { children: ReactNode }) {
  const slot = useBarSlot()

  return slot ? createPortal(children, slot) : <div className="flex shrink-0 flex-wrap items-center justify-end gap-2">{children}</div>
}

function Frame({ children }: { children: ReactNode }) {
  return (
    <div className="canvas-paper @container flex h-full min-h-0 flex-col gap-3.5 overflow-auto p-3 pl-1.5 text-ink">{children}</div>
  )
}

function Notice({ children }: { children: ReactNode }) {
  return (
    <p className="shrink-0 self-start rounded-field border border-white/70 bg-white/50 px-4 py-2.5 text-body font-semibold text-ink-soft" role="status">
      {children}
    </p>
  )
}
