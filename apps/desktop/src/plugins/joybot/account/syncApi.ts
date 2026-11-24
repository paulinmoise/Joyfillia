// Sync, and the plugins shared with the Owner, through the add-on's doors under `/online/sync` (stage 7,
// phase 14b). The add-on (`sync.py`) owns every rule; the screens read what it answers failing closed: a
// card that is not plainly the add-on's shape is left out, never guessed at. A plugin's name, its hosts and
// a sender's email are someone else's words, cut to a length and drawn as text.
import { call } from '../brain/api'
import { hostShown, type Look, parseLook, plain } from '../plugins/sheetApi'

export interface OfferReach {
  network: string[]
  account: null | string
  files: ('pick' | 'save')[]
  checkout: null | string
}

/** A plugin from the Owner's other computer (`sync`) or shared with him (`shared`, `from` is the sender). */
export interface SyncOffer {
  offer: string
  kind: 'shared' | 'sync'
  from: null | string
  name: string
  version: string
  reach: OfferReach
}

export interface SyncState {
  on: boolean
  offers: SyncOffer[]
}

export interface SyncRefused {
  name: null | string
  sentence: string
}

export interface SyncRun {
  sent: string[]
  notSent: SyncRefused[]
  offers: SyncOffer[]
}

const TOKEN = /^[0-9a-f]{32}$/
const EMAIL = /^[!-?A-~]{1,64}@[A-Za-z0-9-]{1,63}(\.[A-Za-z0-9-]{1,63})+$/
const LONGEST = { name: 60, version: 20, email: 254, host: 120, sentence: 300 } as const

function isObject(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function texts(value: unknown): null | string[] {
  return Array.isArray(value) && value.every(item => typeof item === 'string') ? (value as string[]) : null
}

function host(value: unknown): null | string | undefined {
  if (value === null) {
    return null
  }

  return typeof value === 'string' && value ? hostShown(plain(value, LONGEST.host)).text : undefined
}

function checkoutHost(value: unknown): null | string | undefined {
  if (value === null) {
    return null
  }

  if (typeof value !== 'string') {
    return undefined
  }

  try {
    const url = new URL(value)

    return url.protocol === 'https:' && url.hostname ? hostShown(url.hostname).text : undefined
  } catch {
    return undefined
  }
}

/** One card, or null when any part of it cannot be plainly read. */
export function parseOffer(raw: unknown): null | SyncOffer {
  if (!isObject(raw) || !isObject(raw.plugin) || !isObject(raw.plugin.reach)) {
    return null
  }

  const { plugin } = raw
  const reach = plugin.reach as Record<string, unknown>
  const network = texts(reach.network)
  const files = texts(reach.files)
  const account = reach.account === null ? null : isObject(reach.account) ? host(reach.account.host) : undefined
  const checkout = checkoutHost(reach.checkout)

  const from =
    raw.kind === 'shared' && typeof raw.from === 'string' && raw.from.length <= LONGEST.email && EMAIL.test(raw.from)
      ? raw.from
      : null

  if (
    typeof raw.offer !== 'string' ||
    !TOKEN.test(raw.offer) ||
    (raw.kind !== 'sync' && raw.kind !== 'shared') ||
    (raw.kind === 'sync' && raw.from !== null) ||
    (raw.kind === 'shared' && from === null) ||
    typeof plugin.name !== 'string' ||
    !plugin.name ||
    typeof plugin.version !== 'string' ||
    !network ||
    !files ||
    files.some(kind => kind !== 'pick' && kind !== 'save') ||
    account === undefined ||
    checkout === undefined
  ) {
    return null
  }

  const hosts = network.map(item => host(item))

  if (hosts.some(item => typeof item !== 'string')) {
    return null
  }

  return {
    offer: raw.offer,
    kind: raw.kind,
    from,
    name: plain(plugin.name, LONGEST.name),
    version: plain(plugin.version, LONGEST.version),
    reach: { network: hosts as string[], account, files: files as OfferReach['files'], checkout }
  }
}

function offersOf(value: unknown): SyncOffer[] {
  return Array.isArray(value) ? value.map(parseOffer).filter((offer): offer is SyncOffer => offer !== null) : []
}

function refusedOf(value: unknown): SyncRefused[] {
  if (!Array.isArray(value)) {
    return []
  }

  return value.flatMap(item =>
    isObject(item) && typeof item.sentence === 'string' && item.sentence
      ? [
          {
            name: typeof item.name === 'string' && item.name ? plain(item.name, LONGEST.name) : null,
            sentence: plain(item.sentence, LONGEST.sentence)
          }
        ]
      : []
  )
}

export function parseState(raw: unknown): SyncState {
  return isObject(raw)
    ? { on: raw.on === true, offers: raw.on === true ? offersOf(raw.offers) : [] }
    : { on: false, offers: [] }
}

export function parseRun(raw: unknown): SyncRun {
  const sent = isObject(raw) && isObject(raw.sent) ? raw.sent : {}
  const offers = isObject(raw) && isObject(raw.offers) ? raw.offers : {}

  return {
    sent: (texts(sent.sent) ?? []).map(name => plain(name, LONGEST.name)),
    notSent: [...refusedOf(sent.refused), ...refusedOf(offers.refused)],
    offers: offersOf(offers.offers)
  }
}

export const syncApi = {
  async state(): Promise<SyncState> {
    return parseState(await call<unknown>('/online/sync'))
  },

  async switchTo(on: boolean): Promise<boolean> {
    const wire = await call<{ on?: unknown }>('/online/sync/switch', { method: 'POST', body: { on } })

    return wire.on === true
  },

  /** Sends what changed and reads what waits. */
  async run(): Promise<SyncRun> {
    return parseRun(await call<unknown>('/online/sync/run', { method: 'POST' }))
  },

  async notHere(offer: string): Promise<void> {
    await call('/online/sync/not-here', { method: 'POST', body: { offer } })
  },

  /** The install sheet's look for a card; null when it cannot be plainly read. The yes is `installLook`. */
  async look(offer: string): Promise<Look | null> {
    return parseLook(await call<unknown>('/online/sync/look', { method: 'POST', body: { offer } }))
  }
}
