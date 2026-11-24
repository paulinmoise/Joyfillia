// Notepad. Notes are kept by Joyfillia per Workspace: key "notes" holds the list of {id, title}, and each
// note's text is its own key "note-<id>". Everything typed is shown with textContent or a field's value.
const { data, actions } = window.joyfillia
const { cleanTitle, cleanBody, findNote } = window.NotepadRules || {}
const MOST_NOTES = 200

let notes = []
let openId = null
let timer = null
let queue = Promise.resolve()

// One thing at a time touches the list, so a typed save and an Agent's action never cross.
function alone(job) {
  const next = queue.then(job, job)
  queue = next.catch(() => undefined)
  return next
}

const el = id => document.getElementById(id)

async function load() {
  const kept = await data.get('notes')
  notes = Array.isArray(kept) ? kept.filter(n => n && typeof n.id === 'string' && typeof n.title === 'string') : []
}

const saveList = () => data.set('notes', notes)
const newId = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 6)

function drawList() {
  el('list').replaceChildren(
    ...notes.map(n => {
      const li = document.createElement('li')
      const b = document.createElement('button')
      b.type = 'button'
      b.textContent = n.title
      b.className = n.id === openId ? 'row on' : 'row'
      b.addEventListener('click', () => open(n.id))
      li.append(b)
      return li
    })
  )
  el('empty').hidden = notes.length > 0
  el('page').hidden = openId === null
}

async function open(id) {
  await flush()
  const note = notes.find(n => n.id === id)
  if (!note) return
  const text = await data.get('note-' + id)
  openId = id
  el('title').value = note.title
  el('body').value = typeof text === 'string' ? text : ''
  el('state').textContent = 'Saved'
  drawList()
  el('body').focus()
}

async function create(title, text) {
  if (notes.length >= MOST_NOTES) throw new Error('The notepad holds at most ' + MOST_NOTES + ' notes.')
  const note = { id: newId(), title: cleanTitle(title) }
  await data.set('note-' + note.id, cleanBody(text))
  notes = [note, ...notes]
  await saveList()
  return note
}

function typed() {
  el('state').textContent = 'Saving…'
  clearTimeout(timer)
  timer = setTimeout(() => void flush(), 400)
}

// Save what is in the fields now (called after a pause, on leaving a note and when the page hides).
function flush() {
  clearTimeout(timer)
  timer = null
  if (openId === null) return Promise.resolve()
  const id = openId
  const title = cleanTitle(el('title').value)
  const text = cleanBody(el('body').value)
  return alone(async () => {
    const note = notes.find(n => n.id === id)
    if (!note) return
    await data.set('note-' + id, text)
    if (note.title !== title) {
      note.title = title
      await saveList()
      drawList()
    }
    if (openId === id) el('state').textContent = 'Saved'
  })
}

el('title').addEventListener('input', typed)
el('body').addEventListener('input', typed)
el('title').addEventListener('blur', () => void flush())
el('body').addEventListener('blur', () => void flush())
window.addEventListener('pagehide', () => void flush())
document.addEventListener('visibilitychange', () => {
  if (document.hidden) void flush()
})

el('new').addEventListener('click', async () => {
  await flush()
  const note = await alone(() => create('Untitled', ''))
  await open(note.id)
  el('title').select()
})

el('delete').addEventListener('click', async () => {
  const id = openId
  if (id === null) return
  openId = null
  clearTimeout(timer)
  await alone(async () => {
    notes = notes.filter(n => n.id !== id)
    await saveList()
    await data.remove('note-' + id)
  })
  drawList()
})

actions.on('list_notes', () => alone(async () => ({ titles: notes.slice(0, 100).map(n => n.title) })))

actions.on('read_note', input =>
  alone(async () => {
    const note = findNote(notes, input && input.title)
    if (!note) return { found: false }
    const text = await data.get('note-' + note.id)
    return { found: true, title: note.title, text: typeof text === 'string' ? text.slice(0, 4000) : '' }
  })
)

actions.on('add_note', input =>
  alone(async () => {
    await create(input && input.title, input && input.text)
    drawList()
    return { added: true, count: notes.length }
  })
)

load().then(() => {
  drawList()
  if (notes.length) return open(notes[0].id)
})
