import { type FormEvent, useEffect, useState } from 'react'

import { CHIEF_OF_STAFF_ID, type JoyAgent } from '../agents'
import { brainApi, refusal, type Workspace } from '../brain/api'
import { t } from '../i18n'
import { vault } from '../i18n/en/vault'
import { limitSentence } from '../licence/model'
import { openGetPro } from '../licence/proDialog'
import { shown as drawn, vaultApi, VaultError } from '../settings/vault'
import { Button } from '../ui/components/Button'
import { Dialog } from '../ui/components/Dialog'
import { Mascot } from '../ui/mascots/Mascot'

const text = t.brain.workspaceDialog

type Place = 'member' | 'none' | 'reader'

function placeOf(agentId: string, workspace: undefined | Workspace): Place {
  return workspace?.memberIds.includes(agentId) ? 'member' : workspace?.readerIds.includes(agentId) ? 'reader' : 'none'
}

/** Create a Workspace, or rename one, and choose which Agents are its Members and Readers. */
export function WorkspaceDialog({
  workspace,
  agents,
  onClose,
  onSaved
}: {
  /** Leave out to create a new one. */
  workspace?: Workspace
  agents: JoyAgent[]
  onClose: () => void
  onSaved: () => void
}) {
  // The Chief of Staff belongs to the whole Company and records into Company memory.
  const staff = agents.filter(agent => agent.id !== CHIEF_OF_STAFF_ID)
  const [name, setName] = useState(workspace?.name ?? '')

  const [places, setPlaces] = useState<Record<string, Place>>(() =>
    Object.fromEntries(staff.map(agent => [agent.id, placeOf(agent.id, workspace)]))
  )

  const [error, setError] = useState<null | string>(null)
  // Free's own sentence when it has no room for another Workspace.
  const [limit, setLimit] = useState<null | string>(null)
  const [saving, setSaving] = useState(false)
  const ready = name.trim().length > 0 && !saving

  // Stage 5, phase 9: the Vault's names an Agent working here may use. Left as they are unless read and changed.
  const [vaultNames, setVaultNames] = useState<'unreadable' | null | { name: string; was: boolean }[]>(null)
  const [ticked, setTicked] = useState<Set<string>>(new Set())
  const workspaceId = workspace?.id

  useEffect(() => {
    let alive = true

    vaultApi
      .list()
      .then(entries => {
        if (!alive) {
          return
        }

        const names = entries.map(entry => ({ name: entry.name, was: workspaceId !== undefined && entry.workspaceIds.includes(workspaceId) }))

        setVaultNames(names)
        setTicked(new Set(names.filter(one => one.was).map(one => one.name)))
      })
      .catch(() => alive && setVaultNames('unreadable'))

    return () => {
      alive = false
    }
  }, [workspaceId])

  const namesChanged = Array.isArray(vaultNames) && vaultNames.some(one => one.was !== ticked.has(one.name))
  // A new Workspace that was made, whose names then could not be saved: the dialog settles on it, never "Create" again.
  const [made, setMade] = useState<null | { id: number; name: string; said: null | string }>(null)

  /** The ticked names for the Workspace, and any name chosen for it since the dialog opened: none is dropped. */
  const chooseNames = async (id: number) => {
    const listed = Array.isArray(vaultNames) ? vaultNames : []
    const ticks = listed.filter(one => ticked.has(one.name)).map(one => one.name)
    const known = new Set(listed.map(one => one.name))
    const since = (await vaultApi.list()).filter(entry => !known.has(entry.name) && entry.workspaceIds.includes(id)).map(entry => entry.name)

    await vaultApi.choose(id, [...ticks, ...since])
  }

  const namesNotSaved = (id: number, madeName: string, failure: unknown) =>
    setMade({ id, name: madeName, said: failure instanceof VaultError ? failure.refusal : null })

  const tryNamesAgain = () => {
    if (!made || saving) {
      return
    }

    setSaving(true)
    chooseNames(made.id)
      .then(() => {
        onSaved()
        onClose()
      })
      .catch((failure: unknown) => namesNotSaved(made.id, made.name, failure))
      .finally(() => setSaving(false))
  }

  // An Agent that no longer exists keeps the place it had: this dialog cannot show it, so it must not drop it.
  const shown = new Set(staff.map(agent => agent.id))
  const hidden = (ids: string[] = []) => ids.filter(id => !shown.has(id))
  // An Agent that showed up after the dialog opened has no choice made for it yet: it keeps the place it has.
  const placeNow = (agentId: string) => places[agentId] ?? placeOf(agentId, workspace)
  const chosen = (place: Place) => staff.filter(agent => placeNow(agent.id) === place).map(agent => agent.id)

  const save = (event: FormEvent) => {
    event.preventDefault()

    if (!ready || made) {
      return
    }

    const memberIds = [...chosen('member'), ...hidden(workspace?.memberIds)]
    const readerIds = [...chosen('reader'), ...hidden(workspace?.readerIds)]

    const saved = workspace
      ? brainApi.saveWorkspace(workspace.id, { name: name.trim(), memberIds, readerIds })
      : brainApi.createWorkspace(name.trim()).then(made =>
          memberIds.length + readerIds.length > 0 ? brainApi.saveWorkspace(made.id, { memberIds, readerIds }) : made
        )

    const settled = Symbol('settled on the Workspace made')

    const work = saved.then(async done => {
      if (!namesChanged) {
        return
      }

      try {
        await chooseNames(workspaceId ?? done.id)
      } catch (failure) {
        if (workspace) {
          throw failure
        }

        // The Workspace exists now: show it, and offer only its names again.
        onSaved()
        namesNotSaved(done.id, done.name, failure)
        throw settled
      }
    })

    setError(null)
    setLimit(null)
    setSaving(true)
    work
      .then(() => {
        onSaved()
        onClose()
      })
      .catch((failure: unknown) => {
        if (failure === settled) {
          return
        }

        // The add-on's door says 402 and its sentence when Free is full; a mistake or a failure is the dialog's own.
        const full = workspace ? null : limitSentence(failure)

        setLimit(full)
        const said = failure instanceof VaultError ? failure.refusal : refusal(failure)

        setError(full ? null : (said ?? t.brain.states.failed))
      })
      .finally(() => setSaving(false))
  }

  return (
    <Dialog onClose={onClose} title={workspace ? text.editTitle(workspace.name) : text.newTitle}>
      <form className="flex flex-col gap-4" onSubmit={save}>
        <label className="flex flex-col gap-1.5">
          <span className="text-small font-bold">{text.name}</span>
          <input
            autoFocus
            className="glass-field h-11 rounded-field px-3.5 text-body-lg outline-none placeholder:text-placeholder focus-visible:border-ink"
            maxLength={60}
            onChange={event => setName(event.target.value)}
            placeholder={text.namePlaceholder}
            value={name}
          />
        </label>

        <div className="flex flex-col gap-1.5">
          <span className="text-small font-bold">{text.agents}</span>
          <p className="text-small text-ink-soft">{text.agentsHint}</p>
          {staff.length === 0 ? (
            <p className="rounded-field bg-ink/6 px-3.5 py-3 text-body text-ink-soft">{text.noAgents}</p>
          ) : (
            <ul className="flex max-h-[264px] flex-col overflow-y-auto">
              {staff.map(agent => (
                <li className="flex items-center gap-2.5 border-t border-ink/12 py-2 first:border-t-0" key={agent.id}>
                  <Mascot name={agent.mascot} size={30} />
                  <span className="min-w-0 flex-1 truncate text-body-lg font-semibold">{agent.name}</span>
                  <select
                    aria-label={text.roleFor(agent.name)}
                    className="glass-field h-9 rounded-chip px-2.5 text-body font-semibold outline-none focus-visible:border-ink"
                    onChange={event => setPlaces(current => ({ ...current, [agent.id]: event.target.value as Place }))}
                    value={placeNow(agent.id)}
                  >
                    <option value="none">{text.role.none}</option>
                    <option value="member">{text.role.member}</option>
                    <option value="reader">{text.role.reader}</option>
                  </select>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="flex flex-col gap-1.5">
          <span className="text-small font-bold">{vault.workspace.title}</span>
          <p className="text-small text-ink-soft">{vault.workspace.hint}</p>
          {vaultNames === null ? (
            <p className="text-small text-ink-soft">{vault.loading}</p>
          ) : vaultNames === 'unreadable' ? (
            <p className="text-small text-ink-soft">{vault.workspace.unknown}</p>
          ) : vaultNames.length === 0 ? (
            <p className="rounded-field bg-ink/6 px-3.5 py-3 text-body text-ink-soft">{vault.workspace.none}</p>
          ) : (
            <ul className="flex max-h-[176px] flex-col overflow-y-auto">
              {vaultNames.map(one => (
                <li className="border-t border-ink/12 first:border-t-0" key={one.name}>
                  <label className="flex items-center gap-2.5 py-2">
                    <input
                      aria-label={vault.workspace.tick(drawn(one.name))}
                      checked={ticked.has(one.name)}
                      className="size-4 accent-ink"
                      onChange={event =>
                        setTicked(current => {
                          const next = new Set(current)

                          if (event.target.checked) {
                            next.add(one.name)
                          } else {
                            next.delete(one.name)
                          }

                          return next
                        })
                      }
                      type="checkbox"
                    />
                    <span className="min-w-0 flex-1 truncate text-body-lg font-semibold">{drawn(one.name)}</span>
                  </label>
                </li>
              ))}
            </ul>
          )}
        </div>

        {error && (
          <p className="text-small font-semibold text-stop-ink" role="alert">
            {error}
          </p>
        )}

        {limit && (
          <p className="flex items-baseline gap-3 text-small font-semibold text-ink" role="alert">
            {limit}
            <button className="shrink-0 font-bold underline decoration-1" onClick={() => openGetPro(limit)} type="button">
              {t.licence.getPro}
            </button>
          </p>
        )}

        {made ? (
          <>
            <p className="text-small font-semibold text-stop-ink" role="alert">
              {vault.workspace.notSaved(drawn(made.name), made.said ? drawn(made.said) : null)}
            </p>
            <div className="flex justify-end gap-2">
              <Button disabled={saving} onClick={onClose} size="md" variant="outline">
                {vault.workspace.close}
              </Button>
              <Button disabled={saving} onClick={tryNamesAgain} size="md">
                {vault.workspace.tryAgain}
              </Button>
            </div>
          </>
        ) : (
          <div className="flex justify-end gap-2">
            <Button onClick={onClose} size="md" variant="outline">
              {text.cancel}
            </Button>
            <Button disabled={!ready} size="md" type="submit">
              {workspace ? text.save : text.create}
            </Button>
          </div>
        )}
      </form>
    </Dialog>
  )
}
