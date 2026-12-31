import { type FormEvent, type KeyboardEvent, type ReactNode, useEffect, useState } from 'react'

import type { JoyAgent } from '../agents'
import { brainApi, type Layer, type Memory, refusal, type Workspace } from '../brain/api'
import { dayLabel, notConnected, problemToday, whereLabel, whoRecorded } from '../brain/model'
import { notesOffered, visible } from '../brain/notes'
import { useAttachFailed, useMemories, useSummary } from '../brain/useBrain'
import { useAgents } from '../hermes'
import { t } from '../i18n'
import { usePlace } from '../shell/place'
import { cn } from '../ui/cn'
import { Tag } from '../ui/components/Badge'
import { Button } from '../ui/components/Button'
import { Dialog } from '../ui/components/Dialog'
import { Glass } from '../ui/components/Glass'
import { IconPlus, IconSearch } from '../ui/components/icons'
import { Mascot } from '../ui/mascots/Mascot'

import { BrainCards } from './BrainCards'
import { BrainNotes, type BrainView } from './BrainNotes'
import { RowAction } from './RowAction'
import { WorkspaceDialog } from './WorkspaceDialog'

const text = t.brain

/** How long the Owner must stop typing before the Brain is searched. */
const SEARCH_PAUSE_MS = 250

/** Where a Memory lives, or the part of the Brain the list is narrowed to. */
interface Place {
  layer?: Layer
  workspaceId?: number
}

const EVERYWHERE: Place = {}

/** What the Brain screen needs to tell whoever asks to change something. */
type Change = (work: () => Promise<unknown>) => Promise<void>

/** Everything the Company knows: search it, add to it, correct it, move it, delete it. */
export function Brain() {
  const { agents, reach } = useAgents()
  const { summary, unreachable, refresh: refreshSummary } = useSummary()
  const attachFailed = useAttachFailed()
  const [typed, setTyped] = useState('')
  const [query, setQuery] = useState('')
  const [place, setPlace] = useState<Place>(EVERYWHERE)
  const { memories, loading, failed, refresh: refreshMemories } = useMemories({ query, ...place })
  const [adding, setAdding] = useState(false)
  const [editing, setEditing] = useState<'new' | null | Workspace>(null)
  // Stage 4, phase 4: the switch of three. Notes and Map read the Workspace chosen in the list.
  const chosenPlace = usePlace()
  const [view, setView] = useState<BrainView>('notes')

  useEffect(() => {
    const pause = setTimeout(() => setQuery(typed.trim()), SEARCH_PAUSE_MS)

    return () => clearTimeout(pause)
  }, [typed])

  /** Runs one change, then shows what the Brain holds now. A failure is the caller's to show. */
  const change: Change = async work => {
    await work()
    refreshMemories()
    refreshSummary()
  }

  /** After an answer on a card: the Brain holds something else now. */
  const changed = () => {
    refreshMemories()
    refreshSummary()
  }

  // What is on screen may be old while the Brain cannot be reached.
  const stale = unreachable || failed

  if (summary === null) {
    return (
      <Frame>
        <Glass className="self-start px-6 py-5" role="status">
          <p className="text-body-lg text-ink-soft">{stale ? text.states.unreachable : text.states.loading}</p>
        </Glass>
      </Frame>
    )
  }

  const { workspaces } = summary
  const names = Object.fromEntries(agents.map(agent => [agent.id, agent.name]))
  const total = summary.company + summary.workspace
  const problemAt = problemToday(summary.problem, new Date())
  const unconnected = reach === 'ready' ? notConnected(agents, summary.connected, attachFailed) : []
  const narrowed = place.layer !== undefined || place.workspaceId !== undefined
  const offered = notesOffered(chosenPlace, workspaces)
  const shown: BrainView = offered.workspace ? view : 'list'

  const right = (
    <>
      <Layers agents={agents} company={summary.company} onEdit={setEditing} onPlace={setPlace} place={place} workspaces={workspaces} />
      {unconnected.length > 0 && <p className="px-2 text-small text-ink-soft">{text.connection.missing(unconnected)}</p>}
    </>
  )

  return (
    <Frame>
      {/* The screen stays, with what the Owner has open or half typed. It is dimmed and says why. */}
      {stale && (
        <p className="shrink-0 px-2 text-body font-semibold text-ink-soft" role="status">
          {text.states.unreachable}
        </p>
      )}

      <div className={cn('flex shrink-0 items-center gap-2.5', stale && 'opacity-60')} data-stale={stale}>
        <ViewSwitch listOnly={offered.workspace === null} onView={setView} view={shown} />
        <label className="glass-field flex h-12 min-w-0 flex-1 items-center gap-2.5 rounded-sheet pr-[18px] pl-4">
          <IconSearch strokeWidth={2} />
          <input
            aria-label={text.search.label}
            className="min-w-0 flex-1 bg-transparent text-body-lg leading-[22px] outline-none placeholder:text-placeholder"
            onChange={event => {
              setTyped(event.target.value)
              // A search is answered by the List.
              setView('list')
            }}
            placeholder={text.search.placeholder}
            type="search"
            value={typed}
          />
        </label>
        <Stat>{text.stats.total(total)}</Stat>
        <Stat>{text.stats.newToday(summary.newToday)}</Stat>
        <Button className="h-12 px-5" onClick={() => setAdding(true)} size="md">
          <IconPlus size={16} />
          {text.add.open}
        </Button>
      </div>

      {problemAt && !stale && (
        <p className="shrink-0 px-2 text-small font-semibold text-stop-ink">{text.states.problem(problemAt)}</p>
      )}

      {offered.why && <p className="shrink-0 px-2 text-body text-ink-soft">{text.notes.listOnly[offered.why]}</p>}

      {offered.workspace && shown !== 'list' ? (
        <div className={cn('flex min-h-0 flex-1', stale && 'opacity-60')}>
          <BrainNotes
            aside={
              <>
                {/* Stage 4, phase 4b: each card only when its route has something. */}
                <BrainCards onChanged={changed} workspaceId={offered.workspace.id} />
                {right}
              </>
            }
            change={change}
            company={summary.company}
            key={offered.workspace.id}
            names={names}
            onCompany={() => {
              setPlace({ layer: 'company' })
              setView('list')
            }}
            onView={setView}
            view={shown}
            workspace={offered.workspace}
          />
        </div>
      ) : (
      <div className={cn('flex min-h-0 flex-1 gap-3.5', stale && 'opacity-60')}>
        <Glass className="flex min-h-0 min-w-0 flex-1 basis-0 flex-col px-[22px] pt-[18px] pb-2.5">
          <div className="flex shrink-0 items-baseline justify-between gap-3 pb-2">
            <h2 className="font-display text-title font-semibold">{query ? text.list.found(memories.length) : text.list.newest}</h2>
          </div>
          {memories.length === 0 ? (
            // Nothing is said about an empty list until there is a list.
            !loading && <Empty narrowed={narrowed} query={query} total={total} />
          ) : (
            <ul className="min-h-0 overflow-y-auto">
              {memories.map(memory => (
                <MemoryRow change={change} key={memory.id} memory={memory} names={names} workspaces={workspaces} />
              ))}
            </ul>
          )}
        </Glass>

        <div className="flex min-h-0 w-[328px] shrink-0 flex-col gap-3.5 overflow-y-auto">
          {/* The List is the Company's: every Workspace's changed notes, and the night's questions with or without a folder. */}
          <BrainCards everyWorkspace={workspaces.filter(workspace => workspace.folder)} onChanged={changed} />
          {right}
        </div>
      </div>
      )}

      {adding && (
        <AddDialog
          change={change}
          onClose={() => setAdding(false)}
          // In Notes and Map a new Memory starts in the Workspace on screen. The box reads this once, when it opens.
          startIn={offered.workspace && shown !== 'list' ? { workspaceId: offered.workspace.id } : place}
          workspaces={workspaces}
        />
      )}
      {editing && (
        <WorkspaceDialog
          agents={agents}
          onClose={() => setEditing(null)}
          onSaved={refreshSummary}
          workspace={editing === 'new' ? undefined : editing}
        />
      )}
    </Frame>
  )
}

function Frame({ children }: { children: ReactNode }) {
  return (
    <div className="canvas-paper flex h-full min-h-0 flex-col gap-3.5 overflow-y-auto p-3 pl-1.5 text-ink">
      <header className="flex shrink-0 flex-col gap-0.5 px-2 pt-1">
        <h1 className="font-display text-page font-semibold tracking-display">{text.title}</h1>
      </header>
      {children}
    </div>
  )
}

/** Notes, Map, List (JF-13). With `listOnly`, Notes and Map cannot be chosen. */
function ViewSwitch({ view, onView, listOnly }: { view: BrainView; onView: (view: BrainView) => void; listOnly: boolean }) {
  const views: BrainView[] = ['notes', 'map', 'list']

  return (
    <div aria-label={text.views.label} className="glass flex h-12 shrink-0 items-center gap-1 rounded-full p-1" role="group">
      {views.map(each => (
        <button
          aria-pressed={view === each}
          className={cn(
            'h-10 rounded-full px-4 text-body-lg font-semibold disabled:opacity-40',
            view === each ? 'bg-ink text-on-ink' : 'text-ink hover:bg-ink/6 disabled:hover:bg-transparent'
          )}
          disabled={listOnly && each !== 'list'}
          key={each}
          onClick={() => onView(each)}
          type="button"
        >
          {text.views[each]}
        </button>
      ))}
    </div>
  )
}

function Stat({ children }: { children: ReactNode }) {
  return (
    <Glass className="flex h-12 shrink-0 items-center rounded-sheet px-4 text-body font-bold whitespace-nowrap">{children}</Glass>
  )
}

function Empty({ narrowed, query, total }: { narrowed: boolean; query: string; total: number }) {
  if (query) {
    return <p className="border-t border-ink/12 py-3 text-body text-ink-soft">{text.states.noMatch(query)}</p>
  }

  if (total > 0 || narrowed) {
    return <p className="border-t border-ink/12 py-3 text-body text-ink-soft">{text.states.emptyLayer}</p>
  }

  return (
    <div className="flex flex-col gap-1 border-t border-ink/12 py-4">
      <p className="text-body-lg font-bold">{text.states.emptyTitle}</p>
      <p className="max-w-[52ch] text-body text-ink-soft">{text.states.emptyBody}</p>
    </div>
  )
}

/** One Memory: what it says, who recorded it and when, where it lives, and what the Owner can do to it. */
function MemoryRow({
  memory,
  names,
  workspaces,
  change
}: {
  memory: Memory
  names: Record<string, string>
  workspaces: Workspace[]
  change: Change
}) {
  const [mode, setMode] = useState<'delete' | 'edit' | 'move' | null>(null)
  const [draft, setDraft] = useState(memory.text)
  const [error, setError] = useState<null | string>(null)
  const [busy, setBusy] = useState(false)

  const run = (work: () => Promise<unknown>) => {
    setError(null)
    setBusy(true)
    change(work)
      .then(() => setMode(null))
      .catch((failure: unknown) => setError(refusal(failure) ?? text.states.failed))
      .finally(() => setBusy(false))
  }

  const startEdit = () => {
    setDraft(memory.text)
    setError(null)
    setMode('edit')
  }

  const saveEdit = () => {
    if (draft.trim() && !busy) {
      run(() => brainApi.correct(memory.id, draft.trim()))
    }
  }

  const onDraftKey = (event: KeyboardEvent) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      saveEdit()
    } else if (event.key === 'Escape') {
      event.stopPropagation()
      setMode(null)
    }
  }

  // Everywhere this Memory could live other than where it is.
  const elsewhere: { label: string; to: { layer: Layer; workspaceId: null | number } }[] = [
    ...(memory.layer === 'company' ? [] : [{ label: text.layers.company, to: { layer: 'company' as const, workspaceId: null } }]),
    ...workspaces
      .filter(workspace => workspace.id !== memory.workspaceId)
      .map(workspace => ({ label: workspace.name, to: { layer: 'workspace' as const, workspaceId: workspace.id } }))
  ]

  const who = whoRecorded(memory, names)

  const meta = [
    text.memory.meta(who, dayLabel(memory.recordedAt, new Date())),
    text.memory.source[memory.sourceKind],
    ...(memory.ownerReported ? [text.memory.reported(who)] : []),
    ...(memory.editedAt ? [text.memory.corrected] : [])
  ].join(' · ')

  return (
    <li className="flex flex-col gap-2 border-t border-ink/12 py-3">
      <div className="flex items-start gap-3.5">
        <div className="flex min-w-0 flex-1 flex-col gap-1">
          {mode === 'edit' ? (
            <textarea
              aria-label={text.memory.editLabel}
              autoFocus
              className="glass-field min-h-[72px] w-full resize-y rounded-field px-3 py-2 text-body-lg leading-[21px] font-semibold outline-none focus-visible:border-ink"
              maxLength={2000}
              onChange={event => setDraft(event.target.value)}
              onKeyDown={onDraftKey}
              value={draft}
            />
          ) : (
            <p className="text-body-lg leading-[21px] font-semibold break-words">{visible(memory.text, { lines: true })}</p>
          )}
          <p className="text-small text-ink-soft">{meta}</p>
        </div>
        <div className="flex shrink-0 flex-col items-end gap-1.5">
          <Tag className="rounded-full px-[11px] py-[3px]" tone="quiet">
            {whereLabel(memory, workspaces)}
          </Tag>
          {memory.statedByOwner && memory.recordedBy !== 'owner' && (
            <Tag className="rounded-full px-[11px] py-[3px]" tone="ok">
              {text.memory.youSaid}
            </Tag>
          )}
        </div>
      </div>

      {mode === 'edit' ? (
        <div className="flex items-center gap-2">
          <Button disabled={!draft.trim() || busy} onClick={saveEdit}>
            {text.memory.save}
          </Button>
          <Button onClick={() => setMode(null)} variant="outline">
            {text.memory.cancel}
          </Button>
        </div>
      ) : (
        <div className="flex flex-wrap items-center gap-x-4 gap-y-1.5">
          <RowAction onClick={startEdit}>{text.memory.edit}</RowAction>
          {elsewhere.length > 0 && (
            <RowAction onClick={() => setMode(mode === 'move' ? null : 'move')} pressed={mode === 'move'}>
              {text.memory.move}
            </RowAction>
          )}
          <RowAction onClick={() => setMode('delete')}>{text.memory.delete}</RowAction>
        </div>
      )}

      {mode === 'move' && (
        <div className="flex flex-wrap gap-2">
          {elsewhere.map(target => (
            <Button disabled={busy} key={target.label} onClick={() => run(() => brainApi.move(memory.id, target.to))} variant="outline">
              {text.memory.moveTo(target.label)}
            </Button>
          ))}
        </div>
      )}

      {error && mode !== 'delete' && (
        <p className="text-small font-semibold text-stop-ink" role="alert">
          {error}
        </p>
      )}

      {mode === 'delete' && (
        <Dialog onClose={() => setMode(null)} title={text.deleteDialog.title}>
          <p className="rounded-field bg-ink/6 px-3.5 py-3 text-body-lg font-semibold break-words">{visible(memory.text, { lines: true })}</p>
          <p className="text-body text-ink-soft">{text.deleteDialog.body}</p>
          {error && (
            <p className="text-small font-semibold text-stop-ink" role="alert">
              {error}
            </p>
          )}
          <div className="flex justify-end gap-2">
            <Button autoFocus onClick={() => setMode(null)} size="md" variant="outline">
              {text.deleteDialog.cancel}
            </Button>
            <Button disabled={busy} onClick={() => run(() => brainApi.remove(memory.id))} size="md">
              {text.deleteDialog.confirm}
            </Button>
          </div>
        </Dialog>
      )}
    </li>
  )
}

/** The Brain's layers with what each holds. Pressing one narrows the list to it; pressing it again shows everything. */
function Layers({
  agents,
  company,
  workspaces,
  place,
  onPlace,
  onEdit
}: {
  agents: JoyAgent[]
  company: number
  workspaces: Workspace[]
  place: Place
  onPlace: (place: Place) => void
  onEdit: (workspace: 'new' | Workspace) => void
}) {
  const byId = new Map(agents.map(agent => [agent.id, agent]))
  const name = (id: string) => byId.get(id)?.name ?? id
  const onCompany = place.layer === 'company'

  return (
    <Glass className="flex min-h-[200px] shrink flex-col px-5 pt-[18px] pb-3">
      <h2 className="shrink-0 pb-2 font-display text-title font-semibold">{text.layers.title}</h2>
      <ul className="min-h-0 overflow-y-auto">
        <li className="flex border-t border-ink/12">
          <LayerButton
            count={company}
            detail={text.layers.companyDetail}
            label={text.layers.showOnly(text.layers.company)}
            name={text.layers.company}
            onClick={() => onPlace(onCompany ? EVERYWHERE : { layer: 'company' })}
            pressed={onCompany}
          />
        </li>
        {workspaces.map(workspace => {
          const pressed = place.workspaceId === workspace.id
          const members = workspace.memberIds.map(name)

          return (
            <li className="flex flex-col items-start border-t border-ink/12 pb-2" key={workspace.id}>
              <LayerButton
                count={workspace.memoryCount}
                detail={members.length > 0 ? text.layers.members(members) : text.layers.noMembers}
                faces={workspace.memberIds.map(id => byId.get(id)).filter((agent): agent is JoyAgent => agent !== undefined)}
                label={text.layers.showOnly(workspace.name)}
                more={workspace.readerIds.length > 0 ? text.layers.readers(workspace.readerIds.map(name)) : undefined}
                name={workspace.name}
                onClick={() => onPlace(pressed ? EVERYWHERE : { workspaceId: workspace.id })}
                pressed={pressed}
              />
              <button
                aria-label={text.layers.edit(workspace.name)}
                className="-mt-0.5 shrink-0 rounded-tag text-small font-bold text-ink-quiet underline decoration-1 underline-offset-2 hover:text-ink"
                onClick={() => onEdit(workspace)}
                type="button"
              >
                {text.memory.edit}
              </button>
            </li>
          )
        })}
      </ul>
      <button
        className="mt-1.5 flex h-9 shrink-0 items-center gap-2 self-start rounded-full px-3 text-small font-bold hover:bg-ink/6"
        onClick={() => onEdit('new')}
        type="button"
      >
        <IconPlus size={16} />
        {text.layers.newWorkspace}
      </button>
    </Glass>
  )
}

function LayerButton({
  name,
  detail,
  more,
  count,
  faces = [],
  label,
  pressed,
  onClick
}: {
  name: string
  detail: string
  more?: string
  count: number
  faces?: JoyAgent[]
  label: string
  pressed: boolean
  onClick: () => void
}) {
  return (
    <button
      aria-label={label}
      aria-pressed={pressed}
      className={cn(
        '-mx-2 flex w-[calc(100%+16px)] min-w-0 items-center gap-3 rounded-tile px-2 py-2.5 text-left hover:bg-white/30',
        pressed && 'bg-white/60 hover:bg-white/60'
      )}
      onClick={onClick}
      type="button"
    >
      <span className="flex min-w-0 flex-1 flex-col gap-px">
        <span className="truncate text-body-lg font-bold">{name}</span>
        <span className="flex min-w-0 items-center gap-1.5 text-small text-ink-soft">
          {faces.length > 0 && (
            <span aria-hidden className="flex shrink-0 -space-x-1.5">
              {faces.slice(0, 4).map(agent => (
                <Mascot key={agent.id} name={agent.mascot} size={18} />
              ))}
            </span>
          )}
          <span className="min-w-0 truncate">{detail}</span>
        </span>
        {more && <span className="truncate text-small text-ink-quiet">{more}</span>}
      </span>
      <span className="shrink-0 font-display text-title-lg leading-[26px] font-semibold">{count}</span>
    </button>
  )
}

/** The Owner tells the Brain something directly. It counts as stated by the Owner. */
function AddDialog({
  workspaces,
  startIn,
  change,
  onClose
}: {
  workspaces: Workspace[]
  startIn: Place
  change: Change
  onClose: () => void
}) {
  const [words, setWords] = useState('')
  const [where, setWhere] = useState(startIn.workspaceId === undefined ? 'company' : String(startIn.workspaceId))
  const [error, setError] = useState<null | string>(null)
  const [saving, setSaving] = useState(false)
  const ready = words.trim().length > 0 && !saving

  const save = (event: FormEvent) => {
    event.preventDefault()

    if (!ready) {
      return
    }

    const input =
      where === 'company'
        ? { text: words.trim(), layer: 'company' as const, workspaceId: null }
        : { text: words.trim(), layer: 'workspace' as const, workspaceId: Number(where) }

    setError(null)
    setSaving(true)
    change(() => brainApi.add(input))
      .then(onClose)
      .catch((failure: unknown) => setError(refusal(failure) ?? text.states.failed))
      .finally(() => setSaving(false))
  }

  return (
    <Dialog onClose={onClose} title={text.add.title}>
      <form className="flex flex-col gap-4" onSubmit={save}>
        <label className="flex flex-col gap-1.5">
          <span className="text-small font-bold">{text.add.label}</span>
          <textarea
            autoFocus
            className="glass-field min-h-[96px] resize-y rounded-field px-3.5 py-2.5 text-body-lg leading-[22px] outline-none placeholder:text-placeholder focus-visible:border-ink"
            maxLength={2000}
            onChange={event => setWords(event.target.value)}
            placeholder={text.add.placeholder}
            value={words}
          />
        </label>
        <label className="flex flex-col gap-1.5">
          <span className="text-small font-bold">{text.add.where}</span>
          <select
            className="glass-field h-11 rounded-field px-3 text-body-lg font-semibold outline-none focus-visible:border-ink"
            onChange={event => setWhere(event.target.value)}
            value={where}
          >
            <option value="company">{text.layers.company}</option>
            {workspaces.map(workspace => (
              <option key={workspace.id} value={String(workspace.id)}>
                {workspace.name}
              </option>
            ))}
          </select>
        </label>
        {error && (
          <p className="text-small font-semibold text-stop-ink" role="alert">
            {error}
          </p>
        )}
        <div className="flex justify-end gap-2">
          <Button onClick={onClose} size="md" variant="outline">
            {text.add.cancel}
          </Button>
          <Button disabled={!ready} size="md" type="submit">
            {text.add.save}
          </Button>
        </div>
      </form>
    </Dialog>
  )
}
