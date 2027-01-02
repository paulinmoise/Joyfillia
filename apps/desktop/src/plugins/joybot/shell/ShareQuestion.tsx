import { useEffect, useRef, useState } from 'react'

import { visible } from '../brain/notes'
import { type SaidRow, type ShareAsk } from '../history'
import { t } from '../i18n'
import { Button } from '../ui/components/Button'
import { Dialog } from '../ui/components/Dialog'

import { TextButton } from './press'

const text = t.shell.panel.files.saves.shareAsk
/** The rows shown at first; the rest are counted, and opened by the person before "Share anyway" is live. */
const FIRST = 5

/** How many files the rows speak of: a file with two findings is one file. */
const filesOf = (rows: readonly SaidRow[]) =>
  new Set(rows.filter(row => row.path).map(row => row.path)).size +
  rows.filter(row => !row.path).reduce((sum, row) => sum + (row.what === 'files' ? row.files : 1), 0)

/** What the row is about: a file by its name and place, or words for what is no file or has a name that is not said. */
function What({ alone, row }: { alone: boolean; row: SaidRow }) {
  if (row.what === 'file' && row.path) {
    return (
      <>
        <code className="font-mono text-small">{row.inside ? text.inside(visible(row.path), visible(row.inside)) : visible(row.path)}</code>
        {row.line > 0 && text.line(row.line, row.places - 1)}
      </>
    )
  }

  switch (row.what) {
    case 'branch':
      return text.branch

    case 'file':
      return text.unnamed(visible(row.folder))

    case 'files':
      return text.files(row.files, !alone)

    case 'line':
      return text.saveLine

    case 'name':
      return text.names(row.places, visible(row.folder))
  }
}

function Rows({ rows }: { rows: readonly SaidRow[] }) {
  return (
    <ul className="mt-2">
      {rows.map((row, at) => (
        <li className="border-t border-line-strong py-2 text-body wrap-anywhere last:pb-0" key={at}>
          <What alone={rows.length === 1} row={row} />
          <p className="text-small text-ink-soft">
            {[row.sentence, row.save && text.where(row.save, row.later, new Date()), row.gone && (row.still ? text.takenOut : text.gone)].filter(Boolean).join(' ')}
          </p>
        </li>
      ))}
    </ul>
  )
}

/**
 * The question "Share them" asks when something that would go online may hold a key, or could not be looked at (brief
 * 388). Nothing was sent. What is said, and in which words each finding, is the add-on's (`share_look.py`), which never
 * gives the key itself; a yes is given to exactly this question, by its id.
 */
export function ShareQuestion({ ask, onNo, onYes }: { ask: ShareAsk; onNo: () => void; onYes: () => void }) {
  const no = useRef<HTMLButtonElement>(null)
  const [opened, setOpened] = useState(false)
  const most = opened ? Infinity : FIRST
  const found = ask.found.slice(0, most)
  const unseen = ask.unseen.slice(0, most - found.length)
  const hidden = ask.found.length + ask.unseen.length - found.length - unseen.length
  const files = filesOf(ask.found)

  // The answer that sends nothing is the one a stray Enter gives.
  useEffect(() => no.current?.focus(), [])

  return (
    <Dialog className="w-[560px]" onClose={onNo} title={ask.found.length > 0 ? text.title : text.titleUnseen}>
      <p className="text-body text-ink-soft">{ask.found.length > 0 ? text.lead : ask.rest ? text.leadRest : text.leadNothingSent}</p>
      {!ask.rest && <p className="text-body font-bold">{text.notAll}</p>}
      {found.length > 0 && (
        <section className="rounded-group border-[1.5px] border-stop-ink/50 bg-white/40 px-4 py-3">
          <h3 className="text-body font-bold text-stop-ink">
            {ask.found.every(row => row.what === 'file') ? text.mayHoldFiles(files) : text.mayHoldThings(files)}
          </h3>
          <Rows rows={found} />
        </section>
      )}
      {unseen.length > 0 && (
        <section className="rounded-group border border-white/70 bg-white/40 px-4 py-3">
          <h3 className="text-body font-bold">{text.notLookedAt(filesOf(ask.unseen))}</h3>
          <Rows rows={unseen} />
        </section>
      )}
      {hidden > 0 && (
        <TextButton
          className="self-start"
          onClick={() => {
            setOpened(true)
            // This button goes with the rest of the list; without the focus, Escape would not reach the question.
            no.current?.focus()
          }}
        >
          {text.more(hidden)}
        </TextButton>
      )}
      {ask.found.length > 0 && <p className="text-small text-ink-soft">{text.advice}</p>}
      <div className="flex justify-end gap-2">
        <Button disabled={hidden > 0} onClick={onYes} size="md" variant="outline">
          {text.yes}
        </Button>
        <Button onClick={onNo} ref={no} size="md">
          {text.no}
        </Button>
      </div>
    </Dialog>
  )
}
