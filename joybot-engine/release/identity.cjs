// identity.cjs: Joyfillia's release identity, the one place its values live.
//
// Read by the app's build config (the package's Name, Publisher, feed, link
// scheme and titles), by the scripts that stage and stamp a build, and,
// bundled, by the running app (the link scheme). See README.md beside it.
//
// A build is a release only when JOYFILLIA_RELEASE=1 at build time. A
// release takes Joyfillia's Name, its Publisher and its feed address from
// this file; any other build takes the test Name and the test Publisher and
// has no feed of its own, so a test install never shares Joyfillia's
// identity. The Publisher is a placeholder until the Owner's signing
// identity gives the real one, and a release build with it fails.
// @ts-check
'use strict'

const PLACEHOLDER_PUBLISHER = 'CN=Joyfillia placeholder, awaiting the signing identity'

const identity = Object.freeze({
  displayName: 'Joyfillia',
  publisherDisplayName: 'Joyfillia',
  installerTitle: 'Joyfillia Installer',
  maintainer: 'Joyfillia',
  synopsis: 'Joyfillia, a desktop app for working with AI agents.',
  // The link scheme the running app registers (`joyfillia://…`); a run from
  // source registers the dev scheme, so it never takes an installed handler.
  scheme: 'joyfillia',
  devScheme: 'joyfillia-dev',
  // The package's identity. Fixed once from the signing identity before the
  // first release: a Publisher changed after it leaves every install without
  // updates.
  releaseName: 'Joyfillia.Joyfillia',
  publisher: PLACEHOLDER_PUBLISHER,
  testName: 'Joyfillia.JoyfilliaTest',
  testPublisher: 'CN=Joyfillia Test',
  // The public feed a release reads its updates from: a canonical https
  // base. Empty until the Owner's download host exists; a release without
  // it fails.
  feedBaseUrl: '',
  // The online service a release's add-on talks to (a canonical https base),
  // and the public halves of its signing keys by purpose, in signing.py's
  // shape: { pro: [{ id, key }], notice: [...], store: [...] }, each key the
  // base64url of a 32-byte public key. Both come from the same place as the
  // feed and are optional: a release without them is offline. Only the public
  // halves ever sit here.
  serviceUrl: '',
  /** @type {Readonly<Record<string, readonly { id: string, key: string }[]>> | null} */
  publicKeys: null
})

/**
 * @typedef {{ id: string, key: string }} PublicKey
 * @typedef {{ pro: PublicKey[], notice: PublicKey[], store: PublicKey[] }} PublicKeys
 * @typedef {{ release: boolean, packageName: string, publisher: string, feedBaseUrl: string, serviceUrl: string, publicKeys: PublicKeys | null }} ReleaseValues
 */

/** @param {string} raw @param {string} what @returns {string} */
function canonicalHttps(raw, what) {
  /** @type {URL} */
  let url
  try {
    url = new URL(raw)
  } catch {
    throw new Error(`Joyfillia's release ${what} is not an address: ${raw}`)
  }
  const canonical = url.origin + url.pathname.replace(/\/+$/, '')
  if (url.protocol !== 'https:' || url.username || url.password || url.search || url.hash || canonical !== raw.replace(/\/+$/, '')) {
    throw new Error(`Joyfillia's release ${what} must be a canonical https base (got ${raw})`)
  }

  return canonical
}

// signing.py's purposes and key ids. A key list it cannot fully read makes it
// trust nothing, so a release with one fails here, at build, instead.
const PURPOSES = Object.freeze(['pro', 'notice', 'store'])
const KEY_ID = /^[A-Za-z0-9_-]{1,64}$/
const KEYS_REFUSED = "Joyfillia's release public keys are not in signing.py's shape: { pro, notice, store }, each a list of { id, key }, a key the base64url of 32 bytes, an id used once in a purpose, a key under one purpose only."

/** @param {unknown} handed @returns {PublicKeys} */
function canonicalKeys(handed) {
  if (!handed || typeof handed !== 'object' || Array.isArray(handed)) throw new Error(KEYS_REFUSED)
  const given = /** @type {Record<string, unknown>} */ (handed)
  if (Object.keys(given).some(purpose => !PURPOSES.includes(purpose))) throw new Error(KEYS_REFUSED)
  /** @type {Map<string, string>} */
  const seen = new Map()
  /** @type {Record<string, PublicKey[]>} */
  const out = {}
  for (const purpose of PURPOSES) {
    const entries = given[purpose] ?? []
    if (!Array.isArray(entries)) throw new Error(KEYS_REFUSED)
    /** @type {Set<string>} */
    const ids = new Set()
    out[purpose] = entries.map(/** @param {unknown} entry */ entry => {
      const { id, key } = /** @type {{ id?: unknown, key?: unknown }} */ (entry && typeof entry === 'object' ? entry : {})
      if (typeof id !== 'string' || typeof key !== 'string' || !KEY_ID.test(id) || ids.has(id)) throw new Error(KEYS_REFUSED)
      const raw = Buffer.from(key, 'base64url')
      if (raw.length !== 32 || raw.toString('base64url') !== key || (seen.get(key) ?? purpose) !== purpose) throw new Error(KEYS_REFUSED)
      ids.add(id)
      seen.set(key, purpose)

      return { id, key }
    })
  }

  return /** @type {PublicKeys} */ (out)
}

/**
 * The values a build is made with. Throws for a release that cannot be one.
 * @param {NodeJS.ProcessEnv} env the build's environment; only JOYFILLIA_RELEASE is read
 * @param {typeof identity} values
 * @returns {ReleaseValues}
 */
function releaseValues(env, values = identity) {
  const flag = (env.JOYFILLIA_RELEASE ?? '').trim()
  if (!['', '0', '1'].includes(flag)) {
    throw new Error(`JOYFILLIA_RELEASE must be 1 for a release, or unset; it is "${flag}".`)
  }
  if (flag !== '1') {
    return Object.freeze({ release: false, packageName: values.testName, publisher: values.testPublisher, feedBaseUrl: '', serviceUrl: '', publicKeys: null })
  }
  if (!values.publisher || values.publisher === PLACEHOLDER_PUBLISHER) {
    throw new Error("A Joyfillia release build cannot be made: identity.cjs still holds the placeholder Publisher. The real one comes from the Owner's signing identity.")
  }
  if (!values.feedBaseUrl) {
    throw new Error('A Joyfillia release build cannot be made without a feed address: identity.cjs has none.')
  }

  return Object.freeze({
    release: true,
    packageName: values.releaseName,
    publisher: values.publisher,
    feedBaseUrl: canonicalHttps(values.feedBaseUrl, 'feed'),
    serviceUrl: values.serviceUrl ? canonicalHttps(values.serviceUrl, 'service address') : '',
    publicKeys: values.publicKeys === null || values.publicKeys === undefined ? null : canonicalKeys(values.publicKeys)
  })
}

/**
 * Whether the build environment asks for one of Joyfillia's own variants: the
 * default one (HERMES_DESKTOP_VARIANT unset), or Joyfillia's bundled one, with
 * Python inside and the App Installer updater (HERMES_DESKTOP_VARIANT=bundled
 * with JOYFILLIA_BUNDLED=1). The engine's variants (light, bundled without the
 * flag, store) are not Joyfillia's and keep their own names.
 * @param {NodeJS.ProcessEnv} env
 * @returns {boolean}
 */
function isJoyfilliaVariant(env) {
  const variant = (env.HERMES_DESKTOP_VARIANT || '').trim()
  if (env.JOYFILLIA_BUNDLED === '1' && variant !== 'bundled') {
    throw new Error('JOYFILLIA_BUNDLED=1 is for HERMES_DESKTOP_VARIANT=bundled only.')
  }

  return variant === '' || (variant === 'bundled' && env.JOYFILLIA_BUNDLED === '1')
}

/**
 * Whether a build is Joyfillia's own, so it takes Joyfillia's release values:
 * one of its variants, and not one of the engine's channel builds. A release
 * (JOYFILLIA_RELEASE=1) asked of anything else fails.
 * @param {NodeJS.ProcessEnv} env
 * @param {unknown} channelRequest the engine's channel build request, if any
 * @returns {boolean}
 */
function isJoyfilliaBuild(env, channelRequest) {
  const own = isJoyfilliaVariant(env) && !channelRequest
  if (env.JOYFILLIA_RELEASE === '1' && !own) {
    throw new Error("A Joyfillia release is built only from Joyfillia's own product identity, not from an engine variant.")
  }

  return own
}

/** @type {Readonly<Record<keyof ReleaseValues, string>>} */
const FIELD_NAMES = Object.freeze({
  release: 'release',
  packageName: 'package Name',
  publisher: 'Publisher',
  feedBaseUrl: 'feed address',
  serviceUrl: 'service address',
  publicKeys: 'public keys'
})

/**
 * Throws, with a plain sentence, unless the install stamp the build step wrote
 * and the packaging step agree: on Joyfillia's own builds the stamp's
 * `joyfillia` block must equal the release values the packaging step uses; on
 * the engine's variants the stamp carries none. Otherwise an app stamped
 * non-release could ship inside a release package and read its feed from the
 * data folder's settings.
 * @param {{ joyfillia?: unknown } | null} stamp the parsed build/install-stamp.json, or null when there is none
 * @param {NodeJS.ProcessEnv} env the packaging step's environment
 * @param {unknown} channelRequest the engine's channel build request, if any
 * @param {typeof identity} values
 */
function assertStampAgrees(stamp, env, channelRequest, values = identity) {
  if (!isJoyfilliaBuild(env, channelRequest)) {
    if (stamp && stamp.joyfillia !== undefined) {
      throw new Error("The install stamp is a Joyfillia build's, but the packaging step is making one of the engine's variants. Run the build and the packaging with the same variant.")
    }

    return
  }
  if (!stamp) {
    throw new Error('There is no install stamp: run the build step (pnpm run build) before packaging Joyfillia.')
  }
  const block = /** @type {Record<string, unknown> | undefined} */ (stamp.joyfillia)
  if (!block || typeof block !== 'object') {
    throw new Error('The install stamp has no release values: run the build step again with the same settings as the packaging.')
  }
  const expected = releaseValues(env, values)
  if (block.release !== expected.release) {
    throw new Error(expected.release
      ? 'The install stamp says this build is not a release, but the packaging step is making a release. Run the build and the packaging with the same JOYFILLIA_RELEASE.'
      : 'The install stamp says this build is a release, but the packaging step is not making one. Run the build and the packaging with the same JOYFILLIA_RELEASE.')
  }
  for (const key of /** @type {(keyof ReleaseValues)[]} */ (Object.keys(FIELD_NAMES))) {
    if (JSON.stringify(block[key]) !== JSON.stringify(expected[key])) {
      throw new Error(`The install stamp and the packaging step disagree on the ${FIELD_NAMES[key]}. Run the build and the packaging with the same settings.`)
    }
  }
}

module.exports = { identity, releaseValues, isJoyfilliaVariant, isJoyfilliaBuild, assertStampAgrees, PLACEHOLDER_PUBLISHER }
