import { useQuery } from '@hermes/plugin-sdk'
import { createContext, type FormEvent, useContext, useEffect, useState } from 'react'
import { createPortal } from 'react-dom'

import type { Workspace } from '../brain/api'
import { historyApi, NoAnswer, onlyHere, whenLabel } from '../history'
import { t } from '../i18n'
import { cn } from '../ui/cn'
import { SectionLabel, Tag } from '../ui/components/Badge'
import { Button } from '../ui/components/Button'
import { Dialog } from '../ui/components/Dialog'

import { ChangeRow } from './ChangeRow'
import { Copies } from './Copies'
import { useSaveLine } from './saveLine'

const text = t.shell.panel.files.saves
const REFRESH_MS = 4_000

/**
 * Places the tool panel gives this view outside its white card: one in the panel's heading row (for
 * "Get the latest") and one below the card, on the glass (for the foot). Without them, as when the
 * view is shown on its own, both are drawn inside the view.
 */
export const PanelPlaces = createContext<{ foot: HTMLElement | null; heading: HTMLElement | null }>({ foot: null, heading: null })

/** The add-on's own words when it refused, or ours when it said nothing or no answer came. */
const said = (error: unknown, ours: string = text.failed) =>
  error instanceof Error && !(error instanceof NoAnswer) && error.message ? error.message : ours

/** What is running, so that only the button pressed shows it: Save, Share them, Get the latest, or another. */
type Doing = 'getLatest' | 'other' | 'save' | 'share'

/**
 * The second view of the Files tool (JF-11): what changed in the Workspace's folder since the last
 * save, a save with a line, Undo all (which can be brought back), and the saves, newest first.
 * Each change is a `ChangeRow`; the line of the save is an Agent's proposal until the Owner types (`useSaveLine`).
 * When the folder has an online copy, "Get the latest" and "Share them" (only the Owner's own press
 * shares; an Agent's share waits on the Approvals screen).
 */
export function SaveAndShare({ onBack, workspace }: { onBack: () => void; workspace: Workspace }) {
  const changes = useQuery({
    queryKey: ['joybot', 'history', 'changes', workspace.id],
    queryFn: () => historyApi.changes(workspace.id),
    refetchInterval: REFRESH_MS
  })

  const saves = useQuery({
    queryKey: ['joybot', 'history', 'saves', workspace.id],
    queryFn: () => historyApi.saves(workspace.id),
    refetchInterval: REFRESH_MS
  })

  const online = useQuery({
    queryKey: ['joybot', 'history', 'online', workspace.id],
    queryFn: async () => historyApi.onlineStatus(workspace.id),
    refetchInterval: REFRESH_MS
  })

  const hasOnlineCopy = Boolean(changes.data?.history && online.data?.online)

  // The site's own page for a new review request. Asked only when there is an online copy; nothing goes online.
  const review = useQuery({
    queryKey: ['joybot', 'history', 'review', workspace.id],
    queryFn: async () => historyApi.reviewAddress(workspace.id),
    enabled: hasOnlineCopy,
    refetchInterval: REFRESH_MS
  })

  const places = useContext(PanelPlaces)
  const { by, line, saved, type } = useSaveLine(changes.data?.proposed)
  const [doing, setDoing] = useState<Doing | null>(null)
  const [failed, setFailed] = useState<null | string>(null)
  const [asking, setAsking] = useState(false)
  // What the last Undo all kept, to bring back, until something changes again or is saved.
  const [kept, setKept] = useState<null | string>(null)

  const changed = changes.data?.changes ?? []
  const listed = saves.data?.saves ?? []
  const foot = onlyHere(listed)
  const now = new Date()

  useEffect(() => {
    if (kept && changed.length > 0) {
      setKept(null)
    }
  }, [kept, changed.length])

  const readAgain = () => Promise.all([changes.refetch(), saves.refetch(), online.refetch(), review.refetch()])

  const busy = doing !== null

  const act = (work: () => Promise<unknown>, what: Doing = 'other', ours?: string) => {
    setDoing(what)
    setFailed(null)

    return work()
      .catch((error: unknown) => setFailed(said(error, ours)))
      .finally(() => setDoing(null))
  }

  const save = (event: FormEvent) => {
    event.preventDefault()

    if (!line.trim() || busy) {
      return
    }

    void act(async () => {
      await historyApi.save(workspace.id, line.trim())
      saved()
      setKept(null)
      await readAgain()
    }, 'save')
  }

  const undoAll = () => {
    setAsking(false)
    void act(async () => {
      const keptNow = await historyApi.undoAll(workspace.id)

      // Read first, so the changes just taken away do not count as a new change.
      await readAgain()
      setKept(keptNow)
    })
  }

  const bringBack = () => {
    if (!kept) {
      return
    }

    void act(async () => {
      await historyApi.bringBack(workspace.id, kept)
      setKept(null)
      await readAgain()
    })
  }

  const start = () =>
    void act(async () => {
      await historyApi.start(workspace.id)
      await readAgain()
    })

  const getLatest = () =>
    void act(async () => {
      const got = await historyApi.getLatest(workspace.id)

      await readAgain()

      if (got.clash.length > 0) {
        setFailed(text.clash(got.clash.map(one => one.path)))
      }
    }, 'getLatest', text.noAnswer)

  const share = () =>
    void act(async () => {
      await historyApi.share(workspace.id)
      await readAgain()
    }, 'share', text.noAnswer)

  // Opens the page in the Owner's browser; the address is the add-on's, and only https is ever opened.
  const reviewPage = review.data?.address?.startsWith('https://') ? review.data.address : null

  const askForReview = () => {
    if (reviewPage) {
      void act(() => window.hermesDesktop.openExternal(reviewPage))
    }
  }

  const unread = changes.isError && !changes.data
  const noHistory = changes.data?.history === false
  const hasOnline = hasOnlineCopy

  const getLatestButton = hasOnline && (
    <Button disabled={busy} onClick={getLatest} variant="outline">
      {doing === 'getLatest' ? text.gettingLatest : text.getLatest}
    </Button>
  )

  const footParts = (
    <>
      <p className="flex min-w-0 flex-1 items-center gap-2 text-small">
        {foot.count > 0 && (
          <>
            <span aria-hidden className="size-2 shrink-0 rounded-full bg-ink-quiet" />
            <span className="truncate">{text.onlyHereFoot(foot.count, foot.more)}</span>
          </>
        )}
      </p>
      <Button disabled={busy} onClick={onBack} variant="outline">
        {text.back}
      </Button>
      {hasOnline && foot.count > 0 && (
        <Button disabled={busy} onClick={share}>
          {doing === 'share' ? text.sharing : text.share}
        </Button>
      )}
      {hasOnline && foot.count === 0 && listed.length > 0 && reviewPage && (
        <Button disabled={busy} onClick={askForReview}>
          {text.askForReview}
        </Button>
      )}
    </>
  )

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="flex min-h-0 flex-1 flex-col overflow-y-auto">
        {(failed || unread) && (
          <p className="px-5 pt-3 text-small font-semibold text-stop-ink" role="alert">
            {failed ?? said(changes.error, text.unreachable)}
          </p>
        )}

        {getLatestButton && !places.heading && <div className="flex shrink-0 justify-end px-5 pt-3">{getLatestButton}</div>}

        {noHistory && (
          <div className="flex flex-col items-start gap-2 px-5 py-5">
            <p className="text-body font-bold">{text.noHistory}</p>
            <p className="text-small text-ink-soft">{text.startNote}</p>
            <Button className="mt-1" disabled={busy} onClick={start}>
              {text.start}
            </Button>
          </div>
        )}

        {changes.data?.history && (
          <>
            <div className="flex shrink-0 items-center gap-3 border-b border-ink/8 py-3.5 pr-5 pl-5">
              <h3 className="shrink-0 text-strong font-bold">{text.notSaved}</h3>
              <p className="min-w-0 flex-1 truncate text-small text-ink-quiet">{changed.length > 0 ? text.since(changed.length) : ''}</p>
              {kept ? (
                <button className="shrink-0 text-small font-bold underline underline-offset-2" disabled={busy} onClick={bringBack} type="button">
                  {text.bringBack}
                </button>
              ) : (
                changed.length > 0 && (
                  <button className="shrink-0 text-small font-bold underline underline-offset-2" disabled={busy} onClick={() => setAsking(true)} type="button">
                    {text.undoAll}
                  </button>
                )
              )}
            </div>

            {changed.length === 0 ? (
              <p className="border-b border-ink/8 px-5 py-4 text-body text-ink-soft">{text.nothing}</p>
            ) : (
              <ul aria-label={text.changesLabel} className="flex shrink-0 flex-col">
                {changed.map(change => (
                  <ChangeRow change={change} key={`${change.kind}:${change.path}`} />
                ))}
              </ul>
            )}

            <form className="flex shrink-0 flex-col gap-2 border-b border-ink/8 px-5 py-4" onSubmit={save}>
              <SectionLabel>
                <label htmlFor={`joy-save-line-${workspace.id}`}>{text.about}</label>
              </SectionLabel>
              <div className="flex items-center gap-2">
                <input
                  className="h-11 min-w-0 flex-1 rounded-field border border-line bg-white px-3.5 text-body outline-none placeholder:text-placeholder"
                  id={`joy-save-line-${workspace.id}`}
                  maxLength={200}
                  onChange={event => type(event.target.value)}
                  placeholder={text.aboutHint}
                  value={line}
                />
                <Button disabled={busy || !line.trim()} size="md" type="submit">
                  {doing === 'save' ? text.saving : text.save}
                </Button>
              </div>
              <p className="text-small text-ink-soft">{by ? `${text.aboutBy(by)} ${text.aboutNote}` : text.aboutNote}</p>
              <NotInSaves names={changes.data.ownHistory} words={text.ownHistory} />
              <NotInSaves names={changes.data.notLookedAt} words={text.notLookedAt} />
            </form>

            <Copies key={workspace.id} workspaceId={workspace.id} />

            <div className="flex shrink-0 items-center justify-between px-5 pt-4 pb-1">
              <h3 className="text-strong font-bold">{text.saved}</h3>
              <span className="text-small text-ink-quiet">{text.newest}</span>
            </div>
            {listed.length === 0 ? (
              <p className="px-5 py-3 text-body text-ink-soft">{text.noSaves}</p>
            ) : (
              <ul aria-label={text.saved} className="flex shrink-0 flex-col pb-2">
                {listed.map(one => (
                  <li className="flex items-center gap-3 px-5 py-2.5" key={one.id}>
                    <span aria-hidden className={cn('size-3 shrink-0 rounded-full border-[2.5px] border-ink', one.shared && 'bg-ink')} />
                    <span className="min-w-0 flex-1 truncate text-body font-semibold">{one.line}</span>
                    <span className="hidden w-[150px] shrink-0 truncate text-small text-ink-soft sm:block">{text.byWhen(one.by, whenLabel(one.at, now))}</span>
                    <Tag tone={one.shared ? 'ok' : 'quiet'}>{one.shared ? text.sharedTag : text.onlyHereTag}</Tag>
                  </li>
                ))}
              </ul>
            )}
          </>
        )}
      </div>

      {places.foot ? (
        createPortal(<div className="flex min-w-0 flex-1 items-center gap-2">{footParts}</div>, places.foot)
      ) : (
        <div className="flex shrink-0 items-center gap-2 border-t border-ink/8 py-2.5 pr-2.5 pl-5">{footParts}</div>
      )}
      {getLatestButton && places.heading && createPortal(getLatestButton, places.heading)}

      {asking && (
        <Dialog onClose={() => setAsking(false)} title={text.undoTitle}>
          <p className="text-body">{text.undoAsk}</p>
          <div className="flex justify-end gap-2">
            <Button onClick={() => setAsking(false)} variant="outline">
              {text.undoNo}
            </Button>
            <Button onClick={undoAll}>{text.undoYes}</Button>
          </div>
        </Dialog>
      )}
    </div>
  )
}

/** What the next save does not take in, by name; nothing when there is none. */
function NotInSaves({ names, words }: { names?: string[]; words: (names: string, one: boolean) => string }) {
  return names ? <p className="text-small text-ink-soft">{words(t.copies.firstOf(names), names.length === 1)}</p> : null
}
