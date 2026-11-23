// Get Pro, drawn on JF-27: Free beside Pro, the three prices, "Buy on the website" and "I have a Pro
// code". The add-on decides everything (`licence.py`, doors under `/licence/pro`): whether this computer
// has Pro, the title when a limit was met, the sentences, and the one address where Pro is bought. This
// file shows its answers and sends what the Owner typed; it never holds a Pro token.
import { type FormEvent, useEffect, useState } from 'react'

import { call } from '../brain/api'
import { t } from '../i18n'
import { Button } from '../ui/components/Button'
import { Dialog } from '../ui/components/Dialog'
import { Mascot } from '../ui/mascots/Mascot'

const text = t.licence.dialog

/** What the add-on says about Pro on this computer. */
export interface ProScreen {
  pro: boolean
  plan: null | string
  /** The end of what was paid, in seconds; null for the lifetime price. */
  until: null | number
  /** When the token ends, in seconds: how long Pro holds without a connection. */
  offlineUntil: null | number
  /** Why this computer is not Pro, when there is something to explain (a move, a removal, 30 days offline). */
  sentence: null | string
  /** The service's own page where Pro is bought; null when the online service is off. */
  buyUrl: null | string
  title: null | string
  testService: boolean
}

export interface Computer {
  name: string
  lastSeen: number
}

/** The add-on's answer to a code: Pro, or why not (with the two computers when Pro is on two already). */
export type Unlocked = { ok: true; pro: ProScreen } | { ok: false; code: string; sentence: string; computers: Computer[] }

const PLANS = new Set(['monthly', 'yearly', 'lifetime'])
const isText = (value: unknown): value is null | string => value === null || typeof value === 'string'
const isWhole = (value: unknown): value is number => typeof value === 'number' && Number.isInteger(value) && value >= 0

/** The add-on's answer, or null when it is not one: then the dialog says it could not ask. */
export function toProScreen(wire: unknown): null | ProScreen {
  if (typeof wire !== 'object' || wire === null) {
    return null
  }

  const w = wire as Record<string, unknown>

  if (
    typeof w.pro !== 'boolean' ||
    !(w.plan === null || (typeof w.plan === 'string' && PLANS.has(w.plan))) ||
    !(w.until === null || isWhole(w.until)) ||
    !(w.offline_until === null || isWhole(w.offline_until)) ||
    !isText(w.sentence) ||
    !isText(w.buy_url) ||
    !isText(w.title) ||
    typeof w.test_service !== 'boolean'
  ) {
    return null
  }

  return {
    pro: w.pro,
    plan: w.plan as null | string,
    until: w.until as null | number,
    offlineUntil: w.offline_until as null | number,
    sentence: w.sentence || null,
    buyUrl: w.buy_url && /^https?:\/\/[^\s]+$/.test(w.buy_url) ? w.buy_url : null,
    title: w.title || null,
    testService: w.test_service
  }
}

function toUnlocked(wire: unknown): null | Unlocked {
  if (typeof wire !== 'object' || wire === null) {
    return null
  }

  const w = wire as Record<string, unknown>

  if (w.ok === true) {
    const pro = toProScreen(w.pro)

    return pro ? { ok: true, pro } : null
  }

  if (w.ok !== false || typeof w.code !== 'string' || typeof w.sentence !== 'string' || !w.sentence) {
    return null
  }

  const computers = Array.isArray(w.computers)
    ? w.computers.flatMap(one => {
        const { name, last_seen: lastSeen } = (one ?? {}) as Record<string, unknown>

        return typeof name === 'string' && name && isWhole(lastSeen) ? [{ name, lastSeen }] : []
      })
    : []

  return { ok: false, code: w.code, sentence: w.sentence, computers }
}

const DAY = new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'long', year: 'numeric' })

/** "23 November 2027", from seconds. */
export const dateOf = (seconds: number) => DAY.format(new Date(seconds * 1000))

const UNLOCK_MS = 30_000

/** Asks the add-on about Pro on this computer; null when it cannot be asked. */
export async function askPro(why?: string): Promise<null | ProScreen> {
  try {
    return toProScreen(await call<unknown>(`/licence/pro${why ? `?${new URLSearchParams({ why })}` : ''}`))
  } catch {
    return null
  }
}

/** Sends a Pro code (and `move` once the Owner said yes to moving Pro here); null when the add-on
 *  could not be asked. */
export async function unlockPro(code: string, move = false): Promise<null | Unlocked> {
  try {
    return toUnlocked(
      await call<unknown>('/licence/pro/activate', { method: 'POST', body: move ? { code, move } : { code }, timeoutMs: UNLOCK_MS })
    )
  } catch {
    return null
  }
}

/** Takes Pro off this computer; null when the add-on could not be asked. */
export async function removePro(): Promise<null | Unlocked> {
  try {
    return toUnlocked(await call<unknown>('/licence/pro/remove', { method: 'POST', timeoutMs: UNLOCK_MS }))
  } catch {
    return null
  }
}

export function GetPro({ why, onClose }: { why?: string; onClose: () => void }) {
  const [screen, setScreen] = useState<null | ProScreen>(null)
  const [failed, setFailed] = useState(false)
  const [entering, setEntering] = useState(false)
  const [code, setCode] = useState('')
  const [busy, setBusy] = useState(false)
  const [problem, setProblem] = useState<null | string>(null)
  const [computers, setComputers] = useState<Computer[] | null>(null)

  useEffect(() => {
    let live = true

    void askPro(why).then(answer => {
      if (live) {
        setScreen(answer)
        setFailed(answer === null)
      }
    })

    return () => {
      live = false
    }
  }, [why])

  const answered = (answer: null | Unlocked) => {
    if (!answer) {
      setProblem(text.failed)
    } else if (answer.ok) {
      setScreen({ ...answer.pro, title: null })
      setEntering(false)
      setComputers(null)
      setProblem(null)
      setCode('')
    } else {
      setProblem(answer.sentence)
      setComputers(answer.code === 'two_computers' && answer.computers.length ? answer.computers : null)
    }
  }

  const unlock = (move: boolean) => {
    setBusy(true)
    void unlockPro(code.trim(), move)
      .then(answered)
      .finally(() => setBusy(false))
  }

  const submit = (event: FormEvent) => {
    event.preventDefault()

    if (code.trim() && !busy) {
      unlock(false)
    }
  }

  const remove = () => {
    setBusy(true)
    void removePro()
      .then(answered)
      .finally(() => setBusy(false))
  }

  const buy = () => {
    if (screen?.buyUrl) {
      void window.hermesDesktop.openExternal(screen.buyUrl)
    }
  }

  const title = screen?.pro ? text.title : (screen?.title ?? text.title)

  return (
    <Dialog
      className="w-[804px] gap-5 p-10"
      lead={<Mascot className="shrink-0" detail="full" name="stella" size={56} />}
      onClose={onClose}
      title={title}
    >
      {screen?.testService && <p className="-mt-2 text-small text-ink-soft">{text.testService}</p>}

      {failed && <p className="text-body text-ink-soft">{text.failed}</p>}

      {screen?.pro ? (
        <div className="flex flex-col gap-5">
          <p className="text-body-lg">{text.onPro(screen.plan ?? '', screen.until === null ? null : dateOf(screen.until))}</p>
          {screen.offlineUntil !== null && <p className="-mt-3 text-body text-ink-soft">{text.offline(dateOf(screen.offlineUntil))}</p>}
          {screen.sentence && <p className="text-body text-ink-soft">{screen.sentence}</p>}
          {problem && <p className="text-body text-ink-soft" role="alert">{problem}</p>}
          <div className="flex justify-end gap-2">
            <Button disabled={busy} onClick={remove} size="lg" variant="outline">
              {busy ? text.removing : text.remove}
            </Button>
            <Button onClick={onClose} size="lg">
              {text.done}
            </Button>
          </div>
        </div>
      ) : (
        screen && (
          <div className="flex flex-col gap-5">
            {screen.sentence && <p className="text-body-lg text-ink-soft">{screen.sentence}</p>}

            <div className="rounded-group border border-white/70 bg-white/40 px-6 py-3">
              <table className="w-full text-left text-body">
                <thead>
                  <tr className="text-small font-bold tracking-wide text-ink-soft uppercase">
                    <th className="py-2 font-bold" scope="col">
                      <span className="sr-only">{text.title}</span>
                    </th>
                    <th className="w-[200px] py-2 font-bold" scope="col">
                      {text.free}
                    </th>
                    <th className="w-[150px] py-2 font-bold" scope="col">
                      {text.pro}
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {text.rows.map(row => (
                    <tr className="border-t border-ink/10" key={row.label}>
                      <th className="py-2.5 font-normal" scope="row">
                        {row.label}
                      </th>
                      <td className="py-2.5">{row.free}</td>
                      <td className="py-2.5 font-bold">{row.pro}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <ul className="grid grid-cols-3 gap-3">
              {text.prices.map(tile => (
                <li className="rounded-group border border-white/70 bg-white/40 px-4 py-4" key={tile.price}>
                  <p className="font-display text-title font-semibold">{tile.price}</p>
                  <p className="text-small text-ink-soft">{tile.what}</p>
                </li>
              ))}
            </ul>

            {entering ? (
              <form className="flex flex-col gap-2" onSubmit={submit}>
                <label className="sr-only" htmlFor="joy-pro-code">
                  {text.codeLabel}
                </label>
                <div className="flex gap-2">
                  <input
                    autoCapitalize="characters"
                    autoComplete="off"
                    autoFocus
                    className="glass-field h-[46px] min-w-0 flex-1 rounded-group px-4 font-mono text-body-lg outline-none placeholder:text-placeholder focus-visible:border-ink"
                    id="joy-pro-code"
                    maxLength={64}
                    onChange={event => setCode(event.target.value)}
                    placeholder={text.codePlaceholder}
                    spellCheck={false}
                    value={code}
                  />
                  <Button disabled={busy || !code.trim()} size="lg" type="submit">
                    {busy ? text.unlocking : text.unlock}
                  </Button>
                </div>
              </form>
            ) : null}

            {problem && (
              <div className="flex flex-col gap-2" role="alert">
                <p className="text-body text-ink-soft">{problem}</p>
                {computers && (
                  <>
                    <ul className="text-body">
                      {computers.map(one => (
                        <li key={`${one.name}-${one.lastSeen}`}>{text.lastSeen(one.name, dateOf(one.lastSeen))}</li>
                      ))}
                    </ul>
                    <p className="text-small text-ink-soft">{text.movesFrom}</p>
                    <div className="flex gap-2">
                      <Button disabled={busy} onClick={() => unlock(true)} size="md">
                        {text.moveHere}
                      </Button>
                      <Button disabled={busy} onClick={() => (setComputers(null), setProblem(null))} size="md" variant="outline">
                        {text.cancel}
                      </Button>
                    </div>
                  </>
                )}
              </div>
            )}

            <div className="flex items-center gap-3">
              <p className="flex-1 text-body text-ink-soft">{screen.buyUrl ? text.refunded : text.buyOff}</p>
              {!entering && (
                <Button onClick={() => setEntering(true)} size="lg" variant="outline">
                  {text.haveCode}
                </Button>
              )}
              <Button disabled={!screen.buyUrl} onClick={buy} size="lg">
                {text.buy}
              </Button>
            </div>

            <p className="border-t border-ink/10 pt-4 text-body">{text.foot}</p>
          </div>
        )
      )}
    </Dialog>
  )
}
