// JOYBOT: brief 308, slice 0. The development-only measure of the Owner's terminal: what the page writes with no key
// before it, and what the shell asks. It logs by kind and length, never by content, and a packaged build ignores it.
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'

import { test } from 'vitest'

import {
  createTerminalMeasure,
  shellAsked,
  TERMINAL_MEASURE_ENV,
  terminalMeasureEnabled,
  writeShape
} from './terminal-measure'

type Listener = (event: unknown, input: Record<string, unknown>) => void

function makeWindow(id: number) {
  const listeners = new Map<string, Listener[]>()

  return {
    id,
    on(name: string, listener: Listener) {
      listeners.set(name, [...(listeners.get(name) ?? []), listener])
    },
    fire(name: string, input: Record<string, unknown>) {
      for (const listener of listeners.get(name) ?? []) {listener({}, input)}
    },
    count: (name: string) => listeners.get(name)?.length ?? 0
  }
}

function setup() {
  const lines: string[] = []
  let clock = 10_000
  const measure = createTerminalMeasure({ log: line => lines.push(line), now: () => clock })

  return { lines, measure, advance: (ms: number) => void (clock += ms) }
}

test('a packaged build ignores the switch, whatever the environment says', () => {
  assert.equal(terminalMeasureEnabled({ env: { [TERMINAL_MEASURE_ENV]: '1' }, isPackaged: true }), false)
  assert.equal(terminalMeasureEnabled({ env: { [TERMINAL_MEASURE_ENV]: '1' }, isPackaged: false }), true)
})

test('the switch is off by default and on only for "1"', () => {
  assert.equal(terminalMeasureEnabled({ env: {}, isPackaged: false }), false)
  assert.equal(terminalMeasureEnabled({ env: { [TERMINAL_MEASURE_ENV]: '' }, isPackaged: false }), false)
  assert.equal(terminalMeasureEnabled({ env: { [TERMINAL_MEASURE_ENV]: 'yes' }, isPackaged: false }), false)
  assert.equal(terminalMeasureEnabled({ env: { [TERMINAL_MEASURE_ENV]: ' 1 ' }, isPackaged: false }), true)
})

test('main passes the packaged state, the one main.ts already trusts, to the switch', () => {
  const main = fs.readFileSync(path.join(__dirname, 'main.ts'), 'utf8')

  assert.match(main, /terminalMeasureEnabled\(\{ env: process\.env, isPackaged: IS_PACKAGED \}\)/)
})

test('a write is shaped by kind and length: digits and text never appear', () => {
  assert.equal(writeShape('\x1b[12;40R'), 'csi n;nR, 8 chars')
  assert.equal(writeShape('\x1b[?1;2c'), 'csi ?n;nc, 7 chars')
  assert.equal(writeShape('\x1b]11;rgb:1e1e/1e1e/1e1e\x1b\\'), 'osc 11, 25 chars')
  assert.equal(writeShape('\x1b]10;rgb:ffff/ffff/ffff\x07'), 'osc 10, 24 chars')
  assert.equal(writeShape('\x1b[<0;12;5M'), 'csi <n;n;nM, 10 chars')
  assert.equal(writeShape('\x1bOA'), 'ss3 A, 3 chars')
  assert.equal(writeShape('\x1b[I'), 'csi I, 3 chars')
  assert.equal(writeShape('whoami\r'), 'text + c0 0x0d, 7 chars')
  assert.equal(writeShape('\x1bx'), 'esc+printable, 2 chars')
  assert.equal(writeShape('\x1b[200~secret\x1b[201~'), 'csi n~ + text + csi n~, 18 chars')

  for (const shape of [writeShape('whoami\r'), writeShape('\x1b[12;40R'), writeShape('\x1b[200~secret\x1b[201~')]) {
    assert.doesNotMatch(shape, /whoami|secret|12|40/)
  }
})

test('the shell\'s queries and modes are named; plain output is not', () => {
  assert.deepEqual(shellAsked('\x1b[6n'), ['cursor position (csi 6n)'])
  assert.deepEqual(shellAsked('\x1b[c\x1b[>0c'), ['device attributes (csi c)', 'secondary device attributes (csi >0c)'])
  assert.deepEqual(shellAsked('\x1b]11;?\x07\x1b]4;1;?\x1b\\'), ['colour query (osc 11)', 'colour query (osc 4)'])
  assert.deepEqual(shellAsked('\x1b[?2004h\x1b[?1004l'), ['mode ?2004 on', 'mode ?1004 off'])
  assert.deepEqual(shellAsked('\x1b[?2026$p'), ['mode query (csi ?n$p)'])
  assert.deepEqual(shellAsked('\x1bP$qm\x1b\\'), ['setting query (dcs $q)'])
  assert.deepEqual(shellAsked('\x1b[>0q'), ['terminal version (csi >0q)'])
  assert.deepEqual(shellAsked('\x1b[14t\x1b[?u'), ['window report (csi 14t)', 'keyboard protocol query (csi ?u)'])
  assert.deepEqual(shellAsked('PS C:\\> \x1b[32mok\x1b[0m\x1b[?25l\x1b[2J'), [])
})

test('a write with no key before it is logged by shape; one after a key is not', () => {
  const { lines, measure, advance } = setup()
  const window = makeWindow(7)

  measure.watch(window)
  measure.started('uuid-a', 7, 'pwsh.exe')
  advance(120)
  measure.write('uuid-a', 7, '\x1b[3;1R')
  window.fire('before-input-event', { type: 'keyDown', key: 'a' })
  advance(30)
  measure.write('uuid-a', 7, 'a')

  assert.deepEqual(lines, [
    '[terminal-measure] T1 started (pwsh.exe)',
    '[terminal-measure] T1 +120 ms: a write with no key before it: csi n;nR, 6 chars (no key yet, no mouse in the last second)'
  ])
})

test('a key older than a second does not count, and a mouse press is named', () => {
  const { lines, measure, advance } = setup()
  const window = makeWindow(7)

  measure.watch(window)
  measure.started('uuid-a', 7, 'bash')
  window.fire('before-input-event', { type: 'keyDown', key: 'a' })
  advance(1_500)
  window.fire('input-event', { type: 'mouseDown', button: 'left' })
  measure.write('uuid-a', 7, '\x1b[<0;3;4M')

  assert.match(lines.at(-1) ?? '', /T1 \+1500 ms: a write with no key before it: csi <n;n;nM, 9 chars \(last key 1500 ms before, a mouse in the last second\)$/)
})

test('a key on another window does not count for this one', () => {
  const { lines, measure } = setup()
  const terminalWindow = makeWindow(7)
  const other = makeWindow(8)

  measure.watch(terminalWindow)
  measure.watch(other)
  measure.started('uuid-a', 7, 'cmd.exe')
  other.fire('before-input-event', { type: 'keyDown', key: 'a' })
  measure.write('uuid-a', 7, 'a')

  assert.match(lines.at(-1) ?? '', /a write with no key before it: text, 1 chars/)
})

test('a window is watched once, however many terminals it starts', () => {
  const { measure } = setup()
  const window = makeWindow(7)

  measure.watch(window)
  measure.watch(window)

  assert.equal(window.count('before-input-event'), 1)
  assert.equal(window.count('input-event'), 1)
})

test('a query split across two chunks is still named once', () => {
  const { lines, measure, advance } = setup()

  measure.started('uuid-a', 7, 'pwsh.exe')
  advance(5)
  measure.output('uuid-a', 'hello\x1b[')
  measure.output('uuid-a', '6n')

  assert.deepEqual(lines.slice(1), ['[terminal-measure] T1 +5 ms: the shell asked: cursor position (csi 6n)'])
})

test('the end of a session counts its writes with and without a key', () => {
  const { lines, measure } = setup()
  const window = makeWindow(7)

  measure.watch(window)
  measure.started('uuid-a', 7, 'pwsh.exe')
  measure.write('uuid-a', 7, '\x1b[1;1R')
  window.fire('before-input-event', { type: 'keyDown', key: 'l' })
  measure.write('uuid-a', 7, 'l')
  measure.ended('uuid-a')
  measure.ended('uuid-a')

  assert.equal(lines.at(-1), '[terminal-measure] T1 ended: 1 writes after a key, 1 with no key before it')
  assert.equal(lines.filter(line => line.includes('ended')).length, 1)
})

test('a session stops logging after its limit, and says so once', () => {
  const { lines, measure } = setup()

  measure.started('uuid-a', 7, 'pwsh.exe')

  for (let i = 0; i < 500; i += 1) {measure.write('uuid-a', 7, 'x')}

  assert.equal(lines.filter(line => line.includes('a write with no key')).length, 300)
  assert.equal(lines.filter(line => line.includes('stops logging')).length, 1)
})
