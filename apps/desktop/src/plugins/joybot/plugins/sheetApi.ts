// What the install sheet (JF-22) reads from the shelf and how it reads it. Folded into `plugins/api.ts`
// later (brief 121 makes that file): `lookAtPlugin` and `installLook` become two of its calls, and
// `parseLook`, `plain` and `hostShown` stay here, because the sheet owns the rule that a word from a
// manifest is shown as text and cut, and that what cannot be read is refused.
import { call } from '../brain/api'

export type Choice = 'allowed' | 'asks_first' | 'not_allowed'
export type FileKind = 'pick' | 'save'

/** One kind of reach each: hosts, account hosts, file kinds and checkout hosts. */
export interface ReachList {
  network: string[]
  account: string[]
  files: FileKind[]
  checkout: string[]
}

export interface SheetAction {
  name: string
  says: string
  choice: Choice
  changed: boolean
}

/** What `/plugins/look` told of a staged copy. Every text is already plain and cut. */
export interface Look {
  /** The shelf's token of the copy that was looked at. Install sends this and the fingerprint, and nothing else. */
  staged: string
  fingerprint: string
  name: string
  version: string
  /** Where it came from, never what the plugin says of itself. */
  maker: string
  cameFrom: 'first_set' | 'link' | 'shared' | 'store' | 'sync' | 'workspace'
  commit: string
  /** The version the Owner has, when this is an update. */
  updateOf: string | null
  reach: ReachList
  added: ReachList
  removed: ReachList
  actions: SheetAction[]
}

const TOKEN = /^[0-9a-f]{32}$/
const CHOICES: readonly Choice[] = ['allowed', 'asks_first', 'not_allowed']
const FILE_KINDS: readonly FileKind[] = ['pick', 'save']
const CAME_FROM: readonly Look['cameFrom'][] = ['first_set', 'link', 'store', 'workspace', 'sync', 'shared']
const KINDS = ['network', 'account', 'files', 'checkout'] as const
const LONGEST = { name: 60, maker: 120, says: 200, host: 120, version: 40, commit: 12 } as const

// Control characters, and the ones that turn text round or hide it: direction marks and overrides,
// zero-width characters, line and paragraph separators, the soft hyphen and the byte-order mark.
const UNSAFE_RANGES: readonly (readonly [number, number])[] = [
  [0x0000, 0x001f],
  [0x007f, 0x009f],
  [0x00ad, 0x00ad],
  [0x200b, 0x200f],
  [0x2028, 0x202e],
  [0x2060, 0x206f],
  [0xfeff, 0xfeff]
]

const unsafe = (character: string) => {
  const code = character.codePointAt(0) ?? 0

  return UNSAFE_RANGES.some(([low, high]) => code >= low && code <= high)
}

const stripped = (value: string) => Array.from(value).filter(character => !unsafe(character)).join('')

/** A word from a manifest, as plain text of at most `longest` characters (counting the "…"). */
/** The one limit on a sharer's email, as the add-on reads it (`plugin_shelf.SENDER_MOST`): shown whole or not at all. */
export const SENDER_MOST = 80
const SENDER = /^[!-?A-~]{1,64}@[A-Za-z0-9-]{1,63}(\.[A-Za-z0-9-]{1,63})+$/

/** A sharer's email, whole: one plain address of at most SENDER_MOST characters, else null. Never cut (review 157). */
export function wholeSender(value: unknown): null | string {
  return typeof value === 'string' && value.length <= SENDER_MOST && SENDER.test(value) ? value : null
}

export function plain(value: string, longest: number): string {
  const clean = stripped(value)
  const characters = Array.from(clean)

  return characters.length <= longest ? clean : `${characters.slice(0, longest - 1).join('')}…`
}

/**
 * A host as the sheet shows it. A host with letters outside a to z is shown with its punycode form
 * beside it, and one already in punycode is shown as written; both are marked odd. What cannot be
 * made into an address is shown cleaned of anything that hides, and marked odd.
 */
export function hostShown(host: string): { text: string; odd: boolean } {
  const text = plain(host, LONGEST.host)
  let ascii: string | null = null

  try {
    ascii = new URL(`https://${host}`).hostname
  } catch {
    ascii = null
  }

  if (ascii === null || stripped(host) !== host) {
    return { text, odd: true }
  }

  if (ascii !== host.toLowerCase()) {
    return { text: `${text} (${plain(ascii, LONGEST.host)})`, odd: true }
  }

  return { text, odd: ascii.split('.').some(label => label.startsWith('xn--')) }
}

const isObject = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value)

const texts = (value: unknown): string[] | null =>
  Array.isArray(value) && value.every(item => typeof item === 'string') ? (value as string[]) : null

const hostOfAddress = (address: string): string | null => {
  try {
    const url = new URL(address)

    return url.protocol === 'https:' && url.hostname ? url.hostname : null
  } catch {
    return null
  }
}

/** The reach of one kind of difference (`new` or `removed`): account items are `{host, key}`; the key is never read. */
function reachList(value: unknown): ReachList | null {
  if (!isObject(value) || Object.keys(value).some(key => !(KINDS as readonly string[]).includes(key))) {
    return null
  }

  const network = texts(value.network)
  const files = texts(value.files)
  const checkoutAddresses = texts(value.checkout)
  const checkout = checkoutAddresses?.map(hostOfAddress)
  const account = Array.isArray(value.account) ? value.account : null

  if (!network || !files || !checkout || checkout.includes(null) || !account) {
    return null
  }

  const hosts = account.map(item => (isObject(item) && typeof item.host === 'string' ? item.host : null))

  if (hosts.includes(null) || files.some(kind => !(FILE_KINDS as readonly string[]).includes(kind))) {
    return null
  }

  return { network, account: hosts as string[], files: files as FileKind[], checkout: checkout as string[] }
}

/** The look at a staged copy, or null when anything in it cannot be fully read: the sheet then offers no Install. */
export function parseLook(raw: unknown): Look | null {
  if (!isObject(raw) || !isObject(raw.plugin)) {
    return null
  }

  const { plugin } = raw
  const reach = plugin.reach
  const added = reachList(raw.new)
  const removed = reachList(raw.removed)
  const changed = texts(raw.changed_actions)

  if (
    typeof raw.staged !== 'string' ||
    !TOKEN.test(raw.staged) ||
    typeof raw.fingerprint !== 'string' ||
    !raw.fingerprint ||
    typeof raw.maker !== 'string' ||
    !raw.maker ||
    !(CAME_FROM as readonly unknown[]).includes(raw.came_from) ||
    // A sharer's email is shown whole or the sheet is unreadable: a cut address hides its real end.
    (raw.came_from === 'shared' && wholeSender(raw.maker) === null) ||
    typeof plugin.name !== 'string' ||
    typeof plugin.version !== 'string' ||
    !isObject(reach) ||
    !added ||
    !removed ||
    !changed ||
    !Array.isArray(plugin.actions) ||
    !isObject(raw.choices)
  ) {
    return null
  }

  const network = texts(reach.network)
  const files = texts(reach.files)
  const account = reach.account === null ? null : isObject(reach.account) && typeof reach.account.host === 'string' ? reach.account.host : undefined
  const checkoutHost = typeof reach.checkout === 'string' ? hostOfAddress(reach.checkout) : null
  // No checkout is null; a checkout that cannot be read as an https address is undefined, and refused.
  const checkout = reach.checkout === null ? null : checkoutHost ?? undefined

  if (
    !network ||
    !files ||
    account === undefined ||
    checkout === undefined ||
    files.some(kind => !(FILE_KINDS as readonly string[]).includes(kind)) ||
    (raw.commit !== undefined && typeof raw.commit !== 'string') ||
    (raw.update_of !== null && raw.update_of !== undefined && typeof raw.update_of !== 'string')
  ) {
    return null
  }

  const actions: SheetAction[] = []

  for (const item of plugin.actions) {
    if (!isObject(item) || typeof item.name !== 'string' || typeof item.says !== 'string') {
      return null
    }

    // A choice the shelf did not name is the strictest one, never Allowed.
    const choice = raw.choices[item.name] ?? 'not_allowed'

    if (!(CHOICES as readonly unknown[]).includes(choice)) {
      return null
    }

    actions.push({ name: item.name, says: plain(item.says, LONGEST.says), choice: choice as Choice, changed: changed.includes(item.name) })
  }

  return {
    staged: raw.staged,
    fingerprint: raw.fingerprint,
    name: plain(plugin.name, LONGEST.name),
    version: plain(plugin.version, LONGEST.version),
    maker: plain(raw.maker, LONGEST.maker),
    cameFrom: raw.came_from as Look['cameFrom'],
    commit: plain(typeof raw.commit === 'string' ? raw.commit : '', LONGEST.commit + 1).slice(0, LONGEST.commit),
    updateOf: typeof raw.update_of === 'string' ? plain(raw.update_of, LONGEST.version) : null,
    reach: { network, account: account === null ? [] : [account], files: files as FileKind[], checkout: checkout === null ? [] : [checkout] },
    added,
    removed,
    actions
  }
}

/** Stage the plugin in a Workspace's folder and read what the sheet shows. Null: it could not be read. */
export async function lookAtPlugin(workspaceId: number, path: string): Promise<Look | null> {
  return parseLook(await call<unknown>('/plugins/look', { method: 'POST', body: { workspace_id: workspaceId, path } }))
}

/** The Owner's yes: install the copy that was shown, held to the fingerprint he was shown. */
export async function installLook(shown: { staged: string; seen: string }): Promise<void> {
  await call('/plugins/install', { method: 'POST', body: { staged: shown.staged, seen: shown.seen } })
}
