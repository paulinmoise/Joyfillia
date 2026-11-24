// Light mode on screen (stage 7, phase 6b): the switch in Settings and the one-time card on Home.
// The add-on owns light mode (`attach.py`, `GET /light` and `PUT /light`): whether it is on, the limit
// of Tasks, the count of Agents at work. This file reads its answers and passes the Owner's switch on.
// An answer it cannot read is shown as "cannot be read", never as on or off.
import { useEffect, useId, useState } from 'react'

import { call } from '../brain/api'
import { t } from '../i18n'
import { Button } from '../ui/components/Button'
import { Glass } from '../ui/components/Glass'

const text = t.settings.light

/** Kept on this computer once the Owner has closed the card on Home. */
export const CARD_SEEN = 'joybot.lightCardSeen'

/** Below this the add-on counts a computer as "8 GB" (`attach.LIGHT_BELOW_GB`). */
const EIGHT_GB_BELOW = 9

export interface LightMode {
  on: boolean
  /** The Owner's own choice, or null when the computer's memory decides. */
  chosen: boolean | null
  /** The computer's memory in GB; 0 when it could not be read. */
  memoryGb: number
}

export function toLight(wire: unknown): LightMode | null {
  if (typeof wire !== 'object' || wire === null) {
    return null
  }

  const { on, chosen, memory_gb: memoryGb } = wire as Record<string, unknown>

  if (
    typeof on !== 'boolean' ||
    !(chosen === null || typeof chosen === 'boolean') ||
    typeof memoryGb !== 'number' ||
    !Number.isFinite(memoryGb) ||
    memoryGb < 0
  ) {
    return null
  }

  return { on, chosen, memoryGb }
}

/** Light mode as the add-on says, or null when it cannot be had. Never throws. */
export async function askLight(): Promise<LightMode | null> {
  try {
    return toLight(await call<unknown>('/light'))
  } catch {
    return null
  }
}

/** Switch light mode on or off, or give it back to the memory (null). The add-on's answer, or null when it did not switch. */
export async function switchLight(on: boolean | null): Promise<LightMode | null> {
  try {
    return toLight(await call<unknown>('/light', { method: 'PUT', body: { on } }))
  } catch {
    return null
  }
}

/** The switch, in Settings. */
export function Light() {
  const titleId = useId()
  const [light, setLight] = useState<'reading' | LightMode | null>('reading')
  const [busy, setBusy] = useState(false)
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    let live = true

    void askLight().then(next => live && setLight(next))

    return () => {
      live = false
    }
  }, [])

  async function choose(on: boolean | null) {
    setBusy(true)
    setFailed(false)
    const next = await switchLight(on)

    if (next) {
      setLight(next)
    } else {
      setFailed(true)
    }

    setBusy(false)
  }

  return (
    <Glass aria-labelledby={titleId} className="flex shrink-0 flex-col gap-3 px-[22px] pt-5 pb-[18px]" level="panel" role="region">
      <h2 className="font-display text-title-lg font-semibold tracking-title" id={titleId}>
        {text.title}
      </h2>
      <p className="text-body text-ink-soft">{text.note}</p>
      {light === 'reading' ? (
        <p className="text-body text-ink-soft" role="status">
          {text.reading}
        </p>
      ) : light === null ? (
        <p className="text-body text-ink-soft" role="status">
          {text.unknown}
        </p>
      ) : (
        <>
          <label className="flex items-center gap-2.5 text-body-lg font-semibold">
            <input
              checked={light.on}
              className="size-4 accent-ink"
              disabled={busy}
              onChange={event => void choose(event.target.checked)}
              type="checkbox"
            />
            {text.switch}
          </label>
          {light.chosen === null ? (
            <p className="text-small text-ink-soft">{light.on ? text.byMemoryOn : text.byMemoryOff}</p>
          ) : (
            <Button className="self-start" disabled={busy} onClick={() => void choose(null)} variant="outline">
              {text.giveBack}
            </Button>
          )}
        </>
      )}
      {failed && (
        <p className="text-small font-semibold text-stop-ink" role="alert">
          {text.failed}
        </p>
      )}
    </Glass>
  )
}

function seen(): boolean {
  try {
    return window.localStorage.getItem(CARD_SEEN) === '1'
  } catch {
    // Storage that cannot be read: the card is not shown rather than shown every time.
    return true
  }
}

/** The one-time card on Home: on an 8 GB computer where the memory, not the Owner, turned light mode on. */
export function LightCard() {
  const [shown, setShown] = useState(false)

  useEffect(() => {
    if (seen()) {
      return
    }

    let live = true

    void askLight().then(light => {
      if (live && light && light.on && light.chosen === null && light.memoryGb > 0 && light.memoryGb < EIGHT_GB_BELOW) {
        setShown(true)
      }
    })

    return () => {
      live = false
    }
  }, [])

  if (!shown) {
    return null
  }

  const close = () => {
    setShown(false)

    try {
      window.localStorage.setItem(CARD_SEEN, '1')
    } catch {
      // Not kept for the next start; closed for now.
    }
  }

  return (
    <Glass className="flex w-[800px] max-w-full shrink-0 items-center gap-3 px-5 py-3" level="panel" role="status">
      <p className="min-w-0 flex-1 text-body-lg font-semibold">{text.card}</p>
      <Button onClick={close} variant="outline">
        {text.cardClose}
      </Button>
    </Glass>
  )
}
