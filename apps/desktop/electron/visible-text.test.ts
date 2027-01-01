// JOYBOT: brief 282, slice 2. What the Approval window shows of a command: every sign that hides or turns text is
// shown, and the text is cut only with a flag that says so.
import assert from 'node:assert/strict'
import crypto from 'node:crypto'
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

// Review 301, finding 5: shown.py's own rule in `visible()`: a combining mark that stands on nothing (at the start, after
// a space, a quote, or a sign shown as its code) is shown as its code. On a letter it is part of the letter.

test('a combining mark that stands on nothing is shown as its code; on a letter it stays', () => {
  assert.equal(shown('\u0300ls'), '[U+0300]ls')
  assert.equal(shown('rm \u0338-rf x'), 'rm [U+0338]-rf x')
  assert.equal(shown('echo "\u0301x"'), 'echo "[U+0301]x"')
  assert.equal(shown('a\u200B\u0301'), 'a[U+200B][U+0301]')
  assert.equal(shown('a\t\u0301'), 'a[\u21e5][U+0301]')
  assert.equal(shown('\u0301\u0302'), '[U+0301][U+0302]')
  // On a letter, one mark or more, the letter is what is seen.
  assert.equal(shown('caf\u00e9 cafe\u0301 e\u0301\u0302'), 'caf\u00e9 cafe\u0301 e\u0301\u0302')
})

/** The digest of shown.py's rules, `_unseen` to the end of `visible()`, as the window follows them (1 January 2027). */
const VISIBLE_PIN = '16dc10b4f2d2d5c693b8b1535dbda262be3e972f0b3f158fee5966002ca51672'

test('shown.py\'s visible() and its helpers are the ones the window follows: a change fails here until the window is checked', () => {
  // The list test above reads the add-on's lists, so a sign added to a list is caught. A new rule inside visible() or
  // the helpers it calls (_unseen, _pictograph, _part_of_an_emoji) is not a list: this pin fails on any change to that
  // code, so whoever changes it checks visible-text.ts.
  const source = fs.readFileSync(path.join(__dirname, '../../../joybot-engine/addon/joybot/shown.py'), 'utf8')
  const body = source.slice(source.indexOf('def _unseen('), source.indexOf('def shows_as_is('))
  const pinned = crypto.createHash('sha256').update(body.replace(/\r\n/g, '\n')).digest('hex')

  assert.equal(pinned, VISIBLE_PIN, 'shown.py visible() changed: make visible-text.ts follow it, then pin the new digest')
  // Followed means "boxes at least as much". One rule is stricter here on purpose: shown.py lets a joiner or a selector
  // inside an emoji through (_part_of_an_emoji); the window boxes it anywhere.
  assert.equal(shown('\u{1F468}\u200D\u{1F469} \u2764\uFE0F'), '\u{1F468}[U+200D]\u{1F469} \u2764[U+FE0F]')
  // So is the second (brief 320): with `lines`, how a note draws a Memory, shown.py lets a joiner or a direction mark
  // through in its place in ordinary writing, and the three flags made of tags. A card never does: the window boxes each.
  assert.equal(shown('\u0645\u06CC\u200C\u062E \u05D0\u200E1'), '\u0645\u06CC[U+200C]\u062E \u05D0[U+200E]1')
  assert.ok(shown('\u{1F3F4}\u{E0067}\u{E0062}').endsWith('[U+E0067][U+E0062]'))
})
