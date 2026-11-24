// The timeline's page. Everything typed is shown with `value` or `textContent`, never as markup.
const { data, actions } = window.joyfillia
const timeline = window.JoyfilliaTimeline.create(data)
const line = document.getElementById('line')
const problem = document.getElementById('problem')
const form = document.getElementById('edit')
let open = null

function say(words) {
  problem.textContent = words || ''
  problem.hidden = !words
}

async function run(work) {
  try {
    await work()
    say('')
  } catch (error) {
    say(error && error.message ? error.message : 'That did not work.')
  }
  await draw()
}

async function draw() {
  const { events } = await timeline.state()
  if (open !== null && !events.some((e) => e.id === open)) open = null
  line.replaceChildren(
    ...events.map((event) => {
      const button = Object.assign(document.createElement('button'), { type: 'button', className: 'item' })
      const title = Object.assign(document.createElement('strong'), { textContent: event.title })
      button.append(title)
      if (event.note) button.append(Object.assign(document.createElement('div'), { textContent: event.note.slice(0, 80) }))
      button.addEventListener('click', () => {
        open = event.id
        document.getElementById('edit-date').value = event.date
        document.getElementById('edit-title').value = event.title
        document.getElementById('edit-note').value = event.note
        draw()
      })
      const item = document.createElement('li')
      if (event.id === open) item.className = 'open'
      item.append(Object.assign(document.createElement('time'), { className: 'when', textContent: event.date, dateTime: event.date }), button)
      return item
    })
  )
  document.getElementById('empty').hidden = events.length > 0
  form.hidden = open === null
}

document.getElementById('add').addEventListener('submit', (event) => {
  event.preventDefault()
  const date = document.getElementById('add-date')
  const title = document.getElementById('add-title')
  run(async () => {
    await timeline.add({ date: date.value, title: title.value })
    title.value = ''
  })
})
form.addEventListener('submit', (event) => {
  event.preventDefault()
  run(() =>
    timeline.update(open, {
      date: document.getElementById('edit-date').value,
      title: document.getElementById('edit-title').value,
      note: document.getElementById('edit-note').value
    })
  )
})
document.getElementById('edit-cancel').addEventListener('click', () => {
  open = null
  draw()
})
document.getElementById('edit-remove').addEventListener('click', () =>
  run(async () => {
    const id = open
    open = null
    await timeline.remove(id)
  })
)

actions.on('list_events', async (input) => timeline.list(input || {}))
actions.on('add_event', async (input) => {
  const answer = await timeline.add(input || {})
  await draw()
  return answer
})

draw()
