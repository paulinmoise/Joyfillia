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
  byId('allow').click()
  assert.deepEqual(sent, [['deny', 'tok-1'], ['once', 'tok-1']])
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
