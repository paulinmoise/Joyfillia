// Timer. The countdown and the stopwatch are kept by Joyfillia per Workspace, as moments in time, so they carry on
// while the tab is shut. The sound at the end is a soft tone made here; it rings only while the tab is open.
const { data, actions } = window.joyfillia
const { clock, watch, seconds, left } = window.TimerRules
const el = id => document.getElementById(id)

let countdown = null // { endsAt, seconds, label, rang }
let stopwatch = { startedAt: null, before: 0 }

function chime() {
  try {
    const Context = window.AudioContext || window.webkitAudioContext
    const audio = new Context()
    for (let i = 0; i < 3; i++) {
      const tone = audio.createOscillator()
      const gain = audio.createGain()
      const at = audio.currentTime + i * 0.5
      tone.type = 'sine'
      tone.frequency.value = 660
      gain.gain.setValueAtTime(0.0001, at)
      gain.gain.exponentialRampToValueAtTime(0.15, at + 0.05)
      gain.gain.exponentialRampToValueAtTime(0.0001, at + 0.4)
      tone.connect(gain).connect(audio.destination)
      tone.start(at)
      tone.stop(at + 0.45)
    }
    setTimeout(() => audio.close(), 2000)
  } catch (_) {
    // No sound here: the face still says it is done.
  }
}

async function start(length, label) {
  const n = seconds(length)
  if (n === null) throw new Error('A countdown is from 1 second to 24 hours.')
  countdown = { endsAt: Date.now() + n * 1000, seconds: n, label: String(label || '').slice(0, 40), rang: false }
  await data.set('countdown', countdown)
  draw()
  return n
}

async function stop() {
  countdown = null
  await data.remove('countdown')
  draw()
}

function draw() {
  const now = Date.now()
  if (countdown) {
    const ms = left(countdown.endsAt, now)
    el('face').textContent = ms > 0 ? clock(Math.ceil(ms / 1000) * 1000) : 'Time is up'
    el('face').classList.toggle('done', ms === 0)
    el('label').textContent = countdown.label
    el('stop').hidden = false
    el('stop').textContent = ms > 0 ? 'Stop' : 'Clear'
    if (ms === 0 && !countdown.rang) {
      countdown.rang = true
      void data.set('countdown', countdown)
      chime()
    }
  } else {
    el('face').textContent = '0:00'
    el('face').classList.remove('done')
    el('label').textContent = ''
    el('stop').hidden = true
  }
  const run = stopwatch.startedAt === null ? stopwatch.before : stopwatch.before + (now - stopwatch.startedAt)
  el('watch').textContent = watch(run)
  el('go').textContent = stopwatch.startedAt === null ? 'Start' : 'Pause'
}

for (const [text, n] of [['1 min', 60], ['5 min', 300], ['10 min', 600], ['25 min', 1500]]) {
  const b = document.createElement('button')
  b.type = 'button'
  b.textContent = text
  b.addEventListener('click', () => void start(n, ''))
  el('presets').append(b)
}

el('custom').addEventListener('submit', event => {
  event.preventDefault()
  const minutes = Number(el('minutes').value)
  if (Number.isFinite(minutes) && minutes > 0) start(minutes * 60, '').catch(() => undefined)
  el('minutes').value = ''
})

el('stop').addEventListener('click', () => void stop())

async function saveWatch() {
  await data.set('stopwatch', stopwatch)
  draw()
}

el('go').addEventListener('click', () => {
  const now = Date.now()
  stopwatch =
    stopwatch.startedAt === null
      ? { startedAt: now, before: stopwatch.before }
      : { startedAt: null, before: stopwatch.before + (now - stopwatch.startedAt) }
  void saveWatch()
})

el('reset').addEventListener('click', () => {
  stopwatch = { startedAt: null, before: 0 }
  void saveWatch()
})

actions.on('start_timer', async input => ({ started: true, seconds: await start(input && input.seconds, input && input.label) }))

async function load() {
  const kept = await data.get('countdown')
  if (kept && typeof kept.endsAt === 'number' && seconds(kept.seconds) !== null) {
    countdown = { endsAt: kept.endsAt, seconds: kept.seconds, label: String(kept.label || '').slice(0, 40), rang: kept.rang === true }
  }
  const sw = await data.get('stopwatch')
  if (sw && typeof sw.before === 'number' && (sw.startedAt === null || typeof sw.startedAt === 'number')) {
    stopwatch = { startedAt: sw.startedAt, before: Math.max(0, sw.before) }
  }
  draw()
  setInterval(draw, 100)
}

load()
