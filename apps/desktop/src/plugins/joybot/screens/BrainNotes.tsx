import { host, useQuery, useValue } from '@hermes/plugin-sdk'
import { type ReactNode, useState } from 'react'

import { brainApi, type Memory, type NotePage, refusal, type Workspace } from '../brain/api'
import { dayLabel, whoRecorded } from '../brain/model'
import { FRONT_PAGE, noteFile, notePath, sections, updatedLabel, visible } from '../brain/notes'
import { showFolder } from '../hermes'
import { t } from '../i18n'
import { askForFile } from '../shell/filesDoor'
import { cn } from '../ui/cn'
import { Button } from '../ui/components/Button'
import { Split } from '../ui/components/columns'
import { Glass } from '../ui/components/Glass'
import { IconFile } from '../ui/components/icons'

import { BrainMap } from './BrainMap'
import { RowAction } from './RowAction'

const text = t.brain

/** As often as the List: a note is written again within seconds of a change in the store. */
const REFRESH_MS = 10_000

export type BrainView = 'list' | 'map' | 'notes'

/**
 * The Brain as notes (JF-13) and as a map (JF-14) for one Workspace: the pages on the left, the page
 * or the map in the middle, `aside` on the right. Its pages come from the add-on (`notes.py`); a
 * note's words are shown as text, from its Memories, never as HTML.
 */
export function BrainNotes({
  workspace,
  view,
  onView,
  names,
  change,
  company,
  onCompany,
  aside
}: {
  workspace: Workspace
  view: Exclude<BrainView, 'list'>
  onView: (view: BrainView) => void
  /** Agent id to the name the sidebar shows. */
  names: Record<string, string>
  /** Runs one change, then the screen asks the Brain again (the one refresh road). A failure is ours to show. */
  change: (work: () => Promise<unknown>) => Promise<void>
  company: number
  onCompany: () => void
  aside: ReactNode
}) {
  const socket = useValue(host.state.gateway)
  const connectionId = useValue(host.state.connectionId)
  const [chosen, setChosen] = useState<string>(FRONT_PAGE)

  const notes = useQuery({
    queryKey: ['joybot', 'brain', 'notes', connectionId, workspace.id],
    queryFn: () => brainApi.notes(workspace.id),
    enabled: socket === 'open',
    refetchInterval: REFRESH_MS
  })

  const pages = notes.data?.pages ?? []
  // A topic page that is gone since: back to the Front page.
  const page = pages.some(found => found.name === chosen) ? chosen : FRONT_PAGE

  const choose = (name: string) => {
    setChosen(name)
    onView('notes')
  }

  return (
    <Split three>
      <Glass className="flex max-h-[240px] flex-col px-3 pt-[18px] pb-3 @[960px]:max-h-none @[960px]:min-h-0 @[960px]:w-[260px]">
        <h2 className="shrink-0 px-2.5 pb-2 font-display text-title font-semibold">{text.notes.pages}</h2>
        {notes.data ? (
          <PageList chosen={view === 'notes' ? page : null} onChoose={choose} pages={pages} />
        ) : (
          <p className="px-2.5 text-body text-ink-soft" role="status">
            {notes.isError ? text.notes.failed : text.notes.loading}
          </p>
        )}
      </Glass>

      <Glass className="flex h-[480px] min-w-0 flex-col px-8 pt-6 pb-5 @[960px]:h-auto @[960px]:min-h-0 @[960px]:flex-1 @[960px]:basis-0" level="hero">
        {notes.data &&
          (view === 'map' ? (
            <BrainMap company={company} onCompany={onCompany} onPage={choose} pages={pages} workspace={workspace} />
          ) : (
            <PageView
              change={change}
              folder={notes.data.folder}
              key={page}
              names={names}
              onChoose={choose}
              page={page}
              pages={pages}
              workspace={workspace}
            />
          ))}
      </Glass>

      <div className="flex flex-col gap-3.5 @[960px]:min-h-0 @[960px]:w-[328px] @[960px]:overflow-y-auto">{aside}</div>
    </Split>
  )
}

function PageList({ pages, chosen, onChoose }: { pages: NotePage[]; chosen: null | string; onChoose: (name: string) => void }) {
  const { fixed, topics } = sections(pages)

  const row = (page: NotePage) => (
    <li key={page.name}>
      <button
        aria-current={chosen === page.name ? 'page' : undefined}
        className={cn(
          'flex h-11 w-full min-w-0 items-center gap-3 rounded-row px-2.5 text-left hover:bg-white/30',
          chosen === page.name && 'bg-white hover:bg-white'
        )}
        onClick={() => onChoose(page.name)}
        type="button"
      >
        <IconFile size={16} />
        <span className={cn('min-w-0 flex-1 truncate text-body-lg', chosen === page.name ? 'font-bold' : 'font-semibold')}>{visible(page.name)}</span>
        {page.name !== FRONT_PAGE && <span className="shrink-0 text-small text-ink-quiet">{page.count}</span>}
      </button>
    </li>
  )

  return (
    <nav aria-label={text.notes.pages} className="min-h-0 overflow-y-auto">
      <ul className="flex flex-col gap-0.5">{fixed.map(row)}</ul>
      {topics.length > 0 && (
        <>
          <hr className="mx-2.5 my-2 border-ink/12" />
          <ul className="flex flex-col gap-0.5">{topics.map(row)}</ul>
        </>
      )}
    </nav>
  )
}

/** One page, drawn from its Memories: never its Markdown, so nothing in a note can become markup. */
function PageView({
  workspace,
  page,
  pages,
  folder,
  names,
  change,
  onChoose
}: {
  change: (work: () => Promise<unknown>) => Promise<void>
  workspace: Workspace
  page: string
  pages: NotePage[]
  folder: null | string
  names: Record<string, string>
  onChoose: (name: string) => void
}) {
  const socket = useValue(host.state.gateway)
  const connectionId = useValue(host.state.connectionId)
  const [gone, setGone] = useState(false)

  const read = useQuery({
    queryKey: ['joybot', 'brain', 'notes', connectionId, workspace.id, 'page', page],
    queryFn: () => brainApi.notePage(workspace.id, page),
    enabled: socket === 'open',
    refetchInterval: REFRESH_MS
  })

  const memories = read.data?.memories ?? []
  const front = page === FRONT_PAGE
  const now = new Date()
  const path = folder && workspace.folder ? notePath(workspace.folder, folder, `${page}.md`) : null
  const file = folder ? noteFile(folder, `${page}.md`) : null

  // The Files tool when the sidebar can show it beside a Session of this Workspace; otherwise, as before, the
  // computer's own file window.
  const openNote = () => {
    if (file && askForFile(workspace.id, file)) {
      return
    }

    if (path) {
      void showFolder(path).then(shown => setGone(!shown))
    }
  }

  return (
    <section aria-label={visible(page)} className="flex min-h-0 flex-1 flex-col">
      <header className="shrink-0 pb-4">
        <h2 className="font-display text-page font-semibold tracking-display">{visible(page)}</h2>
        <p className="text-body text-ink-soft">{text.notes.written(workspace.name, updatedLabel(memories, now))}</p>
      </header>

      <div className="min-h-0 flex-1 overflow-y-auto">
        {!read.data ? (
          <p className="text-body text-ink-soft" role="status">
            {read.isError ? text.notes.failed : text.notes.loading}
          </p>
        ) : front ? (
          <>
            <p className="max-w-[60ch] text-body-lg">{text.notes.frontLead(workspace.name)}</p>
            <h3 className="pt-5 pb-2 font-display text-title font-semibold">{text.notes.pagesHeading}</h3>
            <ul className="flex flex-col gap-1.5">
              {pages
                .filter(other => other.name !== FRONT_PAGE)
                .map(other => (
                  <li className="flex min-w-0 items-baseline gap-4" key={other.name}>
                    <button
                      className="w-[140px] shrink-0 truncate text-left text-body-lg font-semibold text-info-ink underline decoration-1 underline-offset-2"
                      onClick={() => onChoose(other.name)}
                      type="button"
                    >
                      {visible(other.name)}
                    </button>
                    <span className="min-w-0 truncate text-body text-ink-soft">{other.first}</span>
                  </li>
                ))}
            </ul>
            <h3 className="pt-5 pb-1 font-display text-title font-semibold">{text.notes.newest}</h3>
            <MemoryLines change={change} memories={memories} names={names} now={now} onChoose={onChoose} page={page} pages={pages} />
          </>
        ) : (
          <MemoryLines change={change} memories={memories} names={names} now={now} onChoose={onChoose} page={page} pages={pages} />
        )}
      </div>

      {path && (
        <footer className="flex shrink-0 flex-wrap items-center gap-x-4 gap-y-1 border-t border-ink/12 pt-4">
          <Button onClick={openNote} size="md" variant="outline">
            {text.notes.open}
          </Button>
          <span className="text-body text-ink-soft">{text.notes.otherApps}</span>
          {gone && (
            <p className="w-full text-small font-semibold text-stop-ink" role="alert">
              {text.notes.notShown}
            </p>
          )}
        </footer>
      )}
    </section>
  )
}

function MemoryLines({
  memories,
  names,
  now,
  change,
  page,
  pages,
  onChoose
}: {
  memories: Memory[]
  names: Record<string, string>
  now: Date
  change: (work: () => Promise<unknown>) => Promise<void>
  page: string
  pages: NotePage[]
  /** Go to the page a Memory was moved to. */
  onChoose: (name: string) => void
}) {
  if (memories.length === 0) {
    return <p className="border-t border-ink/12 py-3 text-body text-ink-soft">{text.notes.empty}</p>
  }

  return (
    <ul>
      {memories.map(memory => (
        <li className="flex flex-col gap-1 border-t border-ink/12 py-2.5" key={memory.id}>
          <p className="text-body-lg break-words">{memory.text}</p>
          <p className="text-small text-ink-soft">{text.memory.meta(whoRecorded(memory, names), dayLabel(memory.recordedAt, now))}</p>
          <MoveToPage change={change} memory={memory} onMoved={onChoose} page={page} pages={pages} />
        </li>
      ))}
    </ul>
  )
}

/** "Move", as on the List, but to another page of this Workspace's notes. The add-on alone checks a name: the
 *  screen sends what was typed and goes to the page the add-on says the Memory is on. */
function MoveToPage({
  memory,
  page,
  pages,
  change,
  onMoved
}: {
  memory: Memory
  page: string
  pages: NotePage[]
  change: (work: () => Promise<unknown>) => Promise<void>
  onMoved: (name: string) => void
}) {
  const [open, setOpen] = useState(false)
  const [naming, setNaming] = useState(false)
  const [name, setName] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<null | string>(null)

  // The Front page is written by Joyfillia and holds no Memory of its own: no Memory moves there.
  const others = pages.filter(other => other.name !== FRONT_PAGE && other.name !== page)

  const move = (asked: string) => {
    setError(null)
    setBusy(true)

    let landed = ''

    change(async () => {
      landed = (await brainApi.movePage(memory.id, asked)).page
    })
      .then(() => {
        setOpen(false)
        setNaming(false)
        setName('')
        onMoved(landed || 'Notes')
      })
      .catch((failure: unknown) => setError(refusal(failure) ?? t.brain.states.failed))
      .finally(() => setBusy(false))
  }

  return (
    <div className="flex flex-col gap-1.5">
      <div className="flex flex-wrap items-center gap-x-4 gap-y-1.5">
        <RowAction onClick={() => setOpen(now => !now)} pressed={open}>
          {text.memory.move}
        </RowAction>
      </div>

      {open && (
        <div className="flex flex-wrap items-center gap-2">
          {others.map(other => (
            <Button disabled={busy} key={other.name} onClick={() => move(other.name)} variant="outline">
              {text.memory.moveTo(visible(other.name))}
            </Button>
          ))}
          {!naming && (
            <Button disabled={busy} onClick={() => setNaming(true)} variant="outline">
              {text.notes.moveNew}
            </Button>
          )}
          {naming && (
            <>
              <input
                aria-label={text.notes.pageName}
                autoFocus
                className="glass-field h-8 min-w-0 rounded-field px-3 text-small outline-none focus-visible:border-ink"
                onChange={event => setName(event.target.value)}
                onKeyDown={event => {
                  if (event.key === 'Enter' && name.trim() && !busy) {
                    move(name)
                  }
                }}
                value={name}
              />
              <Button disabled={!name.trim() || busy} onClick={() => move(name)}>
                {text.notes.moveIt}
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
    </div>
  )
}
