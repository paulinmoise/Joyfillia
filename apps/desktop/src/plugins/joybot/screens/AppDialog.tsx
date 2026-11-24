import { useEffect, useState } from 'react'

import { type AppCall, appsApi, type ConnectedApp, type Level, LEVELS, type OfferedTool } from '../apps/client'
import { AgentFace } from '../face'
import { apps as text } from '../i18n/en/apps'
import { shown } from '../settings/vault'
import { SectionLabel, Tag } from '../ui/components/Badge'
import { Button } from '../ui/components/Button'
import { Segmented, Toggle } from '../ui/components/Controls'
import { Dialog } from '../ui/components/Dialog'

import { appName } from './ConnectedApps'

const said = text.dialog

/** How many calls "What was done" shows before "See all". */
const FIRST_CALLS = 3

/** One row of the actions list as the dialog holds it until Save. */
export interface Row {
  tool: string
  shown: string
  readOnly: boolean
  reads: boolean
  spends: boolean
  on: boolean
  asks: boolean
}

/** An action's own name as a person reads it: `search_mail` as "Search mail". The add-on drew its hidden signs. */
export function actionName(drawn: string): string {
  const spaced = drawn.replace(/[_-]+/g, ' ').trim()

  return spaced ? spaced[0].toUpperCase() + spaced.slice(1) : drawn
}

/** The saved list, with what the app offers now. Each action the app offers comes with its marks and whether it is
 *  on now, as `apps.py` answers through the door (an action new or re-marked since the last save is off), so the
 *  Owner saves what the app is today. A saved action the app no longer offers stays as it was saved. */
export function rowsOf(app: ConnectedApp, offered: OfferedTool[] | null): Row[] {
  const rows: Row[] = app.actions.map(one => ({ ...one }))

  for (const tool of offered ?? []) {
    const at = rows.findIndex(row => row.tool === tool.tool)
    const now = { tool: tool.tool, shown: tool.shown, readOnly: tool.readOnly, reads: tool.reads, spends: tool.spends, on: tool.on }

    if (at >= 0) {
      rows[at] = { ...rows[at], ...now }
    } else {
      rows.push({ ...now, asks: true })
    }
  }

  return rows
}

function when(at: string): string {
  const time = new Date(at)

  return Number.isNaN(time.getTime()) ? '' : time.toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' })
}

function addedOn(at: string): string {
  const time = new Date(at)

  return Number.isNaN(time.getTime()) ? '' : time.toLocaleDateString('en-GB', { day: 'numeric', month: 'long' })
}

/** One app's settings (JF-19): its level, "Ask before it changes anything", who may use it, its actions with
 *  "asks", what was done, and "Remove this app". Nothing is kept until Save; the add-on keeps the rules. */
export function AppDialog({
  app,
  names,
  onClose,
  onDone
}: {
  app: ConnectedApp
  names: Record<string, string>
  onClose: () => void
  onDone: () => void
}) {
  const [level, setLevel] = useState<Level>(app.level)
  const [askChanges, setAskChanges] = useState(app.askChanges)
  const [agents, setAgents] = useState(app.agents)
  const [rows, setRows] = useState<Row[]>(() => rowsOf(app, null))
  const [offerNote, setOfferNote] = useState<null | string>(null)
  const [calls, setCalls] = useState<AppCall[] | null>(null)
  const [allCalls, setAllCalls] = useState(false)
  const [picking, setPicking] = useState(false)
  const [asking, setAsking] = useState(false)
  const [busy, setBusy] = useState(false)
  const [failed, setFailed] = useState<null | string>(null)

  useEffect(() => {
    let alive = true
    // What the app offers now is read with an Agent that is signed in, or with the first one allowed.
    const reader = app.agents.find(agent => app.signedIn[agent] !== false) ?? app.agents[0]

    if (reader && app.kind !== 'mail') {
      appsApi
        .offered(app.entry, reader)
        .then(found => alive && setRows(rowsOf(app, found)))
        .catch((error: unknown) => alive && setOfferNote((error as { refusal?: null | string }).refusal ?? null))
    }

    appsApi
      .calls(app.entry)
      .then(found => alive && setCalls(found))
      .catch(() => alive && setCalls([]))

    return () => {
      alive = false
    }
  }, [app])

  const name = appName(app)
  const agentName = (id: string) => shown(names[id] ?? id)
  const others = Object.keys(names).filter(id => !agents.includes(id))
  const setRow = (tool: string, change: Partial<Row>) => setRows(all => all.map(row => (row.tool === tool ? { ...row, ...change } : row)))

  const save = () => {
    setBusy(true)
    setFailed(null)
    appsApi
      .save(app, { level, askChanges, agents, actions: rows.map(row => ({ tool: row.tool, readOnly: row.readOnly, on: row.on, asks: row.asks })) })
      .then(onDone)
      .catch((error: unknown) => {
        setBusy(false)
        setFailed((error as { refusal?: null | string }).refusal ?? text.failed)
      })
  }

  const remove = () => {
    setAsking(false)
    setBusy(true)
    setFailed(null)
    appsApi
      .remove(app)
      .then(onDone)
      .catch((error: unknown) => {
        setBusy(false)
        setFailed((error as { refusal?: null | string }).refusal ?? text.failed)
      })
  }

  const listedCalls = calls === null ? [] : allCalls ? calls : calls.slice(0, FIRST_CALLS)

  return (
    <Dialog className="w-[760px] max-w-full" onClose={onClose} title={name}>
      <div className="flex flex-col gap-5">
        {app.addedAt && <p className="-mt-3 text-body-lg text-ink-soft">{said.added(addedOn(app.addedAt))}</p>}
        <div className="flex flex-col gap-2.5">
          <Segmented
            className="self-start"
            items={LEVELS.map(id => ({ id, label: text.levels[id] }))}
            label={text.levelLabel(name)}
            onChange={setLevel}
            value={level}
          />
          <p className="text-body text-ink-soft">{said.levelNote[level]}</p>
        </div>
        <div className="flex items-center justify-between gap-4 rounded-group bg-white/70 px-5 py-4">
          <div className="flex flex-col gap-0.5">
            <h3 className="text-strong font-bold">{said.ask.title}</h3>
            <p className="text-body text-ink-soft">{said.ask.note}</p>
          </div>
          <Toggle checked={askChanges} label={said.ask.title} onChange={setAskChanges} size="lg" />
        </div>
        <div className="flex flex-wrap items-center gap-5">
          <SectionLabel>{said.who}</SectionLabel>
          {agents.map(id => (
            <button
              aria-label={said.removeAgent(agentName(id))}
              className="flex items-center gap-2 text-strong font-bold"
              key={id}
              onClick={() => setAgents(all => all.filter(one => one !== id))}
              type="button"
            >
              <AgentFace id={id} size={36} />
              {agentName(id)}
            </button>
          ))}
          {others.length > 0 && (
            <button className="text-strong font-bold" onClick={() => setPicking(open => !open)} type="button">
              + {said.addAgent}
            </button>
          )}
        </div>
        {picking && (
          <ul className="-mt-3 flex flex-wrap gap-2">
            {others.map(id => (
              <li key={id}>
                <Button
                  onClick={() => {
                    setAgents(all => [...all, id])
                    setPicking(false)
                  }}
                  variant="outline"
                >
                  {agentName(id)}
                </Button>
              </li>
            ))}
          </ul>
        )}
        <div className="flex flex-col gap-2.5">
          <SectionLabel>{said.actions}</SectionLabel>
          {rows.length === 0 ? (
            <p className="text-body text-ink-soft">{offerNote ?? said.noActions}</p>
          ) : (
            <ul className="flex flex-col rounded-group bg-white/70 px-5 py-1">
              {rows.map(row => {
                const label = actionName(row.shown)
                // "asks" is shown on a change while the switch is on; a spend always asks and cannot lose it.
                const asksShown = !row.reads && askChanges

                return (
                  <li className="flex items-center gap-3 border-t border-line py-2.5 first:border-t-0" data-joy-action={row.tool} key={row.tool}>
                    <span className="min-w-0 flex-1 truncate text-strong">
                      {label}
                      {asksShown && (
                        <>
                          {' · '}
                          <button
                            aria-label={said.asksLabel(label)}
                            aria-pressed={row.asks || row.spends}
                            className="text-small font-bold text-ink-soft disabled:cursor-default"
                            disabled={row.spends}
                            onClick={() => setRow(row.tool, { asks: !row.asks })}
                            type="button"
                          >
                            {row.asks || row.spends ? said.asks : said.doesNotAsk}
                          </button>
                        </>
                      )}
                    </span>
                    <Tag tone="quiet">{row.reads ? said.reads : said.changes}</Tag>
                    <Toggle checked={row.on} label={said.switchLabel(label)} onChange={on => setRow(row.tool, { on })} />
                  </li>
                )
              })}
            </ul>
          )}
          {rows.length > 0 && offerNote && <p className="text-body text-ink-soft">{offerNote}</p>}
        </div>
        <div className="flex flex-col gap-2">
          <SectionLabel>{said.done}</SectionLabel>
          {calls !== null && calls.length === 0 && <p className="text-body text-ink-soft">{said.nothingDone}</p>}
          <ul className="flex flex-col gap-1.5 text-body">
            {listedCalls.map((one, at) => (
              <li key={`${one.at}:${at}`}>
                {said.call(agentName(one.agent), actionName(one.shown), when(one.at))}
                {said.outcome[one.outcome] ? ` · ${said.outcome[one.outcome]}` : one.outcome === 'allowed' ? '' : ` · ${said.outcome.refused}`}
              </li>
            ))}
          </ul>
          {calls !== null && !allCalls && calls.length > FIRST_CALLS && (
            <button className="self-start text-body font-bold underline underline-offset-2" onClick={() => setAllCalls(true)} type="button">
              {said.seeAll}
            </button>
          )}
        </div>
        {failed && (
          <p className="text-body font-semibold" role="alert">
            {failed}
          </p>
        )}
        <div className="flex items-center justify-between gap-3">
          <button className="text-body font-bold text-stop-ink underline underline-offset-2" disabled={busy} onClick={() => setAsking(true)} type="button">
            {said.remove}
          </button>
          <div className="flex gap-2.5">
            <Button onClick={onClose} size="lg" variant="outline">
              {said.cancel}
            </Button>
            <Button disabled={busy} onClick={save} size="lg">
              {busy ? said.saving : said.save}
            </Button>
          </div>
        </div>
      </div>
      {asking && (
        <Dialog onClose={() => setAsking(false)} title={said.removeAsk.title(name)}>
          <div className="flex flex-col gap-4">
            <p className="-mt-2 text-body-lg text-ink-soft">{said.removeAsk.note}</p>
            <div className="flex justify-end gap-2">
              <Button autoFocus onClick={() => setAsking(false)} size="md" variant="outline">
                {said.removeAsk.keep}
              </Button>
              <Button onClick={remove} size="md">
                {said.removeAsk.yes}
              </Button>
            </div>
          </div>
        </Dialog>
      )}
    </Dialog>
  )
}
