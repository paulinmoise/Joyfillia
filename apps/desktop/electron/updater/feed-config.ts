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
      publisher: joyfillia.identity.testPublisher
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
    return {
      release: values.release,
      feedBaseUrl: values.feedBaseUrl,
      packageName: values.packageName,
      publisher: values.publisher
    }
  }

  return {
    release: true,
    feedBaseUrl: '',
    packageName: joyfillia.identity.releaseName,
    publisher: joyfillia.identity.publisher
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

  let url: URL

  try {
    url = new URL(release.feedBaseUrl)
  } catch {
    throw new Error('This Joyfillia release has a feed address that is not an address.')
  }

  const canonical: string = url.origin + url.pathname.replace(/\/+$/, '')

  if (
    url.protocol !== 'https:' ||
    url.username ||
    url.password ||
    url.search ||
    url.hash ||
    canonical !== release.feedBaseUrl.replace(/\/+$/, '')
  ) {
    throw new Error('This Joyfillia release has a feed address that is not a canonical https base.')
  }

  return channelPublicBase(canonical)
}
