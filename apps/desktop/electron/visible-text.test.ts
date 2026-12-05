// JOYBOT: brief 282, slice 2. What the Approval window shows of a command: every sign that hides or turns text is
// shown, and the text is cut only with a flag that says so.
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'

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

// Brief 282, slice 3e (review 300, finding 1): the window marks at least every sign the add-on marks on its own cards
// (joybot-engine/addon/joybot/shown.py `_unseen`), read from the add-on itself, so the two lists cannot drift apart.

/** shown.py's three lists, as it writes them. */
function addOnLists() {
  const source = fs.readFileSync(path.join(__dirname, '../../../joybot-engine/addon/joybot/shown.py'), 'utf8')

  const block = (name: string) => {
    const found = new RegExp(`^${name} = ([\\s\\S]*?)\\n"""`, 'm').exec(source)

    assert.ok(found, `shown.py names ${name}`)

    return found[1]
  }

  const classes = [...block('UNSEEN').matchAll(/"([A-Z][a-z])"/g)].map(found => found[1])
  const ranges = [...block('DEFAULT_IGNORABLE').matchAll(/\((0x[0-9A-F]+), (0x[0-9A-F]+)\)/g)].map(found => [Number(found[1]), Number(found[2])])
  const fillers = [...block('FILLERS').matchAll(/0x[0-9A-F]+/g)].map(found => Number(found[0]))

  return { classes, ranges, fillers }
}

test('every sign the add-on marks on its cards, the window marks too', () => {
  const { classes, ranges, fillers } = addOnLists()

  assert.deepEqual(classes.sort(), ['Cc', 'Cf', 'Cn', 'Co', 'Cs', 'Zl', 'Zp'])
  assert.ok(ranges.length >= 11 && fillers.length >= 11, 'the lists were read')
  const inClass = new RegExp(`^[${classes.map(name => `\\p{gc=${name}}`).join('')}]$`, 'u')
  const missed: string[] = []

  for (let code = 0; code <= 0x10FFFF; code += 1) {
    const sign = String.fromCodePoint(code)
    const addOn = inClass.test(sign) || fillers.includes(code) || ranges.some(([from, to]) => code >= from && code <= to)

    if (addOn && !('sign' in (visiblePieces(sign)[0] ?? {}))) {missed.push(code.toString(16))}
  }

  assert.deepEqual(missed.slice(0, 20), [], `${missed.length} signs the add-on marks are shown as nothing`)
})

test('the blank braille pattern, the Hangul fillers and the variation selectors show as boxed codes', () => {
  assert.equal(shown('ls\u2800x\u3164y\u115Fz\uFFA0w\uFE0Fv\u{E0100}u\u034Ft\u180Es\u1680r'),
    'ls[U+2800]x[U+3164]y[U+115F]z[U+FFA0]w[U+FE0F]v[U+E0100]u[U+034F]t[U+180E]s[U+1680]r')
  // A plain space is a plain space.
  assert.equal(shown('rm -rf a'), 'rm -rf a')
})
