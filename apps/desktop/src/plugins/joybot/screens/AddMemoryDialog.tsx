// The "Add a Memory" box of the Brain screen: what the Owner tells the Brain, and where it lives.
import { type FormEvent, useState } from 'react'

import { brainApi, refusal, type Workspace } from '../brain/api'
import { t } from '../i18n'
import { Button } from '../ui/components/Button'
import { Dialog } from '../ui/components/Dialog'

const text = t.brain

/** The Owner tells the Brain something directly. It counts as stated by the Owner. */
export function AddMemoryDialog({
  workspaces,
  startIn,
  change,
  onClose
}: {
  workspaces: Workspace[]
  /** Where the box starts. Read once, when it opens: it never moves while the person types. */
  startIn: { workspaceId?: number }
  /** Runs the change, then the screen asks the Brain again. */
  change: (work: () => Promise<unknown>) => Promise<void>
  onClose: () => void
}) {
  const [words, setWords] = useState('')
  const [where, setWhere] = useState(startIn.workspaceId === undefined ? 'company' : String(startIn.workspaceId))
  const [error, setError] = useState<null | string>(null)
  const [saving, setSaving] = useState(false)
  const ready = words.trim().length > 0 && !saving

  const save = (event: FormEvent) => {
    event.preventDefault()

    if (!ready) {
      return
    }

    const input =
      where === 'company'
        ? { text: words.trim(), layer: 'company' as const, workspaceId: null }
        : { text: words.trim(), layer: 'workspace' as const, workspaceId: Number(where) }

    setError(null)
    setSaving(true)
    change(() => brainApi.add(input))
      .then(onClose)
      .catch((failure: unknown) => setError(refusal(failure) ?? text.states.failed))
      .finally(() => setSaving(false))
  }

  return (
    <Dialog onClose={onClose} title={text.add.title}>
      <form className="flex flex-col gap-4" onSubmit={save}>
        <label className="flex flex-col gap-1.5">
          <span className="text-small font-bold">{text.add.label}</span>
          <textarea
            autoFocus
            className="glass-field min-h-[96px] resize-y rounded-field px-3.5 py-2.5 text-body-lg leading-[22px] outline-none placeholder:text-placeholder focus-visible:border-ink"
            maxLength={2000}
            onChange={event => setWords(event.target.value)}
            placeholder={text.add.placeholder}
            value={words}
          />
        </label>
        <label className="flex flex-col gap-1.5">
          <span className="text-small font-bold">{text.add.where}</span>
          <select
            className="glass-field h-11 rounded-field px-3 text-body-lg font-semibold outline-none focus-visible:border-ink"
            onChange={event => setWhere(event.target.value)}
            value={where}
          >
            <option value="company">{text.layers.company}</option>
            {workspaces.map(workspace => (
              <option key={workspace.id} value={String(workspace.id)}>
                {workspace.name}
              </option>
            ))}
          </select>
        </label>
        {error && (
          <p className="text-small font-semibold text-stop-ink" role="alert">
            {error}
          </p>
        )}
        <div className="flex justify-end gap-2">
          <Button onClick={onClose} size="md" variant="outline">
            {text.add.cancel}
          </Button>
          <Button disabled={!ready} size="md" type="submit">
            {text.add.save}
          </Button>
        </div>
      </form>
    </Dialog>
  )
}
