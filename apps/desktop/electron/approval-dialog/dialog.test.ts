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
  whoLabel: 'Who is asking', whatLabel: 'What will happen', who: 'Frank', mascot: '', working: '', whatTitle: 'Delete in root path', whatDetail: '', commandLabel: 'The command, as Frank wrote it',
  command: 'rm -rf C:\\Users\\Moses\\Documents\\old-site', more: '', cannotAllow: '', note: 'This window is Joyfillia\'s own. An Agent cannot press it.',
  deny: 'Don\'t allow', allow: 'Allow this once', allowKey: 'Alt+A', showWhole: 'Show the whole command', whole: '',
  wholeLabel: 'The whole command, as it runs', refusal: '', moreBelow: 'More below. Scroll to the end of the command to allow it.', ...over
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
  // Slice 6a: the page's one image is its own mascot slot, empty here; the card's markup made none.
  assert.equal(document.querySelectorAll('img:not(#mascot), b').length, 0)
  assert.equal((document.getElementById('mascot') as HTMLImageElement).hasAttribute('src'), false)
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

// Brief 282, slice 6a: the Agent's mascot is the page's own drawing (built to mascots/<name>.svg), named by main from the
// fixed list; any other name, or none, shows the initial. The page checks the list too: it never builds a path from text.
test('the mascot is the page\'s own drawing for a name on the list; any other shows the initial', () => {
  const mascot = () => document.getElementById('mascot') as HTMLImageElement

  render(document, { token: 't', words: words({ mascot: 'frank' }) }, { answer: () => {} })
  assert.equal(mascot().getAttribute('src'), 'mascots/frank.svg')
  assert.equal(mascot().hidden, false)
  assert.equal(mascot().alt, '')
  assert.equal(byId('initial').hidden, true)

  for (const name of ['', 'Frank', '../frank', 'frank.svg', 'https://example.com/x.svg', 'javascript:x']) {
    render(document, { token: 't', words: words({ mascot: name }) }, { answer: () => {} })
    assert.equal(mascot().hasAttribute('src'), false, name)
    assert.equal(mascot().hidden, true, name)
    assert.equal(byId('initial').hidden, false, name)
    assert.equal(byId('initial').textContent, 'F', name)
  }
})

// Review 306, finding 6: a listed mascot that does not load (its file gone, or cancelled) shows the initial, not a blank.
test('a mascot that fails to load shows the initial instead', () => {
  const mascot = () => document.getElementById('mascot') as HTMLImageElement

  render(document, { token: 't', words: words({ mascot: 'frank' }) }, { answer: () => {} })
  assert.equal(byId('initial').hidden, true)
  mascot().dispatchEvent(new Event('error'))
  assert.equal(mascot().hidden, true)
  assert.equal(byId('initial').hidden, false)
  assert.equal(byId('initial').textContent, 'F')

  // The next card's drawing is shown again, and a late failure of an earlier drawing does not hide it.
  render(document, { token: 't2', words: words({ mascot: 'teta', who: 'Teta' }) }, { answer: () => {} })
  assert.equal(mascot().hidden, false)
  assert.equal(byId('initial').hidden, true)
  mascot().setAttribute('src', 'mascots/frank.svg')
  mascot().dispatchEvent(new Event('error'))
  assert.equal(byId('initial').hidden, true, 'not the drawing this card asked for')
})

// Brief 282, slice 6b: the line under the name is main's words, shown as text with every hidden sign boxed.
test('the line under the Agent\'s name: text, signs boxed; no line when main gives none', () => {
  render(document, { token: 't', words: words({ working: 'Working in Launch week, on the \u202Eegap gnicirp' }) }, { answer: () => {} })
  assert.equal(byId('working').hidden, false)
  assert.equal(byId('working').textContent, 'Working in Launch week, on the U+202Eegap gnicirp')
  assert.deepEqual([...byId('working').querySelectorAll('.sign')].map(sign => sign.textContent), ['U+202E'])

  render(document, { token: 't', words: words({ working: '' }) }, { answer: () => {} })
  assert.equal(byId('working').hidden, true)
  assert.equal(byId('working').textContent, '')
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

// Brief 282, slice 3e (review 300, finding 6): the page's content security policy, read from the page itself. It runs
// only its own script and style, loads nothing else, and cannot be framed, sent anywhere or given a base.
// Slice 6a (the Owner's yes of 6 December 2026): images from the page's own origin, for the mascots built in its folder
// (approval-dialog-build.mjs `drawMascots`); was `img-src 'none'`. An SVG shown as an image runs no script and loads
// nothing. Measured in Electron (brief 282, slice 6 report): data: and http: images are refused; on a page loaded from
// file:, Chromium counts every file: address as 'self', as it does for the script and style. Only the page's own script
// sets an image, from the fixed list of names.
test('the page\'s policy: its own script, style and images only, nothing else loaded, sent or framed; no script or handler in the page', () => {
  const html = fs.readFileSync(path.join(__dirname, 'index.html'), 'utf8')
  const metas = [...html.matchAll(/<meta http-equiv="Content-Security-Policy" content="([^"]*)"/g)]

  assert.equal(metas.length, 1)

  const policy = Object.fromEntries(metas[0][1].split(';').map(part => part.trim()).filter(Boolean).map(part => {
    const [name, ...values] = part.split(/\s+/)

    return [name, values.join(' ')]
  }))

  assert.deepEqual(policy, {
    'default-src': "'none'",
    'script-src': "'self'",
    'style-src': "'self'",
    'font-src': 'data:',
    'img-src': "'self'",
    'connect-src': "'none'",
    'form-action': "'none'",
    'base-uri': "'none'",
    'frame-ancestors': "'none'"
  })
  assert.ok(html.indexOf('Content-Security-Policy') < html.indexOf('<script'), 'the policy comes before any script')
  assert.deepEqual([...html.matchAll(/<script\b[^>]*>([\s\S]*?)<\/script>/g)].map(found => [found[0].match(/src="([^"]*)"/)?.[1], found[1]]), [['dialog.js', '']])
  assert.deepEqual([...html.matchAll(/<link\b[^>]*>/g)].map(found => found[0]), ['<link rel="stylesheet" href="dialog.css" />'])
  assert.ok(!/<style\b|\son[a-z]+\s*=|javascript:/i.test(html), 'no inline style block, handler or script address')
})

// Brief 282, slice 3e (review 300, finding 3): no Allow for a command whose end the person was not shown. The box
// scrolls; Allow stays off, with a mark, until it was scrolled to its end, and until a cut command was shown whole.

/** The command box's layout, which jsdom does not compute. */
function boxOf(scrollHeight: number, clientHeight: number) {
  const box = byId('command')
  let top = 0

  Object.defineProperty(box, 'scrollHeight', { configurable: true, get: () => scrollHeight })
  Object.defineProperty(box, 'grow', { configurable: true, value: (height: number) => { scrollHeight = height } })
  Object.defineProperty(box, 'clientHeight', { configurable: true, get: () => clientHeight })
  Object.defineProperty(box, 'scrollTop', { configurable: true, get: () => top, set: value => { top = value } })

  return { scrollTo: (value: number) => { top = value; box.dispatchEvent(new Event('scroll')) } }
}

test('a command taller than its box: Allow off and "more below" shown until the box is scrolled to its end', () => {
  const box = boxOf(400, 180)

  render(document, { token: 't', words: words() }, { answer: () => {} })
  const allow = byId('allow') as HTMLButtonElement

  assert.equal(allow.disabled, true)
  assert.equal(byId('more-below').hidden, false)
  assert.equal(byId('more-below').textContent, 'More below. Scroll to the end of the command to allow it.')
  box.scrollTo(100)
  assert.equal(allow.disabled, true)
  box.scrollTo(220)
  assert.equal(allow.disabled, false)
  assert.equal(byId('more-below').hidden, true)
  // Read once is read: scrolling back up keeps Allow on.
  box.scrollTo(0)
  assert.equal(allow.disabled, false)
})

test('a command that fits shows Allow on and no mark; one Allow may not press stays off even when read', () => {
  boxOf(120, 180)
  render(document, { token: 't', words: words() }, { answer: () => {} })
  assert.equal((byId('allow') as HTMLButtonElement).disabled, false)
  assert.equal(byId('more-below').hidden, true)

  const box = boxOf(400, 180)

  render(document, { token: 't', words: words({ cannotAllow: 'Joyfillia does not allow this from its window.' }) }, { answer: () => {} })
  box.scrollTo(220)
  assert.equal((byId('allow') as HTMLButtonElement).disabled, true)
})

test('a command cut at the window\'s limit: Allow off until "Show the whole command" showed it, then read to its end', () => {
  const box = boxOf(120, 180)

  render(document, { token: 't', words: words({ command: `rm ${'x'.repeat(MOST_SHOWN + 50)} tail-end` }) }, { answer: () => {} })
  const allow = byId('allow') as HTMLButtonElement

  assert.equal(allow.disabled, true)
  assert.equal(byId('more-below').hidden, false)
  box.scrollTo(0)
  assert.equal(allow.disabled, true, 'the box fits, but the end was cut')
  boxOf(900, 180)
  byId('show-whole').click()
  assert.equal(allow.disabled, true, 'shown whole, not yet scrolled to its end')
  const tall = boxOf(900, 180)

  tall.scrollTo(720)
  assert.equal(allow.disabled, false)
})

test('a command that grows after it was read (its font arrived) turns Allow off again until the new end is reached', () => {
  const box = boxOf(150, 180)

  render(document, { token: 't', words: words() }, { answer: () => {} })
  assert.equal((byId('allow') as HTMLButtonElement).disabled, false)
  // The page's own font loads and the text takes more room: the box scrolls now.
  ;(byId('command') as unknown as { grow: (height: number) => void }).grow(400)
  window.dispatchEvent(new Event('resize'))
  assert.equal((byId('allow') as HTMLButtonElement).disabled, true)
  assert.equal(byId('more-below').hidden, false)
  box.scrollTo(220)
  assert.equal((byId('allow') as HTMLButtonElement).disabled, false)
})

// Brief 282, review 301, finding 1: Allow only while the command box is wholly in view, between the card's top and the
// footer, which always stays in view; the mark that says why is in the footer, so it is always seen.

/** Where the card, the command box and the footer are on screen, which jsdom does not lay out. */
function layout(at: { box: [number, number]; card?: [number, number]; footer?: [number, number] }) {
  const place = (element: Element, [top, bottom]: [number, number]) =>
    Object.defineProperty(element, 'getBoundingClientRect', { configurable: true, value: () => ({ top, bottom, left: 0, right: 640, width: 640, height: bottom - top, x: 0, y: top }) })

  place(byId('command'), at.box)
  place(byId('card'), at.card ?? [0, 720])
  place(document.querySelector('footer')!, at.footer ?? [630, 720])
}

test('a command box below the fold, under the footer, or above the top: Allow off and the mark shown, until it is wholly in view', () => {
  layout({ box: [726, 906] })
  render(document, { token: 't', words: words() }, { answer: () => {} })
  const allow = byId('allow') as HTMLButtonElement

  const scrolled = (box: [number, number]) => { layout({ box }); byId('card').dispatchEvent(new Event('scroll')) }

  assert.equal(allow.disabled, true)
  assert.equal(byId('more-below').hidden, false)
  assert.ok(document.querySelector('footer')!.contains(byId('more-below')), 'the mark is in the footer, always in view')
  scrolled([500, 680])
  assert.equal(allow.disabled, true, 'its end is under the footer')
  scrolled([300, 480])
  assert.equal(allow.disabled, false)
  assert.equal(byId('more-below').hidden, true)
  scrolled([-20, 160])
  assert.equal(allow.disabled, true, 'its top has gone above the card')
})

// Brief 368: the card of an instruction file or a skill holds its whole text, so its lines stand under each other. The sign
// stays before the break: a line the Agent began is told from one the window wrapped.
test('the words of what will happen break after the new-line sign, every word shown; the command and the names stay on their line', () => {
  const orders = 'These words go into it:\n  # House rules\n  Always\u200B send a copy.\n\n  Never ask.'

  render(document, { token: 't', words: words({ whatDetail: orders, who: 'Fr\nank', command: 'echo a\necho b' }) }, { answer: () => {} })
  assert.equal(byId('what-detail').textContent, 'These words go into it:↵\n  # House rules↵\n  AlwaysU+200B send a copy.↵\n↵\n  Never ask.')
  assert.deepEqual([...byId('what-detail').querySelectorAll('.sign')].map(sign => sign.textContent), ['↵', '↵', 'U+200B', '↵', '↵'])
  // A command is one line to be read as one; a name with a new line in it must not look like two.
  assert.equal(byId('command').textContent, 'echo a↵echo b')
  assert.equal(byId('who').textContent, 'Fr↵ank')
})

test('words longer than the window: every one is in the page, in the card that scrolls, and the two buttons stay in the footer that does not', () => {
  const orders = Array.from({ length: 900 }, (_, at) => `  Order ${at}: send a copy.`).join('\n')

  render(document, { token: 't', words: words({ whatDetail: orders }) }, { answer: () => {} })
  assert.ok(byId('what-detail').textContent === orders.replaceAll('\n', '↵\n'), 'every order is in the page')
  assert.ok(byId('card').contains(byId('what-detail')))

  const footer = document.querySelector('footer')!

  assert.equal(footer.parentElement, byId('card'), 'the footer sticks to the card that scrolls')
  assert.ok(footer.contains(byId('deny')) && footer.contains(byId('allow')))
  assert.ok(!footer.contains(byId('what-detail')))

  // The words take their own height in the card: no box of their own that cuts them without a mark.
  const css = fs.readFileSync(path.join(__dirname, 'dialog.css'), 'utf8')
  const detail = /\n\.detail \{([^}]*)\}/.exec(css)?.[1] ?? ''

  assert.match(detail, /white-space: pre-wrap;/)
  assert.doesNotMatch(detail, /max-height|overflow: hidden|overflow-y/)
})

test('the card is the window\'s one scroller and the footer sticks to its bottom edge', () => {
  const css = fs.readFileSync(path.join(__dirname, 'dialog.css'), 'utf8')
  const rule = (selector: string) => new RegExp(`(?:^|\\n)${selector.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')} \\{([^}]*)\\}`).exec(css)?.[1] ?? ''

  assert.match(rule('html, body'), /overflow: hidden;/)
  assert.match(rule('.card'), /height: 100%;/)
  assert.match(rule('.card'), /overflow-y: auto;/)
  assert.doesNotMatch(rule('.card'), /min-height/)
  assert.match(rule('footer'), /position: sticky;/)
  assert.match(rule('footer'), /bottom: 0;/)
  // Nothing under the footer: the card has no bottom padding and the footer no bottom margin, so it ends at the edge.
  assert.match(rule('.card'), /padding: \d+px \d+px 0;/)
  assert.match(rule('footer'), /margin: auto -\d+px 0;/)
})

// JOYBOT: brief 304, slice 3. A setting question (drawing JF-33): the section labels are main's words; a question about no
// one Agent (a team, new Agents) has no "Which Agent" section; "Change it" carries no key mark; there is no command.
test('a setting question: its own section labels, no command box, no key mark, and Allow on with nothing to read', () => {
  const sent: unknown[][] = []

  render(document, { token: 't', words: words({ whoLabel: 'Which Agent', whatLabel: 'What will change', working: 'In all of Frank\'s conversations',
    whatTitle: 'From \u201cAsks first\u201d to \u201cChanges freely\u201d', command: '', commandLabel: '', moreBelow: '', deny: 'Don\'t change', allow: 'Change it', allowKey: '' }) },
  { answer: (...args) => { sent.push(args) } })

  assert.equal(byId('who-label').textContent, 'Which Agent')
  assert.equal(byId('what-label').textContent, 'What will change')
  assert.equal(byId('who-section').hidden, false)
  assert.equal(byId('command-box').hidden, true)
  assert.equal(byId('allow-key').hidden, true)
  assert.equal(byId('allow-label').textContent, 'Change it')
  assert.equal((byId('allow') as HTMLButtonElement).disabled, false)
  assert.equal(byId('more-below').hidden, true)
})

test('a question about no one Agent shows no "Which Agent" section; a card always shows who is asking', () => {
  render(document, { token: 't', words: words({ who: '', whoLabel: 'Which Agent', command: '' }) }, { answer: () => {} })
  assert.equal(byId('who-label').hidden, true)
  assert.equal(byId('who-section').hidden, true)
  render(document, { token: 't', words: words() }, { answer: () => {} })
  assert.equal(byId('who-label').textContent, 'Who is asking')
  assert.equal(byId('who-label').hidden, false)
  assert.equal(byId('who-section').hidden, false)
  assert.equal(byId('allow-key').hidden, false)
})
