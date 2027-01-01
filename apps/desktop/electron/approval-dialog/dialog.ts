// JOYBOT: brief 282, slice 2. The Approval window's page: it asks main what to show (`shown`), fills itself with those
// words as text only (every hidden sign shown, visible-text.ts), and asks main for an answer (`answer`). It decides
// nothing: main checks every answer (approval-window.ts).

import { MASCOT_NAMES } from '../../src/plugins/joybot/ui/mascots/names'
import type { DialogWords } from '../approval-words'
import { showable, visiblePieces } from '../visible-text'

export interface Given { token: string; words: DialogWords }
/** What the page saw of a click on Allow: 'pointer' is the only press (send-back 1 of slice 3); main refuses the rest. */
export type ClickKind = 'keyboard' | 'no-press' | 'pointer' | 'untrusted'
export interface Bridge { answer: (choice: 'deny' | 'once', token: string, how?: ClickKind) => void }

/** Puts `text` in `node` as text: plain runs as text nodes, each hidden sign as a boxed mark. `breaks`: the line also
 *  ends after the mark of a new line. */
function fill(node: HTMLElement, text: string, breaks = false) {
  const doc = node.ownerDocument

  node.replaceChildren(...visiblePieces(text).flatMap((piece): Node[] => {
    if ('text' in piece) {return [doc.createTextNode(piece.text)]}
    const sign = doc.createElement('span')

    sign.className = 'sign'
    sign.textContent = piece.sign

    return breaks && piece.sign === '↵' ? [sign, doc.createTextNode('\n')] : [sign]
  }))
}

/** Shows `given` in `doc`; nothing to press when main gives nothing. `trusted`: whether a person made an event (the
 *  browser's own `isTrusted`; the tests stand in for it). */
export function render(doc: Document, given: Given | null, bridge: Bridge, trusted: (event: Event) => boolean = event => event.isTrusted): void {
  const byId = (id: string) => doc.getElementById(id) as HTMLElement
  const card = byId('card')

  if (!given) {
    card.hidden = true

    return
  }

  const { token, words } = given

  const say = (id: string, text: string, breaks = false) => {
    fill(byId(id), text, breaks)
    byId(id).hidden = !text
  }

  say('badge', words.badge)
  say('title', words.title)
  say('plain', words.plain)
  // Brief 304, slice 3: the section labels are main's; a question about no one Agent has no "Which Agent" section.
  say('who-label', words.who ? words.whoLabel : '')
  byId('who-section').hidden = !words.who
  say('what-label', words.whatLabel)
  say('who', words.who)
  say('working', words.working)
  // Slice 6a: the page's own drawing, only for a name on the fixed list (main checks it too); never a path from text.
  const mascot = byId('mascot') as HTMLImageElement
  const drawn = (MASCOT_NAMES as readonly string[]).includes(words.mascot)

  const wanted = `mascots/${words.mascot}.svg`

  // Review 306, finding 6: a drawing that does not load shows the initial, not a blank; only this card's drawing.
  mascot.onerror = () => {
    if (mascot.getAttribute('src') !== wanted) {return}
    mascot.hidden = true
    byId('initial').hidden = false
  }

  if (drawn) {mascot.src = wanted} else {mascot.removeAttribute('src')}
  mascot.hidden = !drawn
  byId('initial').hidden = drawn
  byId('initial').textContent = [...words.who.trim()][0]?.toUpperCase() ?? ''
  say('what-title', words.whatTitle)
  // JOYBOT: brief 368. Here only: a card can hold a whole instruction file or skill, to be read line by line. The mark
  // stays, so a line the Agent began is told from one the window wrapped. A name or a command stays one line.
  say('what-detail', words.whatDetail, true)
  byId('command-box').hidden = !words.command
  say('command-label', words.commandLabel)
  const cut = showable(words.command)
  const whole = byId('show-whole')

  const box = byId('command')
  const allow = byId('allow') as HTMLButtonElement
  const below = byId('more-below')
  // Slice 3e (review 300, finding 3): Allow only once the person was shown the command to its end: all of it shown
  // (not cut at the window's limit), and its box scrolled to the bottom. Read once is read, at the height it was read:
  // when the text takes more room later (the page's font arrives), the new end must be reached again.
  let shownWhole = !cut.cut
  let readTo = -1

  const footer = doc.querySelector('footer')

  // Review 301, finding 1: and only while the box is wholly in view, between the card's top and the footer (which
  // sticks to the window's bottom edge). Not latched: scrolled away, Allow is off again. The mark is in the footer.
  const inView = () => {
    if (!words.command || !footer) {return true}
    const at = box.getBoundingClientRect()

    return at.top >= card.getBoundingClientRect().top - 1 && at.bottom <= footer.getBoundingClientRect().top + 1
  }

  const update = () => {
    const height = box.scrollHeight

    if (shownWhole && box.scrollTop + box.clientHeight >= height - 2) {readTo = Math.max(readTo, height)}
    const read = shownWhole && readTo >= 0 && height <= readTo + 2
    const seen = read && inView()

    allow.disabled = !!words.cannotAllow || !seen
    below.textContent = words.moreBelow
    below.hidden = seen || !words.command
  }

  fill(box, cut.text)
  whole.textContent = words.showWhole
  whole.hidden = !cut.cut && !words.whole

  // The whole command: all of a long one, or the whole line a command at Low runs as, under its own words.
  whole.onclick = () => {
    if (words.whole) {say('command-label', words.wholeLabel)}
    fill(box, words.whole || words.command)
    whole.hidden = true
    shownWhole = true
    update()
  }

  box.addEventListener('scroll', update)
  card.addEventListener('scroll', update)
  // The layout can change after the card is shown: the font arrives, or the window is sized.
  doc.defaultView?.addEventListener('resize', update)
  void doc.fonts?.ready.then(update, () => {})

  if (typeof ResizeObserver === 'function') {
    const observer = new ResizeObserver(update)

    observer.observe(box)
    observer.observe(card)
  }

  say('more', words.more)
  say('note', words.note)
  // Why Allow is off, or why the last yes was not sent while it stays on.
  say('cannot', words.cannotAllow || words.refusal)
  byId('deny').textContent = words.deny
  byId('allow-label').textContent = words.allow
  byId('allow-key').textContent = words.allowKey
  byId('allow-key').hidden = !words.allowKey
  update()
  byId('deny').onclick = () => bridge.answer('deny', token)

  // Send-back 1 of slice 3: "once" only for a click a pointer made on Allow in this showing: a trusted press of the main
  // button (or a touch), down and up on Allow, then its click with `detail > 0`. A key, a replay or a script is not one;
  // such a click is sent named for what it is, and main refuses it. The keyboard's road to a yes is main's Alt+A.
  let downId: null | number = null
  let pressed = false
  const pointerId = (event: Event) => (event as PointerEvent).pointerId

  allow.addEventListener('pointerdown', event => {
    downId = trusted(event) && (event as PointerEvent).button === 0 ? pointerId(event) : null
    pressed = false
  })
  allow.addEventListener('pointerup', event => {
    pressed = trusted(event) && downId !== null && (event as PointerEvent).button === 0 && pointerId(event) === downId
    downId = null
  })
  allow.addEventListener('click', event => {
    if (allow.disabled) {return}
    const kind: ClickKind = !trusted(event) ? 'untrusted' : event.detail === 0 ? 'keyboard' : pressed ? 'pointer' : 'no-press'

    pressed = false
    bridge.answer('once', token, kind)
  })

  // A press never moves the focus to a button: the text keeps it, and no key can activate a button.
  for (const button of [byId('deny'), allow]) {button.addEventListener('mousedown', event => event.preventDefault())}

  card.hidden = false
  // Focus starts on the text, never on a button.
  card.focus()
}

declare global {
  interface Window { approvalDialog?: { shown: () => Promise<Given | null>; answer: Bridge['answer'] } }
}

if (typeof window !== 'undefined' && window.approvalDialog) {
  const bridge = window.approvalDialog

  void bridge.shown().then(given => render(document, given, bridge), () => render(document, null, bridge))
}
