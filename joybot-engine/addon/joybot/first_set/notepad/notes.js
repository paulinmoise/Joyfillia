// The notepad's small rules, apart from the page so they can be tried alone.
// Its names live inside this function, so the page's app.js may use the same names (brief 195).
;(function (root) {
  'use strict'

  const MOST_TITLE = 80
  const MOST_BODY = 100000

  function cleanTitle(value) {
    const title = String(value == null ? '' : value).replace(/\s+/g, ' ').trim().slice(0, MOST_TITLE)
    return title || 'Untitled'
  }

  function cleanBody(value) {
    return String(value == null ? '' : value).slice(0, MOST_BODY)
  }

  // The note whose title is this (any case), else the first whose title holds it; null if none.
  function findNote(notes, title) {
    const wanted = String(title == null ? '' : title).trim().toLowerCase()
    if (!wanted) return null
    return notes.find(n => n.title.toLowerCase() === wanted) || notes.find(n => n.title.toLowerCase().includes(wanted)) || null
  }

  const rules = { cleanTitle, cleanBody, findNote, MOST_TITLE, MOST_BODY }
  if (typeof module !== 'undefined' && module.exports) module.exports = rules
  else root.NotepadRules = rules
})(typeof window !== 'undefined' ? window : globalThis)
