import { useEffect, useId, useState } from 'react'

import { sync as words } from '../i18n/en/sync'
import { Toggle } from '../ui/components/Controls'
import { Glass } from '../ui/components/Glass'

import { saidWhy } from './api'
import { syncApi, type SyncRun } from './syncApi'

const text = words.card

/**
 * Your account, card 5 (D1): one switch and one line. On, the add-on sends the Owner's own plugins (after the
 * key check) and reads what waits for him here; nothing installs from it without his yes on the Approvals
 * screen. Off, nothing is sent or fetched.
 */
export function SyncCard({ signedIn }: { signedIn: boolean }) {
  const id = useId()
  const [on, setOn] = useState<boolean | null>(null)
  const [busy, setBusy] = useState(false)
  const [result, setResult] = useState<null | SyncRun>(null)
  const [said, setSaid] = useState<null | string>(null)

  useEffect(() => {
    let live = true

    syncApi
      .state()
      .then(state => live && setOn(state.on))
      .catch(() => live && setOn(false))

    return () => {
      live = false
    }
  }, [])

  const change = async (next: boolean) => {
    setBusy(true)
    setSaid(null)
    setResult(null)

    try {
      const now = await syncApi.switchTo(next)

      setOn(now)

      if (now) {
        setSaid(text.working)
        setResult(await syncApi.run())
        setSaid(null)
      }
    } catch (failure) {
      setSaid(saidWhy(failure, text.failed))
    } finally {
      setBusy(false)
    }
  }

  return (
    <Glass
      aria-labelledby={id}
      className="flex shrink-0 flex-col gap-3 px-[28px] pt-5 pb-[22px]"
      level="panel"
      role="region"
    >
      <div className="flex flex-wrap items-center gap-x-6 gap-y-3">
        <div className="flex min-w-0 flex-1 flex-col gap-1">
          <h2 className="font-display text-title-lg font-semibold tracking-title" id={id}>
            {text.title}
          </h2>
          <p className="text-body-lg text-ink-soft">{text.line}</p>
        </div>
        <Toggle
          checked={on === true}
          disabled={busy || on === null || (!signedIn && on !== true)}
          label={text.switch}
          onChange={next => void change(next)}
          size="lg"
        />
      </div>
      {!signedIn && on !== true && <p className="text-small text-ink-soft">{text.signInFirst}</p>}
      {said && (
        <p className="text-small font-semibold" role="status">
          {said}
        </p>
      )}
      {result && (
        <div className="flex flex-col gap-1 text-small" role="status">
          {result.sent.length > 0 && <p>{text.sent(result.sent.length)}</p>}
          {result.offers.length > 0 && <p>{text.waiting(result.offers.length)}</p>}
          {result.arrivedRefused > 0 && <p>{text.arrivedRefused(result.arrivedRefused)}</p>}
          {result.notSent.length > 0 && (
            <>
              <p className="font-semibold">{text.notSent}</p>
              <ul className="flex flex-col gap-0.5">
                {result.notSent.map((item, index) => (
                  <li key={index}>
                    {item.name && <span className="font-mono">{item.name}</span>}
                    {item.name && ' · '}
                    {item.sentence}
                  </li>
                ))}
              </ul>
            </>
          )}
        </div>
      )}
    </Glass>
  )
}
