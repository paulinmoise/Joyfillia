import { type ReactNode, useState } from 'react'
import { createPortal } from 'react-dom'

import type { Workspace } from '../brain/api'
import { startGuided } from '../chat/GuidedSession'
import { startSession } from '../hermes'
import { t } from '../i18n'
import { library as text } from '../i18n/en/library'
import { type Added, AsksToReplace, guidedOf, type ItemState, type Kind, KINDS, libraryApi, type LibraryItem, sentenceOf, type Trust } from '../library/api'
import { NotUsed } from '../library/ItemState'
import { alsoAdds, isAdded, isUsed, type KindFilter, narrow, pathsAdded, sectionsOf, usesSkills } from '../library/model'
import { RemoveItem } from '../library/RemoveItem'
import { StoreShelf } from '../library/StoreShelf'
import { useLibrary } from '../library/useLibrary'
import { useBarSlot } from '../shell/barSlot'
import { usePlace } from '../shell/place'
import { useAllWorkspaces } from '../shell/workspaces'
import { cn } from '../ui/cn'
import { AGENT_BG } from '../ui/components/agentColor'
import { Tag } from '../ui/components/Badge'
import { Button } from '../ui/components/Button'
import { Glass } from '../ui/components/Glass'
import { IconDoc, IconFolder, IconPencil, IconPicture, IconSearch, IconSparkle } from '../ui/components/icons'
import { MASCOT_NAMES } from '../ui/mascots/names'

const ICONS: Record<Kind, typeof IconPencil> = {
  skill: IconPencil,
  'starter-kit': IconFolder,
  'design-pack': IconPicture,
  guided: IconSparkle,
  prompt: IconDoc
}

/** A card's tile takes one character's colour, by where the item is on the shelf. */
const tint = (id: string, shelf: LibraryItem[]) => AGENT_BG[MASCOT_NAMES[Math.max(0, shelf.findIndex(item => item.id === id)) % MASCOT_NAMES.length]]

/** What adding did, in the words the Owner reads: what was left alone, what was kept, a trust list that failed. */
export function wordsOfAdding(
  item: LibraryItem,
  workspace: string,
  { added, trust, state }: { added: Added; trust: Trust; state?: ItemState | null },
  shelf: LibraryItem[]
): string[] {
  if (added.already) {
    return [text.said.already(item.name)]
  }

  const lines: string[] = [text.said.added(item.name, workspace)]

  if (added.replaced) {
    lines.push(text.said.replaced(shelf.find(candidate => candidate.id === added.replaced)?.name ?? added.replaced))
  }

  if (added.skipped.length > 0) {
    lines.push(text.said.skipped(added.skipped))
  }

  if (added.kept.length > 0) {
    lines.push(text.said.kept(added.kept))
  }

  if (state?.why) {
    lines.push(text.unused[state.why](workspace))
  } else if (trust.failed.length > 0) {
    lines.push(text.said.trustFailed(trust.failed.map(failure => failure.agent).filter(Boolean)))
  }

  return lines
}

export function Library() {
  const place = usePlace()
  const workspaces = useAllWorkspaces()
  const inPlace = place === 'home' ? null : (workspaces.find(candidate => candidate.id === place) ?? null)
  const [picked, setPicked] = useState<null | number>(null)
  const target: Workspace | null = inPlace ?? workspaces.find(candidate => candidate.id === picked) ?? null
  const { shelf, unreachable, refresh } = useLibrary(target?.id ?? null)
  const [kind, setKind] = useState<KindFilter>('all')
  const [query, setQuery] = useState('')
  const [chosenId, setChosenId] = useState<null | string>(null)
  const [busy, setBusy] = useState(false)
  const [said, setSaid] = useState<string[]>([])
  const [question, setQuestion] = useState<null | { item: LibraryItem; seen: null | string; sentence: string }>(null)
  // Stage 7, phase 14a (brief 131): the store is the Library's second shelf, "From other people" (JF-29).
  const [which, setWhich] = useState<'others' | 'own'>('own')

  const items = shelf?.items ?? []
  const added = shelf?.added ?? []
  const shown = narrow(items, kind, query)
  const chosen = items.find(item => item.id === chosenId) ?? null

  const add = async (item: LibraryItem, replace: boolean | string = false) => {
    if (!target) {
      return
    }

    if (!target.folder) {
      setSaid([text.said.needsFolder])

      return
    }

    setBusy(true)
    setSaid([])
    setQuestion(null)

    try {
      const result = await libraryApi.add(target.id, item.id, replace)

      setSaid(wordsOfAdding(item, target.name, result, items))
    } catch (error) {
      if (error instanceof AsksToReplace) {
        setQuestion({ item, seen: error.seen, sentence: error.message })
      } else {
        setSaid([sentenceOf(error, 422) ?? sentenceOf(error, 404) ?? text.said.failed])
      }
    } finally {
      setBusy(false)
      refresh()
    }
  }

  const start = (item: LibraryItem) => {
    if (!target?.folder) {
      return
    }

    const agentId = target.memberIds[0] || 'default'

    // A guided Session opens as JF-16 (stage 4, phase 8); anything else opens as an ordinary Session.
    if (guidedOf(item)) {
      void startGuided(item, agentId, target.folder)
    } else {
      void startSession(agentId, target.folder, item.kind === 'prompt' ? item.prompts[0]?.words : undefined)
    }
  }

  if (workspaces.length === 0) {
    return (
      <Frame>
        <Notice>{text.noWorkspace}</Notice>
      </Frame>
    )
  }

  return (
    <Frame>
      <Controls>
        <label className="glass-field flex h-10 min-w-[220px] items-center gap-2 rounded-field px-3.5 text-body">
          <IconSearch size={16} />
          <span className="sr-only">{text.search}</span>
          <input
            className="min-w-0 flex-1 bg-transparent outline-none placeholder:text-placeholder"
            onChange={event => setQuery(event.target.value)}
            placeholder={text.search}
            type="search"
            value={query}
          />
        </label>
      </Controls>

      <div aria-label={text.chips} className="flex shrink-0 flex-wrap items-center gap-2" role="group">
        {which === 'own' && (['all', ...KINDS] as const).map(chip => (
          <button
            aria-pressed={kind === chip}
            className={cn(
              'h-10 rounded-full border-[1.5px] px-4 text-body font-semibold transition-colors',
              kind === chip ? 'border-ink bg-ink text-on-ink' : 'border-ink/15 hover:bg-ink/6'
            )}
            key={chip}
            onClick={() => setKind(chip)}
            type="button"
          >
            {chip === 'all' ? text.all : text.kinds[chip]}
          </button>
        ))}
        <span className="ml-auto flex items-center gap-2 text-body text-ink-soft">
          {inPlace === null && (
            <label className="flex items-center gap-2">
              <span className="font-semibold">{text.chooseWorkspace}</span>
              <select
                className="h-10 rounded-field bg-ink/6 px-3 text-body font-bold outline-none hover:bg-ink/10"
                onChange={event => setPicked(event.target.value ? Number(event.target.value) : null)}
                value={picked ?? ''}
              >
                <option value="" />
                {workspaces.map(workspace => (
                  <option key={workspace.id} value={workspace.id}>
                    {workspace.name}
                  </option>
                ))}
              </select>
            </label>
          )}
          {target && which === 'own' && <span>{text.addedCount(target.name, added.length)}</span>}
          <span aria-label={t.store.shelves} className="flex rounded-full bg-ink/6 p-1" role="group">
            {(['own', 'others'] as const).map(shelfName => (
              <button
                aria-pressed={which === shelfName}
                className={cn('h-8 rounded-full px-4 text-body font-semibold', which === shelfName ? 'bg-white text-ink shadow-sm' : 'text-ink-soft')}
                key={shelfName}
                onClick={() => setWhich(shelfName)}
                type="button"
              >
                {t.store[shelfName]}
              </button>
            ))}
          </span>
        </span>
      </div>

      {unreachable && shelf !== null && <Notice>{text.stale}</Notice>}
      {target && !target.folder && <Notice>{text.noFolder}</Notice>}
      {said.map(line => (
        <Notice key={line}>{line}</Notice>
      ))}
      {question && (
        <Glass className="flex shrink-0 flex-wrap items-center gap-3 self-start px-5 py-3" level="group">
          <p className="text-body font-semibold">{text.replace.question(question.sentence)}</p>
          <Button disabled={busy} onClick={() => void add(question.item, question.seen ?? true)} size="md">
            {text.replace.yes}
          </Button>
          <Button onClick={() => setQuestion(null)} size="md" variant="outline">
            {text.replace.no}
          </Button>
        </Glass>
      )}

      {which === 'others' ? (
        <StoreShelf query={query} target={target} />
      ) : shelf === null ? (
        <Notice>{unreachable ? text.unreachable : text.loading}</Notice>
      ) : items.length === 0 ? (
        <Notice>{text.empty}</Notice>
      ) : (
        <div className="grid min-h-0 flex-1 grid-cols-[minmax(0,1fr)_minmax(280px,380px)] gap-3.5">
          <Glass className="min-h-0 overflow-auto p-4">
            {shown.length === 0 ? (
              <p className="px-1 text-body-lg text-ink-soft" role="status">
                {text.nothingMatches}
              </p>
            ) : (
              sectionsOf(shown).map(section => (
                <section className="mb-5" key={section.kind}>
                  <h2 className="mb-2 px-1 text-caption font-bold tracking-[0.12em] text-ink-quiet uppercase">{text.kinds[section.kind]}</h2>
                  <ul className="grid grid-cols-[repeat(auto-fill,minmax(210px,1fr))] gap-3">
                    {section.items.map(item => (
                      <Card
                        added={isAdded(added, item)}
                        busy={busy}
                        canAdd={target !== null}
                        chosen={item.id === chosenId}
                        item={item}
                        key={item.id}
                        onAdd={() => void add(item)}
                        onChoose={() => setChosenId(item.id)}
                        shelf={items}
                        state={shelf.states[item.id]}
                        workspace={target?.name ?? ''}
                      />
                    ))}
                  </ul>
                </section>
              ))
            )}
          </Glass>

          <Glass className="flex min-h-0 flex-col overflow-auto p-5">
            {chosen ? (
              <Detail
                added={isAdded(added, chosen)}
                busy={busy}
                item={chosen}
                onAdd={() => void add(chosen)}
                onRemoved={lines => {
                  setSaid(lines)
                  refresh()
                }}
                onStart={() => start(chosen)}
                refresh={refresh}
                shelf={items}
                state={shelf.states[chosen.id]}
                workspace={target}
              />
            ) : (
              <p className="text-body-lg text-ink-soft">{text.detail.choose}</p>
            )}
          </Glass>
        </div>
      )}
    </Frame>
  )
}

function Card({
  item,
  shelf,
  added,
  chosen,
  canAdd,
  busy,
  state,
  workspace,
  onChoose,
  onAdd
}: {
  item: LibraryItem
  shelf: LibraryItem[]
  added: boolean
  chosen: boolean
  canAdd: boolean
  busy: boolean
  state: ItemState | undefined
  workspace: string
  onChoose: () => void
  onAdd: () => void
}) {
  const Icon = ICONS[item.kind]

  return (
    <li className={cn('flex flex-col gap-1 rounded-group border p-3.5', chosen ? 'border-white bg-white shadow-sm' : 'border-white/60 bg-white/35')}>
      <div className="flex items-start justify-between gap-2">
        <span className={cn('flex size-10 shrink-0 items-center justify-center rounded-[11px] text-white', tint(item.id, shelf))}>
          <Icon size={18} />
        </span>
        {added ? (
          <Tag tone={isUsed(state) ? 'ok' : 'quiet'}>{isUsed(state) ? text.added : text.notUsed}</Tag>
        ) : (
          <Button aria-label={`${text.add} ${item.name}`} disabled={!canAdd || busy} onClick={onAdd} variant="outline">
            {text.add}
          </Button>
        )}
      </div>
      <button className="flex flex-col gap-1 pt-1 text-left" onClick={onChoose} type="button">
        <span className="text-strong font-bold">{item.name}</span>
        <span className="text-body text-ink-soft">{item.line}</span>
        {added && !isUsed(state) && state?.why && (
          <span className="mt-1 border-t border-ink/10 pt-2 text-small font-semibold">{text.unused[state.why](workspace)}</span>
        )}
      </button>
    </li>
  )
}

function Detail({
  item,
  shelf,
  added,
  busy,
  state,
  workspace,
  onAdd,
  onRemoved,
  onStart,
  refresh
}: {
  item: LibraryItem
  shelf: LibraryItem[]
  added: boolean
  busy: boolean
  state: ItemState | undefined
  workspace: null | Workspace
  onAdd: () => void
  onRemoved: (lines: string[]) => void
  onStart: () => void
  refresh: () => void
}) {
  const Icon = ICONS[item.kind]
  const paths = pathsAdded(item)
  const skills = alsoAdds(item, shelf)

  const buttons = (
    <div className="flex flex-wrap gap-2">
      <Button disabled={added || busy || workspace === null} onClick={onAdd} size="lg">
        {added ? text.added : workspace ? text.addTo(workspace.name) : text.add}
      </Button>
      <Button disabled={!workspace?.folder} onClick={onStart} size="lg" variant="outline">
        {text.startSession}
      </Button>
    </div>
  )

  return (
    <div className="flex min-h-0 flex-1 flex-col gap-4">
      <span className={cn('flex size-[52px] items-center justify-center rounded-[14px] text-white', tint(item.id, shelf))}>
        <Icon size={24} />
      </span>
      <div>
        <h2 className="font-display text-[26px] leading-8 font-semibold tracking-title">{item.name}</h2>
        <p className="text-body-lg text-ink-soft">
          {text.kindOf[item.kind]} · {text.by}
        </p>
      </div>
      <p className="text-body-lg">{item.line}</p>

      {paths.length > 0 && (
        <Part title={text.detail.folder}>
          <ul className="flex flex-col gap-1.5 font-mono text-body">
            {paths.map(path => (
              <li key={path}>{path}</li>
            ))}
          </ul>
          <p className="text-body text-ink-soft">{text.detail.never}</p>
        </Part>
      )}
      {item.prompts.length > 0 && (
        <Part title={text.detail.prompts}>
          <ul className="flex flex-col gap-1.5 text-body">
            {item.prompts.map(prompt => (
              <li key={prompt.name}>{prompt.name}</li>
            ))}
          </ul>
        </Part>
      )}
      {item.steps.length > 0 && (
        <Part title={text.detail.steps}>
          <ol className="flex list-decimal flex-col gap-1.5 pl-5 text-body">
            {item.steps.map(step => (
              <li key={step}>{step}</li>
            ))}
          </ol>
        </Part>
      )}
      {skills.length > 0 && (
        <Part title={text.detail.alsoAdds}>
          <ul className="flex flex-col gap-1.5 text-body">
            {skills.map(skill => (
              <li key={skill.id}>
                {text.detail.theSkill} <strong>{skill.name}</strong>
              </li>
            ))}
          </ul>
        </Part>
      )}
      {added && state?.why && workspace ? (
        <NotUsed state={state} workspace={workspace.name} />
      ) : (
        usesSkills(item) && <p className="text-body text-ink-soft">{text.detail.skillLine(workspace?.name ?? null)}</p>
      )}

      <div className="mt-auto flex flex-col gap-4 pt-2">
        {added && workspace ? (
          <RemoveItem item={item} key={`${workspace.id}:${item.id}`} onRemoved={onRemoved} refresh={refresh} shelf={shelf} state={state} workspace={workspace}>
            {isUsed(state) && buttons}
          </RemoveItem>
        ) : (
          buttons
        )}
      </div>
    </div>
  )
}

function Part({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="flex flex-col gap-2 border-t border-ink/10 pt-3">
      <h3 className="text-strong font-bold">{title}</h3>
      {children}
    </section>
  )
}

/** The page's own controls: in the app's one bar beside its name, or in a row of their own when no bar is on screen. */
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
