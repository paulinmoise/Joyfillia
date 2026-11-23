import { type FormEvent, useState } from 'react'

import { brainApi, type FolderLook, refusal, type Workspace } from '../brain/api'
import { chooseFolder } from '../hermes'
import { t } from '../i18n'
import { limitSentence, willBeLine } from '../licence/model'
import { openGetPro } from '../licence/proDialog'
import { useLicence } from '../licence/useLicence'
import { cn } from '../ui/cn'
import { AGENT_BG, AGENT_ON } from '../ui/components/agentColor'
import { SectionLabel } from '../ui/components/Badge'
import { Button } from '../ui/components/Button'
import { Dialog } from '../ui/components/Dialog'
import type { MascotName } from '../ui/mascots/names'

const text = t.brain.newWorkspace
const licenceText = t.licence

/** The colours a tile may have: the characters', in the order of the drawing. */
export const TILE_TINTS: readonly MascotName[] = ['frank', 'mutoni', 'kagabo', 'teta', 'shema', 'ganza', 'stella']

/** The last part of a path, on either kind of computer: "D:\\Work\\Kigali Cakes" gives "Kigali Cakes". */
export function folderName(path: string): string {
  return (
    path
      .split(/[\\/]/)
      .filter(Boolean)
      .pop() ?? ''
  )
}

/**
 * Make a Workspace from a folder on the computer, or give a folder to a Workspace that has none.
 * The engine looks at the folder before anything is made, and refuses in words.
 */
export function NewWorkspaceDialog({
  onClose,
  onSaved,
  workspace
}: {
  onClose: () => void
  /** Called with the Workspace as the engine now has it. */
  onSaved: (workspace: Workspace) => void
  /** Given for a Workspace that was made before Workspaces had folders: only its folder is asked for. */
  workspace?: Workspace
}) {
  const [look, setLook] = useState<FolderLook | null>(null)
  const [name, setName] = useState(workspace?.name ?? '')
  const [tint, setTint] = useState<MascotName>(TILE_TINTS[0])
  const [error, setError] = useState<null | string>(null)
  const [busy, setBusy] = useState(false)
  const licence = useLicence()
  // The add-on's sentence when Free has no room for another Workspace: from its count on opening, or
  // from the door itself if the count was old. A Workspace only given its folder is not a new one.
  const [refused, setRefused] = useState<null | string>(null)
  const full = workspace ? null : (refused ?? licence?.workspaces.sentence ?? null)
  const ready = look !== null && name.trim().length > 0 && !busy

  // The Owner sees what is in the folder before it becomes a Workspace.
  const take = (asked: Promise<FolderLook | null>) => {
    setError(null)
    setBusy(true)
    asked
      .then(found => {
        if (!found) {
          return
        }

        setLook(found)
        // The folder's own name is the first guess for the Workspace's.
        setName(now => now.trim() || folderName(found.path))
      })
      .catch((failure: unknown) => setError(refusal(failure) ?? text.failed))
      .finally(() => setBusy(false))
  }

  const pick = () => take(chooseFolder(text.choosing).then(path => (path ? brainApi.lookAtFolder(path) : null)))

  const startEmpty = () => {
    if (!name.trim()) {
      setError(text.needsName)

      return
    }

    take(brainApi.newFolder(name.trim()))
  }

  const save = (event: FormEvent) => {
    event.preventDefault()

    if (!ready || !look) {
      return
    }

    setError(null)
    setBusy(true)
    ;(workspace ? brainApi.setWorkspaceFolder(workspace.id, look.path) : brainApi.createWorkspace(name.trim(), { folder: look.path, tint }))
      .then(saved => {
        onSaved(saved)
        onClose()
      })
      .catch((failure: unknown) => {
        const limit = workspace ? null : limitSentence(failure)

        setRefused(limit)
        setError(limit ? null : (refusal(failure) ?? text.failed))
      })
      .finally(() => setBusy(false))
  }

  if (full) {
    return (
      <Dialog className="w-[560px]" onClose={onClose} title={text.title}>
        <div className="flex flex-col gap-5">
          <p className="-mt-2 text-body-lg text-ink-soft">{full}</p>
          <div className="flex justify-end gap-2">
            <Button onClick={onClose} size="md" variant="outline">
              {text.cancel}
            </Button>
            <Button onClick={() => openGetPro(full)} size="md">
              {licenceText.getPro}
            </Button>
          </div>
        </div>
      </Dialog>
    )
  }

  return (
    <Dialog className="w-[560px]" onClose={onClose} title={workspace ? text.folderTitle(workspace.name) : text.title}>
      <form className="flex flex-col gap-5" onSubmit={save}>
        <p className="-mt-2 text-body-lg text-ink-soft">{workspace ? text.folderLead(workspace.name) : text.lead}</p>

        <div className="flex flex-col gap-2">
          <SectionLabel>{text.folder}</SectionLabel>
          <div className="glass-field flex min-h-[52px] items-center gap-3 rounded-group py-1.5 pr-1.5 pl-4">
            <span className={cn('min-w-0 flex-1 truncate font-mono text-small', !look && 'text-ink-quiet')} title={look?.path}>
              {look?.path ?? text.noFolder}
            </span>
            <Button disabled={busy} onClick={pick} variant="outline">
              {text.choose}
            </Button>
          </div>
          <p className="text-small text-ink-soft">
            {look && `${text.files(look.files, look.more)} `}
            {!workspace && (
              <button className="font-bold text-ink underline decoration-1" disabled={busy} onClick={startEmpty} type="button">
                {text.empty}
              </button>
            )}
          </p>
        </div>

        {!workspace && (
          <div className="flex flex-col gap-2">
            <SectionLabel>{text.nameAndTile}</SectionLabel>
            <div className="flex items-center gap-3">
              <span
                aria-hidden
                className={cn(
                  'flex size-[52px] shrink-0 items-center justify-center rounded-full font-display text-[22px] font-semibold',
                  AGENT_BG[tint],
                  AGENT_ON[tint]
                )}
              >
                {(name.trim().charAt(0) || '?').toUpperCase()}
              </span>
              <input
                aria-label={text.name}
                className="glass-field h-[52px] min-w-0 flex-1 rounded-group px-4 text-body-lg font-semibold outline-none placeholder:font-normal placeholder:text-placeholder focus-visible:border-ink"
                maxLength={60}
                onChange={event => setName(event.target.value)}
                placeholder={text.namePlaceholder}
                value={name}
              />
            </div>
            <div aria-label={text.colours} className="flex gap-2.5 pl-[64px]" role="radiogroup">
              {TILE_TINTS.map((choice, index) => (
                <button
                  aria-checked={choice === tint}
                  aria-label={text.colour(index + 1)}
                  className={cn(
                    'size-6 rounded-full',
                    AGENT_BG[choice],
                    choice === tint && 'ring-2 ring-ink ring-offset-2 ring-offset-canvas'
                  )}
                  key={choice}
                  onClick={() => setTint(choice)}
                  role="radio"
                  type="button"
                />
              ))}
            </div>
          </div>
        )}

        <div className="rounded-group border border-white/70 bg-white/40 px-4 py-3">
          <p className="text-body-lg font-bold">{text.hold}</p>
          <p className="text-small text-ink-soft">{text.holdNote}</p>
        </div>

        {error && (
          <p className="text-small font-semibold text-stop-ink" role="alert">
            {error}
          </p>
        )}

        <div className="flex items-center justify-end gap-2">
          {/* Where the Owner will stand on Free once this one is made, as drawn on JF-05. */}
          <span className="mr-auto text-small text-ink-soft">{workspace ? null : willBeLine(licence)}</span>
          <Button onClick={onClose} size="md" variant="outline">
            {text.cancel}
          </Button>
          <Button disabled={!ready} size="md" type="submit">
            {workspace ? text.save : text.create}
          </Button>
        </div>
      </form>
    </Dialog>
  )
}
