import { type ReactNode, useState } from 'react'
import { createPortal } from 'react-dom'

import { timedOut, type Workspace } from '../brain/api'
import { startGuided } from '../chat/GuidedSession'
import { startSession, useAgents } from '../hermes'
import { t } from '../i18n'
import { library as text } from '../i18n/en/library'
import { share as shareText } from '../i18n/en/share'
import { AddQuestion } from '../library/AddQuestion'
import {
  guidedOf,
  type ItemState,
  KINDS,
  libraryApi,
  type LibraryItem,
  nextQuestion,
  NO_YES,
  type Question,
  sentenceOf,
  type Yes
} from '../library/api'
import { ICONS, ItemPage, tint } from '../library/ItemPage'
import { canBeAdded, isAdded, isUsed, type KindFilter, narrow, sectionsOf } from '../library/model'
import { StoreShelf } from '../library/StoreShelf'
import { useLibrary } from '../library/useLibrary'
import { wordsOfAdding } from '../library/wordsOfAdding'
import { useBarSlot } from '../shell/barSlot'
import { usePlace } from '../shell/place'
import { useAllWorkspaces } from '../shell/workspaces'
import { cn } from '../ui/cn'
import { Tag } from '../ui/components/Badge'
import { Button } from '../ui/components/Button'
import { Split } from '../ui/components/columns'
import { Glass } from '../ui/components/Glass'
import { IconClose, IconSearch } from '../ui/components/icons'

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
  const [asked, setAsked] = useState<null | (Question & { item: LibraryItem; workspaceId: number })>(null)
  // A yes about one Workspace's folder is never given to another's.
  const question = asked && asked.workspaceId === target?.id ? asked : null
  // Stage 7, phase 14a (brief 131): the store is the Library's second shelf, "From other people" (JF-29).
  const [which, setWhich] = useState<'others' | 'own'>('own')

  const { agents } = useAgents()

  const items = shelf?.items ?? []
  const added = (shelf?.added ?? []).filter(id => items.find(item => item.id === id)?.kind !== 'guided')
  const shown = narrow(items, kind, query)
  const chosen = items.find(item => item.id === chosenId) ?? null

  const add = async (item: LibraryItem, said: Yes = NO_YES) => {
    if (!target) {
      return
    }

    if (!target.folder) {
      setSaid([text.said.needsFolder])

      return
    }

    setBusy(true)
    setSaid([])

    // The first save may take minutes: its question stays, and says that it runs.
    if (!said.firstSave) {
      setAsked(null)
    }

    try {
      const result = said.firstSave
        ? await libraryApi.add(target.id, item.id, said.replace, true)
        : await libraryApi.add(target.id, item.id, said.replace)

      setAsked(null)

      const members = target.memberIds.map(id => ({ id, name: agents.find(agent => agent.id === id)?.name || id }))

      setSaid(wordsOfAdding(item, target.name, result, items, members))
    } catch (error) {
      const next = nextQuestion(error, said)

      setAsked(next && { ...next, item, workspaceId: target.id })

      if (!next) {
        const silent = said.firstSave && timedOut(error) ? text.history.noAnswer : text.said.failed

        setSaid([sentenceOf(error, 422) ?? sentenceOf(error, 404) ?? silent])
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
        <span className="ml-auto flex flex-wrap items-center justify-end gap-2 text-body text-ink-soft">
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
      {question?.about === 'history' && (
        <AddQuestion
          busy={busy}
          name={question.item.name}
          onNo={() => setAsked(null)}
          onYes={() => void add(question.item, question.yes)}
        />
      )}
      {question?.about === 'replace' && (
        <Glass className="flex shrink-0 flex-wrap items-center gap-3 self-start px-5 py-3" level="group">
          <p className="text-body font-semibold">{text.replace.question(question.sentence)}</p>
          <Button disabled={busy} onClick={() => void add(question.item, question.yes)} size="md">
            {text.replace.yes}
          </Button>
          <Button onClick={() => setAsked(null)} size="md" variant="outline">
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
        <Split>
          {/* With no room for both, the item pressed stands in the list's place until it is closed. */}
          <Glass className={cn('min-w-0 p-4 @[760px]:min-h-0 @[760px]:flex-1 @[760px]:overflow-auto', chosen && '@max-[760px]:hidden')}>
            {shown.length === 0 ? (
              <p className="px-1 text-body-lg text-ink-soft" role="status">
                {text.nothingMatches}
              </p>
            ) : (
              sectionsOf(shown).map(section => (
                <section className="mb-5" key={section.kind}>
                  <h2 className="mb-2 px-1 text-caption font-bold tracking-[0.12em] text-ink-quiet uppercase">{text.kinds[section.kind]}</h2>
                  <ul className="grid grid-cols-[repeat(auto-fill,minmax(min(210px,100%),1fr))] gap-3">
                    {section.items.map(item => (
                      <Card
                        added={isAdded(added, item)}
                        busy={busy}
                        canAdd={target !== null}
                        canStart={Boolean(target?.folder)}
                        chosen={item.id === chosenId}
                        item={item}
                        key={item.id}
                        onAdd={() => void add(item)}
                        onChoose={() => setChosenId(item.id)}
                        onStart={() => start(item)}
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

          <Glass className={cn('flex flex-col p-5 @[760px]:min-h-0 @[760px]:w-[380px] @[760px]:overflow-auto', !chosen && '@max-[760px]:hidden')}>
            {chosen && (
              <button
                aria-label={shareText.close}
                className="flex size-10 shrink-0 items-center justify-center self-end rounded-full hover:bg-ink/6 @[760px]:hidden"
                onClick={() => setChosenId(null)}
                type="button"
              >
                <IconClose size={16} />
              </button>
            )}
            {chosen ? (
              <ItemPage
                added={isAdded(added, chosen)}
                busy={busy}
                insideHistory={shelf.history === 'inside-history'}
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
        </Split>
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
  canStart,
  busy,
  state,
  workspace,
  onChoose,
  onAdd,
  onStart
}: {
  item: LibraryItem
  shelf: LibraryItem[]
  added: boolean
  chosen: boolean
  canAdd: boolean
  canStart: boolean
  busy: boolean
  state: ItemState | undefined
  workspace: string
  onChoose: () => void
  onAdd: () => void
  onStart: () => void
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
        ) : !canBeAdded(item) ? (
          <Button aria-label={`${text.guided.startCard} ${item.name}`} disabled={!canStart} onClick={onStart} variant="outline">
            {text.guided.startCard}
          </Button>
        ) : (
          <Button aria-label={`${text.add} ${item.name}`} disabled={!canAdd || busy} onClick={onAdd} variant="outline">
            {text.add}
          </Button>
        )}
      </div>
      <button className="flex flex-col gap-1 pt-1 text-left" onClick={onChoose} type="button">
        <span className="text-strong font-bold">{item.name}</span>
        <span className="text-body text-ink-soft">{item.line}</span>
        {state?.why && (state.why === 'prompt-gone' || (added && !isUsed(state))) && (
          <span className="mt-1 border-t border-ink/10 pt-2 text-small font-semibold">{text.unused[state.why](workspace)}</span>
        )}
      </button>
    </li>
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
