import { useState } from 'react'

import { historyApi, type UndoneFiles, type UndoneList, whenLabel } from '../history'
import { t } from '../i18n'
import { Button } from '../ui/components/Button'
import { Dialog } from '../ui/components/Dialog'
import { IconFile } from '../ui/components/icons'

import { type Press, Refused, TextButton } from './press'

const text = t.shell.panel.files.saves.undone
/** The rows shown before "Show all". */
const FIRST = 3

/** The open question, holding what it was opened about: the list, read again every half minute, never changes it. */
interface Asking {
  about: 'again' | 'let go'
  one: UndoneFiles
  seen: string
  /** Why the yes before this one was refused. */
  refused?: string
}

/**
 * The part "Taken away by Undo all" of Save and share (brief 385): one row for each Undo all nobody brought back or let
 * go yet, as the add-on keeps them. "Bring them back" asks only when a newer save changed some of the same files; "Let
 * them go" always asks. With nothing undone, the part is not there.
 */
export function Undone({
  busy,
  list,
  press,
  unread,
  workspaceId
}: {
  busy: boolean
  list: undefined | UndoneList
  press: Press
  /** The list could not be read, and there is no earlier one. */
  unread: boolean
  workspaceId: number
}) {
  const [refused, setRefused] = useState<null | string>(null)
  const [asking, setAsking] = useState<Asking | null>(null)
  const [all, setAll] = useState(false)
  const rows = list?.undone ?? []
  const now = new Date()

  if (rows.length === 0 && !refused && !unread) {
    return null
  }

  // What the add-on keeps at the press, not what the list said up to half a minute ago.
  const readNow = async (kept: string) => {
    const { seen, undone } = await historyApi.undone(workspaceId)

    return { one: undone.find(row => row.kept === kept), seen }
  }

  const bringBack = async (kept: string) => {
    setRefused(
      await press(async () => {
        const { one, seen } = await readNow(kept)

        if (!one) {
          throw new Error(text.notThere)
        }

        if (one.again > 0) {
          setAsking({ about: 'again', one, seen })

          return
        }

        await historyApi.bringBack(workspaceId, kept, seen)

        return 'came back'
      })
    )
  }

  const yes = async ({ about, one, seen }: Asking) => {
    setAsking(null)

    const why = await press(async () => {
      if (about === 'let go') {
        await historyApi.letGo(workspaceId, one.kept)

        return
      }

      await historyApi.bringBack(workspaceId, one.kept, seen)

      return 'came back'
    })

    setRefused(why)

    if (why && about === 'again') {
      const found = await readNow(one.kept).catch(() => null)

      // A newer save was made since: the question is asked again, with what is true now.
      if (found?.one && found.seen !== seen) {
        setRefused(null)
        setAsking({ about, one: found.one, seen: found.seen, refused: why })
      }
    }
  }

  return (
    <section aria-label={text.title} className="flex shrink-0 flex-col border-b border-ink/8 px-5 pt-4 pb-3">
      <div className="flex items-center justify-between">
        <h3 className="text-strong font-bold">{text.title}</h3>
        {rows.length > 1 && <span className="text-small text-ink-quiet">{text.newest}</span>}
      </div>
      <Refused why={refused} />
      {unread && <p className="py-1 text-small text-ink-soft">{text.notRead}</p>}
      {rows.length > 0 && (
        <>
          <p className="text-small">{text.note}</p>
          <ul aria-label={text.title} className="flex flex-col">
            {(all ? rows : rows.slice(0, FIRST)).map(one => (
              <li className="flex items-start gap-3 py-2.5" key={one.kept}>
                <span className="flex size-9 shrink-0 items-center justify-center rounded-tile bg-ink/6">
                  <IconFile size={15} />
                </span>
                <div className="flex min-w-0 flex-1 flex-col">
                  <span className="text-body font-bold">{text.files(one.files)}</span>
                  <span className="text-small text-ink-soft">{text.when(whenOf(one.at, now))}</span>
                  <span className="flex flex-wrap gap-4 pt-0.5">
                    <TextButton disabled={busy} onClick={() => void bringBack(one.kept)}>
                      {text.bringBack}
                    </TextButton>
                    <TextButton disabled={busy} onClick={() => setAsking({ about: 'let go', one, seen: '' })}>
                      {text.letGo}
                    </TextButton>
                  </span>
                </div>
              </li>
            ))}
          </ul>
          {!all && rows.length > FIRST && (
            <TextButton className="self-start py-1" onClick={() => setAll(true)}>
              {text.all(rows.length)}
            </TextButton>
          )}
        </>
      )}
      {asking && <Question asking={asking} now={now} onNo={() => setAsking(null)} onYes={() => void yes(asking)} />}
    </section>
  )
}

function Question({ asking, now, onNo, onYes }: { asking: Asking; now: Date; onNo: () => void; onYes: () => void }) {
  const { about, one, refused } = asking
  const words = about === 'again' ? text.again : text.ask

  return (
    <Dialog onClose={onNo} title={words.title(one.files)}>
      <Refused why={refused} />
      {about === 'again' ? (
        <>
          {one.again > 0 && <p className="text-body">{text.again.what(one.again, one.files)}</p>}
          <p className="text-body">{text.again.stay}</p>
        </>
      ) : (
        <p className="text-body">{text.ask.what(one.files, whenOf(one.at, now))}</p>
      )}
      <div className="flex justify-end gap-2">
        <Button onClick={onNo} variant="outline">
          {words.no(one.files)}
        </Button>
        <Button onClick={onYes}>{words.yes(one.files)}</Button>
      </div>
    </Dialog>
  )
}

/** "at 12:14" for today, "on 29 Dec" for a day before. */
function whenOf(at: string, now: Date): string {
  return (new Date(at).toDateString() === now.toDateString() ? text.today : text.earlier)(whenLabel(at, now))
}
