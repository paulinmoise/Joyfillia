import { type KeyboardEvent, useState } from 'react'

import { refusal } from '../brain/api'
import { t } from '../i18n'
import { usePlace } from '../shell/place'

import { promptsApi } from './api'
import { suggestedName } from './model'
import { workspaceOfOpenSession } from './usePrompts'

const text = t.prompts.save

type State = 'asking' | 'idle' | 'saved' | 'saving'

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

  const ask = () => {
    setName(suggestedName(words))
    setProblem('')
    setState('asking')
  }

  const save = async () => {
    setState('saving')
    setProblem('')

    try {
      const workspace = await workspaceOfOpenSession(place)

      if (!workspace) {
        setProblem(text.noWorkspace)
        setState('asking')

        return
      }

      await promptsApi.save(workspace.id, name, words)
      setState('saved')
    } catch (error) {
      setProblem(refusal(error) ?? text.failed)
      setState('asking')
    }
  }

  const onKeyDown = (event: KeyboardEvent) => {
    if (event.key === 'Enter' && name.trim()) {
      event.preventDefault()
      void save()
    } else if (event.key === 'Escape') {
      event.stopPropagation()
      setState('idle')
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
    <span className="ml-auto flex items-center gap-2">
      {problem && (
        <span className="text-small text-ink-soft" role="alert">
          {problem}
        </span>
      )}
      <input
        aria-label={text.nameLabel}
        autoFocus
        className="glass-field h-8 w-56 rounded-field px-3 text-small text-ink outline-none"
        disabled={state === 'saving'}
        onChange={event => setName(event.target.value)}
        onKeyDown={onKeyDown}
        value={name}
      />
      <button
        className="text-small font-bold text-ink hover:underline disabled:opacity-40"
        disabled={state === 'saving' || !name.trim()}
        onClick={() => void save()}
        type="button"
      >
        {text.save}
      </button>
      <button className="text-small text-ink-quiet hover:text-ink" disabled={state === 'saving'} onClick={() => setState('idle')} type="button">
        {text.cancel}
      </button>
    </span>
  )
}
