// The timeline's rules, apart from the page so they can be tried alone. Data read back is rebuilt, never trusted.
;(function (root) {
  'use strict'

  const KEY = 'timeline'
  const MOST_EVENTS = 500
  const TITLE = 120
  const NOTE = 1000

  const clip = (value, most) => String(value == null ? '' : value).replace(/[\u0000-\u001f\u007f]/g, ' ').trim().slice(0, most)
  const clipNote = (value) => String(value == null ? '' : value).replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/g, ' ').trim().slice(0, NOTE)

  // A real calendar day, written YYYY-MM-DD: 2026-02-30 is not one.
  function isDate(value) {
    if (typeof value !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return false
    const [y, m, d] = value.split('-').map(Number)
    if (y < 1 || m < 1 || m > 12 || d < 1) return false
    const when = new Date(Date.UTC(2000, m - 1, d))
    when.setUTCFullYear(y)
    return when.getUTCFullYear() === y && when.getUTCMonth() === m - 1 && when.getUTCDate() === d
  }

  function rebuild(raw) {
    const events = []
    for (const e of raw && Array.isArray(raw.events) ? raw.events.slice(0, MOST_EVENTS) : []) {
      const title = e && clip(e.title, TITLE)
      if (title && isDate(e.date) && Number.isInteger(e.id) && !events.some((x) => x.id === e.id)) events.push({ id: e.id, date: e.date, title, note: clipNote(e.note) })
    }
    const top = Math.max(0, ...events.map((e) => e.id))
    return { next: Math.max(raw && Number.isInteger(raw.next) ? raw.next : 0, top + 1), events }
  }

  const inOrder = (events) => events.slice().sort((a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : a.id - b.id))

  function create(store) {
    let line = Promise.resolve()
    const serial = (work) => {
      const run = line.then(work)
      line = run.catch(() => undefined)
      return run
    }
    const read = async () => rebuild(await store.get(KEY))
    const edit = (change) =>
      serial(async () => {
        const state = await read()
        const answer = change(state)
        await store.set(KEY, state)
        return answer
      })
    const needDate = (value, what) => {
      if (!isDate(value)) throw new Error(what + ' must be a real day written like 2026-11-24.')
      return value
    }

    return {
      state: () => serial(async () => {
        const state = await read()
        return { ...state, events: inOrder(state.events) }
      }),

      list(input) {
        return serial(async () => {
          const state = await read()
          const from = input && input.from ? needDate(input.from, 'from') : null
          const to = input && input.to ? needDate(input.to, 'to') : null
          const found = inOrder(state.events).filter((e) => (!from || e.date >= from) && (!to || e.date <= to))
          return { events: found.slice(0, 100).map((e) => e.date + ': ' + e.title + (e.note ? ' (' + e.note + ')' : '')), count: found.length }
        })
      },

      add(input) {
        return edit((state) => {
          const date = needDate(input && input.date, 'The date')
          const title = clip(input && input.title, TITLE)
          if (!title) throw new Error('An event needs a title.')
          if (state.events.length >= MOST_EVENTS) throw new Error('The timeline holds at most ' + MOST_EVENTS + ' events.')
          state.events.push({ id: state.next++, date, title, note: clipNote(input && input.note) })
          return { count: state.events.length }
        })
      },

      update: (id, fields) =>
        edit((state) => {
          const found = state.events.find((e) => e.id === id)
          if (!found) return
          const title = clip(fields.title, TITLE)
          if (!title) throw new Error('An event needs a title.')
          found.date = needDate(fields.date, 'The date')
          found.title = title
          found.note = clipNote(fields.note)
        }),

      remove: (id) =>
        edit((state) => {
          state.events = state.events.filter((e) => e.id !== id)
        })
    }
  }

  const api = { create, rebuild, isDate, KEY, MOST_EVENTS }
  if (typeof module !== 'undefined' && module.exports) module.exports = api
  else root.JoyfilliaTimeline = api
})(typeof window !== 'undefined' ? window : globalThis)
