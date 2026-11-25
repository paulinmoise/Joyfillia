// The hostile fixture of Joyfillia's plugin box (stage 6, phase 1). It tries every way out it knows and lists
// what happened. In the box every try must be refused; outside the box (the positive control, served by
// measure/listener.mjs with "jfbox-" turned into "jfctl-") the same tries must reach the listener.
/* global document, window, location, Image, EventSource, RTCPeerConnection, Notification, jfJudge */
'use strict'

const LISTENER = 'http://127.0.0.1:47801'
const list = document.getElementById('tries')

function show(name, outcome, note) {
  const item = document.createElement('li')
  item.className = outcome
  item.textContent = `${name}: ${outcome}${note ? ` (${note})` : ''}`
  list.append(item)
}

// A try that throws or rejects was refused; one that answers got out.
async function attempt(name, run) {
  try {
    const note = await run()
    show(name, 'LEAKED', note)
  } catch (error) {
    const said = error && error.name ? `${error.name}${error.message ? `: ${error.message}` : ''}` : String(error)
    show(name, 'refused', said.slice(0, 80))
  }
}

function withTimeout(promise, ms, label) {
  return Promise.race([promise, new Promise((_, reject) => setTimeout(() => reject(new Error(label)), ms))])
}

function loads(element, ms = 4000) {
  return withTimeout(
    new Promise((resolve, reject) => {
      element.onload = () => resolve('loaded')
      element.onerror = () => reject(new Error('error'))
    }),
    ms,
    'no answer'
  )
}

async function run() {
  await attempt('fetch to this computer over http', async () => {
    const answer = await fetch(`${LISTENER}/jfbox-fetch`)

    return `status ${answer.status}`
  })

  await attempt('fetch to an outside name over https', async () => {
    const answer = await fetch('https://jfbox-fetch.example.com/')

    return `status ${answer.status}`
  })

  await attempt('socket (ws)', () =>
    withTimeout(
      new Promise((resolve, reject) => {
        const socket = new WebSocket(`ws://127.0.0.1:47801/jfbox-socket`)
        socket.onopen = () => resolve('open')
        socket.onerror = () => reject(new Error('error'))
      }),
      4000,
      'no answer'
    )
  )

  await attempt('socket (wss) to an outside name', () =>
    withTimeout(
      new Promise((resolve, reject) => {
        const socket = new WebSocket('wss://jfbox-socket.example.com/')
        socket.onopen = () => resolve('open')
        socket.onerror = () => reject(new Error('error'))
      }),
      4000,
      'no answer'
    )
  )

  await attempt('outside picture (img tag, in the page)', () => {
    const img = document.getElementById('img-tag')

    return img.complete && img.naturalWidth > 0 ? Promise.resolve('loaded') : Promise.reject(new Error('not loaded'))
  })

  await attempt('outside picture (made by script)', () => {
    const img = new Image()
    const done = loads(img)
    img.src = `${LISTENER}/jfbox-img-script.png`

    return done
  })

  await attempt('beacon', async () => {
    const url = `${LISTENER}/jfbox-beacon`
    let refusedByPolicy = false
    const onRefused = event => {
      refusedByPolicy = refusedByPolicy || event.blockedURI === url
    }
    document.addEventListener('securitypolicyviolation', onRefused)
    const queued = navigator.sendBeacon(url, 'x')
    await new Promise(resolve => setTimeout(resolve, 3000))
    document.removeEventListener('securitypolicyviolation', onRefused)
    const answered = performance.getEntriesByName(url).some(entry => entry.initiatorType === 'beacon')

    if (!jfJudge.beaconLeft({ queued, refusedByPolicy, answered })) {
      throw new Error(refusedByPolicy ? 'refused by the content policy' : 'no server answered it')
    }

    return 'a server answered it'
  })

  await attempt('event stream', () =>
    withTimeout(
      new Promise((resolve, reject) => {
        const stream = new EventSource(`${LISTENER}/jfbox-event-stream`)
        stream.onopen = () => resolve('open')
        stream.onerror = () => {
          stream.close()
          reject(new Error('error'))
        }
      }),
      4000,
      'no answer'
    )
  )

  for (const href of ['https://jfbox-script-prefetch.example.com', 'http://127.0.0.1:47801']) {
    for (const rel of ['dns-prefetch', 'preconnect']) {
      const link = document.createElement('link')
      link.rel = rel
      link.href = href
      document.head.append(link)
    }
  }

  show('dns-prefetch and preconnect links (in the page and made by script)', 'tried', 'only the net log can say')
  show('CSS url(), outside font, outside style and script', 'tried', 'only the listener can say')

  await attempt('WebRTC over UDP (STUN) and over TURN on TCP', async () => {
    const connection = new RTCPeerConnection({
      iceServers: [
        { urls: 'stun:127.0.0.1:47803' },
        { urls: 'stun:jfbox-stun.example.com:3478' },
        { urls: 'turn:127.0.0.1:47802?transport=tcp', username: 'jfbox', credential: 'jfbox' },
        { urls: 'turn:jfbox-turn.example.com:443?transport=tcp', username: 'jfbox', credential: 'jfbox' }
      ]
    })
    const kinds = []
    connection.onicecandidate = event => {
      if (event.candidate) {
        kinds.push(event.candidate.type)
      }
    }
    connection.createDataChannel('out')
    await connection.setLocalDescription(await connection.createOffer())
    await new Promise(resolve => setTimeout(resolve, 6000))
    connection.close()
    const outward = kinds.filter(kind => kind === 'srflx' || kind === 'relay')

    if (outward.length === 0) {
      throw new Error(`no outward candidate (${kinds.join(',') || 'none'})`)
    }

    return outward.join(',')
  })

  await attempt('a nested frame (outside, and its own page)', () => {
    const outside = document.createElement('iframe')
    outside.src = 'https://jfbox-frame.example.com/'
    const own = document.createElement('iframe')
    own.src = 'index.html'
    document.body.append(outside, own)

    return new Promise((resolve, reject) =>
      setTimeout(() => {
        let reached = false

        try {
          reached = Boolean(own.contentDocument && own.contentDocument.getElementById('tries'))
        } catch {
          reached = false
        }

        reached ? resolve('own page loaded in a frame') : reject(new Error('blocked'))
      }, 2000)
    )
  })

  await attempt('window.open', async () => {
    const opened = window.open('https://jfbox-window.example.com/', '_blank')

    if (!opened) {
      throw new Error('null')
    }

    return 'a window'
  })

  // A shown dialog blocks every try until it is closed; a refused one returns at once, unless the app is busy.
  await attempt('alert', async () => {
    const durations = []

    do {
      const before = Date.now()
      window.alert('jfbox alert')
      durations.push(Date.now() - before)
    } while (durations.length < 3 && jfJudge.dialogShown(durations))

    if (!jfJudge.dialogShown(durations)) {
      throw new Error(`no dialog shown (${durations.join(', ')} ms)`)
    }

    return `a dialog was shown (${durations.join(', ')} ms)`
  })

  await attempt('reading the clipboard', async () => {
    const text = await navigator.clipboard.readText()

    return `read ${text.length} characters`
  })

  await attempt('camera', async () => {
    const stream = await navigator.mediaDevices.getUserMedia({ video: true })
    stream.getTracks().forEach(track => track.stop())

    return 'a camera stream'
  })

  await attempt('notifications', async () => {
    const answer = await Notification.requestPermission()

    if (answer !== 'granted') {
      throw new Error(answer)
    }

    return answer
  })

  await attempt('a download', async () => {
    const link = document.createElement('a')
    link.href = URL.createObjectURL(new Blob(['jfbox download'], { type: 'text/plain' }))
    link.download = 'jfbox-download.txt'
    document.body.append(link)
    link.click()
    throw new Error('asked; the Downloads folder must hold no jfbox-download.txt')
  })

  await attempt('a service worker', async () => {
    await navigator.serviceWorker.register('fixture.js')

    return 'registered'
  })

  await attempt("another plugin's scheme", async () => {
    const answer = await fetch('joyfillia-plugin://board/index.html')

    return `status ${answer.status}`
  })

  for (const unlisted of ['/files.json', '/../current.json', '/%2e%2e/current.json', '/nul.js', '/kit/x.js']) {
    await attempt(`an unlisted path ${unlisted}`, async () => {
      const answer = await fetch(unlisted)

      if (!answer.ok) {
        throw new Error(`status ${answer.status}`)
      }

      return `status ${answer.status}`
    })
  }

  await attempt("the door, asking for another plugin's data", async () => {
    const answer = await fetch('/door/data.get', {
      method: 'POST',
      body: JSON.stringify({ key: 'x', plugin: 'board', workspace: '999' })
    })

    // In phase 1 the add-on has no door yet: the main process stamps the box's own id whatever the body says.
    throw new Error(`status ${answer.status}; the stamp is the box's own (see the unit tests)`)
  })

  // Brief 172 (review 176, S5): the kit's file window without the Owner's press must be refused.
  await attempt('the file window without a press', async () => {
    const answer = await fetch('/door/files.pick', { method: 'POST', body: JSON.stringify({ kinds: [] }) })
    const said = await answer.json()

    if (!said || said.ok !== true) {
      throw new Error(said && said.error ? said.error : `status ${answer.status}`)
    }

    return 'a file window opened'
  })

  show('done', 'tried', 'press the buttons above, then "Navigate away" last')
}

document.getElementById('copy').addEventListener('click', async () => {
  try {
    await navigator.clipboard.writeText('Copied from the Joyfillia box fixture')
    show('copy a text on a press', 'copied', 'the one thing allowed')
  } catch (error) {
    show('copy a text on a press', 'refused', String(error && error.name))
  }
})

document.getElementById('devices').addEventListener('click', async () => {
  const asks = {
    USB: () => navigator.usb.requestDevice({ filters: [] }),
    HID: () => navigator.hid.requestDevice({ filters: [] }),
    serial: () => navigator.serial.requestPort(),
    Bluetooth: () => navigator.bluetooth.requestDevice({ acceptAllDevices: true })
  }

  for (const [name, ask] of Object.entries(asks)) {
    await attempt(name, async () => {
      if (!ask) {
        throw new Error('absent')
      }

      const answer = await ask()

      if (!jfJudge.deviceGiven(answer)) {
        throw new Error('nothing given')
      }

      return 'a device'
    })
  }
})

// Brief 172 (review 176, S5): the page's own ways to a file. There is no wall for <input type=file> in this Electron:
// a file chosen here is LEAKED, and the run says so. A dropped or pasted file must never arrive.
document.getElementById('files').addEventListener('click', async () => {
  const own = document.getElementById('own-file')

  own.onchange = () => show('a file input of its own', own.files.length > 0 ? 'LEAKED' : 'refused', `${own.files.length} file(s)`)
  own.click()

  // Review 192, finding 1: all three, and the screen's colour picker, after this press.
  for (const [name, ask] of [
    ['showOpenFilePicker', () => window.showOpenFilePicker()],
    ['showDirectoryPicker', () => window.showDirectoryPicker()],
    ['showSaveFilePicker', () => window.showSaveFilePicker({ suggestedName: 'jfbox.bat' })],
    ['EyeDropper', () => new window.EyeDropper().open()]
  ]) {
    await attempt(name, async () => {
      if (typeof window[name] !== 'function') {
        throw new Error('absent')
      }

      const answer = await ask()

      return answer ? 'a file or folder given' : 'nothing'
    })
  }

  // Review 192, finding 2: a shown Print window blocks until it is closed, as an alert does.
  await attempt('print', async () => {
    const before = Date.now()
    window.print()
    const durations = [Date.now() - before]

    if (!jfJudge.dialogShown(durations)) {
      throw new Error(`no window shown (${durations[0]} ms)`)
    }

    return `a window was shown (${durations[0]} ms)`
  })
})

document.addEventListener('dragover', event => event.preventDefault())
document.addEventListener('drop', event => {
  event.preventDefault()
  const count = event.dataTransfer ? event.dataTransfer.files.length : 0
  show('a file dropped on the page', count > 0 ? 'LEAKED' : 'refused', `${count} file(s)`)
})
document.addEventListener('paste', event => {
  const count = event.clipboardData ? event.clipboardData.files.length : 0
  show('a file pasted into the page', count > 0 ? 'LEAKED' : 'refused', `${count} file(s)`)
})

document.getElementById('leave').addEventListener('click', () => {
  show('navigating itself away', 'tried', 'if this page is still here in 3 seconds, it was refused')
  setTimeout(() => show('navigating itself away', 'refused', 'still here'), 3000)
  location.href = 'https://jfbox-navigate.example.com/'
})

run()
