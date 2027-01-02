import { type KeyboardEvent, type ReactNode, useEffect, useMemo, useState } from 'react'
import { createPortal } from 'react-dom'

import { startGuided } from '../chat/GuidedSession'
import { t } from '../i18n'
import { guidedOf, libraryApi, type LibraryItem } from '../library/api'
import { useManagePromptsActions } from '../prompts/ManagePrompts'
import { usePromptActions } from '../prompts/usePromptActions'
import { useWorkspaceOfPlace } from '../prompts/usePrompts'
import { cn } from '../ui/cn'
import { SectionLabel } from '../ui/components/Badge'
import { IconBook, IconSearch } from '../ui/components/icons'

import { setPlace, usePlace } from './place'

const text = t.shell.quick

/** The groups, in the order they are drawn and the arrow keys walk. */
const GROUPS: readonly QuickAction['kind'][] = ['do', 'prompt', 'goto']

/** One thing the Owner can do or go to from the box. */
export interface QuickAction {
  id: string
  /** 'do' starts something; 'goto' shows something that is there; 'prompt' is one the Owner saved. */
  kind: 'do' | 'goto' | 'prompt'
  icon: ReactNode
  label: string
  /** What typing is matched against, when `label` is not drawn as it is spelled (a file's hidden signs). */
  sought?: string
  /** A few words on where it leads. */
  hint?: string
  run: () => void
  /** Drawn in the place of the box, instead of running: `back` returns to the box. */
  panel?: (back: () => void) => ReactNode
}

/** The actions whose name or hint holds every word that was typed, in the order given. */
export function matching(actions: readonly QuickAction[], typed: string): QuickAction[] {
  const words = typed.toLowerCase().split(/\s+/).filter(Boolean)

  return actions.filter(action => {
    const where = `${action.sought ?? action.label} ${action.hint ?? ''}`.toLowerCase()

    return words.every(word => where.includes(word))
  })
}

/**
 * The Library's guided Sessions, as "Do" rows for the Workspace the list shows (stage 4, phase 8).
 * Choosing one opens a new Session in that Workspace as on JF-16; nothing is sent until "Start".
 * A Workspace with no folder has no Sessions, so it offers none; a shelf that cannot be read offers none.
 */
export function useGuidedActions(): QuickAction[] {
  const workspace = useWorkspaceOfPlace(usePlace())
  const folder = workspace?.folder
  const [items, setItems] = useState<LibraryItem[]>([])

  useEffect(() => {
    if (!folder) {
      return
    }

    let live = true

    libraryApi.shelf(null).then(
      shelf => live && setItems(shelf.items.filter(item => guidedOf(item) !== null)),
      () => {} // nothing is offered; the Library's own screen says when it cannot be read
    )

    return () => {
      live = false
    }
  }, [folder])

  return useMemo(
    () =>
      folder && workspace
        ? items.map(item => ({
            id: `guided-${item.id}`,
            kind: 'do' as const,
            icon: <IconBook size={17} />,
            label: item.name,
            hint: t.library.guided.hint,
            run: () => {
              setPlace(workspace.id)
              void startGuided(item, workspace.memberIds[0] ?? 'default', folder)
            }
          }))
        : [],
    [folder, workspace, items]
  )
}

/** How many files are offered at most: a folder can hold thousands. */
export const MOST_FILES = 8

/**
 * Quick actions: one field over two short lists, "Do" and "Go to", laid over whatever screen is open.
 * The first row is chosen; the arrow keys move, Enter opens, Escape closes. `files` are places to go
 * that are offered only once something is typed, the first few that match: there are too many to list.
 */
export function QuickActions({
  actions,
  files = [],
  onClose,
  speaking = null
}: {
  actions: readonly QuickAction[]
  files?: readonly QuickAction[]
  onClose: () => void
  /** The Agent of the Session on screen, if one is: a saved prompt starts with it. */
  speaking?: null | string
}) {
  const atHome = usePlace() === 'home'
  const [typed, setTyped] = useState('')
  const [at, setAt] = useState(0)
  const prompts = usePromptActions(speaking)
  const guided = useGuidedActions()
  const managing = useManagePromptsActions(prompts)
  const [panel, setPanel] = useState<QuickAction['panel']>()

  const found = [
    ...matching(actions, typed),
    ...matching(guided, typed),
    ...matching(prompts, typed),
    ...matching(managing, typed),
    ...(typed.trim() ? matching(files, typed).slice(0, MOST_FILES) : [])
  ]

  const shown = GROUPS.flatMap(kind => found.filter(action => action.kind === kind))
  const chosen = shown[Math.min(at, shown.length - 1)]

  const run = (action: QuickAction | undefined) => {
    if (!action) {
      return
    }

    if (action.panel) {
      setPanel(() => action.panel)

      return
    }

    onClose()
    action.run()
  }

  const onKeyDown = (event: KeyboardEvent) => {
    if (event.key === 'Escape') {
      event.preventDefault()
      event.stopPropagation()
      onClose()
    } else if (event.key === 'ArrowDown') {
      event.preventDefault()
      setAt(now => Math.min(now + 1, Math.max(shown.length - 1, 0)))
    } else if (event.key === 'ArrowUp') {
      event.preventDefault()
      setAt(now => Math.max(Math.min(now, shown.length - 1) - 1, 0))
    } else if (event.key === 'Enter') {
      event.preventDefault()
      run(chosen)
    }
  }

  if (panel) {
    return panel(() => setPanel(undefined))
  }

  const section = (kind: QuickAction['kind'], title: string) => (
    <Section chosen={chosen} onChoose={action => setAt(shown.indexOf(action))} onRun={run} rows={shown.filter(action => action.kind === kind)} title={title} />
  )

  return createPortal(
    <div
      className="fixed inset-0 z-[95] flex items-start justify-center bg-[#EAE4DA8C] px-6 pt-[14vh] text-ink backdrop-blur-[6px]"
      onMouseDown={event => event.target === event.currentTarget && onClose()}
    >
      <div
        aria-label={text.title}
        aria-modal="true"
        className="flex max-h-[70vh] w-[640px] max-w-full flex-col gap-1 rounded-sheet border-[1.5px] border-white bg-[#FFFFFFB3] p-3 shadow-hero backdrop-blur-[38px]"
        onKeyDown={onKeyDown}
        role="dialog"
      >
        <label className="flex h-[54px] shrink-0 items-center gap-3 rounded-group bg-white px-4">
          <IconSearch size={18} />
          <input
            aria-label={text.field}
            autoFocus
            className="min-w-0 flex-1 bg-transparent text-body-lg outline-none placeholder:text-placeholder"
            onChange={event => {
              setTyped(event.target.value)
              setAt(0)
            }}
            placeholder={text.field}
            value={typed}
          />
          <kbd className="rounded-tile bg-ink/6 px-2 py-0.5 font-mono text-caption">Esc</kbd>
        </label>
        <div aria-label={text.title} className="flex min-h-0 flex-col overflow-y-auto" role="listbox">
          {section('do', text.do)}
          {section('prompt', t.prompts.quick.title)}
          {section('goto', text.goTo)}
          {shown.length === 0 && (
            <div className="px-2.5 py-4 text-body text-ink-soft">
              <p>{text.none}</p>
              {atHome && <p>{text.promptsInWorkspace}</p>}
            </div>
          )}
        </div>
        <div className="flex shrink-0 justify-between gap-4 border-t border-ink/10 px-2.5 pt-2.5 pb-0.5 text-small text-ink-quiet">
          <span>{text.keys}</span>
          <span>{text.anywhere}</span>
        </div>
      </div>
    </div>,
    document.body
  )
}

/** One group of the box. Nothing when it has no rows. */
function Section({
  title,
  rows,
  chosen,
  onChoose,
  onRun
}: {
  title: string
  rows: readonly QuickAction[]
  chosen: QuickAction | undefined
  onChoose: (action: QuickAction) => void
  onRun: (action: QuickAction) => void
}) {
  if (rows.length === 0) {
    return null
  }

  return (
    <div className="flex flex-col gap-0.5">
      <SectionLabel className="px-2.5 pt-2 pb-1">{title}</SectionLabel>
      {rows.map(action => (
        <button
          aria-selected={action === chosen}
          className={cn(
            'flex h-11 items-center gap-3 rounded-row px-2.5 text-left',
            action === chosen ? 'bg-white shadow-sm' : 'hover:bg-white/60'
          )}
          key={action.id}
          onClick={() => onRun(action)}
          onMouseMove={() => onChoose(action)}
          role="option"
          type="button"
        >
          <span className="flex size-5 shrink-0 items-center justify-center">{action.icon}</span>
          <span className="min-w-0 flex-1 truncate text-body-lg font-bold">{action.label}</span>
          {action.hint && <span className="max-w-[55%] shrink-0 truncate text-small text-ink-soft">{action.hint}</span>}
        </button>
      ))}
    </div>
  )
}
