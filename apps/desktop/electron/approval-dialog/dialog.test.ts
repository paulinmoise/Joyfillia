// @vitest-environment jsdom
// JOYBOT: brief 282, slice 2. The Approval window's page fills itself with main's words as text only.
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'

import { beforeEach, test } from 'vitest'

import type { DialogWords } from '../approval-words'
import { MOST_SHOWN } from '../visible-text'

import { render } from './dialog'

const words = (over: Partial<DialogWords> = {}): DialogWords => ({
  badge: 'Needs your answer', title: 'Frank asks to run a command', plain: 'Frank is waiting. Nothing happens until you choose.',
  who: 'Frank', whatTitle: 'Delete in root path', whatDetail: '', commandLabel: 'The command, as Frank wrote it',
  command: 'rm -rf C:\\Users\\Moses\\Documents\\old-site', more: '', cannotAllow: '', note: 'This window is Joyfillia\'s own. An Agent cannot press it.',
  deny: 'Don\'t allow', allow: 'Allow this once', allowKey: 'Alt+A', showWhole: 'Show the whole command', whole: '',
  wholeLabel: 'The whole command, as it runs', refusal: '', ...over
})

beforeEach(() => {
  const html = fs.readFileSync(path.join(__dirname, 'index.html'), 'utf8')

  document.documentElement.innerHTML = html.replace(/^[\s\S]*?<html[^>]*>/i, '').replace(/<\/html>[\s\S]*$/i, '')
})

const byId = (id: string) => document.getElementById(id) as HTMLElement

test('the page shows main\'s words, each as text: markup in a card is shown, never run', () => {
  const sent: unknown[][] = []

  render(document, { token: 't', words: words({ title: '<img src=x onerror="window.ran=1">', command: '<b>bold</b>' }) }, { answer: (...args) => { sent.push(args) } })

  assert.equal(byId('title').textContent, '<img src=x onerror="window.ran=1">')
  assert.equal(document.querySelectorAll('img, b').length, 0)
  assert.equal(byId('command').textContent, '<b>bold</b>')
  assert.equal(byId('badge').textContent, 'Needs your answer')
  assert.equal(byId('who').textContent, 'Frank')
  assert.equal(byId('initial').textContent, 'F')
  assert.equal(byId('deny').textContent, 'Don\'t allow')
  assert.equal(byId('allow-label').textContent, 'Allow this once')
  assert.equal(byId('allow-key').textContent, 'Alt+A')
  assert.equal(byId('note').textContent, 'This window is Joyfillia\'s own. An Agent cannot press it.')
  assert.equal(byId('more').hidden, true)
  assert.equal(byId('what-detail').hidden, true)
})

test('signs that hide or turn text are shown as boxed codes', () => {
  render(document, { token: 't', words: words({ command: 'echo \u202Etxt.exe\tx', who: 'Fr\u200Bank' }) }, { answer: () => {} })

  const signs = [...byId('command').querySelectorAll('.sign')].map(sign => sign.textContent)

  assert.deepEqual(signs, ['U+202E', '⇥'])
  assert.equal(byId('command').textContent, 'echo U+202Etxt.exe⇥x')
  assert.deepEqual([...byId('who').querySelectorAll('.sign')].map(sign => sign.textContent), ['U+200B'])
})

test('a long command is cut with a way to see all of it in the window', () => {
  const long = `rm ${'x'.repeat(MOST_SHOWN + 50)} tail-end`

  render(document, { token: 't', words: words({ command: long }) }, { answer: () => {} })
  assert.ok(!byId('command').textContent?.includes('tail-end'))
  assert.equal(byId('show-whole').hidden, false)
  assert.equal(byId('show-whole').textContent, 'Show the whole command')
  byId('show-whole').click()
  assert.ok(byId('command').textContent?.endsWith('tail-end'))
  assert.equal(byId('show-whole').hidden, true)
})

test('a launcher line: the Agent\'s typed command first; "Show the whole command" opens the whole line under its own words', () => {
  const line = '# The command as the Agent typed it.\n# rm -rf x\nJOYFILLIA_COMMAND_B64=cm0gLXJmIHg= JOYFILLIA_LOW_HOME=low launch'

  render(document, { token: 't', words: words({ command: 'rm -rf x', whole: line }) }, { answer: () => {} })
  assert.equal(byId('command-label').textContent, 'The command, as Frank wrote it')
  assert.equal(byId('command').textContent, 'rm -rf x')
  assert.equal(byId('show-whole').hidden, false)
  byId('show-whole').click()
  assert.equal(byId('command-label').textContent, 'The whole command, as it runs')
  assert.equal(byId('command').textContent, line.replaceAll('\n', '\u21b5'))
  assert.equal(byId('show-whole').hidden, true)
})

test('the buttons ask main for an answer with this showing\'s token; focus starts on the text, not a button', () => {
  const sent: unknown[][] = []

  render(document, { token: 'tok-1', words: words({ more: '2 more are waiting' }) }, { answer: (...args) => { sent.push(args) } })
  assert.equal(document.activeElement, byId('card'))
  assert.equal(byId('more').textContent, '2 more are waiting')
  byId('deny').click()
  // A click no pointer made is sent as what it is, and main refuses it (slice 3, send-back 1).
  byId('allow').click()
  assert.deepEqual(sent, [['deny', 'tok-1'], ['once', 'tok-1', 'untrusted']])
})

test('a card that may not be allowed says so, and its Allow cannot be pressed', () => {
  const sent: unknown[][] = []

  render(document, { token: 't', words: words({ cannotAllow: 'Joyfillia does not allow this from its window.' }) }, { answer: (...args) => { sent.push(args) } })
  assert.equal(byId('cannot').hidden, false)
  assert.equal(byId('cannot').textContent, 'Joyfillia does not allow this from its window.')
  assert.equal((byId('allow') as HTMLButtonElement).disabled, true)
  byId('allow').click()
  assert.deepEqual(sent, [])
})

test('no card to show: the page shows nothing to press', () => {
  render(document, null, { answer: () => {} })
  assert.equal(byId('card').hidden, true)
})

test('a yes main could not send yet says why, and Allow stays on', () => {
  render(document, { token: 't', words: words({ refusal: 'Joyfillia is still setting up. Try again in a moment.' }) }, { answer: () => {} })
  assert.equal(byId('cannot').textContent, 'Joyfillia is still setting up. Try again in a moment.')
  assert.equal(byId('cannot').hidden, false)
  assert.equal((byId('allow') as HTMLButtonElement).disabled, false)
})

// Brief 282, slice 3, send-back 1: two allows nobody pressed. The page answers "once" only for a click a pointer made on
// Allow in this showing: trusted, `detail > 0`, a pointer down and up on the button. Anything else goes to main named
// for what it is, and main refuses it; the keyboard's only road to a yes is main's Alt+A.

const pointer = (target: HTMLElement, type: 'pointerdown' | 'pointerup', id = 1, button = 0) => {
  const event = new MouseEvent(type, { bubbles: true, cancelable: true, button })

  Object.defineProperty(event, 'pointerId', { value: id })
  target.dispatchEvent(event)
}

const click = (target: HTMLElement, detail: number) => target.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, detail }))

/** The page as a browser runs it, where a person's acts are trusted events (jsdom's are not). */
const asTrusted = (sent: unknown[][], over: Partial<DialogWords> = {}) =>
  render(document, { token: 'tok', words: words(over) }, { answer: (...args) => { sent.push(args) } }, () => true)

test('a pointer pressed and let go on Allow, then its click: "once", said to come from a pointer', () => {
  const sent: unknown[][] = []

  asTrusted(sent)
  pointer(byId('allow'), 'pointerdown')
  pointer(byId('allow'), 'pointerup')
  click(byId('allow'), 1)
  assert.deepEqual(sent, [['once', 'tok', 'pointer']])
  // That press is spent: a second click without a new press is not one.
  click(byId('allow'), 1)
  assert.deepEqual(sent.at(-1), ['once', 'tok', 'no-press'])
})

test('a click a key made (detail 0), a click with no press on Allow, or an untrusted one is never "pointer"', () => {
  const sent: unknown[][] = []

  asTrusted(sent)
  // The keyboard: Space or Enter on a focused button clicks with detail 0.
  click(byId('allow'), 0)
  // Pressed elsewhere, let go on Allow; or pressed on Allow, let go elsewhere; or another pointer let go.
  pointer(byId('deny'), 'pointerdown')
  pointer(byId('allow'), 'pointerup')
  click(byId('allow'), 1)
  pointer(byId('allow'), 'pointerdown')
  pointer(byId('card'), 'pointerup')
  click(byId('allow'), 1)
  pointer(byId('allow'), 'pointerdown', 1)
  pointer(byId('allow'), 'pointerup', 2)
  click(byId('allow'), 1)
  // Not the main button.
  pointer(byId('allow'), 'pointerdown', 1, 2)
  pointer(byId('allow'), 'pointerup', 1, 2)
  click(byId('allow'), 1)
  assert.deepEqual(sent.map(args => args[2]), ['keyboard', 'no-press', 'no-press', 'no-press', 'no-press'])

  const untrusted: unknown[][] = []

  render(document, { token: 'tok', words: words() }, { answer: (...args) => { untrusted.push(args) } }, () => false)
  pointer(byId('allow'), 'pointerdown')
  pointer(byId('allow'), 'pointerup')
  click(byId('allow'), 1)
  assert.deepEqual(untrusted, [['once', 'tok', 'untrusted']])
})

test('a press from before the page was shown again does not count: a reload is a new showing', () => {
  const sent: unknown[][] = []

  asTrusted(sent)
  pointer(byId('allow'), 'pointerdown')
  pointer(byId('allow'), 'pointerup')
  // main shows the card again (a new token): the page is loaded anew.
  document.documentElement.innerHTML = fs.readFileSync(path.join(__dirname, 'index.html'), 'utf8').replace(/^[\s\S]*?<html[^>]*>/i, '').replace(/<\/html>[\s\S]*$/i, '')
  asTrusted(sent)
  click(byId('allow'), 1)
  assert.deepEqual(sent, [['once', 'tok', 'no-press']])
})

test('no button can hold the focus: none is in the tab order, a press does not move the focus, and the text holds it', () => {
  const sent: unknown[][] = []

  asTrusted(sent)
  assert.equal(document.activeElement, byId('card'))

  for (const id of ['deny', 'allow']) {
    assert.equal(byId(id).tabIndex, -1, id)
    const down = new MouseEvent('mousedown', { bubbles: true, cancelable: true, button: 0 })

    byId(id).dispatchEvent(down)
    assert.equal(down.defaultPrevented, true, `${id}: a press keeps the focus on the text`)
  }
})
