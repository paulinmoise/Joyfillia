#!/usr/bin/env node
// check-identity.mjs: proves Joyfillia's release identity (stage 7, phase 7a).
//
// Loads the app's build config the way electron-builder would, in a fresh
// process each time, and fails when any value still carries the engine
// maker's name, repository or publisher, or the engine's `hermes` link
// scheme. Then greps the main bundle for that scheme and that publisher.
// Run from the repository root: `node joybot-engine/release/check-identity.mjs`.
// It reads no data folder and prints no environment.

import { execFileSync, spawnSync } from 'node:child_process'
import { existsSync, mkdtempSync, readFileSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'
import { pathToFileURL } from 'node:url'

const here = import.meta.dirname
const repoRoot = resolve(here, '../..')
const desktop = join(repoRoot, 'apps/desktop')
const configPath = join(desktop, 'electron-builder.config.cjs')
const identityPath = join(here, 'identity.cjs')

const MAKER = [/nous\s*research/i, /nousresearch/i, /hermes-agent/i, /hermes agent/i]
const failures = []
const fail = line => failures.push(line)
const pass = line => console.log(`ok  ${line}`)

// The environment a child gets: only what loading the config needs, never
// a variable that would pick another variant, a feed or a release.
function childEnv(extra = {}) {
  const keep = ['PATH', 'Path', 'SystemRoot', 'ComSpec', 'TEMP', 'TMP', 'HOME', 'USERPROFILE', 'APPDATA', 'LOCALAPPDATA']
  const env = {}
  for (const key of keep) if (process.env[key] !== undefined) env[key] = process.env[key]

  return { ...env, ...extra }
}

// Loads the config in a fresh process. `swap` replaces fields of Joyfillia's
// identity in memory before the config reads it (a stand-in Publisher).
function loadConfig(extraEnv, swap = null, platform = null) {
  const script = `
const identityPath = process.argv[1]
const configPath = process.argv[2]
const swap = JSON.parse(process.argv[3])
if (process.argv[4]) Object.defineProperty(process, 'platform', { value: process.argv[4] })
if (swap) {
  const real = require(identityPath)
  require.cache[require.resolve(identityPath)].exports = { ...real, identity: Object.freeze({ ...real.identity, ...swap }) }
}
process.stdout.write(JSON.stringify(require(configPath)))
`
  return spawnSync(process.execPath, ['-e', script, identityPath, configPath, JSON.stringify(swap), platform ?? ''], {
    cwd: desktop,
    env: childEnv(extraEnv),
    encoding: 'utf8'
  })
}

/** Every string in the config, with the path it sits at. */
function strings(value, at = '', out = []) {
  if (typeof value === 'string') out.push([at, value])
  else if (Array.isArray(value)) value.forEach((item, index) => strings(item, `${at}[${index}]`, out))
  else if (value && typeof value === 'object') for (const [key, item] of Object.entries(value)) strings(item, at ? `${at}.${key}` : key, out)

  return out
}

function makerPublisher() {
  const source = readFileSync(join(repoRoot, 'scripts/msix-shared.mjs'), 'utf8')
  const match = /OUT_OF_STORE_PUBLISHER\s*=\s*'([^']+)'/.exec(source)
  if (!match) throw new Error('the engine maker publisher could not be read from scripts/msix-shared.mjs')

  return match[1]
}

function scanConfig(label, config, publisher) {
  let clean = true
  for (const [at, text] of strings(config)) {
    if (MAKER.some(pattern => pattern.test(text)) || text.includes(publisher)) {
      fail(`${label}: ${at} still names the engine maker: ${text}`)
      clean = false
    }
  }
  const schemes = (config.protocols || []).flatMap(protocol => protocol.schemes || [])
  if (schemes.some(scheme => /^hermes/i.test(scheme)) || !schemes.includes('joyfillia')) {
    fail(`${label}: protocols register ${JSON.stringify(schemes)}, expected joyfillia only`)
    clean = false
  }
  if (clean) pass(`${label}: no engine maker name, repository, publisher or hermes scheme in the config`)
}

const { identity } = (await import(pathToFileURL(identityPath).href)).default
const publisher = makerPublisher()

// Joyfillia's own variants: the default one, and its bundled one (Python inside, the
// App Installer updater). Each is held to the same rules.
const VARIANTS = [
  ['default', {}],
  ['bundled', { HERMES_DESKTOP_VARIANT: 'bundled', JOYFILLIA_BUNDLED: '1' }]
]

for (const [variant, base] of VARIANTS) {
  // 1. A test build: every build that is not a release.
  {
    const label = `${variant} test build`
    const run = loadConfig(base)
    if (run.status !== 0) fail(`${label}: the config did not load: ${run.stderr.trim().split('\n').slice(-3).join(' | ')}`)
    else {
      const config = JSON.parse(run.stdout)
      scanConfig(label, config, publisher)
      if (config.appId !== 'com.joyfillia.desktop' || config.productName !== identity.displayName) fail(`${label}: app is ${config.appId} / ${config.productName}, expected Joyfillia's`)
      else pass(`${label}: the app is ${config.productName} (${config.appId})`)
      if (config.msix.identityName !== identity.testName) fail(`${label}: package Name is ${config.msix.identityName}, expected the test Name ${identity.testName}`)
      else pass(`${label}: package Name is the test Name ${identity.testName}`)
      if (config.publish !== null) fail(`${label}: has a feed ${JSON.stringify(config.publish)}`)
      else pass(`${label}: no feed is published`)
    }
  }

  // 2. A release build with the placeholder Publisher must fail.
  {
    const run = loadConfig({ ...base, JOYFILLIA_RELEASE: '1' })
    if (run.status === 0) fail(`${variant} release build: the config loaded with the placeholder Publisher`)
    else if (!/placeholder/i.test(run.stderr)) fail(`${variant} release build: failed, but not for the placeholder Publisher: ${run.stderr.trim().split('\n').slice(-2).join(' | ')}`)
    else pass(`${variant} release build with the placeholder Publisher fails`)
  }

  // 3. A release build with a Publisher but no feed address must fail.
  {
    const run = loadConfig({ ...base, JOYFILLIA_RELEASE: '1' }, { publisher: 'CN=Check Stand-in Publisher', feedBaseUrl: '' })
    if (run.status === 0) fail(`${variant} release build: the config loaded without a feed address`)
    else if (!/feed/i.test(run.stderr)) fail(`${variant} release build without a feed: failed for another reason: ${run.stderr.trim().split('\n').slice(-2).join(' | ')}`)
    else pass(`${variant} release build without a feed address fails`)
  }

  // 4. A release build as it will be made once the Owner's signing identity
  //    exists: a stand-in Publisher and feed swapped in memory only.
  {
    const label = `${variant} release build`
    const feed = 'https://feed.check.invalid/joyfillia'
    const run = loadConfig({ ...base, JOYFILLIA_RELEASE: '1' }, { publisher: 'CN=Check Stand-in Publisher', feedBaseUrl: feed })
    if (run.status !== 0) fail(`${label}: the config did not load with a stand-in Publisher: ${run.stderr.trim().split('\n').slice(-3).join(' | ')}`)
    else {
      const config = JSON.parse(run.stdout)
      scanConfig(label, config, publisher)
      const ok = config.msix.identityName === identity.releaseName &&
        config.msix.publisher === 'CN=Check Stand-in Publisher' &&
        config.msix.publisherDisplayName === identity.publisherDisplayName &&
        JSON.stringify(config.publish) === JSON.stringify([{ provider: 'generic', url: feed, channel: 'latest' }])
      if (!ok) fail(`${label}: identity or feed is not Joyfillia's: ${JSON.stringify({ msix: config.msix, publish: config.publish })}`)
      else pass(`${label}: Name ${identity.releaseName}, Publisher and feed from identity.cjs only`)
    }
  }
}

// 2a. The Mac half (stage 8, phase 3): the config loaded as on a Mac (its hooks and icon step too) names
//     Joyfillia and publishes no feed but Joyfillia's own, and only for a release. Stand-ins in memory only.
for (const [variant, base] of VARIANTS) {
  const test = loadConfig(base, null, 'darwin')
  if (test.status !== 0) fail(`${variant} Mac test build: the config did not load: ${test.stderr.trim().split('\n').slice(-3).join(' | ')}`)
  else {
    const config = JSON.parse(test.stdout)
    scanConfig(`${variant} Mac test build`, config, publisher)
    const info = config.mac?.extendInfo ?? {}
    const named = ['CFBundleDisplayName', 'CFBundleExecutable', 'CFBundleName'].every(key => info[key] === identity.displayName)
    if (!named) fail(`${variant} Mac test build: the bundle names are ${JSON.stringify([info.CFBundleDisplayName, info.CFBundleExecutable, info.CFBundleName])}, expected ${identity.displayName}`)
    else pass(`${variant} Mac test build: the bundle is named ${identity.displayName}`)
    if (config.dmg?.title !== identity.installerTitle) fail(`${variant} Mac test build: the disk image is titled ${config.dmg?.title}, expected ${identity.installerTitle}`)
    else pass(`${variant} Mac test build: the disk image is titled ${identity.installerTitle}`)
    if (config.mac?.publish !== null) fail(`${variant} Mac test build: has a Mac feed ${JSON.stringify(config.mac?.publish)}`)
    else pass(`${variant} Mac test build: no Mac feed is published`)
  }

  const feed = 'https://feed.check.invalid/joyfillia'
  const swap = { publisher: 'CN=Check Stand-in Publisher', feedBaseUrl: feed }
  // The engine's own feed variables are set on purpose: a release must not take either.
  const engineFeeds = { CLOUDFLARE_R2_PUBLIC_URL: 'https://engine.check.invalid/bucket', GITHUB_REPOSITORY: 'someone/else' }
  const release = loadConfig({ ...base, JOYFILLIA_RELEASE: '1', ...engineFeeds }, swap, 'darwin')
  if (release.status !== 0) fail(`${variant} Mac release build: the config did not load with a stand-in Publisher: ${release.stderr.trim().split('\n').slice(-3).join(' | ')}`)
  else {
    const config = JSON.parse(release.stdout)
    scanConfig(`${variant} Mac release build`, config, publisher)
    const urls = (config.mac?.publish ?? []).map(entry => entry.url)
    const ok = urls.length === 1 && urls[0].startsWith(`${feed}/`) && config.mac.publish[0].provider === 'generic' && config.dmg?.title === identity.installerTitle
    if (!ok) fail(`${variant} Mac release build: the Mac feed or title is not Joyfillia's: ${JSON.stringify({ publish: config.mac?.publish, title: config.dmg?.title })}`)
    else pass(`${variant} Mac release build: the Mac feed is Joyfillia's own feed and nothing else`)
    if (release.stdout.includes('engine.check.invalid') || release.stdout.includes('someone/else')) fail(`${variant} Mac release build: the engine's feed settings reached the config`)
    else pass(`${variant} Mac release build: the engine's feed settings are not read`)
  }
}

// 2b. A release asked of one of the engine's variants must fail, not build the engine's identity.
for (const variant of ['bundled', 'light', 'store']) {
  const run = loadConfig({ JOYFILLIA_RELEASE: '1', HERMES_DESKTOP_VARIANT: variant })
  if (run.status === 0) fail(`release build of the engine's ${variant} variant: the config loaded`)
  else if (!/engine variant/i.test(run.stderr)) fail(`release build of the engine's ${variant} variant: failed for another reason: ${run.stderr.trim().split('\n').slice(-2).join(' | ')}`)
  else pass(`release build of the engine's ${variant} variant fails`)
}

// 2c. Signing: the signing service's publisher must be the package's Publisher, or the build fails
//     (review 086). The variables are stand-ins; nothing is signed by loading the config.
{
  const signing = { AZURE_SIGN_ENDPOINT: 'https://sign.check.invalid', AZURE_CLIENT_ID: 'check-stand-in' }
  const other = loadConfig({ ...signing, AZURE_SIGN_PUBLISHER: 'CN=Someone Else' })
  if (other.status === 0) fail('signing with another publisher than the package Publisher: the config loaded')
  else if (!/signing/i.test(other.stderr)) fail(`signing with another publisher: failed for another reason: ${other.stderr.trim().split('\n').slice(-2).join(' | ')}`)
  else pass('signing with another publisher than the package Publisher fails')
  const same = loadConfig({ ...signing, AZURE_SIGN_PUBLISHER: identity.testPublisher })
  if (same.status !== 0) fail(`signing with the package Publisher: the config did not load: ${same.stderr.trim().split('\n').slice(-2).join(' | ')}`)
  else if (JSON.parse(same.stdout).win?.sign?.publisherName !== identity.testPublisher) fail('signing with the package Publisher: the signing publisher is not the package Publisher')
  else pass('signing with the package Publisher loads, and signs as that Publisher')
}

// 2d. Only JOYFILLIA_RELEASE=1 makes a release; another yes-like value fails rather than make a test build.
for (const flag of ['true', 'yes']) {
  const run = loadConfig({ JOYFILLIA_RELEASE: flag })
  if (run.status === 0) fail(`JOYFILLIA_RELEASE=${flag}: the config loaded`)
  else if (!/JOYFILLIA_RELEASE must be 1/.test(run.stderr)) fail(`JOYFILLIA_RELEASE=${flag}: failed for another reason: ${run.stderr.trim().split('\n').slice(-2).join(' | ')}`)
  else pass(`JOYFILLIA_RELEASE=${flag} fails`)
}

// 2e. The service address and the public keys a release hands its add-on (optional; without them
//     it is offline): an address that is not a canonical https base, or keys signing.py could not
//     read, fail the build. Stand-ins in memory only.
{
  const release = { JOYFILLIA_RELEASE: '1' }
  const standIn = { publisher: 'CN=Check Stand-in Publisher', feedBaseUrl: 'https://feed.check.invalid/joyfillia' }
  const key = Buffer.alloc(32, 1).toString('base64url')
  const online = loadConfig(release, { ...standIn, serviceUrl: 'https://service.check.invalid', publicKeys: { pro: [{ id: 'pro-1', key }] } })
  if (online.status !== 0) fail(`release with a service address and keys: the config did not load: ${online.stderr.trim().split('\n').slice(-2).join(' | ')}`)
  else pass('release with a service address and public keys loads')
  for (const [label, swap, sentence] of [
    ['a plain-http service address', { serviceUrl: 'http://service.check.invalid' }, /service address/],
    ['public keys signing.py could not read', { publicKeys: { pro: [{ id: 'pro-1', key: 'short' }] } }, /public keys/]
  ]) {
    const run = loadConfig(release, { ...standIn, ...swap })
    if (run.status === 0) fail(`release with ${label}: the config loaded`)
    else if (!sentence.test(run.stderr)) fail(`release with ${label}: failed for another reason: ${run.stderr.trim().split('\n').slice(-2).join(' | ')}`)
    else pass(`release with ${label} fails`)
  }
}

// 5. The main bundle: the scheme the running app registers, and the publisher.
{
  let bundle = join(desktop, 'dist/electron-main.mjs')
  let temporary = null
  if (!existsSync(bundle)) {
    temporary = mkdtempSync(join(tmpdir(), 'joyfillia-check-identity-'))
    execFileSync(process.execPath, [join(desktop, 'scripts/bundle-electron-main.mjs'), '--dev', '--out', temporary], {
      cwd: desktop, env: childEnv(), stdio: ['ignore', 'ignore', 'pipe']
    })
    bundle = join(temporary, 'electron-main.mjs')
  }
  try {
    const text = readFileSync(bundle, 'utf8')
    const found = []
    for (const pattern of [/["'`]hermes(?:-dev)?:\/\//g, /["'`]hermes-dev["'`]/g, /protocol:\s*["'`]hermes["'`]/g]) {
      for (const match of text.matchAll(pattern)) found.push(match[0])
    }
    if (text.includes(publisher)) found.push(publisher)
    if (!text.includes(`"${identity.scheme}"`)) found.push(`no "${identity.scheme}" scheme at all`)
    if (found.length) fail(`main bundle (${temporary ? 'dev bundle' : 'dist'}): ${[...new Set(found)].join(', ')}`)
    else pass(`main bundle (${temporary ? 'a dev bundle built for this check' : 'dist/electron-main.mjs'}): registers ${identity.scheme}, no hermes scheme, no maker publisher`)
  } finally {
    if (temporary) rmSync(temporary, { recursive: true, force: true })
  }
}

if (failures.length) {
  for (const line of failures) console.error(`FAIL ${line}`)
  process.exit(1)
}
console.log('check-identity: all checks passed')
