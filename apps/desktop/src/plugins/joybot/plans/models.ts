// The models an Agent on a key can think with, as the model picker lists them.

/** One model the Company can use right now, at the provider that offers it. */
export interface ModelChoice {
  /** The engine's name for the provider. */
  provider: string
  providerName: string
  model: string
}

/** A provider with the models it offers, as the engine lists them. */
export interface OfferedProvider {
  slug: string
  name: string
  authenticated?: boolean
  models?: string[]
}

/** Dollars for a million tokens in and out. */
export interface ListPrice {
  in: number
  out: number
}

/** How a pinned model is kept: its provider and its name. */
export const pinKey = (choice: Pick<ModelChoice, 'model' | 'provider'>): string => `${choice.provider}:${choice.model}`

/** Every model of every provider the Company is signed in to with a key. */
export function offered(providers: readonly OfferedProvider[]): ModelChoice[] {
  return providers
    .filter(provider => provider.authenticated !== false)
    .flatMap(provider => (provider.models ?? []).map(model => ({ provider: provider.slug, providerName: provider.name, model })))
}

/** The models whose name or provider holds every word that was typed: the pinned ones first, each
 *  group in the order the engine gave. */
export function shownModels(choices: readonly ModelChoice[], typed: string, pinned: readonly string[]): ModelChoice[] {
  const words = typed.toLowerCase().split(/\s+/).filter(Boolean)
  const found = choices.filter(choice => words.every(word => `${choice.model} ${choice.providerName}`.toLowerCase().includes(word)))

  return [...found.filter(choice => pinned.includes(pinKey(choice))), ...found.filter(choice => !pinned.includes(pinKey(choice)))]
}

const MONEY = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 2 })

/** "$0.25 in · $1.50 out", for a million tokens. Null when no price is known: never "$0.00". */
export function priceLine(price: ListPrice | null | undefined): null | string {
  return price ? `${MONEY.format(price.in)} in · ${MONEY.format(price.out)} out` : null
}

const PINS = 'joybot.pinnedModels'

export function readPins(): string[] {
  try {
    const kept: unknown = JSON.parse(window.localStorage.getItem(PINS) ?? '[]')

    return Array.isArray(kept) ? kept.filter((one): one is string => typeof one === 'string') : []
  } catch {
    return []
  }
}

export function writePins(pins: readonly string[]): void {
  try {
    window.localStorage.setItem(PINS, JSON.stringify(pins))
  } catch {
    // A pin that is not kept is only a pin to set again.
  }
}
