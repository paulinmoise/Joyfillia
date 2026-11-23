import { readFileSync } from 'node:fs'

import { load } from 'js-yaml'

import joyfillia from '../../../../joybot-engine/release/identity.cjs'

import { channelPublicBase } from './channel-protocol'

/**
 * The feed base a bundled install downloads its update descriptor from:
 * config.yaml's `updates.desktop_feed_base_url`, else '' (the OS-registered
 * App Installer source / no feed). Config is the one override: a second env
 * source would let a stray variable silently redirect updates. A configured
 * value is held to the same rule as every other update origin
 * (channelPublicBase: HTTPS or loopback, no credentials/traversal) — the
 * descriptor is fetched and opened unverified, so a plain-http base would
 * hand a network attacker the update source. Throws on a bad value rather
 * than silently falling back, so the misconfiguration is named.
 */
export function resolveFeedBaseUrl(configured: string): string {
  const value: string = configured.trim()

  if (!value) {
    return ''
  }

  channelPublicBase(value)

  return value
}

export function readUpdatesFeedBaseFromConfig(configPath: string): string {
  try {
    // YAML permits scalar and sequence roots; validate the nested string at this I/O boundary.
    const config: unknown = load(readFileSync(configPath, 'utf8'))

    if (!config || typeof config !== 'object' || !('updates' in config)) {
      return ''
    }

    const updates: unknown = config.updates

    if (!updates || typeof updates !== 'object' || !('desktop_feed_base_url' in updates)) {
      return ''
    }

    const value: unknown = updates.desktop_feed_base_url

    return typeof value === 'string' ? value.trim() : ''
  } catch {
    // An absent/unreadable override leaves the registered feed eligible.
    return ''
  }
}

// JOYBOT: stage 7, 7a. Where an update may come from. A build stamped release
// ignores `updates.desktop_feed_base_url` and reads only the feed address of
// its install stamp, on Windows and the Mac: whoever can write the data folder
// must not be able to point a release at another feed. The setting is honoured
// only by a build stamped non-release (the trial on this computer). The values
// are written into the stamp at build from joybot-engine/release/identity.cjs.

/** The release values an artifact was stamped with (the stamp's `joyfillia` field). */
export interface JoyfilliaRelease {
  release: boolean
  /** A release's own feed: a canonical https base. Empty on non-release builds. */
  feedBaseUrl: string
  /** The package Name and Publisher this build was made with. */
  packageName: string
  publisher: string
  /** The online service the add-on's client talks to; '' when this build is offline. */
  serviceUrl: string
  /** The public keys by purpose, in signing.py's shape; null when this build is offline. */
  publicKeys: JoyfilliaPublicKeys | null
}

export interface JoyfilliaPublicKey {
  id: string
  key: string
}

export interface JoyfilliaPublicKeys {
  pro: JoyfilliaPublicKey[]
  notice: JoyfilliaPublicKey[]
  store: JoyfilliaPublicKey[]
}

const PURPOSES = ['pro', 'notice', 'store'] as const

/** A release's own address (feed or service): a canonical https base, or undefined. */
function canonicalHttpsBase(value: string): string | undefined {
  let url: URL

  try {
    url = new URL(value)
  } catch {
    return undefined
  }

  const canonical: string = url.origin + url.pathname.replace(/\/+$/, '')

  return url.protocol === 'https:' && !url.username && !url.password && !url.search && !url.hash && canonical === value.replace(/\/+$/, '')
    ? canonical
    : undefined
}

/**
 * The stamp's service address: '' (offline), or a canonical https base on a
 * release, or https or this computer's own address on a trial build. Anything
 * else is undefined: the block is not well-formed.
 */
function stampedServiceUrl(value: unknown, release: boolean): string | undefined {
  if (value === undefined || value === '') {
    return ''
  }

  if (typeof value !== 'string') {
    return undefined
  }

  if (release) {
    return canonicalHttpsBase(value)
  }

  try {
    return channelPublicBase(value)
  } catch {
    return undefined
  }
}

/**
 * The stamp's public keys: null (offline), or every purpose a list of
 * { id, key } strings. Anything else is undefined: the block is not
 * well-formed. signing.py checks the keys themselves and trusts nothing it
 * cannot fully read.
 */
function stampedPublicKeys(value: unknown): JoyfilliaPublicKeys | null | undefined {
  if (value === undefined || value === null) {
    return null
  }

  if (typeof value !== 'object' || Array.isArray(value)) {
    return undefined
  }

  const given: Record<string, unknown> = value as Record<string, unknown>

  if (Object.keys(given).some(purpose => !(PURPOSES as readonly string[]).includes(purpose))) {
    return undefined
  }

  const keys: JoyfilliaPublicKeys = { pro: [], notice: [], store: [] }

  for (const purpose of PURPOSES) {
    const entries: unknown = given[purpose] ?? []

    if (!Array.isArray(entries)) {
      return undefined
    }

    for (const entry of entries as unknown[]) {
      if (!entry || typeof entry !== 'object' || !('id' in entry) || !('key' in entry) || typeof entry.id !== 'string' || typeof entry.key !== 'string') {
        return undefined
      }

      keys[purpose].push({ id: entry.id, key: entry.key })
    }
  }

  return keys
}

/**
 * The release values of this artifact. Unstamped (a run from source, a test)
 * is non-release with the test identity. A stamp without well-formed values
 * counts as a release with no feed, so updates are refused rather than read
 * from a setting (it fails closed).
 */
export function joyfilliaReleaseFromStamp(stamp: unknown): JoyfilliaRelease {
  if (stamp === null || stamp === undefined) {
    return {
      release: false,
      feedBaseUrl: '',
      packageName: joyfillia.identity.testName,
      publisher: joyfillia.identity.testPublisher,
      serviceUrl: '',
      publicKeys: null
    }
  }

  const values: unknown = typeof stamp === 'object' && 'joyfillia' in stamp ? stamp.joyfillia : undefined

  if (
    values &&
    typeof values === 'object' &&
    'release' in values &&
    typeof values.release === 'boolean' &&
    'feedBaseUrl' in values &&
    typeof values.feedBaseUrl === 'string' &&
    'packageName' in values &&
    typeof values.packageName === 'string' &&
    'publisher' in values &&
    typeof values.publisher === 'string'
  ) {
    const serviceUrl: string | undefined = stampedServiceUrl('serviceUrl' in values ? values.serviceUrl : undefined, values.release)
    const publicKeys: JoyfilliaPublicKeys | null | undefined = stampedPublicKeys('publicKeys' in values ? values.publicKeys : undefined)

    if (serviceUrl !== undefined && publicKeys !== undefined) {
      return {
        release: values.release,
        feedBaseUrl: values.feedBaseUrl,
        packageName: values.packageName,
        publisher: values.publisher,
        serviceUrl,
        publicKeys
      }
    }
  }

  return {
    release: true,
    feedBaseUrl: '',
    packageName: joyfillia.identity.releaseName,
    publisher: joyfillia.identity.publisher,
    serviceUrl: '',
    publicKeys: null
  }
}

/**
 * The feed base an update is read from. A release: its stamp's feed only,
 * never config.yaml; a missing or non-https one throws, so no update is
 * fetched. A non-release build: config.yaml's setting, held to the
 * update-origin rule (HTTPS, or HTTP on this computer's own address).
 */
export function resolveJoyfilliaFeedBaseUrl(release: JoyfilliaRelease, configPath: string): string {
  if (!release.release) {
    return resolveFeedBaseUrl(readUpdatesFeedBaseFromConfig(configPath))
  }

  if (!release.feedBaseUrl) {
    throw new Error('This Joyfillia release has no feed address in its stamp, so it does not update by itself.')
  }

  const canonical: string | undefined = canonicalHttpsBase(release.feedBaseUrl)

  if (canonical === undefined) {
    throw new Error('This Joyfillia release has a feed address that is not a canonical https base.')
  }

  return channelPublicBase(canonical)
}
