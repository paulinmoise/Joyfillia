import { type ReactNode, useEffect, useId, useState } from 'react'

import { call } from '../brain/api'
import { t } from '../i18n'
import { Button } from '../ui/components/Button'
import { Glass } from '../ui/components/Glass'

const credit = t.accounts.credits

/** One card of the AI accounts page: its heading, a line under it, and something to do beside the heading. */
export function Card({
  action,
  children,
  className,
  hero,
  note,
  title
}: {
  action?: ReactNode
  children: ReactNode
  className?: string
  hero?: boolean
  note?: string
  title: string
}) {
  const id = useId()

  return (
    <Glass
      aria-labelledby={id}
      className={`flex shrink-0 flex-col gap-4 px-[22px] pt-5 pb-[20px] ${className ?? ''}`}
      level={hero ? 'hero' : 'panel'}
      role="region"
    >
      <div className="flex flex-col gap-1">
        <div className="flex items-baseline justify-between gap-3">
          <h2 className={`font-display font-semibold tracking-title ${hero ? 'text-page' : 'text-title-lg'}`} id={id}>
            {title}
          </h2>
          {action}
        </div>
        {note && <p className={`text-ink-soft ${hero ? 'text-body-lg leading-[22px]' : 'text-body leading-5'}`}>{note}</p>}
      </div>
      {children}
    </Glass>
  )
}

// ── Joyfillia credits (stage 7, phase 12, brief 123) ─────────────────────────
// Read from the add-on's door `/online/credits`; the screens never call the online service and never see
// a token. "Not available yet" until the service lists models on credits. The price of a call on credits
// is the add-on's (`books.py`); this only shows what the add-on says.

/** The engine's names for the credits provider: its key under `providers:`, or the name it lists it by. */
const CREDITS_PROVIDERS = new Set(['joyfillia-credits', 'custom:joyfillia-credits', 'custom:joyfillia credits'])

export const isCreditsProvider = (slug: string): boolean => CREDITS_PROVIDERS.has(slug.trim().toLowerCase())

export interface CreditPrice {
  model: string
  perTurn: number
  quick: boolean
}

export interface Balance {
  balance: null | number
  monthly: null | number
  /** When the monthly credits renew, in seconds since 1970. */
  monthlyEndsAt: null | number
  packs: null | number
}

export interface Credits {
  available: boolean
  /** "Not available yet", or why the balance could not be read; else null. */
  sentence: null | string
  signedIn: boolean
  prices: CreditPrice[]
  balance: Balance | null
  buyUrl: null | string
  testService: boolean
}

export const NO_CREDITS: Credits = {
  available: false,
  sentence: null,
  signedIn: false,
  prices: [],
  balance: null,
  buyUrl: null,
  testService: false
}

const MODEL = /^[A-Za-z0-9][A-Za-z0-9._:/@+-]{0,99}$/
const isCount = (value: unknown): value is number => typeof value === 'number' && Number.isInteger(value) && value >= 0
const countOrNull = (value: unknown): null | number => (isCount(value) ? value : null)

/** The add-on's answer; anything not of its shape is "not available", never a guess. */
export function toCredits(wire: unknown): Credits {
  if (typeof wire !== 'object' || wire === null) {
    return NO_CREDITS
  }

  const w = wire as Record<string, unknown>
  const prices: CreditPrice[] = []

  if (w.available !== true || !Array.isArray(w.prices)) {
    return { ...NO_CREDITS, testService: w.test_service === true }
  }

  for (const item of w.prices as unknown[]) {
    const one = (typeof item === 'object' && item !== null ? item : {}) as Record<string, unknown>

    if (typeof one.model !== 'string' || !MODEL.test(one.model) || !isCount(one.credits_per_usual_turn) || typeof one.quick !== 'boolean') {
      return { ...NO_CREDITS, testService: w.test_service === true }
    }

    prices.push({ model: one.model, perTurn: one.credits_per_usual_turn, quick: one.quick })
  }

  const kept = typeof w.balance === 'object' && w.balance !== null ? (w.balance as Record<string, unknown>) : null
  const buyUrl = typeof w.buy_url === 'string' && /^https?:\/\/[^\s]+$/.test(w.buy_url) ? w.buy_url : null

  return {
    available: prices.length > 0,
    sentence: typeof w.balance_sentence === 'string' && w.balance_sentence ? w.balance_sentence : null,
    signedIn: w.signed_in === true,
    prices,
    balance: kept && {
      balance: countOrNull(kept.balance),
      monthly: countOrNull(kept.monthly),
      monthlyEndsAt: countOrNull(kept.monthly_ends_at),
      packs: countOrNull(kept.packs)
    },
    buyUrl,
    testService: w.test_service === true
  }
}

export const creditsApi = {
  async read(): Promise<Credits> {
    return toCredits(await call<unknown>('/online/credits'))
  }
}

/** The picker's line for a model on credits: "about 3 credits a turn"; null for any other model. */
export function creditsLine(choice: { model: string; provider: string }, prices: readonly CreditPrice[]): null | string {
  if (!isCreditsProvider(choice.provider)) {
    return null
  }

  const found = prices.find(price => price.model === choice.model)

  return found ? credit.perTurn(found.perTurn) : null
}

function openPage(url: null | string) {
  if (url) {
    void window.hermesDesktop.openExternal(url)
  }
}

const RENEWS = new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'long' })

/** "Joyfillia credits" on the AI accounts page: the balance and "Buy credits", or "Not available yet". */
export function CreditsCard() {
  const [credits, setCredits] = useState<Credits | null>(null)

  useEffect(() => {
    let alive = true

    creditsApi
      .read()
      .catch(() => NO_CREDITS)
      .then(found => alive && setCredits(found))

    return () => {
      alive = false
    }
  }, [])

  const quick = credits?.prices.find(price => price.quick)
  const balance = credits?.balance

  return (
    <Card note={credit.note} title={credit.title}>
      {credits === null ? (
        <p className="text-body text-ink-soft" role="status">
          {credit.loading}
        </p>
      ) : !credits.available ? (
        <p className="text-body font-semibold">{credit.notYet}</p>
      ) : (
        <div className="flex flex-col gap-1.5">
          {credits.testService && <p className="text-small text-ink-soft">{credit.testService}</p>}
          {credits.signedIn && balance ? (
            <>
              {balance.balance !== null && <p className="text-strong font-bold">{credit.balance(balance.balance)}</p>}
              {balance.monthly !== null && balance.monthlyEndsAt !== null && (
                <p className="text-body text-ink-soft">{credit.monthly(balance.monthly, RENEWS.format(new Date(balance.monthlyEndsAt * 1000)))}</p>
              )}
              {balance.packs !== null && balance.packs > 0 && <p className="text-body text-ink-soft">{credit.packs(balance.packs)}</p>}
            </>
          ) : (
            <p className="text-body text-ink-soft">{credits.sentence ?? credit.signIn}</p>
          )}
          {quick && <p className="text-body text-ink-soft">{credit.usual(quick.perTurn)}</p>}
          <div>
            <Button disabled={!credits.buyUrl} onClick={() => openPage(credits.buyUrl)}>
              {credit.buy}
            </Button>
          </div>
        </div>
      )}
    </Card>
  )
}
