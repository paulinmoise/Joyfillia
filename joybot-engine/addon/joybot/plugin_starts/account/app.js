// Your own account at one service: the box adds the key the Vault hands it to requests to that host only,
// so this page never sees the key. Never ask the Owner for a key inside the page.
const SERVICE = 'https://api.example.com/'
const { actions } = window.joyfillia

async function lookUp(query) {
  const response = await fetch(SERVICE + '?q=' + encodeURIComponent(String(query).slice(0, 200)))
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
