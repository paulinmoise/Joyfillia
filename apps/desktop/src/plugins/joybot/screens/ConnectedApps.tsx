import { useEffect, useState } from 'react'

import { type AppCall, appsApi, type CatalogApp, type ConnectedApp, type Level, LEVELS, type SignIn } from '../apps/client'
import { useAgents } from '../hermes'
import { apps as text } from '../i18n/en/apps'
import { shown } from '../settings/vault'
import { cn } from '../ui/cn'
import { Tag } from '../ui/components/Badge'
import { Button } from '../ui/components/Button'
import { WIDE_COLUMN } from '../ui/components/columns'
import { Dialog } from '../ui/components/Dialog'

import { Card } from './AccountCard'
import { AddAppDialog } from './AddAppDialog'
import { AppDialog } from './AppDialog'

/** How many ready apps the card lists before "See all". */
const FIRST_READY = 3

/** An app's name as the page draws it: Mail by its kind and the Owner's name for it, any other by its name. */
export function appName(app: ConnectedApp): string {
  return app.kind === 'mail' ? text.yours.mail(shown(app.name)) : shown(app.name)
}

/** An Agent allowed who must sign in before the app can be used. Mail signs in through the Vault (brief 186). */
const signedOut = (app: ConnectedApp) => app.agents.filter(agent => app.signedIn[agent] === false)

/** Calls today (from the Owner's own midnight) of actions the saved list says read, that went through. */
export function readToday(app: ConnectedApp, calls: AppCall[], now: Date): number {
  const midnight = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime()
  const reading = new Set(app.actions.filter(one => one.reads).map(one => one.tool))

  return calls.filter(one => one.outcome === 'allowed' && reading.has(one.tool) && Date.parse(one.at) >= midnight).length
}

/** The soft line under an app's name. */
export function appLine(app: ConnectedApp, names: Record<string, string>, read: number): string {
  if (signedOut(app).length > 0) {
    return text.yours.signInAgain
  }

  const who = app.agents.length ? text.yours.mayUse(app.agents.map(id => shown(names[id] ?? id))) : text.yours.nobody
  const then = app.level !== 'read' && app.askChanges ? text.yours.asksFirst : text.yours.readToday(read)

  return `${who} · ${then}`
}

/** Connected apps (JF-18): the Owner's apps with their levels, the catalogue, "Add by address", and the card of the
 *  browser and this computer (drawn off; phases 13 and 16). The rules are `apps.py`'s; the page shows its answers. */
export function ConnectedApps() {
  const { agents } = useAgents()
  const [found, setFound] = useState<ConnectedApp[] | null>(null)
  const [calls, setCalls] = useState<Record<string, AppCall[]>>({})
  const [unreadable, setUnreadable] = useState(false)
  const [ready, setReady] = useState<CatalogApp[] | null>(null)
  const [readyUnreadable, setReadyUnreadable] = useState(false)
  const [allReady, setAllReady] = useState(false)
  const [opened, setOpened] = useState<ConnectedApp | null>(null)
  const [adding, setAdding] = useState<CatalogApp | 'address' | null>(null)
  const [signing, setSigning] = useState<ConnectedApp | null>(null)
  const [failed, setFailed] = useState<null | string>(null)
  const [readings, setReadings] = useState(0)
  const read = () => setReadings(count => count + 1)

  useEffect(() => {
    let alive = true

    appsApi
      .list()
      .then(listed => {
        if (!alive) {
          return
        }

        setFound(listed)
        setUnreadable(false)

        for (const app of listed) {
          appsApi
            .calls(app.entry)
            .then(done => alive && setCalls(kept => ({ ...kept, [app.entry]: done })))
            .catch(() => undefined)
        }
      })
      .catch(() => alive && setUnreadable(true))
    appsApi
      .catalog()
      .then(listed => alive && setReady(listed))
      .catch(() => alive && setReadyUnreadable(true))

    return () => {
      alive = false
    }
  }, [readings])

  const names = Object.fromEntries(agents.map(agent => [agent.id, agent.name]))
  const now = new Date()

  const setLevel = (app: ConnectedApp, level: Level) => {
    setFailed(null)
    appsApi
      .save(app, { level })
      .then(read)
      .catch((error: unknown) => setFailed((error as { refusal?: null | string }).refusal ?? text.failed))
  }

  const listedReady = ready === null ? [] : allReady ? ready : ready.slice(0, FIRST_READY)

  return (
    <div className="canvas-paper flex h-full min-h-0 flex-col gap-3.5 overflow-y-auto p-3 pl-1.5 text-ink">
      <div className="flex min-h-0 flex-1 flex-wrap items-start gap-3.5">
        <div className={cn('flex flex-col gap-3.5', WIDE_COLUMN)}>
          <Card hero note={text.yours.note} title={text.yours.title}>
            {found === null ? (
              <p className="text-body text-ink-soft" role="status">
                {unreadable ? text.unknown : text.loading}
              </p>
            ) : found.length === 0 ? (
              <p className="text-body text-ink-soft">{text.yours.none}</p>
            ) : (
              <ul className="flex flex-col">
                {found.map(app => {
                  const name = appName(app)
                  const out = signedOut(app).length > 0
                  const chip = out ? text.yours.chip.signedOut : app.level === 'read' ? text.yours.chip.read : text.yours.chip.working

                  return (
                    <li className="flex items-center gap-3.5 border-t border-line py-3.5 first:border-t-0 first:pt-0" data-joy-app={app.entry} key={app.entry}>
                      <span aria-hidden className="flex size-12 shrink-0 items-center justify-center rounded-field bg-ink text-title font-bold text-on-ink">
                        {name.slice(0, 1).toUpperCase()}
                      </span>
                      <button aria-label={text.yours.open(name)} className="flex min-w-0 flex-1 flex-col gap-0.5 text-left" onClick={() => setOpened(app)} type="button">
                        <span className="flex min-w-0 items-center gap-2">
                          <span className="truncate text-strong font-bold">{name}</span>
                          <Tag tone="quiet">{chip}</Tag>
                        </span>
                        <span className="text-body leading-5 text-ink-soft">{appLine(app, names, readToday(app, calls[app.entry] ?? [], now))}</span>
                      </button>
                      {out ? (
                        <Button onClick={() => setSigning(app)} variant="outline">
                          {text.yours.signIn}
                        </Button>
                      ) : (
                        <select
                          aria-label={text.levelLabel(name)}
                          className="rounded-chip bg-ink/6 px-3.5 py-2 text-body font-bold"
                          onChange={event => setLevel(app, event.target.value as Level)}
                          value={app.level}
                        >
                          {LEVELS.map(level => (
                            <option key={level} value={level}>
                              {text.levels[level]}
                            </option>
                          ))}
                        </select>
                      )}
                    </li>
                  )
                })}
              </ul>
            )}
            {failed && (
              <p className="text-body font-semibold" role="alert">
                {failed}
              </p>
            )}
            <div className="flex flex-col gap-1.5 rounded-group bg-white/70 px-4 py-3.5">
              <h3 className="text-body font-bold">{text.yours.readOnly.title}</h3>
              <p className="text-body leading-5 text-ink-soft">{text.yours.readOnly.note}</p>
            </div>
          </Card>
        </div>
        <div className="flex w-[392px] max-w-full shrink-0 flex-col gap-3.5">
          <Card
            action={
              <button className="text-small font-bold underline underline-offset-2" onClick={() => setAdding('address')} type="button">
                {text.add.byAddress}
              </button>
            }
            note={text.add.note}
            title={text.add.title}
          >
            {ready === null && !readyUnreadable ? (
              <p className="text-body text-ink-soft" role="status">
                {text.loading}
              </p>
            ) : ready === null || ready.length === 0 ? (
              <p className="text-body text-ink-soft">{text.add.none}</p>
            ) : (
              <ul className="flex flex-col">
                {listedReady.map(one => (
                  <li className="flex items-center justify-between gap-3 border-t border-line py-3 first:border-t-0 first:pt-0" key={`${one.name}:${one.address}`}>
                    <span className="min-w-0 truncate text-strong font-bold">{shown(one.name)}</span>
                    <Button aria-label={text.add.addLabel(shown(one.name))} onClick={() => setAdding(one)} variant="outline">
                      {text.add.add}
                    </Button>
                  </li>
                ))}
              </ul>
            )}
            {ready !== null && !allReady && ready.length > FIRST_READY && (
              <button className="self-start text-body font-bold underline underline-offset-2" onClick={() => setAllReady(true)} type="button">
                {text.add.seeAll(ready.length)}
              </button>
            )}
          </Card>
          <Card title={text.machine.title}>
            <div className="flex items-center justify-between gap-3 border-t border-line pt-3.5">
              <h3 className="text-strong font-bold">{text.machine.browser}</h3>
              {/* Its rules are phase 13's: drawn, not pressable yet. */}
              <Button disabled variant="outline">
                {text.machine.rules}
              </Button>
            </div>
            <div className="flex items-center justify-between gap-3 border-t border-line pt-3.5">
              <div className="flex flex-col gap-0.5">
                <h3 className="text-strong font-bold">{text.machine.computer}</h3>
                <p className="text-body text-ink-soft">{text.machine.off}</p>
              </div>
              {/* Phase 16's switch: drawn switched off, not pressable. */}
              <Button disabled variant="outline">
                {text.machine.turnOn}
              </Button>
            </div>
            <p className="text-body text-ink-soft">{text.machine.note}</p>
          </Card>
        </div>
      </div>
      {opened && (
        <AppDialog
          app={opened}
          names={names}
          onClose={() => setOpened(null)}
          onDone={() => {
            setOpened(null)
            read()
          }}
        />
      )}
      {adding && (
        <AddAppDialog
          agents={agents.map(agent => ({ id: agent.id, name: agent.name }))}
          onClose={() => setAdding(null)}
          onDone={() => {
            setAdding(null)
            read()
          }}
          ready={adding === 'address' ? null : adding}
        />
      )}
      {signing && (
        <SignInDialog
          app={signing}
          names={names}
          onClose={() => {
            setSigning(null)
            read()
          }}
        />
      )}
    </div>
  )
}

/** Signs in each Agent allowed who is signed out, one after the other: the host the engine's address leads to is
 *  shown first, and only an https address is opened, in the Owner's browser. */
export function SignInDialog({ app, names, onClose }: { app: ConnectedApp; names: Record<string, string>; onClose: () => void }) {
  const said = text.signingIn
  const [left, setLeft] = useState(() => signedOut(app))
  const [flow, setFlow] = useState<SignIn | null>(null)
  const [opened, setOpened] = useState(false)
  const [note, setNote] = useState<null | string>(null)
  const agent = left[0]

  useEffect(() => {
    if (!agent) {
      onClose()

      return
    }

    let alive = true

    setFlow(null)
    setOpened(false)
    appsApi
      .signIn(app.entry, agent)
      .then(started => (alive ? setFlow(started) : void appsApi.cancelSignIn(started.flowId)))
      .catch(() => alive && setNote(said.failed))

    return () => {
      alive = false
    }
    // One flow per Agent, started when that Agent comes up.
  }, [agent]) // eslint-disable-line react-hooks/exhaustive-deps

  const close = () => {
    if (flow) {
      void appsApi.cancelSignIn(flow.flowId)
    }

    onClose()
  }

  const open = () => {
    if (flow) {
      setOpened(true)
      void window.hermesDesktop.openExternal(flow.url)
    }
  }

  const check = async () => {
    if (!flow) {
      return
    }

    const state = await appsApi.signInState(flow.flowId).catch(() => 'failed' as const)

    if (state === 'done') {
      setNote(null)
      setLeft(rest => rest.slice(1))
    } else {
      setNote(state === 'failed' ? said.failed : said.notYet)
    }
  }

  return (
    <Dialog onClose={close} title={said.title(appName(app))}>
      <div className="flex flex-col gap-4">
        {agent && <p className="-mt-2 text-body text-ink-soft">{said.forAgent(shown(names[agent] ?? agent))}</p>}
        {/* The host first, on a line of its own, before anything opens. */}
        {flow && <p className="text-body-lg">{said.opens(shown(flow.host))}</p>}
        {opened && <p className="text-body text-ink-soft">{said.finish}</p>}
        {note && (
          <p className="text-body font-semibold" role="alert">
            {note}
          </p>
        )}
        <div className="flex justify-end gap-2">
          <Button autoFocus onClick={close} size="md" variant="outline">
            {said.notNow}
          </Button>
          {opened ? (
            <Button onClick={() => void check()} size="md">
              {said.done}
            </Button>
          ) : (
            <Button disabled={!flow} onClick={open} size="md">
              {said.open}
            </Button>
          )}
        </div>
      </div>
    </Dialog>
  )
}
