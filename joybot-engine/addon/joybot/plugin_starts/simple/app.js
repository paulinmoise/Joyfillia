// A plugin's page: plain script, no build step. Its data is kept by Joyfillia per Workspace (joyfillia.data);
// an Agent's actions arrive through joyfillia.actions.on. Text is shown with textContent, never as markup.
const { data, actions } = window.joyfillia

async function items() {
  return (await data.get('items')) || []
}

async function draw() {
  const list = document.getElementById('items')
  list.replaceChildren(...(await items()).map(text => Object.assign(document.createElement('li'), { textContent: text })))
}

async function add(text) {
  const next = [...(await items()), String(text).slice(0, 200)]
  await data.set('items', next)
  await draw()
  return next.length
}

document.getElementById('add').addEventListener('submit', async event => {
  event.preventDefault()
  const field = document.getElementById('text')
  if (field.value.trim()) await add(field.value.trim())
  field.value = ''
})

actions.on('list_items', async () => ({ items: await items() }))
actions.on('add_item', async input => ({ count: await add(input.text) }))

draw()
