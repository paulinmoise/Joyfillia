// Pictures: one picture the Owner picks, changed on a canvas inside this page. Nothing is sent anywhere. Joyfillia's
// own file window opens the picture on his press (`files.pick` gives only its bytes, never its name or place) and, where
// he chooses, saves it (`files.save`). Pictures are held as data: addresses (the box allows pictures from itself and
// data: only).
const { data, files } = window.joyfillia

const MOST_SIDE = 8000
const EXTENSION = { 'image/png': 'png', 'image/jpeg': 'jpg', 'image/webp': 'webp' }

const note = document.getElementById('note')
const stage = document.getElementById('stage')
const canvas = document.getElementById('canvas')
const size = document.getElementById('size')
const kind = document.getElementById('kind')
const saveButton = document.getElementById('save')
const context = canvas.getContext('2d')

const BASE_NAME = 'picture'

function say(words) {
  note.textContent = words
}

function showSize() {
  size.textContent = canvas.width + ' × ' + canvas.height + ' pixels'
}

function blank(width, height) {
  const next = document.createElement('canvas')
  next.width = Math.max(1, Math.round(width))
  next.height = Math.max(1, Math.round(height))
  return next
}

function replace(next) {
  canvas.width = next.width
  canvas.height = next.height
  context.clearRect(0, 0, canvas.width, canvas.height)
  context.drawImage(next, 0, 0)
  showSize()
}

function snapshot() {
  const copy = blank(canvas.width, canvas.height)
  copy.getContext('2d').drawImage(canvas, 0, 0)
  return copy
}

function load(address) {
  return new Promise(resolve => {
    const picture = new Image()
    picture.onload = () => {
      if (picture.naturalWidth > MOST_SIDE || picture.naturalHeight > MOST_SIDE) {
        say('That picture is larger than ' + MOST_SIDE + ' pixels on a side. Pick a smaller one.')
        return resolve(false)
      }
      canvas.width = picture.naturalWidth
      canvas.height = picture.naturalHeight
      context.clearRect(0, 0, canvas.width, canvas.height)
      context.drawImage(picture, 0, 0)
      document.getElementById('width').value = String(Math.min(picture.naturalWidth, 800))
      stage.hidden = false
      showSize()
      say('')
      resolve(true)
    }
    picture.onerror = () => {
      say('That file is not a picture this page can open.')
      resolve(false)
    }
    picture.src = address
  })
}

function readAsAddress(blob) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => resolve(String(reader.result))
    reader.onerror = () => reject(new Error('read'))
    reader.readAsDataURL(blob)
  })
}

// The kind of picture, read from its first bytes: the page is given no file name to read it from.
function kindOf(bytes) {
  const starts = (...values) => values.every((value, at) => bytes[at] === value)
  if (starts(0x89, 0x50, 0x4e, 0x47)) return 'image/png'
  if (starts(0xff, 0xd8, 0xff)) return 'image/jpeg'
  if (starts(0x47, 0x49, 0x46, 0x38)) return 'image/gif'
  if (starts(0x52, 0x49, 0x46, 0x46) && bytes[8] === 0x57 && bytes[9] === 0x45 && bytes[10] === 0x42 && bytes[11] === 0x50) return 'image/webp'
  return null
}

function wordsOf(error, otherwise) {
  return error && typeof error.message === 'string' && error.message ? error.message : otherwise
}

async function open() {
  try {
    const bytes = await files.pick(['png', 'jpg', 'jpeg', 'webp', 'gif'])
    if (bytes === null) return
    const type = kindOf(bytes)
    if (!type) return say('That file is not a picture this page can open.')
    await load(await readAsAddress(new Blob([bytes], { type })))
  } catch (error) {
    say(wordsOf(error, 'Joyfillia could not open that picture.'))
  }
}

function whole(id, least, most) {
  const value = Number(document.getElementById(id).value)
  return Number.isFinite(value) ? Math.min(most, Math.max(least, Math.round(value))) : least
}

function turn(clockwise) {
  const before = snapshot()
  const next = blank(before.height, before.width)
  const pen = next.getContext('2d')
  pen.translate(next.width / 2, next.height / 2)
  pen.rotate((clockwise ? 1 : -1) * Math.PI / 2)
  pen.drawImage(before, -before.width / 2, -before.height / 2)
  replace(next)
}

function crop() {
  const left = whole('cut-left', 0, 90)
  const top = whole('cut-top', 0, 90)
  const right = whole('cut-right', 0, 90)
  const bottom = whole('cut-bottom', 0, 90)
  if (left + right >= 100 || top + bottom >= 100) return say('That would cut away the whole picture.')
  const before = snapshot()
  const x = Math.round((before.width * left) / 100)
  const y = Math.round((before.height * top) / 100)
  const width = Math.round(before.width * (1 - (left + right) / 100))
  const height = Math.round(before.height * (1 - (top + bottom) / 100))
  const next = blank(width, height)
  next.getContext('2d').drawImage(before, x, y, width, height, 0, 0, width, height)
  replace(next)
  for (const id of ['cut-left', 'cut-top', 'cut-right', 'cut-bottom']) document.getElementById(id).value = '0'
  say('')
}

function resize() {
  const width = whole('width', 1, MOST_SIDE)
  const before = snapshot()
  const height = Math.round((before.height * width) / before.width)
  if (height < 1 || height > MOST_SIDE) return say('That size is not possible for this picture.')
  const next = blank(width, height)
  next.getContext('2d').drawImage(before, 0, 0, width, height)
  replace(next)
  say('')
}

function bytesOf(address) {
  const raw = atob(address.slice(address.indexOf(',') + 1))
  const bytes = new Uint8Array(raw.length)
  for (let i = 0; i < raw.length; i += 1) bytes[i] = raw.charCodeAt(i)
  return bytes
}

async function save() {
  const type = Object.hasOwn(EXTENSION, kind.value) ? kind.value : 'image/png'
  const address = canvas.toDataURL(type, 0.92)
  if (!address.startsWith('data:' + type)) return say('This computer cannot make that kind of picture.')
  try {
    const saved = await files.save(BASE_NAME + '.' + EXTENSION[type], bytesOf(address))
    say(saved ? 'Saved.' : '')
  } catch (error) {
    say(wordsOf(error, 'Joyfillia could not save the picture.'))
  }
}

document.getElementById('open').addEventListener('click', open)
document.getElementById('left').addEventListener('click', () => turn(false))
document.getElementById('right').addEventListener('click', () => turn(true))
document.getElementById('crop').addEventListener('click', crop)
document.getElementById('resize').addEventListener('click', resize)
saveButton.addEventListener('click', save)
kind.addEventListener('change', () => data.set('kind', kind.value).catch(() => undefined))

;(async () => {
  const kept = await data.get('kind').catch(() => null)
  if (typeof kept === 'string' && Object.hasOwn(EXTENSION, kept)) kind.value = kept
})()
