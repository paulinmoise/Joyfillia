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
