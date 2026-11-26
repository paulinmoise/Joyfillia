// Your own account at one service: the box adds the key the Vault keeps for it to this page's own fetches to that
// host only, so this page never sees the key. Never ask the Owner for a key inside the page. When the key could not be
// added, the request still goes without it and Joyfillia says why in the response's Joyfillia-Error header.
const SERVICE = 'https://api.example.com/'
const { actions } = window.joyfillia

function refusal(response) {
  try {
    const said = JSON.parse(response.headers.get('Joyfillia-Error') || 'null')
    return said && said.ok === false && typeof said.error === 'string' ? said.error : null
  } catch (_) {
    return null
  }
}

async function lookUp(query) {
  const response = await fetch(SERVICE + '?q=' + encodeURIComponent(String(query).slice(0, 200)))
  const refused = refusal(response)
  if (refused) throw new Error(refused)
  if (!response.ok) throw new Error('The service answered ' + response.status + '.')
  return (await response.text()).slice(0, 2000)
}

document.getElementById('ask').addEventListener('submit', async event => {
  event.preventDefault()
  const out = document.getElementById('answer')
  try {
    out.textContent = await lookUp(document.getElementById('query').value)
  } catch (error) {
    out.textContent = String(error.message || error)
  }
})

actions.on('look_up', async input => ({ answer: await lookUp(input.query) }))
