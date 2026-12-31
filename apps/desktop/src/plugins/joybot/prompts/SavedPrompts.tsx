// The card that owns what a person can do to a saved prompt. Every way in (Quick actions, a new
// Session, a full Workspace) draws this one, so another action is added here and nowhere else.
import { type FormEvent, useEffect, useRef, useState } from 'react'

import { refusal, type Workspace } from '../brain/api'
import { visible } from '../brain/notes'
import { t } from '../i18n'
import { Button } from '../ui/components/Button'
import { Dialog } from '../ui/components/Dialog'
import { IconCheck } from '../ui/components/icons'

import { type Prompt, promptsApi } from './api'
import { quickHint } from './model'

const text = t.prompts.manage
const QUIET = 'shrink-0 rounded-chip px-2 py-1 text-small font-bold text-ink-quiet hover:bg-ink/6 hover:text-ink'

/** The sentence for a change that did not happen: the engine's own when it gave one. */
const notDone = (error: unknown) => refusal(error) ?? t.prompts.save.failed

/** The control the keyboard goes to once the screen has caught up: each names itself in `data-focus`. */
function useFocusNext() {
  const within = useRef<HTMLDivElement>(null)
  // A new object each time, so the same control can be asked for twice.
  const [next, setNext] = useState<null | { name: string }>(null)

  useEffect(() => {
    if (next) {
      within.current?.querySelector<HTMLElement>(`[data-focus="${next.name}"]`)?.focus()
    }
  }, [next])

  return { within, focusNext: (name: string) => setNext({ name }) }
}

export function SavedPrompts({ workspace, onClose }: { workspace: Pick<Workspace, 'id' | 'name'>; onClose: () => void }) {
  const { within, focusNext } = useFocusNext()
  // Null until the engine has answered; 'unreadable' when it could not.
  const [prompts, setPrompts] = useState<'unreadable' | null | Prompt[]>(null)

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
        {prompts === 'unreadable' ? (
          <p className="text-body font-semibold text-stop-ink" role="alert">
            {text.unreadable}
          </p>
        ) : !prompts?.length ? (
          <p className="text-body text-ink-soft" role="status">
            {prompts ? text.none : text.loading}
          </p>
        ) : (
          <ul className="flex max-h-[50vh] flex-col gap-1 overflow-y-auto">
            {prompts.map(prompt => (
              <Row
                key={prompt.id}
                onFocus={focusNext}
                onRenamed={renamed => setPrompts(prompts.map(kept => (kept.id === renamed.id ? renamed : kept)))}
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

function Row({ prompt, onFocus, onRenamed }: { prompt: Prompt; onFocus: (name: string) => void; onRenamed: (prompt: Prompt) => void }) {
  const [renaming, setRenaming] = useState(false)
  const name = visible(prompt.name)

  if (renaming) {
    return (
      <li className="shrink-0">
        <RenameBox
          onDone={renamed => {
            setRenaming(false)
            onFocus(`rename-${prompt.id}`)

            if (renamed) {
              onRenamed(renamed)
            }
          }}
          prompt={prompt}
        />
      </li>
    )
  }

  return (
    <li className="flex shrink-0 flex-col gap-2 rounded-row bg-white/60 px-3 py-2">
      <div className="flex items-center gap-2">
        <span className="flex min-w-0 flex-1 flex-col">
          <span className="truncate text-body-lg font-bold" data-name>
            {name}
          </span>
          <span className="truncate text-small text-ink-soft">{visible(quickHint(prompt.words))}</span>
        </span>
        <button
          aria-label={text.renameOf(name)}
          className={QUIET}
          data-focus={`rename-${prompt.id}`}
          onClick={() => setRenaming(true)}
          type="button"
        >
          {text.rename}
        </button>
        <button aria-label={text.deleteOf(name)} className={QUIET} data-focus={`delete-${prompt.id}`} type="button">
          {text.delete}
        </button>
      </div>
    </li>
  )
}

/** The name in place, as a Session is renamed in the list: Enter saves, Escape leaves it. */
function RenameBox({ prompt, onDone }: { prompt: Prompt; onDone: (renamed?: Prompt) => void }) {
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
      onDone()
    } else {
      setBusy(true)

      try {
        onDone(await promptsApi.rename(prompt.id, typed))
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
          onDone()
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
