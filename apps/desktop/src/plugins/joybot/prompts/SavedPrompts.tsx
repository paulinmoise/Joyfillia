// The card that owns what a person can do to a saved prompt. Every way in (Quick actions, a new
// Session, a full Workspace) draws this one, so another action is added here and nowhere else.
import { useEffect, useRef, useState } from 'react'

import type { Workspace } from '../brain/api'
import { visible } from '../brain/notes'
import { t } from '../i18n'
import { Button } from '../ui/components/Button'
import { Dialog } from '../ui/components/Dialog'

import { type Prompt, promptsApi } from './api'
import { quickHint } from './model'

const text = t.prompts.manage
const QUIET = 'shrink-0 rounded-chip px-2 py-1 text-small font-bold text-ink-quiet hover:bg-ink/6 hover:text-ink'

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
              <Row key={prompt.id} prompt={prompt} />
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

function Row({ prompt }: { prompt: Prompt }) {
  const name = visible(prompt.name)

  return (
    <li className="flex shrink-0 flex-col gap-2 rounded-row bg-white/60 px-3 py-2">
      <div className="flex items-center gap-2">
        <span className="flex min-w-0 flex-1 flex-col">
          <span className="truncate text-body-lg font-bold" data-name>
            {name}
          </span>
          <span className="truncate text-small text-ink-soft">{visible(quickHint(prompt.words))}</span>
        </span>
        <button aria-label={text.renameOf(name)} className={QUIET} data-focus={`rename-${prompt.id}`} type="button">
          {text.rename}
        </button>
        <button aria-label={text.deleteOf(name)} className={QUIET} data-focus={`delete-${prompt.id}`} type="button">
          {text.delete}
        </button>
      </div>
    </li>
  )
}
