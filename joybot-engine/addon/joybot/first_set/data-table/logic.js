// The table's rules and its CSV reading and writing, apart from the page so they can be tried alone.
// What is read back from the data, and what is read from a file, is untrusted: it is rebuilt and cut to size.
;(function (root) {
  'use strict'

  const KEY = 'table'
  const MOST_COLUMNS = 20
  const MOST_ROWS = 2000
  const NAME = 40
  const CELL = 500
  // The data door keeps 1 MB a value; stay well under it, and refuse more instead of losing it.
  const MOST_BYTES = 900000
  const START = ['Name', 'Notes']

  const clean = (value, most) => String(value == null ? '' : value).replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/g, ' ').slice(0, most)
  const name = (value) => clean(value, NAME).replace(/[\r\n\t]/g, ' ').trim()
  const size = (state) => new Blob([JSON.stringify(state)]).size

  function fresh() {
    return { columns: START.slice(), rows: [] }
  }

  function rebuild(raw) {
    if (!raw || typeof raw !== 'object' || !Array.isArray(raw.columns)) return fresh()
    const columns = raw.columns.slice(0, MOST_COLUMNS).map((c, i) => name(c) || 'Column ' + (i + 1))
    if (columns.length === 0) return fresh()
    const rows = (Array.isArray(raw.rows) ? raw.rows.slice(0, MOST_ROWS) : [])
      .filter(Array.isArray)
      .map((row) => columns.map((_, i) => clean(row[i], CELL)))
    return { columns, rows }
  }

  // ── CSV ────────────────────────────────────────────────────────────────────

  // RFC 4180: quotes, doubled quotes inside them, line breaks inside quotes, CRLF or LF. A BOM is dropped.
  function parseCsv(text) {
    const source = String(text).replace(/^﻿/, '')
    const records = []
    let row = []
    let cell = ''
    let quoted = false
    let touched = false
    for (let i = 0; i < source.length; i++) {
      const c = source[i]
      if (quoted) {
        if (c === '"') {
          if (source[i + 1] === '"') {
            cell += '"'
            i++
          } else quoted = false
        } else cell += c
      } else if (c === '"' && cell === '') {
        quoted = true
        touched = true
      } else if (c === ',') {
        row.push(cell)
        cell = ''
        touched = true
      } else if (c === '\n' || c === '\r') {
        if (c === '\r' && source[i + 1] === '\n') i++
        if (touched || cell !== '') records.push([...row, cell])
        row = []
        cell = ''
        touched = false
      } else {
        cell += c
        touched = true
      }
    }
    if (quoted) throw new Error('This file is not a CSV I can read: a quote is never closed.')
    if (touched || cell !== '') records.push([...row, cell])
    return records
  }

  // A cell that a spreadsheet would run as a formula is saved with a leading ' so it opens as text.
  const FORMULA = /^[=+\-@\t\r]/
  const PLAIN_NUMBER = /^[+-]?\d+([.,]\d+)?$/
  function safeCell(value) {
    const text = String(value)
    return FORMULA.test(text) && !PLAIN_NUMBER.test(text) ? "'" + text : text
  }
  function csvCell(value) {
    const text = safeCell(value)
    return /[",\r\n]/.test(text) ? '"' + text.replace(/"/g, '""') + '"' : text
  }
  function toCsv(state) {
    return [state.columns, ...state.rows].map((row) => row.map(csvCell).join(',')).join('\r\n') + '\r\n'
  }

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
        if (size(state) > MOST_BYTES) throw new Error('The table is full. Remove some rows first.')
        await store.set(KEY, state)
        return answer
      })

    return {
      state: () => serial(read),
      edit,

      list(input) {
        return serial(async () => {
          const state = await read()
          const from = input && Number.isInteger(input.from) && input.from > 0 ? input.from : 0
          return {
            columns: state.columns,
            rows: state.rows.slice(from, from + 100).map((row) => JSON.stringify(row)),
            count: state.rows.length
          }
        })
      },

      add(input) {
        return edit((state) => {
          const cells = input && input.cells
          if (!Array.isArray(cells)) throw new Error('A row needs its cells, a list of texts.')
          if (cells.length > state.columns.length) {
            throw new Error('The table has ' + state.columns.length + ' columns (' + state.columns.join(', ') + '); this row has ' + cells.length + ' cells.')
          }
          if (state.rows.length >= MOST_ROWS) throw new Error('The table holds at most ' + MOST_ROWS + ' rows.')
          state.rows.push(state.columns.map((_, i) => clean(cells[i], CELL)))
          return { count: state.rows.length }
        })
      },

      addRow: () =>
        edit((state) => {
          if (state.rows.length >= MOST_ROWS) throw new Error('The table holds at most ' + MOST_ROWS + ' rows.')
          state.rows.push(state.columns.map(() => ''))
        }),

      setCell: (row, column, value) =>
        edit((state) => {
          if (state.rows[row] && column >= 0 && column < state.columns.length) state.rows[row][column] = clean(value, CELL)
        }),

      removeRow: (row) =>
        edit((state) => {
          state.rows.splice(row, 1)
        }),

      addColumn: (title) =>
        edit((state) => {
          const kept = name(title)
          if (!kept) throw new Error('A column needs a name.')
          if (state.columns.length >= MOST_COLUMNS) throw new Error('The table holds at most ' + MOST_COLUMNS + ' columns.')
          state.columns.push(kept)
          for (const row of state.rows) row.push('')
        }),

      renameColumn: (column, title) =>
        edit((state) => {
          const kept = name(title)
          if (kept && column >= 0 && column < state.columns.length) state.columns[column] = kept
        }),

      removeColumn: (column) =>
        edit((state) => {
          if (state.columns.length < 2 || column < 0 || column >= state.columns.length) return
          state.columns.splice(column, 1)
          for (const row of state.rows) row.splice(column, 1)
        }),

      // A CSV the Owner picked replaces the table, only whole: if any of it is too much, nothing changes.
      importCsv: (text) =>
        edit((state) => {
          const records = parseCsv(text)
          if (records.length === 0) throw new Error('That file is empty.')
          const width = Math.max(...records.map((r) => r.length))
          if (width > MOST_COLUMNS) throw new Error('That file has ' + width + ' columns; the table holds at most ' + MOST_COLUMNS + '.')
          if (records.length - 1 > MOST_ROWS) throw new Error('That file has ' + (records.length - 1) + ' rows; the table holds at most ' + MOST_ROWS + '.')
          const next = rebuild({ columns: records[0].concat(Array(width - records[0].length).fill('')), rows: records.slice(1).map((r) => r.concat(Array(width - r.length).fill(''))) })
          state.columns = next.columns
          state.rows = next.rows
        }),

      csv: () => serial(async () => toCsv(await read()))
    }
  }

  const api = { create, rebuild, parseCsv, toCsv, safeCell, KEY, MOST_COLUMNS, MOST_ROWS, MOST_BYTES }
  if (typeof module !== 'undefined' && module.exports) module.exports = api
  else root.JoyfilliaTable = api
})(typeof window !== 'undefined' ? window : globalThis)
