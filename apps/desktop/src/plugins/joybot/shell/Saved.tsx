import { useState } from 'react'

import { visible } from '../brain/notes'
import { type FolderSave, historyApi, type LookBack, whenLabel } from '../history'
import { t } from '../i18n'
import { cn } from '../ui/cn'
import { Tag } from '../ui/components/Badge'
import { Button } from '../ui/components/Button'
import { Dialog } from '../ui/components/Dialog'

import { type Press, Refused, TextButton } from './press'

const text = t.shell.panel.files.saves

/** The open question, holding what it was opened about: the save, and the add-on's look at it. */
interface Asking {
  look: LookBack
  save: FolderSave
  /** Why the yes before this one was refused. */
  refused?: string
}

/**
 * The part "Saved" of Save and share (JF-11): the saves, newest first, each only here or shared. One the add-on says can
 * be brought back (`back`) is offered (brief 385), after one question that says how many files change and which files its
 * older rules would let in. What may be brought back, and how nothing is lost on the way, is the add-on's (`history.saves`,
 * `history.look_back`, `history.back_to`).
 */
export function Saved({ busy, older, press, saves, workspaceId }: { busy: boolean; older: boolean; press: Press; saves: FolderSave[]; workspaceId: number }) {
  const [refused, setRefused] = useState<null | string>(null)
  const [asking, setAsking] = useState<Asking | null>(null)
  const now = new Date()

  const ask = async (save: FolderSave) => {
    setRefused(
      await press(async () => {
        setAsking({ look: await historyApi.lookBack(workspaceId, save.id), save })
      })
    )
  }

  const yes = async ({ look, save }: Asking) => {
    setAsking(null)

    const why = await press(async () => {
      await historyApi.backTo(workspaceId, save.id, look.seen)

      return 'came back'
    })

    setRefused(why)

    if (why) {
      const found = await historyApi.lookBack(workspaceId, save.id).catch(() => null)

      // A newer save was made since: the question is asked again, with the number that is true now.
      if (found && found.seen !== look.seen) {
        setRefused(null)
        setAsking({ look: found, save, refused: why })
      }
    }
  }

  return (
    <section aria-label={text.saved} className="flex shrink-0 flex-col pb-2">
      <div className="flex shrink-0 items-center justify-between px-5 pt-4 pb-1">
        <h3 className="text-strong font-bold">{text.saved}</h3>
        <span className="text-small text-ink-quiet">{text.newest}</span>
      </div>
      <div className="px-5">
        <Refused why={refused} />
      </div>
      {saves.length === 0 ? (
        <p className="px-5 py-3 text-body text-ink-soft">{text.noSaves}</p>
      ) : (
        <ul aria-label={text.saved} className="flex shrink-0 flex-col">
          {saves.map(one => (
            <li className="flex items-center gap-3 px-5 py-2.5" key={one.id}>
              <span aria-hidden className={cn('size-3 shrink-0 rounded-full border-[2.5px] border-ink', one.shared && 'bg-ink')} />
              <span className="min-w-0 flex-1 truncate text-body font-semibold">{one.line}</span>
              <span className="hidden w-[118px] shrink-0 truncate text-small text-ink-soft sm:block">{text.byWhen(one.by, whenLabel(one.at, now))}</span>
              {/* The newest has none: with nothing unsaved the folder is already there, and else Undo all goes there. Nor
                  has one made inside a copy, which the folder never was like. */}
              <span className="flex w-[86px] shrink-0">
                {one.back && (
                  <TextButton aria-label={text.bringSave.of(one.line)} disabled={busy} onClick={() => void ask(one)}>
                    {text.bringSave.button}
                  </TextButton>
                )}
              </span>
              <span className="flex w-[78px] shrink-0 justify-end">
                <Tag tone={one.shared ? 'ok' : 'quiet'}>{one.shared ? text.sharedTag : text.onlyHereTag}</Tag>
              </span>
            </li>
          ))}
        </ul>
      )}
      {older && <p className="px-5 py-2 text-small text-ink-soft">{text.older}</p>}
      {asking && (
        <Dialog onClose={() => setAsking(null)} title={text.bringSave.title(asking.save.line)}>
          <Refused why={asking.refused} />
          <p className="text-body">{text.bringSave.what(asking.look.files)}</p>
          <p className="text-body">{text.bringSave.then(asking.look.files)}</p>
          {asking.look.letIn && <p className="text-body wrap-anywhere">{text.bringSave.letIn(asking.look.letIn.names.map(one => visible(one)), asking.look.letIn.count)}</p>}
          {asking.look.own.length > 0 && <p className="text-body wrap-anywhere">{text.bringSave.own(asking.look.own.map(one => visible(one)))}</p>}
          <div className="flex justify-end gap-2">
            <Button onClick={() => setAsking(null)} variant="outline">
              {text.bringSave.no}
            </Button>
            <Button onClick={() => void yes(asking)}>{text.bringSave.yes}</Button>
          </div>
        </Dialog>
      )}
    </section>
  )
}
