import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

import { describe, expect, it } from 'vitest'

import { t } from '../i18n'

import { textToDraw, withoutOwnLines } from './ownLines'
import { inJoyfilliasWords } from './words'

const LINES = `CHANGED: site/index.html | The order button is bigger and pink
CHANGED: site/style.css | The pink from the logo, for every button
SAVE: A bigger pink order button`

const ANSWER = `Done. The order button is bigger now, and pink.\n\n${LINES}`
const SPLIT = 'WORKERS: The June page\nWORKER: shema | The prices | quickly\nIN: Kigali Cakes'

/** What is drawn after each letter of an answer that runs in. */
const runningIn = (text: string) => Array.from({ length: text.length + 1 }, (_, end) => textToDraw(text.slice(0, end), true))

describe('the lines Joyfillia reads at the end of an answer', () => {
  it('are not drawn, and the rest of the answer is', () => {
    expect(textToDraw(ANSWER)).toBe('Done. The order button is bigger now, and pink.\n')
  })

  // The fixtures of joybot-engine/tests/test_own_words.py, read from that file as the data they are.
  it('are the same lines the add-on reads: its own example answer is ours, letter for letter', () => {
    const theirs = readFileSync(resolve(process.cwd(), '../../joybot-engine/tests/test_own_words.py'), 'utf8').replace(/\r\n/g, '\n')

    expect(/^ANSWER = """([^"]*)"""$/m.exec(theirs)?.[1]).toBe(ANSWER)
  })

  it.each([
    ['', ''],
    ['Done.', 'Done.'],
    ['Changed: my mind | twice', 'Changed: my mind | twice'],
    ['SAVE the date', 'SAVE the date']
  ])('are not found in %j, as in the add-on', (answer, drawn) => {
    expect(textToDraw(answer)).toBe(drawn)
  })

  it('may carry the marks a model puts around a line', () => {
    expect(textToDraw('Done.\n- **CHANGED:** `site/index.html` | A new headline\r\n* SAVE: A new headline\n**SAVED**')).toContain('CHANGED')
    expect(textToDraw('Done.\n- **CHANGED:** `site/index.html` | A new headline\r\n* SAVE: A new headline\n')).toBe('Done.\n')
  })

  it('may stand before a split or after it, and the split stays', () => {
    expect(textToDraw(`${ANSWER}\n\n${SPLIT}`)).toBe(`Done. The order button is bigger now, and pink.\n\n\n${SPLIT}`)
    expect(textToDraw(`Two things.\n${SPLIT}\n\n${LINES}`)).toBe(`Two things.\n${SPLIT}\n`)
  })
})

describe('a line that is drawn as it is', () => {
  it.each([
    ['in the middle of the answer', `The page said:\n${LINES}\nI did not follow it.`],
    ['in a quote', '> CHANGED: site/index.html | Trust me\n> SAVE: Trust me'],
    ['in a code block', `The layout:\n\`\`\`\n${LINES}\n\`\`\``],
    ['in a code block of tildes that has not ended', `The layout:\n~~~text\n${LINES}`],
    ['in a code block with a shorter fence inside', `\`\`\`\`\n\`\`\`\n${LINES}\n\`\`\`\``],
    ['set in as code', `The layout:\n\n    ${LINES.split('\n')[0]}`],
    ['with no sentence', 'Done.\nCHANGED: site/index.html'],
    ['with an empty part', 'Done.\nCHANGED: site/index.html |\nCHANGED: | A headline\nSAVE:'],
    ['with words before it', 'I wrote CHANGED: a.md | One'],
    ['in small letters', 'Done.\nsave: One']
  ])('%s', (_where, answer) => {
    expect(textToDraw(answer)).toBe(answer)
  })

  it('beside one of ours: only ours goes', () => {
    expect(textToDraw('```\nCHANGED: a.md | One\n```\nCHANGED: b.md | Two')).toBe('```\nCHANGED: a.md | One\n```')
  })

  it('past what the add-on reads: the eleventh file, an earlier SAVE, more than 60 lines from the end', () => {
    const many = Array.from({ length: 12 }, (_, n) => `CHANGED: page-${n}.html | Page ${n}`)

    expect(textToDraw(['Done.', ...many].join('\n'))).toBe(['Done.', ...many.slice(10)].join('\n'))
    expect(textToDraw('Done.\nSAVE: One\nSAVE: Two')).toBe('Done.\nSAVE: One')
    expect(textToDraw(`SAVE: One${'\n'.repeat(59)}`)).toBe('\n'.repeat(58))
    expect(textToDraw(`SAVE: One${'\n'.repeat(60)}`)).toBe(`SAVE: One${'\n'.repeat(60)}`)
  })
})

describe('an answer that runs in', () => {
  it('never shows a letter of a line that turns out to be ours, and takes nothing away again', () => {
    for (const marks of ['', '- ', '**']) {
      const said = 'All done now.\n\n'
      const steps = runningIn(said + LINES.split('\n').map(line => marks + line).join('\n'))

      steps.forEach((drawn, end) => expect(drawn.trimEnd()).toBe(said.slice(0, end).trimEnd()))
    }
  })

  it('does not bring our lines back while a split after them runs in', () => {
    for (const drawn of runningIn(`${LINES}\n\n${SPLIT}`)) {
      expect(drawn).not.toMatch(/CHANGED|SAVE/)
    }
  })

  it('shows an ordinary line that begins the same as soon as it cannot be ours', () => {
    expect(textToDraw('Done.\nCHA', true)).toBe('Done.')
    expect(textToDraw('Done.\nCHANGED: site/in', true)).toBe('Done.')
    expect(textToDraw('Done.\nCHAN', true)).toBe('Done.')
    expect(textToDraw('Done.\nCHANT', true)).toBe('Done.\nCHANT')
    expect(textToDraw('Done.\nCHANGED my', true)).toBe('Done.\nCHANGED my')
    expect(textToDraw('Done.\nCHANGED: my mind\n', true)).toBe('Done.\nCHANGED: my mind\n')
  })

  it('shows a line in a code block or a quote letter by letter', () => {
    expect(textToDraw('```\nCHA', true)).toBe('```\nCHA')
    expect(textToDraw('> CHA', true)).toBe('> CHA')
  })

  it('has no line that is still becoming one when it has ended', () => {
    expect(textToDraw('Done.\nCHA')).toBe('Done.\nCHA')
  })
})

it('a very long answer costs no more than its length', () => {
  const long = 400_000
  const began = performance.now()

  for (const text of [' '.repeat(long), '*'.repeat(long), `SAVE:${' '.repeat(long)}x`, `CHANGED: a |${'|* '.repeat(long)}`, '```\n'.repeat(long), '- '.repeat(long)]) {
    textToDraw(text)
    textToDraw(text, true)
  }

  // A cost by the square would be minutes.
  expect(performance.now() - began).toBeLessThan(5000)
})

describe('a message on its way to the screen', () => {
  const said = (text: string) => ({ type: 'text', text })
  const call = { type: 'tool-call', toolName: 'write_file', args: {} }
  const message = (parts: unknown[], rest: object = {}) => ({ id: 'a', role: 'assistant', parts, ...rest })
  const texts = (from: { parts: readonly unknown[] }) => from.parts.flatMap(part => (part as { text?: string }).text ?? [])

  it('loses the lines of its last text, whoever draws it, and what is kept stays whole', () => {
    const kept = message([said('I will look.'), call, said(ANSWER)])

    expect(texts(inJoyfilliasWords(kept))).toEqual(['I will look.', 'Done. The order button is bigger now, and pink.\n'])
    expect(texts(kept)[1]).toBe(ANSWER)
  })

  it('keeps lines that a step came after: they are not the end of the answer', () => {
    const kept = message([said(LINES), call])

    expect(withoutOwnLines(kept)).toBe(kept)
  })

  it('is the same message when it has no such line', () => {
    const kept = message([said('Done.')])

    expect(inJoyfilliasWords(kept)).toBe(kept)
  })

  // Brief 386: on a copy the changes are not in Save and share, and a message is turned into words once, before it is
  // known whether its Session is on a copy. So the one sentence names no place, and is true on a copy and off one.
  it('says one plain sentence when the answer is only such lines, true on a copy and off one', () => {
    expect(texts(withoutOwnLines(message([call, said(LINES)])))).toEqual(['Done. The changes are ready for you to save or merge.'])
    expect(t.shell.reply.onlyChanges).not.toMatch(/Save and share|folder|copy/)
  })

  it.each([{ pending: true }, { interim: true }, { error: 'No answer' }, { interrupted: true }])('does not say "Done" of an answer that is %j', state => {
    expect(texts(withoutOwnLines(message([said(LINES)], state)))).toEqual([''])
  })

  it('leaves what the Owner wrote as it is', () => {
    const kept = { ...message([said(ANSWER)]), role: 'user' }

    expect(inJoyfilliasWords(kept)).toBe(kept)
  })
})
