// Icons: a search over the icons Joyfillia has (kit.icons). The kit answers drawings as text; this page
// rebuilds each one from a short list of shapes and attributes and never puts that text into the page as markup.
const { data, actions, kit } = window.joyfillia

const SVG = 'http://www.w3.org/2000/svg'
const SHAPES = new Set(['svg', 'g', 'path', 'circle', 'rect', 'line', 'polyline', 'polygon', 'ellipse'])
const ATTRIBUTE = /^[a-zA-Z][a-zA-Z-]{0,30}$/

const field = document.getElementById('words')
const grid = document.getElementById('grid')
const note = document.getElementById('note')
const big = document.getElementById('big')
const drawing = document.getElementById('drawing')
const nameLabel = document.getElementById('name')
const copyButton = document.getElementById('copy')
const copied = document.getElementById('copied')

let found = []
let chosen = null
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

function show() {
  grid.replaceChildren()
  for (const icon of found) {
    const picture = drawn(icon.svg)
    if (!picture) continue
    const item = document.createElement('li')
    const button = document.createElement('button')
    button.type = 'button'
    button.title = icon.name.replace(/-/g, ' ')
    button.setAttribute('aria-label', button.title)
    button.setAttribute('aria-pressed', chosen && chosen.name === icon.name ? 'true' : 'false')
    button.append(picture)
    button.addEventListener('click', () => choose(icon))
    item.append(button)
    grid.append(item)
  }
}

function choose(icon) {
  chosen = icon
  const picture = drawn(icon.svg)
  drawing.replaceChildren(...(picture ? [picture] : []))
  nameLabel.textContent = icon.name.replace(/-/g, ' ')
  copied.textContent = ''
  big.hidden = false
  show()
}

async function search(words) {
  const mine = ++turn
  const text = words.trim()
  if (!text) {
    found = []
    note.textContent = 'Type a word to find icons.'
    show()
    return found
  }
  let answer = []
  try {
    answer = await kit.icons(text)
  } catch (error) {
    if (mine === turn) note.textContent = 'Joyfillia could not look for icons just now.'
    throw error
  }
  if (mine !== turn) return answer
  found = Array.isArray(answer) ? answer : []
  note.textContent = found.length ? '' : 'No icon matches those words.'
  show()
  return found
}

field.addEventListener('input', () => {
  clearTimeout(waiting)
  waiting = setTimeout(() => {
    data.set('words', field.value).catch(() => undefined)
    search(field.value).catch(() => undefined)
  }, 200)
})

copyButton.addEventListener('click', async () => {
  if (!chosen) return
  try {
    await navigator.clipboard.writeText(chosen.svg)
    copied.textContent = 'Copied.'
  } catch (error) {
    copied.textContent = 'Joyfillia could not copy it.'
  }
})

actions.on('find_icons', async input => {
  const words = String(input.words || '')
  field.value = words
  const icons = await search(words)
  return { names: icons.map(icon => String(icon.name).slice(0, 80)).slice(0, 24) }
})

;(async () => {
  const kept = await data.get('words').catch(() => null)
  if (typeof kept === 'string' && !field.value) {
    field.value = kept
    await search(kept).catch(() => undefined)
  } else {
    note.textContent = 'Type a word to find icons.'
  }
})()
