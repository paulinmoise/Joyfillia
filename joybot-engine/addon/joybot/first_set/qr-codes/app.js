// QR codes: the code is made by Joyfillia (kit.qr) and answered as a drawing in text. This page rebuilds the
// drawing from a short list of shapes and attributes; the text is never put into the page as markup.
const { data, actions, kit } = window.joyfillia

const SVG = 'http://www.w3.org/2000/svg'
const SHAPES = new Set(['svg', 'g', 'path', 'rect'])
const ATTRIBUTE = /^[a-zA-Z][a-zA-Z-]{0,30}$/
const MOST_ANSWER = 4000

const field = document.getElementById('text')
const note = document.getElementById('note')
const code = document.getElementById('code')
const copyButton = document.getElementById('copy')

let current = null
let turn = 0
let waiting = null

function rebuild(node) {
  const tag = node.localName
  if (!SHAPES.has(tag)) return null
  const made = document.createElementNS(SVG, tag)
  for (const attribute of node.attributes) {
    const name = attribute.name
    if (ATTRIBUTE.test(name) && !/^on/i.test(name) && name !== 'style' && name !== 'href') made.setAttribute(name, attribute.value)
  }
  for (const child of node.children) {
    const inner = rebuild(child)
    if (inner) made.append(inner)
  }
  return made
}

function drawn(text) {
  const parsed = new DOMParser().parseFromString(String(text), 'image/svg+xml')
  const root = parsed.documentElement
  if (!root || root.localName !== 'svg' || parsed.getElementsByTagName('parsererror').length) return null
  return rebuild(root)
}

function clear(words) {
  current = null
  code.replaceChildren()
  copyButton.hidden = true
  note.textContent = words
}

async function make(text) {
  const mine = ++turn
  if (!text.trim()) {
    clear('Type a link or a text to make a QR code.')
    return null
  }
  let svg = null
  try {
    svg = await kit.qr(text)
  } catch (error) {
    if (mine === turn) clear(String(error && error.message ? error.message : 'Joyfillia could not make that code.'))
    throw error
  }
  if (mine !== turn) return svg
  const picture = svg ? drawn(svg) : null
  if (!picture) {
    clear('Joyfillia could not make a code from that.')
    return null
  }
  current = svg
  code.replaceChildren(picture)
  copyButton.hidden = false
  note.textContent = ''
  return svg
}

field.addEventListener('input', () => {
  clearTimeout(waiting)
  waiting = setTimeout(() => {
    data.set('text', field.value).catch(() => undefined)
    make(field.value).catch(() => undefined)
  }, 200)
})

copyButton.addEventListener('click', async () => {
  if (!current) return
  try {
    await navigator.clipboard.writeText(current)
    note.textContent = 'Copied.'
  } catch (error) {
    note.textContent = 'Joyfillia could not copy it.'
  }
})

actions.on('make_qr', async input => {
  const text = String(input.text || '')
  if (!text.trim()) throw new Error('There is nothing to make a QR code of.')
  field.value = text
  const svg = await make(text)
  if (!svg) throw new Error('Joyfillia could not make a QR code from that text.')
  if (svg.length > MOST_ANSWER) throw new Error('That QR code is too large to hand over; use a shorter text.')
  return { svg }
})

;(async () => {
  const kept = await data.get('text').catch(() => null)
  if (typeof kept === 'string' && kept && !field.value) {
    field.value = kept
    await make(kept).catch(() => undefined)
  } else {
    clear('Type a link or a text to make a QR code.')
  }
})()
