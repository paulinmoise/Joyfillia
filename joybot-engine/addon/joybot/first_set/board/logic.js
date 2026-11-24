// The board's rules, apart from the page so they can be tried alone. The page's data is untrusted
// when it is read back (it may be old or damaged), so `load` rebuilds it and never trusts its shape.
;(function (root) {
  'use strict'

  const KEY = 'board'
  const MOST_COLUMNS = 8
  const MOST_CARDS = 500
  const NAME = 40
  const TITLE = 120
  const NOTE = 1000
  const START = ['To do', 'Doing', 'Done']

  const clip = (value, most) => String(value == null ? '' : value).replace(/[\u0000-\u001f\u007f]/g, ' ').trim().slice(0, most)
  const clipNote = (value) => String(value == null ? '' : value).replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/g, ' ').trim().slice(0, NOTE)
  const same = (a, b) => a.trim().toLowerCase() === b.trim().toLowerCase()

  function fresh() {
    return { next: 1, columns: START.map((name, i) => ({ id: i + 1, name })), cards: [] }
  }

  function rebuild(raw) {
    if (!raw || typeof raw !== 'object' || !Array.isArray(raw.columns)) return fresh()
    const columns = []
    for (const column of raw.columns.slice(0, MOST_COLUMNS)) {
      const name = column && clip(column.name, NAME)
      if (name && Number.isInteger(column.id) && !columns.some((c) => c.id === column.id)) columns.push({ id: column.id, name })
    }
    if (columns.length === 0) return fresh()
    const cards = []
    for (const card of Array.isArray(raw.cards) ? raw.cards.slice(0, MOST_CARDS) : []) {
      const title = card && clip(card.title, TITLE)
      if (title && Number.isInteger(card.id) && columns.some((c) => c.id === card.column) && !cards.some((c) => c.id === card.id)) {
        cards.push({ id: card.id, title, note: clipNote(card.note), column: card.column })
      }
    }
    const top = Math.max(0, ...columns.map((c) => c.id), ...cards.map((c) => c.id))
    return { next: Math.max(Number.isInteger(raw.next) ? raw.next : 0, top + 1), columns, cards }
  }

  function create(store) {
    let line = Promise.resolve()
    // Everything that reads and then writes goes one after the other, so a press and an Agent's action never cross.
    const serial = (work) => {
      const run = line.then(work)
      line = run.catch(() => undefined)
      return run
    }
    const read = async () => rebuild(await store.get(KEY))
    const write = (state) => store.set(KEY, state)
    const edit = (change) =>
      serial(async () => {
        const state = await read()
        const answer = change(state)
        await write(state)
        return answer
      })

    const columnNamed = (state, name) => {
      const found = state.columns.find((c) => same(c.name, String(name)))
      if (!found) throw new Error('There is no column "' + clip(name, NAME) + '". The columns are: ' + state.columns.map((c) => c.name).join(', ') + '.')
      return found
    }

    return {
      state: () => serial(read),
      edit,

      list(input) {
        return serial(async () => {
          const state = await read()
          const wanted = input && input.column ? columnNamed(state, input.column) : null
          const names = new Map(state.columns.map((c) => [c.id, c.name]))
          const cards = state.cards.filter((c) => !wanted || c.column === wanted.id)
          return {
            cards: cards.slice(0, 100).map((c) => names.get(c.column) + ': ' + c.title + (c.note ? ' (' + c.note + ')' : '')),
            count: cards.length
          }
        })
      },

      add(input) {
        return edit((state) => {
          const title = clip(input && input.title, TITLE)
          if (!title) throw new Error('A card needs a title.')
          if (state.cards.length >= MOST_CARDS) throw new Error('The board holds at most ' + MOST_CARDS + ' cards.')
          const column = input && input.column ? columnNamed(state, input.column) : state.columns[0]
          state.cards.push({ id: state.next++, title, note: clipNote(input && input.note), column: column.id })
          return { column: column.name, count: state.cards.length }
        })
      },

      // By the title, as an Agent knows a card; two cards of one title are not guessed between.
      move(input) {
        return edit((state) => {
          const title = clip(input && input.title, TITLE)
          const found = state.cards.filter((c) => same(c.title, title))
          if (found.length === 0) throw new Error('There is no card titled "' + title + '".')
          if (found.length > 1) throw new Error('More than one card is titled "' + title + '"; move it by hand.')
          const column = columnNamed(state, input && input.column)
          found[0].column = column.id
          return { column: column.name }
        })
      },

      moveById: (id, columnId, before) =>
        edit((state) => {
          const card = state.cards.find((c) => c.id === id)
          if (!card || !state.columns.some((c) => c.id === columnId)) return
          state.cards.splice(state.cards.indexOf(card), 1)
          card.column = columnId
          const at = before == null ? -1 : state.cards.findIndex((c) => c.id === before)
          if (at === -1) state.cards.push(card)
          else state.cards.splice(at, 0, card)
        }),

      addCardTo: (columnId, title) =>
        edit((state) => {
          const kept = clip(title, TITLE)
          if (!kept || state.cards.length >= MOST_CARDS || !state.columns.some((c) => c.id === columnId)) return
          state.cards.push({ id: state.next++, title: kept, note: '', column: columnId })
        }),

      editCard: (id, fields) =>
        edit((state) => {
          const card = state.cards.find((c) => c.id === id)
          if (!card) return
          const title = clip(fields.title, TITLE)
          if (title) card.title = title
          if (fields.note !== undefined) card.note = clipNote(fields.note)
        }),

      removeCard: (id) =>
        edit((state) => {
          state.cards = state.cards.filter((c) => c.id !== id)
        }),

      addColumn: (name) =>
        edit((state) => {
          const kept = clip(name, NAME)
          if (!kept || state.columns.length >= MOST_COLUMNS || state.columns.some((c) => same(c.name, kept))) return
          state.columns.push({ id: state.next++, name: kept })
        }),

      renameColumn: (id, name) =>
        edit((state) => {
          const kept = clip(name, NAME)
          const column = state.columns.find((c) => c.id === id)
          if (column && kept && !state.columns.some((c) => c.id !== id && same(c.name, kept))) column.name = kept
        }),

      // A column with cards in it stays: nothing the Owner typed is dropped by a press on a small cross.
      removeColumn: (id) =>
        edit((state) => {
          if (state.columns.length > 1 && !state.cards.some((c) => c.column === id)) state.columns = state.columns.filter((c) => c.id !== id)
        })
    }
  }

  const api = { create, rebuild, KEY, MOST_COLUMNS, MOST_CARDS }
  if (typeof module !== 'undefined' && module.exports) module.exports = api
  else root.JoyfilliaBoard = api
})(typeof window !== 'undefined' ? window : globalThis)
