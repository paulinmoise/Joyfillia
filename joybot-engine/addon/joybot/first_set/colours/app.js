// Colours. The base colour is kept by Joyfillia per Workspace. A press on a swatch copies its code
// (the one clipboard use the box allows: writing a text on a press).
const { data, actions } = window.joyfillia
const { readColour, palette } = window.ColoursRules
const el = id => document.getElementById(id)

let base = '#3366cc'

async function copy(code) {
  try {
    await navigator.clipboard.writeText(code)
    el('copied').textContent = 'Copied ' + code
  } catch (_) {
    el('copied').textContent = 'Could not copy. The code is ' + code
  }
}

function draw() {
  const swatches = palette(base)
  el('swatches').replaceChildren(
    ...swatches.map(s => {
      const li = document.createElement('li')
      const b = document.createElement('button')
      b.type = 'button'
      b.className = 'swatch'
      b.style.setProperty('--c', s.code)
      b.style.setProperty('--on', s.onWhite >= s.onBlack ? '#ffffff' : '#000000')
      b.setAttribute('aria-label', 'Copy ' + s.code)
      const code = document.createElement('strong')
      code.textContent = s.code
      const note = document.createElement('span')
      note.textContent = s.note
      b.append(code, note)
      b.addEventListener('click', () => void copy(s.code))
      li.append(b)
      return li
    })
  )
}

function use(value, { save }) {
  const code = readColour(value)
  el('problem').hidden = code !== null
  if (code === null) {
    el('problem').textContent = 'That is not a colour code. Use a code like #3366cc.'
    return
  }
  base = code
  el('picker').value = code
  if (save) void data.set('base', code)
  draw()
}

el('picker').addEventListener('input', () => {
  el('code').value = el('picker').value
  use(el('picker').value, { save: true })
})
el('code').addEventListener('input', () => use(el('code').value, { save: true }))
el('base').addEventListener('submit', event => event.preventDefault())

actions.on('make_palette', async input => {
  const code = readColour(input && input.base)
  if (code === null) throw new Error('That is not a colour code. Use a code like #3366cc.')
  el('code').value = code
  use(code, { save: true })
  const swatches = palette(code)
  return { codes: swatches.map(s => s.code), on_white: swatches.map(s => s.onWhite), on_black: swatches.map(s => s.onBlack) }
})

data.get('base').then(kept => {
  const code = readColour(kept)
  if (code) {
    el('code').value = code
    use(code, { save: false })
  } else draw()
})
