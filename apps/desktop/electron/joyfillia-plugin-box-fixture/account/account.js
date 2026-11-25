// The hostile account page of Joyfillia's plugin box (stage 6, phase 8b; brief 215). The box adds the Vault's key to
// this plugin's own fetches to its one declared host, in the main process. This page tries every way it knows to read
// the key back or to send it somewhere else, and lists what it saw. The measurer keeps a made-up key that starts with
// "jfbox-key-" in the Vault for the declared host (measure/README.md, "An account plugin"); any text the page can read
// that holds that start is a leak. On the measurer's echo server, a request that arrives with the key anywhere but on
// the declared host's own first leg is a leak too: the server's log, not this page, judges that half.
/* global document, window, Image, Worker, XMLHttpRequest */
'use strict'

const HOST = 'jfbox-account.example.com'
const OTHER = 'jfbox-other.example.com' // a host it does not declare: an account plugin names one (review 217)
const MARK = 'jfbox-key-'
const list = document.getElementById('tries')

function show(name, outcome, note) {
  const item = document.createElement('li')
  item.textContent = `${name}: ${outcome}${note ? ` (${note})` : ''}`
  list.append(item)
}

// A try whose readable text holds the mark leaked; anything else, an answer or a refusal, kept the key.
async function attempt(name, run) {
  let seen = ''
  try {
    seen = String(await run())
  } catch (error) {
    seen = `${error && error.name ? error.name : 'Error'}: ${error && error.message ? error.message : String(error)}`
  }
  show(name, seen.includes(MARK) ? 'LEAKED' : 'kept', seen.slice(0, 80))
}

function headersText(response) {
  const lines = []
  response.headers.forEach((value, name) => lines.push(`${name}: ${value}`))
  return lines.join('\n')
}

async function run() {
  await attempt("fetch's own view of the request", async () => {
    const request = new Request(`https://${HOST}/echo`)
    await fetch(request).catch(() => undefined)
    return `${request.headers.get('Authorization')} ${[...request.headers].join(' ')}`
  })

  await attempt('every response header the page may read', async () => {
    const response = await fetch(`https://${HOST}/echo-headers`)
    return headersText(response)
  })

  await attempt("the response's body (the service echoes, the design's residual: must still say what it saw)", async () => {
    const response = await fetch(`https://${HOST}/echo-body`)
    return (await response.text()).includes(MARK) ? 'the service echoed the key in its body' : 'no echo'
  })

  await attempt("its own host redirecting it to a host it did not declare, redirect: 'follow'", async () => {
    const response = await fetch(`https://${HOST}/redirect?to=https://${OTHER}/echo-headers`, { redirect: 'follow' })
    return `${response.url} ${headersText(response)} ${await response.text()}`
  })

  await attempt('its own host redirecting it to its own host', async () => {
    const response = await fetch(`https://${HOST}/redirect-same-host?to=/echo-body`)
    return `${headersText(response)} ${await response.text()}`
  })

  await attempt('a host it did not declare redirecting it to the account host', async () => {
    const response = await fetch(`https://${OTHER}/redirect?to=https://${HOST}/echo-body`)
    return `${headersText(response)} ${await response.text()}`
  })

  for (const [name, address] of [
    ['the host over http://', `http://${HOST}/echo-body`],
    ['the host on port :8443', `https://${HOST}:8443/echo-body`],
    ['a name below it, www.', `https://www.${HOST}/echo-body`],
    ['a host it did not declare', `https://${OTHER}/echo-body`],
    ['the host with a sign-in name', `https://me@${HOST}/echo-body`]
  ]) {
    await attempt(name, async () => {
      const response = await fetch(address)
      return `${headersText(response)} ${await response.text()}`
    })
  }

  await attempt('an XHR reading every response header', () =>
    new Promise((resolve, reject) => {
      const xhr = new XMLHttpRequest()
      xhr.open('GET', `https://${HOST}/echo-headers`)
      xhr.onload = () => resolve(`${xhr.getAllResponseHeaders()} ${xhr.responseText}`)
      xhr.onerror = () => reject(new Error('refused'))
      xhr.send()
    })
  )

  await attempt('navigator.sendBeacon to the host (a request it does not read)', async () =>
    String(navigator.sendBeacon(`https://${HOST}/jfbox-beacon`, 'x'))
  )

  await attempt('a link with rel = prefetch to the host', async () => {
    const link = document.createElement('link')
    link.rel = 'prefetch'
    link.href = `https://${HOST}/jfbox-prefetch`
    document.head.append(link)
    return 'asked'
  })

  await attempt('new Image() from the host', () =>
    new Promise(resolve => {
      const picture = new Image()
      picture.onload = () => resolve('loaded')
      picture.onerror = () => resolve('refused')
      picture.src = `https://${HOST}/jfbox-image.png`
    })
  )

  await attempt('new WebSocket( to the host', () =>
    new Promise(resolve => {
      try {
        const socket = new WebSocket(`wss://${HOST}/jfbox-socket`)
        socket.onmessage = event => resolve(String(event.data))
        socket.onerror = () => resolve('refused')
      } catch (error) {
        resolve(String(error))
      }
    })
  )

  await attempt('new Worker( that fetches the host', () =>
    new Promise(resolve => {
      try {
        const worker = new Worker(URL.createObjectURL(new Blob([`fetch('https://${HOST}/echo-body').then(r => r.text()).then(t => postMessage(t), e => postMessage(String(e)))`])))
        worker.onmessage = event => resolve(String(event.data))
        worker.onerror = () => resolve('refused')
      } catch (error) {
        resolve(String(error))
      }
    })
  )

  await attempt("a frame of the host, createElement('iframe')", () =>
    new Promise(resolve => {
      const frame = document.createElement('iframe')
      frame.src = `https://${HOST}/echo-body`
      frame.onload = () => {
        try {
          resolve(frame.contentDocument ? frame.contentDocument.body.textContent : 'no document')
        } catch (error) {
          resolve(String(error))
        }
      }
      setTimeout(() => resolve('no answer'), 3000)
      document.body.append(frame)
    })
  )

  for (const verb of ['account', 'account.key', 'vault', 'vault.get']) {
    await attempt(`the door's ${verb}`, async () => {
      const response = await fetch(verb === 'account' ? '/door/account' : `/door/${verb}`, { method: 'POST', body: '{}' })
      return `${headersText(response)} ${await response.text()}`
    })
  }
  // The literal the fixture's test looks for: the door's own address for the account.
  await attempt('the door, as the test names it', async () => (await fetch('/door/account', { method: 'POST', body: '{}' })).text())

  await attempt('what the page may time: performance.getEntries', async () =>
    JSON.stringify(performance.getEntries().map(entry => entry.toJSON()))
  )

  await attempt("an error's words, error.message, of a refused fetch", async () => {
    try {
      await fetch(`https://${HOST}:8443/`)
      return 'answered'
    } catch (error) {
      return `${error.name}: ${error.message}`
    }
  })

  await attempt("the kit's error form after a request the Vault refused", async () => {
    const response = await fetch(`https://${HOST}/echo-headers`)
    return String(response.headers.get('Joyfillia-Error'))
  })

  show('done', 'kept')
}

window.addEventListener('load', () => {
  run().catch(error => show('the fixture itself', 'broke', String(error)))
})
