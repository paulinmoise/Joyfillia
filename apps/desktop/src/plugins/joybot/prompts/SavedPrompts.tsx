// The card that owns what a person can do to a saved prompt. Every way in (Quick actions, a new
// Session, a full Workspace) draws this one, so another action is added here and nowhere else.
import { type FormEvent, useEffect, useId, useLayoutEffect, useRef, useState } from 'react'

import { refusal, type Workspace } from '../brain/api'
import { visible } from '../brain/notes'
import { t } from '../i18n'
import { Button } from '../ui/components/Button'
import { Dialog } from '../ui/components/Dialog'
import { IconCheck } from '../ui/components/icons'

import { type Prompt, promptsApi } from './api'
import { quickHint, without } from './model'

const text = t.prompts.manage
const QUIET = 'shrink-0 rounded-chip px-2 py-1 text-small font-bold text-ink-quiet hover:bg-ink/6 hover:text-ink'

/** The sentence for a change that did not happen: the engine's own when it gave one. */
const notDone = (error: unknown) => refusal(error) ?? t.prompts.save.failed

/** The control the keyboard goes to once the screen has caught up: each names itself in `data-focus`. */
function useFocusNext() {
  const within = useRef<HTMLDivElement>(null)
  // A new object each time, so the same control can be asked for twice.
  const [next, setNext] = useState<null | { name: string }>(null)

  // Before the screen is shown: a later move could take the keyboard from where a press just put it.
  useLayoutEffect(() => {
    if (next) {
      within.current?.querySelector<HTMLElement>(`[data-focus="${next.name}"]`)?.focus()
    }
  }, [next])

  return { within, focusNext: (name: string) => setNext({ name }) }
}

/** What a row is doing besides being shown. One row at a time does anything. */
type Doing = 'delete' | 'rename'

/** The Workspace's prompts as the card holds them: null until the engine has answered, 'unreadable' when it could not. */
function usePromptList(workspaceId: number, onFirst: (prompt: Prompt) => void) {
  const [prompts, setPrompts] = useState<'unreadable' | null | Prompt[]>(null)

  useEffect(() => {
    let live = true

    promptsApi.list(workspaceId).then(
      found => {
        if (live) {
          setPrompts(found)

          if (found[0]) {
            onFirst(found[0])
          }
        }
      },
      () => live && setPrompts('unreadable')
    )

    return () => {
      live = false
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps -- asked once for each Workspace
  }, [workspaceId])

  return [prompts, setPrompts] as const
}

export function SavedPrompts({ workspace, onClose }: { workspace: Pick<Workspace, 'id' | 'name'>; onClose: () => void }) {
  const { within, focusNext } = useFocusNext()
  const [prompts, setPrompts] = usePromptList(workspace.id, first => focusNext(`rename-${first.id}`))
  const [open, setOpen] = useState<null | { id: number; doing: Doing }>(null)
  const list = Array.isArray(prompts) ? prompts : []

  const close = (prompt: Prompt, doing: Doing) => {
    setOpen(null)
    focusNext(`${doing}-${prompt.id}`)
  }

  const renamed = (prompt: Prompt) => {
    setPrompts(list.map(kept => (kept.id === prompt.id ? prompt : kept)))
    close(prompt, 'rename')
  }

  const deleted = (prompt: Prompt) => {
    const { left, next } = without(list, prompt.id)

    setPrompts(left)
    setOpen(null)
    focusNext(next ? `rename-${next.id}` : 'close')
  }

  useEffect(() => {
    let live = true

    promptsApi.list(workspace.id).then(
      found => {
        if (live) {
          setPrompts(found)

          if (found[0]) {
            focusNext(`rename-${found[0].id}`)
          }
        }
      },
      () => live && setPrompts('unreadable')
    )

    return () => {
      live = false
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps -- asked once for each Workspace
  }, [workspace.id])

  return (
    <Dialog onClose={onClose} title={text.title(workspace.name)}>
      <div className="flex min-h-0 flex-col gap-4" ref={within}>
        {!list.length ? (
          <NoRows prompts={prompts} />
        ) : (
          <ul className="flex max-h-[50vh] flex-col gap-1 overflow-y-auto">
            {list.map(prompt => (
              <Row
                doing={open?.id === prompt.id ? open.doing : null}
                key={prompt.id}
                onDeleted={() => deleted(prompt)}
                onLeave={doing => close(prompt, doing)}
                onOpen={doing => setOpen({ id: prompt.id, doing })}
                onRenamed={renamed}
                prompt={prompt}
              />
            ))}
          </ul>
        )}
        <div className="flex justify-end">
          <Button autoFocus data-focus="close" onClick={onClose} size="md" variant="outline">
            {text.close}
          </Button>
        </div>
      </div>
    </Dialog>
  )
}

/** What stands where the rows would be. */
function NoRows({ prompts }: { prompts: 'unreadable' | null | Prompt[] }) {
  if (prompts === 'unreadable') {
    return (
      <p className="text-body font-semibold text-stop-ink" role="alert">
        {text.unreadable}
      </p>
    )
  }

  return (
    <p className="text-body text-ink-soft" role="status">
      {prompts ? text.none : text.loading}
    </p>
  )
}

function Row({
  prompt,
  doing,
  onDeleted,
  onLeave,
  onOpen,
  onRenamed
}: {
  prompt: Prompt
  doing: Doing | null
  onDeleted: () => void
  onLeave: (doing: Doing) => void
  onOpen: (doing: Doing) => void
  onRenamed: (prompt: Prompt) => void
}) {
  const name = visible(prompt.name)

  if (doing === 'rename') {
    return (
      <li className="shrink-0">
        <RenameBox onLeave={() => onLeave('rename')} onRenamed={onRenamed} prompt={prompt} />
      </li>
    )
  }

  const action = (of: Doing, label: string, said: string) => (
    <button aria-label={said} className={QUIET} data-focus={`${of}-${prompt.id}`} onClick={() => onOpen(of)} type="button">
      {label}
    </button>
  )

  return (
    <li className="flex shrink-0 flex-col gap-2 rounded-row bg-white/60 px-3 py-2">
      <div className="flex items-center gap-2">
        <span className="flex min-w-0 flex-1 flex-col">
          <span className="truncate text-body-lg font-bold" data-name>
            {name}
          </span>
          <span className="truncate text-small text-ink-soft">{visible(quickHint(prompt.words))}</span>
        </span>
        {action('rename', text.rename, text.renameOf(name))}
        {action('delete', text.delete, text.deleteOf(name))}
      </div>
      {doing === 'delete' && <DeleteQuestion onDeleted={onDeleted} onKeep={() => onLeave('delete')} prompt={prompt} />}
    </li>
  )
}

/** Deleting is for good, so it asks once, naming the prompt. The same card as the Vault's. */
function DeleteQuestion({ prompt, onDeleted, onKeep }: { prompt: Prompt; onDeleted: () => void; onKeep: () => void }) {
  const [problem, setProblem] = useState('')
  const [busy, setBusy] = useState(false)
  const keep = useRef<HTMLButtonElement>(null)
  const askId = useId()

  // A button that was off has lost the keyboard: it goes back to the safe answer.
  useEffect(() => {
    if (problem && !busy) {
      keep.current?.focus()
    }
  }, [problem, busy])

  const remove = async () => {
    setBusy(true)
    setProblem('')

    try {
      await promptsApi.remove(prompt.id)
      onDeleted()
    } catch (error) {
      setProblem(notDone(error))
      setBusy(false)
    }
  }

  return (
    <div
      aria-labelledby={askId}
      className="flex flex-col gap-2 rounded-group bg-white/70 px-3.5 py-3"
      onKeyDown={event => {
        if (event.key === 'Escape') {
          event.stopPropagation()
          onKeep()
        }
      }}
      role="group"
    >
      <p className="text-body font-semibold break-words" id={askId}>
        {text.ask(visible(prompt.name))}
      </p>
      {problem && (
        <p className="text-small font-semibold text-stop-ink" role="alert">
          {problem}
        </p>
      )}
      <div className="flex gap-2">
        <Button disabled={busy} onClick={() => void remove()}>
          {text.yes}
        </Button>
        <Button autoFocus onClick={onKeep} ref={keep} variant="outline">
          {text.keep}
        </Button>
      </div>
    </div>
  )
}

/** The name in place, as a Session is renamed in the list: Enter saves, Escape leaves it. */
function RenameBox({ prompt, onLeave, onRenamed }: { prompt: Prompt; onLeave: () => void; onRenamed: (prompt: Prompt) => void }) {
  const [name, setName] = useState(prompt.name)
  const [problem, setProblem] = useState('')
  const [busy, setBusy] = useState(false)

  const save = async (event: FormEvent) => {
    event.preventDefault()
    const typed = name.trim()

    if (busy) {
      return
    }

    if (!typed) {
      setProblem(text.needsName)
    } else if (typed === prompt.name) {
      onLeave()
    } else {
      setBusy(true)

      try {
        onRenamed(await promptsApi.rename(prompt.id, typed))
      } catch (error) {
        setProblem(notDone(error))
        setBusy(false)
      }
    }
  }

  return (
    <form
      className="flex flex-col gap-1 rounded-row bg-white/70 px-3 py-2 shadow-sm"
      onKeyDown={event => {
        if (event.key === 'Escape') {
          event.stopPropagation()
          onLeave()
        }
      }}
      onSubmit={event => void save(event)}
    >
      <div className="flex items-center gap-2">
        <input
          aria-label={t.prompts.save.nameLabel}
          autoFocus
          className="h-8 min-w-0 flex-1 bg-transparent text-body-lg font-bold outline-none"
          maxLength={80}
          onChange={event => setName(event.target.value)}
          readOnly={busy}
          value={name}
        />
        <button aria-label={text.saveName} className="flex size-7 shrink-0 items-center justify-center rounded-tile hover:bg-ink/6" type="submit">
          <IconCheck size={15} />
        </button>
      </div>
      {problem && (
        <p className="text-small font-semibold text-stop-ink" role="alert">
          {problem}
        </p>
      )}
    </form>
  )
}
