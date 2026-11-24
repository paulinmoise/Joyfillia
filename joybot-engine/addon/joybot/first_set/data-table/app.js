// The table's page. Everything typed is shown with `value` or `textContent`, never as markup.
const { data, actions, files } = window.joyfillia
const table = window.JoyfilliaTable.create(data)
const grid = document.getElementById('table')
const problem = document.getElementById('problem')
const count = document.getElementById('count')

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

async function draw() {
  const state = await table.state()
  const head = make('tr', {}, ...state.columns.map((title, column) => {
    const input = make('input', { value: title, maxLength: 40, ariaLabel: 'Column name' })
    input.addEventListener('change', () => run(() => table.renameColumn(column, input.value)))
    const remove = make('button', { type: 'button', className: 'icon', textContent: '×', title: 'Remove column', ariaLabel: 'Remove column ' + title, disabled: state.columns.length < 2 })
    remove.addEventListener('click', () => run(() => table.removeColumn(column)))
    return make('th', {}, make('div', { className: 'head' }, input, remove))
  }), make('th', { className: 'tools' }))
  const body = state.rows.map((row, r) =>
    make('tr', {}, ...row.map((cell, column) => {
      const input = make('input', { value: cell, maxLength: 500, ariaLabel: state.columns[column] + ', row ' + (r + 1) })
      input.addEventListener('change', () => run(() => table.setCell(r, column, input.value)))
      return make('td', {}, input)
    }), make('td', { className: 'tools' }, (() => {
      const remove = make('button', { type: 'button', className: 'icon', textContent: '×', title: 'Remove row', ariaLabel: 'Remove row ' + (r + 1) })
      remove.addEventListener('click', () => run(() => table.removeRow(r)))
      return remove
    })()))
  )
  grid.replaceChildren(make('thead', {}, head), make('tbody', {}, ...body))
  count.textContent = state.rows.length === 1 ? '1 row' : state.rows.length + ' rows'
}

document.getElementById('new-column').addEventListener('submit', (event) => {
  event.preventDefault()
  const field = document.getElementById('new-column-name')
  const value = field.value
  field.value = ''
  if (value.trim()) run(() => table.addColumn(value))
})
document.getElementById('add-row').addEventListener('click', () => run(() => table.addRow()))

// A file is only ever the Owner's own pick, through Joyfillia's picker. This page offers the two buttons only
// where the kit has that picker; it never reaches a file by itself.
async function textOf(picked) {
  const first = Array.isArray(picked) ? picked[0] : picked
  if (typeof first === 'string') return first
  const bytes = first && (first.bytes || first.data || first.text)
  if (typeof bytes === 'string') return bytes
  if (bytes) return new TextDecoder('utf-8').decode(bytes)
  throw new Error('No file was picked.')
}

if (files && typeof files.pick === 'function') {
  const open = document.getElementById('open-file')
  open.hidden = false
  open.addEventListener('click', () =>
    run(async () => {
      const picked = await files.pick(['csv'])
      if (!picked || (Array.isArray(picked) && picked.length === 0)) return
      await table.importCsv(await textOf(picked))
    })
  )
}
if (files && typeof files.save === 'function') {
  const save = document.getElementById('save-file')
  save.hidden = false
  save.addEventListener('click', () => run(async () => files.save('table.csv', new TextEncoder().encode(await table.csv()))))
}

actions.on('list_rows', async (input) => table.list(input || {}))
actions.on('add_row', async (input) => {
  const answer = await table.add(input || {})
  await draw()
  return answer
})

draw()
