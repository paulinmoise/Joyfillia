// The board's page. Everything typed is shown with `value` or `textContent`, never as markup.
const { data, actions } = window.joyfillia
const board = window.JoyfilliaBoard.create(data)
const columnsBox = document.getElementById('columns')
const problem = document.getElementById('problem')
let dragged = null

function say(words) {
  problem.textContent = words || ''
  problem.hidden = !words
}

function make(tag, props, ...children) {
  const node = Object.assign(document.createElement(tag), props)
  node.append(...children)
  return node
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

function cardNode(card, state) {
  const title = make('input', { value: card.title, maxLength: 120, ariaLabel: 'Card title' })
  title.addEventListener('change', () => run(() => board.editCard(card.id, { title: title.value })))
  const note = make('textarea', { value: card.note, maxLength: 1000, rows: 1, placeholder: 'Note', ariaLabel: 'Card note' })
  note.addEventListener('change', () => run(() => board.editCard(card.id, { title: card.title, note: note.value })))
  const move = make('select', { ariaLabel: 'Move to column' })
  for (const column of state.columns) move.append(make('option', { value: String(column.id), textContent: column.name, selected: column.id === card.column }))
  move.addEventListener('change', () => run(() => board.moveById(card.id, Number(move.value))))
  const remove = make('button', { type: 'button', className: 'icon', textContent: '×', title: 'Remove card', ariaLabel: 'Remove card' })
  remove.addEventListener('click', () => run(() => board.removeCard(card.id)))
  const node = make('div', { className: 'card', draggable: true }, title, note, make('div', { className: 'card-foot' }, move, remove))
  node.addEventListener('dragstart', (event) => {
    dragged = card.id
    node.classList.add('dragging')
    event.dataTransfer.effectAllowed = 'move'
    event.dataTransfer.setData('text/plain', String(card.id))
  })
  node.addEventListener('dragend', () => {
    dragged = null
    node.classList.remove('dragging')
  })
  node.addEventListener('dragover', (event) => {
    if (dragged !== null) event.preventDefault()
  })
  node.addEventListener('drop', (event) => {
    if (dragged === null || dragged === card.id) return
    event.preventDefault()
    event.stopPropagation()
    run(() => board.moveById(dragged, card.column, card.id))
  })
  return node
}

function columnNode(column, state) {
  const mine = state.cards.filter((card) => card.column === column.id)
  const name = make('input', { value: column.name, maxLength: 40, ariaLabel: 'Column name' })
  name.addEventListener('change', () => run(() => board.renameColumn(column.id, name.value)))
  const remove = make('button', { type: 'button', className: 'icon', textContent: '×', title: 'Remove this empty column', ariaLabel: 'Remove column' })
  remove.disabled = mine.length > 0 || state.columns.length < 2
  remove.addEventListener('click', () => run(() => board.removeColumn(column.id)))
  const input = make('input', { maxLength: 120, placeholder: 'Add a card', ariaLabel: 'Add a card to ' + column.name })
  const add = make('form', { className: 'add' }, input, make('button', { type: 'submit', className: 'quiet', textContent: 'Add' }))
  add.addEventListener('submit', (event) => {
    event.preventDefault()
    if (input.value.trim()) run(() => board.addCardTo(column.id, input.value))
  })
  const node = make(
    'section',
    { className: 'column' },
    make('div', { className: 'column-head' }, name, make('span', { className: 'count', textContent: String(mine.length) }), remove),
    make('div', { className: 'cards' }, ...mine.map((card) => cardNode(card, state))),
    add
  )
  node.addEventListener('dragover', (event) => {
    if (dragged === null) return
    event.preventDefault()
    node.classList.add('over')
  })
  node.addEventListener('dragleave', () => node.classList.remove('over'))
  node.addEventListener('drop', (event) => {
    node.classList.remove('over')
    if (dragged === null) return
    event.preventDefault()
    run(() => board.moveById(dragged, column.id))
  })
  return node
}

async function draw() {
  const state = await board.state()
  columnsBox.replaceChildren(...state.columns.map((column) => columnNode(column, state)))
}

document.getElementById('new-column').addEventListener('submit', (event) => {
  event.preventDefault()
  const field = document.getElementById('new-column-name')
  const value = field.value
  field.value = ''
  if (value.trim()) run(() => board.addColumn(value))
})

actions.on('list_cards', async (input) => {
  const answer = await board.list(input || {})
  return answer
})
actions.on('add_card', async (input) => {
  const answer = await board.add(input || {})
  await draw()
  return answer
})
actions.on('move_card', async (input) => {
  const answer = await board.move(input || {})
  await draw()
  return answer
})

draw()
