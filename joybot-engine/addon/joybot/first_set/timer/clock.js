// The timer's small rules, apart from the page so they can be tried alone.
// Its names live inside this function, so the page's app.js may use the same names (brief 195).
;(function (root) {
  'use strict'

  const MOST_SECONDS = 86400

  const two = n => String(n).padStart(2, '0')

  // A length of time as m:ss, or h:mm:ss from an hour on.
  function clock(ms) {
    const total = Math.max(0, Math.floor(ms / 1000))
    const h = Math.floor(total / 3600)
    const m = Math.floor((total % 3600) / 60)
    const s = total % 60
    return h > 0 ? h + ':' + two(m) + ':' + two(s) : m + ':' + two(s)
  }

  // The stopwatch's face: m:ss.t, with tenths.
  function watch(ms) {
    const tenths = Math.floor(Math.max(0, ms) / 100) % 10
    return clock(ms) + '.' + tenths
  }

  // A whole number of seconds from 1 to a day, or null.
  function seconds(value) {
    const n = typeof value === 'number' ? Math.round(value) : NaN
    return Number.isFinite(n) && n >= 1 && n <= MOST_SECONDS ? n : null
  }

  function left(endsAt, now) {
    return Math.max(0, endsAt - now)
  }

  const rules = { clock, watch, seconds, left, MOST_SECONDS }
  if (typeof module !== 'undefined' && module.exports) module.exports = rules
  else root.TimerRules = rules
})(typeof window !== 'undefined' ? window : globalThis)
