import { type KeyboardEvent, type RefObject, useRef, useState } from 'react'

import { refusal, type Workspace } from '../brain/api'
import { t } from '../i18n'
import { usePlace } from '../shell/place'

import { promptsApi } from './api'
import { suggestedName } from './model'
import { SavedPrompts } from './SavedPrompts'
import { workspaceOfOpenSession } from './usePrompts'

const text = t.prompts.save

type State = 'asking' | 'idle' | 'saved' | 'saving'

/** Whether there is anything to delete there. Unreadable reads as no: the refusal is already on screen. */
async function holdsPrompts(workspaceId: number): Promise<boolean> {
  try {
    return (await promptsApi.list(workspaceId)).length > 0
  } catch {
    return false
  }
}

/**
 * "Save as a prompt" over a message the Owner sent: a name, offered from its first line and his to
 * change, and the message's words kept as they are in the Workspace the Session is in. The Owner's
 * own act: nothing here is reached by an Agent, and nothing is sent.
 */
export function SaveAsPrompt({ words }: { words: string }) {
  const place = usePlace()
  const [state, setState] = useState<State>('idle')
  const [name, setName] = useState('')
  const [problem, setProblem] = useState('')
  // The Workspace that refused the save and has prompts to delete.
  const [refusedBy, setRefusedBy] = useState<null | Workspace>(null)

  const ask = () => {
    setName(suggestedName(words))
    setProblem('')
    setRefusedBy(null)
    setState('asking')
  }

  const save = async () => {
    setState('saving')
    setProblem('')
    setRefusedBy(null)
    let workspace: undefined | Workspace

    try {
      workspace = await workspaceOfOpenSession(place)

      if (!workspace) {
        setProblem(text.noWorkspace)
        setState('asking')

        return
      }

      await promptsApi.save(workspace.id, name, words)
      setState('saved')
    } catch (error) {
      const said = refusal(error)

      setProblem(said ?? text.failed)
      setState('asking')

      // The engine's sentence says why. When it refused, deleting a prompt may be the way on.
      if (said && workspace && (await holdsPrompts(workspace.id))) {
        setRefusedBy(workspace)
      }
    }
  }

  if (state === 'saved') {
    return (
      <span className="ml-auto text-small text-ink-quiet" role="status">
        {text.saved}
      </span>
    )
  }

  if (state === 'idle') {
    return (
      <button className="ml-auto text-small font-bold text-ink-quiet hover:text-ink" onClick={ask} type="button">
        {text.button}
      </button>
    )
  }

  return (
    <AskName
      busy={state === 'saving'}
      name={name}
      onCancel={() => setState('idle')}
      onMadeRoom={() => {
        setRefusedBy(null)
        setProblem('')
      }}
      onName={setName}
      onSave={() => void save()}
      problem={problem}
      refusedBy={refusedBy}
    />
  )
}

/** The name's box, with what stopped the last try and the way past it. */
function AskName({
  name,
  busy,
  problem,
  refusedBy,
  onName,
  onSave,
  onCancel,
  onMadeRoom
}: {
  name: string
  busy: boolean
  problem: string
  refusedBy: null | Workspace
  onName: (name: string) => void
  onSave: () => void
  onCancel: () => void
  onMadeRoom: () => void
}) {
  const field = useRef<HTMLInputElement>(null)

  const onKeyDown = (event: KeyboardEvent) => {
    if (event.key === 'Enter' && name.trim()) {
      event.preventDefault()
      onSave()
    } else if (event.key === 'Escape') {
      event.stopPropagation()
      onCancel()
    }
  }

  return (
    <span className="ml-auto flex flex-wrap items-center justify-end gap-2">
      {problem && (
        <span className="text-small text-ink-soft" role="alert">
          {problem}
        </span>
      )}
      {refusedBy && <WayToDelete back={field} onClosed={onMadeRoom} workspace={refusedBy} />}
      <input
        aria-label={text.nameLabel}
        autoFocus
        className="glass-field h-8 w-56 rounded-field px-3 text-small text-ink outline-none"
        disabled={busy}
        onChange={event => onName(event.target.value)}
        onKeyDown={onKeyDown}
        ref={field}
        value={name}
      />
      <button className="text-small font-bold text-ink hover:underline disabled:opacity-40" disabled={busy || !name.trim()} onClick={onSave} type="button">
        {text.save}
      </button>
      <button className="text-small text-ink-quiet hover:text-ink" disabled={busy} onClick={onCancel} type="button">
        {text.cancel}
      </button>
    </span>
  )
}

/** One press to the card where a prompt is deleted. Closing it gives the keyboard back to `back`. */
function WayToDelete({ workspace, back, onClosed }: { workspace: Workspace; back: RefObject<HTMLInputElement | null>; onClosed: () => void }) {
  const [showing, setShowing] = useState(false)

  return (
    <>
      <button className="text-small font-bold text-ink underline" onClick={() => setShowing(true)} type="button">
        {text.showSaved}
      </button>
      {showing && (
        <SavedPrompts
          onClose={() => {
            back.current?.focus()
            onClosed()
          }}
          workspace={workspace}
        />
      )}
    </>
  )
}
