// A paid plugin: "Buy" asks Joyfillia to open the maker's checkout (reach.checkout) in the Owner's browser;
// Joyfillia takes no money. The licence code the Owner types is checked at the maker's own address
// (reach.network). No Agent can start a checkout: paying is never an action.
const LICENCE = 'https://licence.example.com/check'
const { data, actions } = window.joyfillia

async function unlocked() {
  return (await data.get('licence')) === true
}

async function draw() {
  const open = await unlocked()
  document.getElementById('locked').hidden = open
  document.getElementById('items').hidden = !open
}

document.getElementById('buy').addEventListener('click', () => {
  if (typeof window.joyfillia.checkout === 'function') window.joyfillia.checkout()
})

document.getElementById('unlock').addEventListener('submit', async event => {
  event.preventDefault()
  const code = document.getElementById('code').value.trim().slice(0, 64)
  const response = await fetch(LICENCE + '?code=' + encodeURIComponent(code))
  const ok = response.ok && (await response.json()).valid === true
  await data.set('licence', ok)
  document.getElementById('said').textContent = ok ? '' : 'That code was not accepted.'
  await draw()
})

actions.on('list_items', async () => ({ items: (await data.get('items')) || [] }))

draw()
