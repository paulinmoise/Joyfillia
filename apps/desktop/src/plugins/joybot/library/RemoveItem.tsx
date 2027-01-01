// Taking an item off a Workspace: a quiet control on the item's page, and the question that says what goes and what
// stays before anything does. What goes is the add-on's answer about the item (`ItemState`); a skill changed since it
// was added is removed only with the fingerprint this question was drawn from, else it is asked again.
import { type ReactNode, useState } from 'react'

import { library as words } from '../i18n/en/library'
import { Button } from '../ui/components/Button'
import { Glass } from '../ui/components/Glass'

import { AsksAgain, type ItemState, libraryApi, type LibraryItem, sentenceOf } from './api'
import { WithPaths } from './ItemState'
import { alsoAdds } from './model'

const text = words.remove

/** What goes and what stays, one sentence each. */
function linesOf(item: LibraryItem, shelf: LibraryItem[], state: ItemState | undefined, workspace: string): string[] {
  if (state?.skill && state.why === 'gone') {
    return [text.gone]
  }

  if (item.kind === 'prompt') {
    return [text.prompt(workspace)]
  }

  if (item.kind === 'starter-kit') {
    const skills = state?.why === 'not-added' ? [] : alsoAdds(item, shelf).map(skill => skill.name)

    return [text.kit(skills, item.prompts.length > 0)]
  }

  const path = state?.skill ?? '.agents/skills'

  return item.kind === 'design-pack' ? [text.pack(path), text.packFiles] : [text.folder(path)]
}

export function RemoveItem({
  item,
  shelf,
  state: now,
  workspace,
  children,
  onRemoved,
  refresh
}: {
  item: LibraryItem
  shelf: LibraryItem[]
  state: ItemState | undefined
  workspace: { id: number; name: string }
  /** The item's other buttons, whose place the question takes. */
  children?: ReactNode
  /** With what to tell the person. */
  onRemoved: (lines: string[]) => void
  /** Reads the shelf again, so the question is drawn from what is in the folder now. */
  refresh: () => void
}) {
  const [asking, setAsking] = useState(false)
  const [busy, setBusy] = useState(false)
  const [refused, setRefused] = useState<null | string>(null)
  // What the open question is about. What the shelf says later never takes its place: yes is then refused, and it asks
  // again about what is there now.
  const [about, setAbout] = useState<{ state: ItemState | undefined } | null>(null)
  const [refusedSeen, setRefusedSeen] = useState<null | string>(null)
  const state = about ? about.state : now

  if (asking && !about && (now?.seen ?? null) !== refusedSeen) {
    setAbout({ state: now })
  }

  const yes = async () => {
    setBusy(true)
    setRefused(null)

    try {
      const { left } = await libraryApi.remove(workspace.id, item.id, state?.seen ?? null)

      onRemoved([text.done(item.name, workspace.name), ...(left ? [text.left(left)] : [])])
    } catch (error) {
      if (error instanceof AsksAgain) {
        setRefusedSeen(state?.seen ?? null)
        setAbout(null)
      }

      setRefused(error instanceof AsksAgain ? error.message : (sentenceOf(error, 422) ?? sentenceOf(error, 404) ?? words.said.failed))
      refresh()
    } finally {
      setBusy(false)
    }
  }

  if (!asking) {
    return (
      <>
        {children}
        <button
          className="self-start text-body font-bold text-ink-soft underline underline-offset-2 hover:text-ink"
          onClick={() => {
            setAsking(true)
            setAbout({ state: now })
            refresh()
          }}
          type="button"
        >
          {text.button(workspace.name)}
        </button>
      </>
    )
  }

  const title = text.ask(item.name, workspace.name)

  return (
    <Glass aria-label={title} className="flex shrink-0 flex-col gap-3 px-5 py-4" level="group" role="group">
      <p className="text-strong font-bold">{title}</p>
      {linesOf(item, shelf, state, workspace.name).map(line => (
        <p className="text-body" key={line}>
          <WithPaths paths={state?.skill ? [state.skill] : []} sentence={line} />
        </p>
      ))}
      {state?.seen && <p className="text-body font-bold">{text.changed}</p>}
      {refused && (
        <p className="text-body font-semibold text-stop-ink" role="alert">
          {refused}
        </p>
      )}
      <div className="flex flex-wrap gap-2">
        <Button disabled={busy} onClick={() => void yes()} size="md">
          {text.yes}
        </Button>
        <Button
          disabled={busy}
          onClick={() => {
            setAsking(false)
            setRefused(null)
            setAbout(null)
            setRefusedSeen(null)
          }}
          size="md"
          variant="outline"
        >
          {text.no}
        </Button>
      </div>
    </Glass>
  )
}
