// "Save, merge and close all" (brief 364): the button in the foot of a team's Terminal tool (`shell/TeamPanes.tsx`)
// and the question before anything is done. What happened is shown by `CloseAllKeeper.tsx`.
import { useEffect, useState } from 'react'

import type { JoyAgent } from '../agents'
import { historyApi } from '../history'
import { t } from '../i18n'
import { saidWhy } from '../missions/api'
import { SectionLabel } from '../ui/components/Badge'
import { Button } from '../ui/components/Button'
import { Dialog } from '../ui/components/Dialog'

import { teamApi } from './api'
import { CloseStep } from './CloseSteps'
import { noteClosePressed } from './merging'
import { refreshTeams, type TeamAtWork } from './useTeams'

const text = t.team.closeAll
const saves = t.shell.panel.files.saves

interface Asked {
  /** The run it started, once the add-on took it. */
  onStarted: (run: string) => void
  staff: readonly JoyAgent[]
  team: TeamAtWork
}

export function CloseAll({ busy, ...asked }: Asked & { /** The team's work is being merged now. */ busy: boolean }) {
  const [open, setOpen] = useState(false)

  return (
    <>
      <button className="h-9 shrink-0 rounded-field bg-ink px-4 text-small font-bold text-on-ink hover:bg-ink-soft disabled:opacity-50" disabled={busy} onClick={() => setOpen(true)} type="button">
        {text.name}
      </button>
      {open && <Question {...asked} onClose={() => setOpen(false)} />}
    </>
  )
}

/** The three steps, with the line of the save when something is not saved: it can be changed, and nothing is saved
 *  with a line that was not shown here. A refusal is said here, and the typed line stays. */
function Question({ onClose, onStarted, staff, team }: Asked & { onClose: () => void }) {
  const nameOf = (id: string) => staff.find(agent => agent.id === id)?.name || id
  // How many changes are not saved; null until the folder was read.
  const [unsaved, setUnsaved] = useState<null | number>(null)
  const [looks, setLooks] = useState(0)
  const [line, setLine] = useState<string>(text.line)
  const [starting, setStarting] = useState(false)
  const [failed, setFailed] = useState<null | string>(null)
  const toMerge = team.team.workers.filter(worker => worker.copyEnded === null && worker.status === 'done')

  useEffect(() => {
    let current = true

    historyApi
      .changes(team.workspaceId)
      .then(found => current && setUnsaved(found.changes.length))
      .catch((error: unknown) => {
        if (current) {
          setUnsaved(null)
          setFailed(said => said ?? (error instanceof Error && error.message ? error.message : text.notStarted))
        }
      })

    return () => {
      current = false
    }
  }, [team.workspaceId, looks])

  const ready = !starting && unsaved !== null && (unsaved === 0 || line.trim() !== '')

  const press = async () => {
    if (!ready) {
      return
    }

    setStarting(true)
    setFailed(null)

    try {
      const run = await teamApi.close(team.missionId, unsaved > 0 ? line.trim() : null)

      noteClosePressed(run)
      onStarted(run)
      refreshTeams()
      onClose()
    } catch (refused) {
      setFailed(saidWhy(refused) ?? text.notStarted)
      setStarting(false)
      setLooks(now => now + 1) // the folder may have changed since: its line shows then
    }
  }

  return (
    <Dialog onClose={onClose} title={text.name}>
      <ol className="flex flex-col gap-4">
        <CloseStep mark={1} title={text.save}>
          {unsaved !== null && <p className="text-small text-ink-soft">{unsaved > 0 ? saves.since(unsaved) : saves.nothing}</p>}
          {unsaved !== null && unsaved > 0 && (
            <>
              <SectionLabel className="pt-1">
                <label htmlFor="joy-close-line">{saves.about}</label>
              </SectionLabel>
              <input
                className="h-11 min-w-0 rounded-field border border-line bg-white px-3.5 text-body outline-none placeholder:text-placeholder"
                id="joy-close-line"
                maxLength={200}
                onChange={event => setLine(event.target.value)}
                placeholder={saves.aboutHint}
                value={line}
              />
            </>
          )}
        </CloseStep>
        <CloseStep mark={2} title={toMerge.length > 0 ? text.merge(toMerge.length) : text.nothingToMerge}>
          {toMerge.length > 0 && <p className="text-small text-ink-soft">{toMerge.map(worker => nameOf(worker.agent)).join(', ')}</p>}
        </CloseStep>
        <CloseStep mark={3} title={text.close(nameOf(team.lead))}>
          <p className="text-small text-ink-soft">{text.stays}</p>
        </CloseStep>
      </ol>
      <p className="text-small text-ink-soft">{text.stops}</p>
      {failed && (
        <p className="text-small font-semibold text-stop-ink" role="alert">
          {failed}
        </p>
      )}
      <div className="flex justify-end gap-2">
        <Button onClick={onClose} size="md" variant="outline">
          {text.cancel}
        </Button>
        <Button disabled={!ready} onClick={() => void press()} size="md">
          {text.name}
        </Button>
      </div>
    </Dialog>
  )
}
