// JOYBOT: brief 308, slice 2. Main judges each write the page sends to the Owner's terminal: a key main saw on that
// window in the last second whose bytes it is (as xterm.js 6 writes them), or a reply to a question the shell asked,
// or a focus or mouse report the shell turned on. Everything else is refused, and logged by kind and length only.
// Keys arrive here as main's own sight of them (real-press.ts); the debugging port's keys never do (W1, 7 December).
import assert from 'node:assert/strict'

import { test } from 'vitest'

import { watchPresses } from './real-press'
import { createRefusalLog, createTypingJudge, isPasteKey, keyWrites, preparePaste, type Verdict } from './terminal-typing'

type Listener = (event: unknown, input: Record<string, unknown>) => void

function setup() {
  let clock = 100_000
  const listeners = new Map<string, Listener[]>()

  const contents = {
    on(name: string, listener: Listener) {
      listeners.set(name, [...(listeners.get(name) ?? []), listener])
    }
  }

  const fire = (name: string, input: Record<string, unknown>) => {
    for (const listener of listeners.get(name) ?? []) {listener({}, input)}
  }

  const now = () => clock
  const seen = watchPresses(contents, now)
  const judge = createTypingJudge({ now })

  return {
    judge,
    seen,
    key: (key: string, more: Record<string, unknown> = {}) => fire('before-input-event', { type: 'keyDown', key, code: '', ...more }),
    mouse: (type: string, more: Record<string, unknown> = {}) => fire('input-event', { type, ...more }),
    take: (data: string): Verdict => judge.take(data, seen),
    advance: (ms: number) => void (clock += ms)
  }
}

const taken = (verdict: Verdict) => verdict.taken

test('a printable key gives its character; with no key, or another key, the write is refused', () => {
  const t = setup()

  assert.equal(taken(t.take('a')), false)
  t.key('a', { code: 'KeyA' })
  assert.equal(taken(t.take('b')), false)
  assert.equal(taken(t.take('a')), true)
  assert.equal(taken(t.take('a')), false, 'a key is spent once')
})

test('a script cannot type a command, even with a key just pressed', () => {
  const t = setup()

  t.key('l', { code: 'KeyL' })
  assert.deepEqual(t.take('whoami\r'), { taken: false, keySeen: true, reason: '1 key seen, none matching (last: printable)' })
  assert.equal(taken(t.take('l')), true)
})

test('a key older than a second is gone', () => {
  const t = setup()

  t.key('a', { code: 'KeyA' })
  t.advance(1_001)
  assert.deepEqual(t.take('a'), { taken: false, keySeen: false, reason: 'no key in the last second' })
})

test('a write spends its key and every key before it, so nothing is replayed or reordered', () => {
  const t = setup()

  t.key('a', { code: 'KeyA' })
  t.key('b', { code: 'KeyB' })
  assert.equal(taken(t.take('b')), true)
  assert.equal(taken(t.take('a')), false)
})

test('a held key: every repeat main saw is one more character', () => {
  const t = setup()

  t.key('Backspace')
  t.key('Backspace', { isAutoRepeat: true })
  t.key('Backspace', { isAutoRepeat: true })

  for (let i = 0; i < 3; i += 1) {assert.equal(taken(t.take('\x7f')), true, `repeat ${i}`)}

  assert.equal(taken(t.take('\x7f')), false)
})

test('Enter, Backspace, Tab, Shift+Tab and Escape, with their modifiers', () => {
  const cases: [string, Record<string, unknown>, string][] = [
    ['Enter', {}, '\r'],
    ['Enter', { alt: true }, '\x1b\r'],
    ['Enter', { code: 'NumpadEnter' }, '\r'],
    ['Backspace', {}, '\x7f'],
    ['Backspace', { control: true }, '\b'],
    ['Backspace', { alt: true }, '\x1b\x7f'],
    ['Tab', {}, '\t'],
    ['Tab', { shift: true }, '\x1b[Z'],
    ['Escape', {}, '\x1b'],
    ['Escape', { alt: true }, '\x1b\x1b']
  ]

  for (const [key, more, bytes] of cases) {
    const t = setup()

    t.key(key, more)
    assert.equal(taken(t.take(bytes)), true, `${key} ${JSON.stringify(more)}`)
  }
})

test('arrows, Home and End in both cursor modes, and with modifiers', () => {
  for (const [key, final] of [['ArrowUp', 'A'], ['ArrowDown', 'B'], ['ArrowRight', 'C'], ['ArrowLeft', 'D'], ['Home', 'H'], ['End', 'F']]) {
    assert.deepEqual(keyWrites(probe(key)), [`\x1b[${final}`, `\x1bO${final}`], key)
    assert.deepEqual(keyWrites(probe(key, { control: true })), [`\x1b[1;5${final}`], `Ctrl+${key}`)
    assert.deepEqual(keyWrites(probe(key, { shift: true, alt: true })), [`\x1b[1;4${final}`], `Shift+Alt+${key}`)
  }
})

test('Insert, Delete, Page Up and Page Down', () => {
  assert.deepEqual(keyWrites(probe('Insert')), ['\x1b[2~'])
  assert.deepEqual(keyWrites(probe('Insert', { shift: true })), [], 'Shift+Insert is paste, not a key')
  assert.deepEqual(keyWrites(probe('Delete')), ['\x1b[3~'])
  assert.deepEqual(keyWrites(probe('Delete', { control: true })), ['\x1b[3;5~'])
  assert.deepEqual(keyWrites(probe('PageUp')), ['\x1b[5~'])
  assert.deepEqual(keyWrites(probe('PageDown', { control: true })), ['\x1b[6;5~'])
  assert.deepEqual(keyWrites(probe('PageUp', { shift: true })), [], 'Shift+Page Up scrolls the view')
})

test('function keys, plain and with modifiers', () => {
  assert.deepEqual(keyWrites(probe('F1')), ['\x1bOP'])
  assert.deepEqual(keyWrites(probe('F4', { shift: true })), ['\x1b[1;2S'])
  assert.deepEqual(keyWrites(probe('F5')), ['\x1b[15~'])
  assert.deepEqual(keyWrites(probe('F5', { control: true })), ['\x1b[15;5~'])
  assert.deepEqual(keyWrites(probe('F12', { alt: true, shift: true })), ['\x1b[24;4~'])
  assert.deepEqual(keyWrites(probe('F13')), [])
})

test('Ctrl with a letter, Space and the symbol keys', () => {
  assert.ok(keyWrites(probe('c', { code: 'KeyC', control: true })).includes('\x03'))
  assert.ok(keyWrites(probe(' ', { code: 'Space', control: true })).includes('\x00'))
  assert.ok(keyWrites(probe('[', { code: 'BracketLeft', control: true })).includes('\x1b'))
  assert.ok(keyWrites(probe('\\', { code: 'Backslash', control: true })).includes('\x1c'))
  assert.ok(keyWrites(probe(']', { code: 'BracketRight', control: true })).includes('\x1d'))
  assert.ok(keyWrites(probe('3', { code: 'Digit3', control: true })).includes('\x1b'))
  assert.ok(keyWrites(probe('8', { code: 'Digit8', control: true })).includes('\x7f'))
  assert.ok(keyWrites(probe('@', { code: 'Digit2', control: true, shift: true })).includes('\x00'))
  assert.ok(keyWrites(probe('_', { code: 'Minus', control: true, shift: true })).includes('\x1f'))
  assert.deepEqual(keyWrites(probe('V', { code: 'KeyV', control: true, shift: true })), [], 'Ctrl+Shift+V writes nothing as a key')
})

test('Alt with a digit, a shifted digit and a letter', () => {
  assert.ok(keyWrites(probe('1', { code: 'Digit1', alt: true })).includes('\x1b1'))
  assert.ok(keyWrites(probe('!', { code: 'Digit1', alt: true, shift: true })).includes('\x1b!'))
  assert.ok(keyWrites(probe('f', { code: 'KeyF', alt: true })).includes('\x1bf'))
  assert.ok(keyWrites(probe('F', { code: 'KeyF', alt: true, shift: true })).includes('\x1bF'))
})

test('AltGr (Ctrl+Alt on Windows) gives the character the layout makes', () => {
  const t = setup()

  t.key('@', { code: 'Digit2', control: true, alt: true })
  assert.equal(taken(t.take('@')), true)
  t.key('€', { code: 'KeyE', control: true, alt: true })
  assert.equal(taken(t.take('€')), true)
})

test('a dead key, then a letter: the composed letter, or both characters when they do not compose', () => {
  const composed = setup()

  composed.key('Dead', { code: 'Quote' })
  composed.key('é', { code: 'KeyE' })
  assert.equal(taken(composed.take('é')), true)

  const apart = setup()

  apart.key('Dead', { code: 'Quote' })
  apart.key('x', { code: 'KeyX' })
  assert.equal(taken(apart.take('´x')), true)

  const plain = setup()

  plain.key('x', { code: 'KeyX' })
  assert.equal(taken(plain.take('´x')), false, 'two characters only after a dead key')

  const notEnter = setup()

  notEnter.key('Dead', { code: 'Quote' })
  notEnter.key('x', { code: 'KeyX' })
  assert.equal(taken(notEnter.take('x\r')), false, 'a dead key never lets a control character through')
})

test('the numpad gives its characters, with Num Lock on or off', () => {
  const t = setup()

  t.key('5', { code: 'Numpad5' })
  t.key('+', { code: 'NumpadAdd' })
  t.key('ArrowUp', { code: 'Numpad8' })
  assert.equal(taken(t.take('5')), true)
  assert.equal(taken(t.take('+')), true)
  assert.equal(taken(t.take('\x1b[A')), true)
})

test('an input method: printable text up to 32 characters, or one delete; never a control character', () => {
  const t = setup()

  t.key('Process', { code: 'KeyN', isComposing: true })
  assert.equal(taken(t.take('ls\r')), false)
  assert.equal(taken(t.take('日本語')), true)
  t.key('Process', { code: 'Backspace' })
  assert.equal(taken(t.take('\x7f')), true)
  t.key('Process', { code: 'KeyA' })
  assert.equal(taken(t.take('あ'.repeat(33))), false)
})

test('modifier keys alone write nothing', () => {
  for (const key of ['Shift', 'Control', 'Alt', 'Meta', 'AltGraph', 'CapsLock', 'NumLock', 'Unidentified', 'Dead']) {
    assert.deepEqual(keyWrites(probe(key)), [], key)
  }
})

test('a reply is taken once for each question the shell asked, in its own shape', () => {
  const t = setup()

  assert.deepEqual(t.take('\x1b[3;1R'), { taken: false, keySeen: false, reason: 'no key in the last second' })
  t.judge.output('PS> \x1b[6n')
  assert.equal(taken(t.take('\x1b[3;1Rrm -rf ~\r')), false, 'a reply with more after it')
  assert.equal(taken(t.take('\x1b[3;1R')), true)
  assert.equal(taken(t.take('\x1b[3;1R')), false, 'one reply per question')
})

test('a question split across two chunks of output still counts', () => {
  const t = setup()

  t.judge.output('text\x1b[')
  t.judge.output('6n')
  assert.equal(taken(t.take('\x1b[12;40R')), true)
})

test('each kind of reply xterm.js sends, after its question', () => {
  const cases: [string, string][] = [
    ['\x1b[c', '\x1b[?1;2c'],
    ['\x1b[>c', '\x1b[>0;276;0c'],
    ['\x1b[5n', '\x1b[0n'],
    ['\x1b[?6n', '\x1b[?3;1R'],
    ['\x1b[?2004$p', '\x1b[?2004;2$y'],
    ['\x1b[14t', '\x1b[4;600;800t'],
    ['\x1b[16t', '\x1b[6;17;8t'],
    ['\x1b[18t', '\x1b[8;24;80t'],
    ['\x1b]11;?\x07', '\x1b]11;rgb:1e1e/1e1e/1e1e\x1b\\'],
    ['\x1b]4;1;?\x1b\\', '\x1b]4;1;rgb:cd/00/00\x1b\\'],
    ['\x1bP$qm\x1b\\', '\x1bP1$r0m\x1b\\']
  ]

  for (const [asked, reply] of cases) {
    const t = setup()

    assert.equal(taken(t.take(reply)), false, `${JSON.stringify(reply)} before its question`)
    t.judge.output(asked)
    assert.equal(taken(t.take(reply)), true, JSON.stringify(reply))
  }
})

test('a reply to another question is refused: it fails closed', () => {
  const t = setup()

  t.judge.output('\x1b[c')
  assert.equal(taken(t.take('\x1b[3;1R')), false)
  assert.equal(taken(t.take('\x1b[>0;276;0c')), false)
})

test('focus reports only while the shell has focus reporting on', () => {
  const t = setup()

  assert.equal(taken(t.take('\x1b[I')), false)
  t.judge.output('\x1b[?1004h')
  assert.equal(taken(t.take('\x1b[I')), true)
  assert.equal(taken(t.take('\x1b[O')), true)
  assert.equal(taken(t.take('\x1b[Ia')), false)
  t.judge.output('\x1b[?1004l')
  assert.equal(taken(t.take('\x1b[I')), false)
})

test('mouse reports only with a mouse mode on and the pointer just seen; never text', () => {
  const t = setup()

  t.mouse('mouseDown', { button: 'left' })
  assert.equal(taken(t.take('\x1b[<0;12;5M')), false, 'no mouse mode')
  t.judge.output('\x1b[?1000h\x1b[?1006h')
  assert.equal(taken(t.take('\x1b[<0;12;5M')), true)
  assert.equal(taken(t.take('\x1b[<0;12;5m\x1b[<64;3;3M')), true)
  assert.equal(taken(t.take('\x1b[M !!')), true)
  assert.equal(taken(t.take('ls\r')), false, 'a mouse never lets text through')
  t.advance(1_500)
  assert.equal(taken(t.take('\x1b[<0;12;5M')), false, 'no pointer in the last second')
})

test('the wheel on a full-screen program with no mouse mode gives arrows, and only arrows', () => {
  const t = setup()

  t.mouse('mouseWheel')
  assert.equal(taken(t.take('\x1b[A\x1b[A\x1b[A')), false, 'not on the alternate screen')
  t.judge.output('\x1b[?1049h')
  assert.equal(taken(t.take('\x1b[A\x1b[A\x1b[A')), true)
  assert.equal(taken(t.take('\x1bOB\x1bOB')), true)
  assert.equal(taken(t.take('\x1b[A\r')), false)
  t.judge.output('\x1b[?1049l')
  assert.equal(taken(t.take('\x1b[A')), false)
})

test('a full reset turns every mode off', () => {
  const t = setup()

  t.judge.output('\x1b[?1004h\x1bc')
  assert.equal(taken(t.take('\x1b[I')), false)
})

test('a refusal is logged by kind and length only, with whether a key was seen', () => {
  const lines: string[] = []
  const refusals = createRefusalLog({ log: line => lines.push(line), now: () => 0 })

  refusals.refused('3', 'whoami\r', { taken: false, keySeen: true, reason: '1 key seen, none matching (last: printable)' })
  refusals.refused('3', '\x1b[12;40R', { taken: false, keySeen: false, reason: 'no key in the last second' })
  refusals.ended('3')
  refusals.ended('4')

  assert.deepEqual(lines, [
    '[terminal-typing] #3: a write was refused: text + c0 0x0d, 7 chars (1 key seen, none matching (last: printable))',
    '[terminal-typing] #3: a write was refused: csi n;nR, 8 chars (no key in the last second)',
    '[terminal-typing] #3 ended: 2 writes refused, 1 of them with a key seen'
  ])
  assert.doesNotMatch(lines.join('\n'), /whoami|12|40/)
})

test('the refusal log holds at 20 lines in 10 seconds per terminal, then says how many it left out', () => {
  let clock = 0
  const lines: string[] = []
  const refusals = createRefusalLog({ log: line => lines.push(line), now: () => clock })
  const verdict: Verdict = { taken: false, keySeen: false, reason: 'no key in the last second' }

  for (let i = 0; i < 50; i += 1) {refusals.refused('1', 'x', verdict)}

  assert.equal(lines.length, 20)
  clock = 10_001
  refusals.refused('1', 'x', verdict)
  assert.match(lines.at(-1) ?? '', /\(no key in the last second; 30 more not logged\)$/)
})

function probe(key: string, more: Record<string, unknown> = {}) {
  return { key, code: '', alt: false, control: false, shift: false, meta: false, isAutoRepeat: false, isComposing: false, afterDead: false, at: 0, ...more }
}

test('the paste keys main takes: Ctrl+V, Ctrl+Shift+V, Shift+Insert and Cmd+V; nothing else', () => {
  assert.equal(isPasteKey(probe('v', { code: 'KeyV', control: true })), true)
  assert.equal(isPasteKey(probe('V', { code: 'KeyV', control: true, shift: true })), true)
  assert.equal(isPasteKey(probe('Insert', { code: 'Insert', shift: true })), true)
  assert.equal(isPasteKey(probe('v', { code: 'KeyV', meta: true })), true)
  assert.equal(isPasteKey(probe('v', { code: 'KeyV' })), false)
  assert.equal(isPasteKey(probe('v', { code: 'KeyV', control: true, alt: true })), false, 'AltGr+V is a character')
  assert.equal(isPasteKey(probe('Insert', { code: 'Insert' })), false)
})

test('one line is pasted as it is; nothing in it can press Enter or start an escape sequence', () => {
  assert.deepEqual(preparePaste('echo hi', false), { text: 'echo hi', cut: false, lines: 1 })
  assert.deepEqual(preparePaste('a\x1b[201~b\x03c\x7fd\x9be', false), { text: 'a[201~bcde', cut: false, lines: 1 })
  assert.deepEqual(preparePaste('a\tb', false), { text: 'a b', cut: false, lines: 1 })
  assert.deepEqual(preparePaste('echo hi\n', false), { text: 'echo hi', cut: false, lines: 1 }, 'a copied line ends in a break')
  assert.deepEqual(preparePaste('echo hi\r\n\r\n', false), { text: 'echo hi', cut: false, lines: 1 })
})

test('several lines: only the first, unless the shell asked for bracketed paste', () => {
  assert.deepEqual(preparePaste('cd x\r\nrm -rf ~\n', false), { text: 'cd x', cut: true, lines: 2 })
  assert.deepEqual(preparePaste('cd x\r\nls\n', true), { text: '\x1b[200~cd x\rls\r\x1b[201~', cut: false, lines: 2 })
  assert.deepEqual(preparePaste('a\x1b[201~\rrm\n', true), { text: '\x1b[200~a[201~\rrm\r\x1b[201~', cut: false, lines: 2 })
})

test('an empty clipboard pastes nothing; a huge one is cut at 64 KiB', () => {
  assert.deepEqual(preparePaste('', false), { text: '', cut: false, lines: 0 })
  assert.deepEqual(preparePaste('\x1b\x07', false), { text: '', cut: false, lines: 0 })

  const big = preparePaste('x'.repeat(70_000), false)

  assert.equal(big.text.length, 65_536)
  assert.equal(big.cut, true)
})

test('a setting reply carries only digits and its final, never text for the prompt line', () => {
  const t = setup()

  t.judge.output('\x1bP$qm\x1b\\\x1bP$qm\x1b\\\x1bP$q q\x1b\\')
  assert.equal(taken(t.take('\x1bP1$rrm -rf ~\x1b\\')), false)
  assert.equal(taken(t.take('\x1bP1$r0;1m\x1b\\')), true)
  assert.equal(taken(t.take('\x1bP1$r2 q\x1b\\')), true)
})

test('a version question gets no reply: xterm.js 6 sends none, so any is refused', () => {
  const t = setup()

  t.judge.output('\x1b[>0q')
  assert.equal(taken(t.take('\x1bP>|xterm.js(6.0.0)\x1b\\')), false)
})

test('an X10 mouse report carries only the bytes xterm.js encodes (32 to 255)', () => {
  const t = setup()

  t.mouse('mouseDown', { button: 'left' })
  t.judge.output('\x1b[?1000h')
  assert.equal(taken(t.take('\x1b[M !!')), true)
  assert.equal(taken(t.take('\x1b[M日本語')), false)
})
