// JOYBOT: brief 282, slice 2. What the Approval window shows of a command: every sign that hides or turns text is
// shown, and the text is cut only with a flag that says so.
import assert from 'node:assert/strict'

import { test } from 'vitest'

import { MOST_SHOWN, showable, visiblePieces } from './visible-text'

const shown = (text: string) => visiblePieces(text).map(piece => ('sign' in piece ? `[${piece.sign}]` : piece.text)).join('')

test('plain text, markup included, is shown as it is', () => {
  assert.equal(shown('rm -rf C:\\Users\\Moses\\Documents\\old-site'), 'rm -rf C:\\Users\\Moses\\Documents\\old-site')
  assert.equal(shown('<img src=x onerror=alert(1)> & "q"'), '<img src=x onerror=alert(1)> & "q"')
  assert.equal(shown('ünïcødé 日本語 😀'), 'ünïcødé 日本語 😀')
})

test('a tab and a new line show as signs of their own', () => {
  assert.equal(shown('a\tb\nc'), 'a[⇥]b[↵]c')
})

test('control, direction, zero-width and look-alike space signs each show as a boxed code', () => {
  const cases: [string, string][] = [
    ['\u0000', 'U+0000'], ['\u001B', 'U+001B'], ['\r', 'U+000D'], ['\u007F', 'U+007F'], ['\u0085', 'U+0085'], ['\u009F', 'U+009F'],
    ['\u200E', 'U+200E'], ['\u200F', 'U+200F'], ['\u061C', 'U+061C'], ['\u202A', 'U+202A'], ['\u202E', 'U+202E'],
    ['\u2066', 'U+2066'], ['\u2069', 'U+2069'],
    ['\u200B', 'U+200B'], ['\u200D', 'U+200D'], ['\u2060', 'U+2060'], ['\uFEFF', 'U+FEFF'],
    ['\u00A0', 'U+00A0'], ['\u2000', 'U+2000'], ['\u200A', 'U+200A'], ['\u202F', 'U+202F'], ['\u205F', 'U+205F'], ['\u3000', 'U+3000'],
    ['\u2028', 'U+2028'], ['\u2029', 'U+2029'], ['\u00AD', 'U+00AD'], ['\u{E0041}', 'U+E0041']
  ]

  for (const [sign, code] of cases) {assert.equal(shown(`a${sign}b`), `a[${code}]b`, code)}
  // A right-to-left override cannot turn what follows it around: it is a sign, the text stays in order.
  assert.equal(shown('echo \u202Etxt.exe'), 'echo [U+202E]txt.exe')
})

test('a text past the limit is cut whole signs only, and says it was cut', () => {
  const long = '😀'.repeat(MOST_SHOWN + 5)
  const cut = showable(long)

  assert.equal(cut.cut, true)
  assert.equal([...cut.text].length, MOST_SHOWN)
  assert.ok(!/[\uD800-\uDBFF]$/.test(cut.text))
  assert.deepEqual(showable('short'), { text: 'short', cut: false })
  assert.equal(showable('x'.repeat(MOST_SHOWN)).cut, false)
})
