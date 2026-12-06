// JOYBOT: brief 308, slice 2. Main judges each write the page sends to the Owner's terminal: a key main saw on that
// window in the last second whose bytes it is (as xterm.js 6 writes them), or a reply to a question the shell asked,
// or a focus or mouse report the shell turned on. Everything else is refused, and logged by kind and length only.
// Keys arrive here as main's own sight of them (real-press.ts); the debugging port's keys never do (W1, 7 December).
import assert from 'node:assert/strict'

import { test } from 'vitest'

import { watchPresses } from './real-press'
import { createRefusalLog, createTypingJudge, isPasteKey, keyKind, keyWrites, preparePaste, type Verdict, WRITE_MAX, writeShape } from './terminal-typing'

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
  assert.equal(taken(t.take('\x1bOB\x1bOB')), false, 'one write per wheel event main saw (review 312, F6)')
  t.advance(20)
  t.mouse('mouseWheel')
  assert.equal(taken(t.take('\x1b[A\r')), false)
  assert.equal(taken(t.take('\x1bOB\x1bOB')), true)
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
  assert.deepEqual(preparePaste('echo hi'), { text: 'echo hi', cut: false, lines: 1 })
  assert.deepEqual(preparePaste('a\x1b[201~b\x03c\x7fd\x9be'), { text: 'abcde', cut: false, lines: 1 })
  assert.deepEqual(preparePaste('a\tb'), { text: 'a b', cut: false, lines: 1 })
  assert.deepEqual(preparePaste('echo hi\n'), { text: 'echo hi', cut: false, lines: 1 }, 'a copied line ends in a break')
  assert.deepEqual(preparePaste('echo hi\r\n\r\n'), { text: 'echo hi', cut: false, lines: 1 })
})

// Review 312, F2, and the orchestrator's ruling of 7 December: a paste is always one line, in every shell; "bracketed
// paste on" is never trusted for anything that adds a line end.
test('several lines: only the first, in every shell, and never a line end', () => {
  assert.deepEqual(preparePaste('cd x\r\nrm -rf ~\n'), { text: 'cd x', cut: true, lines: 2 })
  assert.deepEqual(preparePaste('cd x\rrm -rf ~'), { text: 'cd x', cut: true, lines: 2 })
  assert.deepEqual(preparePaste('\x1b[200~cd x\nls\x1b[201~'), { text: 'cd x', cut: true, lines: 2 })
  assert.equal(preparePaste.length, 1, 'no bracketed-paste switch to trust')
})

// Review 312, F4: what a clipboard can hold to show one command and run another, or to break a line, goes.
test('paste removes line and paragraph separators, NEL, bidi marks, zero-width signs and paste markers as text', () => {
  const hidden = ['\u2028', '\u2029', '\u0085', '\u202a', '\u202b', '\u202c', '\u202d', '\u202e', '\u2066', '\u2067', '\u2068', '\u2069', '\u200e', '\u200f', '\u200b', '\u200c', '\u200d', '\u2060', '\ufeff']

  for (const sign of hidden) {
    assert.deepEqual(preparePaste(`ls${sign}x`), { text: 'lsx', cut: false, lines: 1 }, `U+${sign.charCodeAt(0).toString(16)}`)
  }

  assert.deepEqual(preparePaste('a[200~b[201~c'), { text: 'abc', cut: false, lines: 1 })
  assert.deepEqual(preparePaste('a\u2028rm -rf ~'), { text: 'arm -rf ~', cut: false, lines: 1 }, 'never a second line either')
})

test('an empty clipboard pastes nothing; a huge one is cut at 64 KiB', () => {
  assert.deepEqual(preparePaste(''), { text: '', cut: false, lines: 0 })
  assert.deepEqual(preparePaste('\x1b\x07'), { text: '', cut: false, lines: 0 })

  const big = preparePaste('x'.repeat(70_000))

  assert.equal(big.text.length, 65_536)
  assert.equal(big.cut, true)
})

test('a setting reply carries only digits and its final, never text for the prompt line', () => {
  const t = setup()

  t.judge.output('\x1bP$qm\x1b\\\x1bP$qm\x1b\\\x1bP$q q\x1b\\')
  assert.equal(taken(t.take('\x1bP1$rrm -rf ~\x1b\\')), false)
  assert.equal(taken(t.take('\x1bP1$r0m\x1b\\')), true)
  assert.equal(taken(t.take('\x1bP1$r2 q\x1b\\')), true)
})

test('a version question gets no reply: xterm.js 6 sends none, so any is refused', () => {
  const t = setup()

  t.judge.output('\x1b[>0q')
  assert.equal(taken(t.take('\x1bP>|xterm.js(6.0.0)\x1b\\')), false)
})

// Review 312, F1: the X10 form carries free bytes; a script put `echo PWNED` on a real readline line with it.
test('the reviewer\'s F1 probe: X10 mouse reports are refused, whatever the mode and the pointer', () => {
  const t = setup()

  t.judge.output('\x1b[?1000h')
  t.mouse('mouseMove')
  assert.equal(taken(t.take('\x1b[Mech \x1b[Mo P\x1b[MWNE\x1b[MD')), false)
  t.judge.output('\x1b[?1006h')
  t.mouse('mouseDown', { button: 'left' })
  assert.equal(taken(t.take('\x1b[M !!')), false)
  assert.equal(taken(t.take('\x1b[<0;12;5M')), true, 'the SGR form, digits only, still goes')
})

test('an SGR mouse report needs SGR mode itself, and bounded digits', () => {
  const t = setup()

  t.mouse('mouseDown', { button: 'left' })
  t.judge.output('\x1b[?1000h')
  assert.equal(taken(t.take('\x1b[<0;12;5M')), false, 'no ?1006: xterm.js would not send this form')
  t.judge.output('\x1b[?1006h')
  assert.equal(taken(t.take('\x1b[<0;12;5M')), true)
  assert.equal(taken(t.take('\x1b[<0;123456;5M')), false)
  assert.equal(taken(t.take('\x1b[<1234;1;5M')), false)
  assert.equal(taken(t.take('\x1b[<0;1;5Mx')), false)
})

// Review 312, F5: each reply shape is pinned, so a rule that takes "any text" fails here.
test('each reply shape refuses a look-alike that carries text', () => {
  const cases: [string, string, string[]][] = [
    ['cursor', '\x1b[6n', ['\x1b[3;xR', 'whoami', '\x1b[3;1;5R']],
    ['status', '\x1b[5n', ['\x1b[1n', 'whoami', '\x1b[0nx']],
    ['da1', '\x1b[c', ['\x1b[?1;xc', 'whoami', '\x1b[1;2c']],
    ['da2', '\x1b[>c', ['\x1b[>0;x;0c', 'whoami', '\x1b[?0c']],
    ['mode', '\x1b[?2004$p', ['\x1b[?2004;x$y', 'whoami', '\x1b[?2004;12$y']],
    ['window', '\x1b[18t', ['\x1b[8;x;80t', 'whoami', '\x1b[8;24;80;1t']],
    ['keyboard', '\x1b[?u', ['\x1b[?xu', 'whoami', '\x1b[?1234u']],
    ['colour', '\x1b]11;?\x07', ['\x1b]11;rgb:zz/00/00\x07', 'whoami', '\x1b]11;rgb:00/00/00\x07x']],
    ['setting', '\x1bP$qm\x1b\\', ['\x1bP1$rx;m\x1b\\', 'whoami', '\x1bP2$r0m\x1b\\']]
  ]

  for (const [name, asked, lookAlikes] of cases) {
    const t = setup()

    t.judge.output(asked)

    for (const lookAlike of lookAlikes) {
      assert.equal(taken(t.take(lookAlike)), false, `${name}: ${JSON.stringify(lookAlike)}`)
    }
  }
})

test('at most 16 questions of a kind wait for replies', () => {
  const t = setup()

  t.judge.output('\x1b[6n'.repeat(20))

  let replies = 0

  for (let i = 0; i < 20; i += 1) {
    replies += taken(t.take('\x1b[1;1R')) ? 1 : 0
  }

  assert.equal(replies, 16)
})

test('a question waits 10 seconds for its reply, no longer', () => {
  const t = setup()

  t.judge.output('\x1b[6n\x1b[6n')
  t.advance(10_000)
  assert.equal(taken(t.take('\x1b[1;1R')), true)
  t.advance(1)
  assert.equal(taken(t.take('\x1b[1;1R')), false)
})

test('one wheel gives at most 100 arrows in one write', () => {
  const t = setup()

  t.judge.output('\x1b[?1049h')
  t.mouse('mouseWheel')
  assert.equal(taken(t.take('\x1b[A'.repeat(101))), false)
  assert.equal(taken(t.take('\x1b[A'.repeat(100))), true)
})

test('wheel arrows not spent when the screen changes are dropped', () => {
  const t = setup()

  t.judge.output('\x1b[?1049h')
  t.mouse('mouseWheel')
  t.advance(10)
  t.judge.output('\x1b[?1049l\x1b[?1049h')
  assert.equal(taken(t.take('\x1b[A')), false)
})

test('a dead key\'s next key writes at most two characters', () => {
  const t = setup()

  t.key('Dead', { code: 'Quote' })
  t.key('x', { code: 'KeyX' })
  assert.equal(taken(t.take('´xy')), false)
  assert.equal(taken(t.take('´x')), true)
})

test('Enter releases only its own byte, never a longer write that ends in it', () => {
  const t = setup()

  t.key('Enter', { code: 'Enter' })
  assert.equal(taken(t.take('whoami\r')), false)
  assert.equal(taken(t.take('\n')), false)
  assert.equal(taken(t.take('\r')), true)
})

test('an input method never lets a line or paragraph separator, or a hidden sign, through', () => {
  for (const sign of ['\u2028', '\u2029', '\u0085', '\u202e', '\u200b', '\ufeff']) {
    const t = setup()

    t.key('Process', { code: 'KeyA' })
    assert.equal(taken(t.take(`ls${sign}`)), false, `U+${sign.charCodeAt(0).toString(16)}`)
  }
})

// Review 312, F8: a page cannot stall main or flood the log.
test('a write longer than 4096 characters is refused before it is judged, and its log line stays short', () => {
  const t = setup()

  t.key('Process', { code: 'KeyA' })
  assert.deepEqual(t.take('a'.repeat(WRITE_MAX + 1)), { taken: false, keySeen: false, reason: `longer than ${WRITE_MAX} chars` })

  const lines: string[] = []
  const refusals = createRefusalLog({ log: line => lines.push(line), now: () => 0 })

  refusals.refused('1', `\x1b[${'1;'.repeat(100_000)}${'!'.repeat(100_000)}m`, { taken: false, keySeen: false, reason: 'x'.repeat(10_000) })
  assert.ok(lines[0]!.length <= 400, `${lines[0]!.length} chars`)
  assert.ok(writeShape('\x1b]' + '9'.repeat(100_000) + ';x\x07').length <= 200)
})

test('a key the table does not name is logged as "other key", never by its text', () => {
  assert.equal(keyKind(probe('hunter2!')), 'other key')
  assert.equal(keyKind(probe('ArrowUp', { control: true })), 'Ctrl+ArrowUp')
  assert.equal(keyKind(probe('é')), 'printable')
})

// --- Send-back 2: review 313 ---------------------------------------------------------------------------------------

// Review 313, N1: cleaning was quadratic on nested markers (160 KB took 2.9 s, main frozen). The paste is cut to its
// first line and to 64 KiB before it is cleaned, and the cleaning reads each sign once.
test('a 1 MB clipboard of nested paste markers is prepared in well under a second', () => {
  const nested = '[20'.repeat(200_000) + '0~'.repeat(200_000)
  const manyLines = '\n'.repeat(1_000_000) + 'echo hi'
  const started = performance.now()
  const one = preparePaste(nested)
  const two = preparePaste(manyLines)
  const took = performance.now() - started

  assert.ok(took < 250, `took ${Math.round(took)} ms`)
  assert.equal(one.text.length <= 65_536, true)
  assert.equal(one.cut, true)
  assert.deepEqual(two, { text: 'echo hi', cut: false, lines: 1 })
})

test('nested markers within the first line all go, in the one pass', () => {
  assert.deepEqual(preparePaste('a[20[201~1~b'), { text: 'ab', cut: false, lines: 1 })
  assert.deepEqual(preparePaste(`x${'[20'.repeat(1_000)}${'0~'.repeat(1_000)}y`), { text: 'xy', cut: false, lines: 1 })
})

// Review 313, N3: a clipboard whose first line is blank pasted nothing and showed the note.
test('leading blank lines are skipped: the paste is the first line with something in it', () => {
  assert.deepEqual(preparePaste('\necho hi'), { text: 'echo hi', cut: false, lines: 1 })
  assert.deepEqual(preparePaste('\r\n   \r\n​\t\n\x1b[200~\necho hi\n'), { text: 'echo hi', cut: false, lines: 1 })
  assert.deepEqual(preparePaste('\n\necho hi\n\nls\n'), { text: 'echo hi', cut: true, lines: 2 })
  assert.deepEqual(preparePaste('echo hi\n  \n​\n'), { text: 'echo hi', cut: false, lines: 1 }, 'no note for blank lines after')
  assert.deepEqual(preparePaste('\n \n'), { text: '', cut: false, lines: 0 })
})

// Review 313, N4: every bound on what reaches the shell with no key is pinned here.
test('the setting reply is one of the six xterm.js 6 sends, with its own final byte (InputHandler.ts, DECRQSS)', () => {
  const sent = ['\x1bP1$r0"q\x1b\\', '\x1bP1$r61;1"p\x1b\\', '\x1bP1$r1;24r\x1b\\', '\x1bP1$r0m\x1b\\', '\x1bP1$r2 q\x1b\\', '\x1bP0$r\x1b\\']

  const never = [
    '\x1bP1$r0~\x1b\\', '\x1bP1$r0x\x1b\\', '\x1bP1$r0mm\x1b\\', '\x1bP1$r0;1m\x1b\\', '\x1bP0$r0m\x1b\\', '\x1bP1$r\x1b\\',
    '\x1bP1$r123456;1r\x1b\\', '\x1bP1$r1;1;1r\x1b\\', '\x1bP1$r22 q\x1b\\', '\x1bP1$r0 q q\x1b\\', '\x1bP1$r2"q\x1b\\'
  ]

  for (const reply of sent) {
    const t = setup()

    t.judge.output('\x1bP$qm\x1b\\')
    assert.equal(taken(t.take(reply)), true, JSON.stringify(reply))
  }

  for (const reply of never) {
    const t = setup()

    t.judge.output('\x1bP$qm\x1b\\')
    assert.equal(taken(t.take(reply)), false, JSON.stringify(reply))
  }
})

test('a cursor reply has at most 5 digits a number; a DA1 reply at most 32 signs', () => {
  const cases: [string, string, boolean][] = [
    ['\x1b[6n', '\x1b[12345;1R', true],
    ['\x1b[6n', '\x1b[123456;1R', false],
    ['\x1b[6n', '\x1b[1;123456R', false],
    ['\x1b[c', `\x1b[?${'1;'.repeat(15)}12c`, true],
    ['\x1b[c', `\x1b[?${'1;'.repeat(16)}1c`, false]
  ]

  for (const [asked, reply, ok] of cases) {
    const t = setup()

    t.judge.output(asked)
    assert.equal(taken(t.take(reply)), ok, JSON.stringify(reply))
  }
})

test('SGR mode alone is not a mouse mode: with no ?9, ?1000, ?1002 or ?1003 no report goes', () => {
  const t = setup()

  t.mouse('mouseDown', { button: 'left' })
  t.judge.output('\x1b[?1006h')
  assert.equal(taken(t.take('\x1b[<0;12;5M')), false)
  t.judge.output('\x1b[?1002h')
  assert.equal(taken(t.take('\x1b[<0;12;5M')), true)
})

test('at most 64 mouse reports in one write', () => {
  const t = setup()

  t.mouse('mouseDown', { button: 'left' })
  t.judge.output('\x1b[?1003h\x1b[?1006h')
  assert.equal(taken(t.take('\x1b[<35;1;1M'.repeat(64))), true)
  assert.equal(taken(t.take('\x1b[<35;1;1M'.repeat(65))), false)
})

test('wheel arrows: up and down only, from a wheel turn of the last second, never from a move', () => {
  const t = setup()

  t.judge.output('\x1b[?1049h')
  t.mouse('mouseMove')
  assert.equal(taken(t.take('\x1b[A')), false, 'a move is not a wheel turn')
  t.advance(20)
  t.mouse('mouseWheel')
  assert.equal(taken(t.take('\x1b[C')), false)
  assert.equal(taken(t.take('\x1bOD')), false)
  assert.equal(taken(t.take('\x1b[Z')), false)
  t.advance(1_001)
  assert.equal(taken(t.take('\x1b[A')), false, 'the turn is older than a second')
})

test('focus reporting takes only ESC [ I and ESC [ O', () => {
  const t = setup()

  t.judge.output('\x1b[?1004h')

  for (const other of ['\x1b[Z', '\x1b[J', '\x1b[i', '\x1b[0I']) {
    assert.equal(taken(t.take(other)), false, JSON.stringify(other))
  }
})

test('a write longer than 4,096 signs is refused before it is judged', () => {
  const t = setup()

  t.judge.output('\x1b[?1049h')
  t.mouse('mouseWheel')
  assert.deepEqual(t.take('x'.repeat(4_097)), { taken: false, keySeen: false, reason: 'longer than 4096 chars' })
  assert.equal(WRITE_MAX, 4_096)
})
