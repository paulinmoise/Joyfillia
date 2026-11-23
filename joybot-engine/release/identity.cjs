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
  feedBaseUrl: ''
})

/**
 * @typedef {{ release: boolean, packageName: string, publisher: string, feedBaseUrl: string }} ReleaseValues
 */

/** @param {string} raw @returns {string} */
function canonicalFeed(raw) {
  /** @type {URL} */
  let url
  try {
    url = new URL(raw)
  } catch {
    throw new Error(`Joyfillia's release feed is not an address: ${raw}`)
  }
  const canonical = url.origin + url.pathname.replace(/\/+$/, '')
  if (url.protocol !== 'https:' || url.username || url.password || url.search || url.hash || canonical !== raw.replace(/\/+$/, '')) {
    throw new Error(`Joyfillia's release feed must be a canonical https base (got ${raw})`)
  }

  return canonical
}

/**
 * The values a build is made with. Throws for a release that cannot be one.
 * @param {NodeJS.ProcessEnv} env the build's environment; only JOYFILLIA_RELEASE is read
 * @param {typeof identity} values
 * @returns {ReleaseValues}
 */
function releaseValues(env, values = identity) {
  if (env.JOYFILLIA_RELEASE !== '1') {
    return Object.freeze({ release: false, packageName: values.testName, publisher: values.testPublisher, feedBaseUrl: '' })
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
    feedBaseUrl: canonicalFeed(values.feedBaseUrl)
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

module.exports = { identity, releaseValues, isJoyfilliaVariant, isJoyfilliaBuild, PLACEHOLDER_PUBLISHER }
