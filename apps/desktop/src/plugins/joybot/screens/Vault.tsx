import { useEffect, useState } from 'react'

import { useAgents } from '../hermes'
import { vault } from '../i18n/en/vault'
import { type KeysFromBefore, type KeysOutcome, shown, vaultApi, type VaultEntry } from '../settings/vault'
import { useAllWorkspaces } from '../shell/workspaces'
import { cn } from '../ui/cn'
import { Button } from '../ui/components/Button'
import { WIDE_COLUMN } from '../ui/components/columns'
import { Dialog } from '../ui/components/Dialog'
import { IconLock } from '../ui/components/icons'

import { Card } from './AccountCard'
import { VaultAddDialog } from './VaultAddDialog'

const text = vault

/** The soft line under a name: what it is, who uses it without asking, where it may be used. Never a value. */
export function entryLine(entry: VaultEntry, agentNames: Record<string, string>, workspaceNames: Record<number, string>): string {
  const said = text.list
  const parts: string[] = []

  if (entry.kind === 'login') {
    parts.push(said.login(shown(entry.host ?? '')))
    parts.push(entry.yesAgents.length ? said.mayUse(entry.yesAgents.map(id => shown(agentNames[id] ?? id))) : said.asksFirst)
  } else if (entry.kind === 'password') {
    parts.push(said.password)
  } else {
    parts.push(entry.host ? said.keyFor(shown(entry.host)) : said.key)
  }

  const places = entry.workspaceIds
    .map(id => workspaceNames[id])
    .filter((name): name is string => Boolean(name))
    .map(shown)

  parts.push(places.length ? said.usedIn(places) : said.notChosen)

  return parts.join(' · ')
}

type Opened = { entry: VaultEntry; kind: 'change' } | { kind: 'add' } | null

/** The Vault (JF-20): the names kept, "Add to the Vault", and the keys still in the older file.
 *  Names, kinds and hosts only: the page never has a value to show. */
export function Vault() {
  const { agents } = useAgents()
  const workspaces = useAllWorkspaces()
  const [entries, setEntries] = useState<null | VaultEntry[]>(null)
  const [unreadable, setUnreadable] = useState(false)
  const [before, setBefore] = useState<KeysFromBefore | null>(null)
  const [opened, setOpened] = useState<Opened>(null)
  // Each press that changes the Vault reads it again.
  const [readings, setReadings] = useState(0)
  const read = () => setReadings(count => count + 1)

  useEffect(() => {
    let alive = true

    vaultApi
      .list()
      .then(found => {
        if (alive) {
          setEntries(found)
          setUnreadable(false)
        }
      })
      .catch(() => alive && setUnreadable(true))
    vaultApi
      .keysFromBefore()
      .catch((): KeysFromBefore => ({ state: 'unknown' }))
      .then(found => alive && setBefore(found))

    return () => {
      alive = false
    }
  }, [readings])

  const agentNames = Object.fromEntries(agents.map(agent => [agent.id, agent.name]))
  const workspaceNames = Object.fromEntries(workspaces.map(workspace => [workspace.id, workspace.name]))

  return (
    <div className="canvas-paper flex h-full min-h-0 flex-col gap-3.5 overflow-y-auto p-3 pl-1.5 text-ink">
      <div className="flex min-h-0 flex-1 flex-wrap items-start gap-3.5">
        <div className={cn('flex flex-col gap-3.5', WIDE_COLUMN)}>
          <Card hero note={text.list.note} title={text.list.title}>
            {entries === null ? (
              <p className="text-body text-ink-soft" role="status">
                {unreadable ? text.unknown : text.loading}
              </p>
            ) : entries.length === 0 ? (
              <p className="text-body text-ink-soft">{text.list.none}</p>
            ) : (
              <ul className="flex flex-col">
                {entries.map(entry => (
                  <li className="flex items-center gap-3.5 border-t border-line py-3.5 first:border-t-0 first:pt-0" key={entry.name}>
                    <span aria-hidden className="flex size-12 shrink-0 items-center justify-center rounded-field bg-ink text-on-ink">
                      <IconLock />
                    </span>
                    <div className="flex min-w-0 flex-1 flex-col gap-0.5">
                      <h3 className="truncate text-strong font-bold">{shown(entry.name)}</h3>
                      <p className="text-body leading-5 text-ink-soft">{entryLine(entry, agentNames, workspaceNames)}</p>
                    </div>
                    <Button aria-label={text.list.changeLabel(shown(entry.name))} onClick={() => setOpened({ kind: 'change', entry })} variant="outline">
                      {text.list.change}
                    </Button>
                  </li>
                ))}
              </ul>
            )}
            {entries !== null && unreadable && (
              <p className="text-body font-semibold" role="status">
                {text.unknown}
              </p>
            )}
            <div className="flex flex-col gap-1.5 rounded-group bg-white/70 px-4 py-3.5">
              <h3 className="text-body font-bold">{text.list.how.title}</h3>
              <p className="text-body leading-5 text-ink-soft">{text.list.how.note}</p>
            </div>
          </Card>
        </div>
        <div className="flex w-[392px] max-w-full shrink-0 flex-col gap-3.5">
          <Card
            action={
              <button className="text-small font-bold underline underline-offset-2" onClick={() => setOpened({ kind: 'add' })} type="button">
                {text.add.open}
              </button>
            }
            note={text.add.note}
            title={text.add.title}
          >
            {null}
          </Card>
          <KeysFromBeforeCard before={before} onChanged={read} />
        </div>
      </div>
      {opened && (
        <VaultAddDialog
          agentNames={agentNames}
          entry={opened.kind === 'change' ? opened.entry : undefined}
          onClose={() => setOpened(null)}
          onSaved={() => {
            setOpened(null)
            read()
          }}
        />
      )}
    </div>
  )
}

/** "Keys from before" (phase 7, brief 158's doors): how many keys are still in the engine's older file, "Move them
 *  into the Vault", and after the move "Put them back", asked once. A key that did not move is named, with the
 *  add-on's words. When it cannot tell, or nothing is in either place, it says so and offers nothing. */
function KeysFromBeforeCard({ before, onChanged }: { before: KeysFromBefore | null; onChanged: () => void }) {
  const said = text.before
  const [busy, setBusy] = useState(false)
  const [failed, setFailed] = useState(false)
  const [asking, setAsking] = useState(false)
  const [outcome, setOutcome] = useState<KeysOutcome | null>(null)

  const run = (work: () => Promise<KeysOutcome>) => {
    if (busy) {
      return
    }

    setBusy(true)
    setFailed(false)
    setOutcome(null)
    work()
      .then(done => {
        setOutcome(done)
        onChanged()
      })
      .catch(() => setFailed(true))
      .finally(() => setBusy(false))
  }

  const notMoved = outcome?.steps.filter(step => !step.moved) ?? []

  const note =
    before?.state === 'left' ? said.left(before.count) : before?.state === 'moved' ? said.moved : before?.state === 'none' ? said.none : undefined

  return (
    <Card note={note} title={said.title}>
      {before === null ? (
        <p className="text-body text-ink-soft" role="status">
          {text.loading}
        </p>
      ) : before.state === 'unknown' ? (
        <p className="text-body text-ink-soft">{said.unknown}</p>
      ) : before.state === 'left' ? (
        <div>
          <Button disabled={busy} onClick={() => run(vaultApi.moveKeys)} size="md">
            {busy ? said.working : said.move}
          </Button>
        </div>
      ) : before.state === 'moved' ? (
        <button
          className="self-start text-body font-bold text-ink-soft underline underline-offset-2"
          disabled={busy}
          onClick={() => setAsking(true)}
          type="button"
        >
          {busy ? said.working : said.putBack}
        </button>
      ) : null}
      {notMoved.length > 0 && (
        <ul className="flex flex-col gap-1 text-body font-semibold" role="alert">
          {notMoved.map(step => (
            <li key={`${step.agent}:${step.key}`}>{said.notMoved(shown(step.key), shown(step.agent), step.why ? shown(step.why) : '')}</li>
          ))}
        </ul>
      )}
      {outcome && !outcome.refreshed && <p className="text-body text-ink-soft">{said.restart}</p>}
      {failed && (
        <p className="text-body font-semibold" role="alert">
          {text.failed}
        </p>
      )}
      {asking && (
        <Dialog onClose={() => setAsking(false)} title={said.ask.title}>
          <div className="flex flex-col gap-4">
            <p className="-mt-2 text-body-lg text-ink-soft">{said.ask.note}</p>
            <div className="flex justify-end gap-2">
              <Button onClick={() => setAsking(false)} size="md" variant="outline">
                {said.ask.keep}
              </Button>
              <Button
                onClick={() => {
                  setAsking(false)
                  run(vaultApi.putKeysBack)
                }}
                size="md"
              >
                {said.ask.yes}
              </Button>
            </div>
          </div>
        </Dialog>
      )}
    </Card>
  )
}
