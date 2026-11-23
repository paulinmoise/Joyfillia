// JOYBOT: stage 7, 7a, send back 1 (review 086). The stamp (written by the build step) and the
// package (made by the packaging step) cannot disagree on release: before-build refuses to package
// when the stamp's `joyfillia` block is not the release values the packaging step uses.
import assert from 'node:assert/strict'
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

import { test } from 'vitest'

import { checkJoyfilliaStamp } from './before-build.mjs'

const require = createRequire(import.meta.url)
const joyfillia = require('../../../joybot-engine/release/identity.cjs')
// The Owner's signing identity does not exist yet: a stand-in Publisher and feed, in memory only.
const standIn = { ...joyfillia.identity, publisher: 'CN=Check Stand-in Publisher', feedBaseUrl: 'https://feed.check.invalid/joyfillia' }

function withStamp(stamp, run) {
  const dir = mkdtempSync(join(tmpdir(), 'joyfillia-stamp-agree-'))
  try {
    if (stamp !== null) {
      mkdirSync(join(dir, 'build'))
      writeFileSync(join(dir, 'build/install-stamp.json'), JSON.stringify(stamp))
    }
    run(dir)
  } finally {
    rmSync(dir, { recursive: true, force: true })
  }
}

const testBlock = joyfillia.releaseValues({}, standIn)
const releaseBlock = joyfillia.releaseValues({ JOYFILLIA_RELEASE: '1' }, standIn)

test('a stamp made without the release flag cannot be packaged as a release, nor the reverse', () => {
  withStamp({ payload: 'bootstrap', joyfillia: testBlock }, dir => {
    assert.throws(() => checkJoyfilliaStamp(dir, { JOYFILLIA_RELEASE: '1' }, standIn), /The install stamp says this build is not a release, but the packaging step is making a release/)
  })
  withStamp({ payload: 'bootstrap', joyfillia: releaseBlock }, dir => {
    assert.throws(() => checkJoyfilliaStamp(dir, {}, standIn), /The install stamp says this build is a release, but the packaging step is not making one/)
  })
})

test('the stamp and the packaging step agree: packaging goes on', () => {
  withStamp({ payload: 'bootstrap', joyfillia: testBlock }, dir => checkJoyfilliaStamp(dir, {}, standIn))
  withStamp({ payload: 'bootstrap', joyfillia: releaseBlock }, dir => checkJoyfilliaStamp(dir, { JOYFILLIA_RELEASE: '1' }, standIn))
  withStamp(
    { payload: 'bundled', joyfillia: testBlock },
    dir => checkJoyfilliaStamp(dir, { HERMES_DESKTOP_VARIANT: 'bundled', JOYFILLIA_BUNDLED: '1' }, standIn)
  )
})

test('a missing stamp, a stamp without release values or with other values stops a Joyfillia package', () => {
  withStamp(null, dir => assert.throws(() => checkJoyfilliaStamp(dir, {}, standIn), /no install stamp/))
  withStamp({ payload: 'bootstrap' }, dir => assert.throws(() => checkJoyfilliaStamp(dir, {}, standIn), /no release values/))
  withStamp({ payload: 'bootstrap', joyfillia: { ...testBlock, publisher: 'CN=Someone Else' } }, dir => {
    assert.throws(() => checkJoyfilliaStamp(dir, {}, standIn), /disagree on the Publisher/)
  })
})

test("the engine's variants are packaged as before, and never from a Joyfillia stamp", () => {
  withStamp(null, dir => checkJoyfilliaStamp(dir, { HERMES_DESKTOP_VARIANT: 'bundled' }, standIn))
  withStamp({ payload: 'bundled' }, dir => checkJoyfilliaStamp(dir, { HERMES_DESKTOP_VARIANT: 'bundled' }, standIn))
  withStamp({ payload: 'bundled', joyfillia: testBlock }, dir => {
    assert.throws(() => checkJoyfilliaStamp(dir, { HERMES_DESKTOP_VARIANT: 'bundled' }, standIn), /Joyfillia build's, but the packaging step is making one of the engine's variants/)
  })
})

// JOYBOT: stage 7, 7a, last slice. The add-on's client needs the service's address and the public
// keys by purpose (signing.py's shape). Both come from identity.cjs, like the feed; a release without
// them is offline, and every other build carries neither.
const KEY_A = Buffer.alloc(32, 1).toString('base64url')
const KEY_B = Buffer.alloc(32, 2).toString('base64url')
const keys = { pro: [{ id: 'pro-1', key: KEY_A }], notice: [{ id: 'notice-1', key: KEY_B }] }
const online = { ...standIn, serviceUrl: 'https://service.check.invalid/api', publicKeys: keys }
const RELEASE = { JOYFILLIA_RELEASE: '1' }

test('a release carries the service address and the public keys by purpose; other builds carry neither', () => {
  const release = joyfillia.releaseValues(RELEASE, online)
  assert.equal(release.serviceUrl, 'https://service.check.invalid/api')
  assert.deepEqual(release.publicKeys, { pro: [{ id: 'pro-1', key: KEY_A }], notice: [{ id: 'notice-1', key: KEY_B }], store: [] })

  const offline = joyfillia.releaseValues(RELEASE, standIn)
  assert.equal(offline.serviceUrl, '')
  assert.equal(offline.publicKeys, null)

  const trial = joyfillia.releaseValues({}, online)
  assert.equal(trial.serviceUrl, '')
  assert.equal(trial.publicKeys, null)
  assert.equal(joyfillia.identity.serviceUrl, '')
  assert.equal(joyfillia.identity.publicKeys, null)
})

test('a release refuses a service address that is not a canonical https base', () => {
  for (const serviceUrl of ['http://service.check.invalid', 'https://u:p@service.check.invalid', 'https://service.check.invalid/?x=1', 'https://service.check.invalid/#x', 'not an address']) {
    assert.throws(() => joyfillia.releaseValues(RELEASE, { ...online, serviceUrl }), /service address/)
  }
})

test("a release refuses public keys signing.py could not read", () => {
  const bad = [
    [],
    { pro: { id: 'pro-1', key: KEY_A } },
    { licence: [{ id: 'x', key: KEY_A }] },
    { pro: [{ id: 'has space', key: KEY_A }] },
    { pro: [{ id: 'a'.repeat(65), key: KEY_A }] },
    { pro: [{ id: 'pro-1', key: KEY_A }, { id: 'pro-1', key: KEY_B }] },
    { pro: [{ id: 'pro-1', key: Buffer.alloc(31, 1).toString('base64url') }] },
    { pro: [{ id: 'pro-1', key: `${KEY_A}=` }] },
    { pro: [{ id: 'pro-1', key: Buffer.alloc(32, 1).toString('base64') + '+' }] },
    { pro: [{ id: 'pro-1', key: 7 }] },
    { pro: [{ id: 'pro-1', key: KEY_A }], store: [{ id: 'store-1', key: KEY_A }] }
  ]
  for (const publicKeys of bad) {
    assert.throws(() => joyfillia.releaseValues(RELEASE, { ...online, publicKeys }), /public keys/, JSON.stringify(publicKeys))
  }
})

test('the stamp and the packaging step must agree on the service address and the public keys', () => {
  const block = joyfillia.releaseValues(RELEASE, online)
  withStamp({ payload: 'bootstrap', joyfillia: block }, dir => checkJoyfilliaStamp(dir, RELEASE, online))
  withStamp({ payload: 'bootstrap', joyfillia: { ...block, serviceUrl: 'https://other.check.invalid' } }, dir => {
    assert.throws(() => checkJoyfilliaStamp(dir, RELEASE, online), /disagree on the service address/)
  })
  withStamp({ payload: 'bootstrap', joyfillia: { ...block, publicKeys: { ...block.publicKeys, store: [{ id: 's', key: KEY_A }] } } }, dir => {
    assert.throws(() => checkJoyfilliaStamp(dir, RELEASE, online), /disagree on the public keys/)
  })
  const { serviceUrl: _s, publicKeys: _k, ...older } = block
  withStamp({ payload: 'bootstrap', joyfillia: older }, dir => {
    assert.throws(() => checkJoyfilliaStamp(dir, RELEASE, online), /disagree on the service address/)
  })
})
