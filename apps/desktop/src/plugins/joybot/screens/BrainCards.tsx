import { host, useQuery, useQueryClient, useValue } from '@hermes/plugin-sdk'
import { type ReactNode, useState } from 'react'

import { brainApi, type NoteChange, refusal, type Tidy, type TidyProposal } from '../brain/api'
import { changeLine, seenIn, tidyLine, timeLabel, visible } from '../brain/notes'
import { t } from '../i18n'
import { cn } from '../ui/cn'
import { Button } from '../ui/components/Button'
import { Glass } from '../ui/components/Glass'

const text = t.brain.cards
const REFRESH_MS = 10_000
/** The lines of a change shown on its card at first; the rest are counted, and opened by the Owner
 *  before "Keep the change" is live (review 191, finding 2: what is kept is what was on the screen). */
const MOST_LINES = 4

type Answer = 'keep-both' | 'leave' | 'merge' | 'move'

/** The two answers of each kind of proposal the screen can read (`tidy.ANSWERS`). Any other kind gets none. */
const ANSWERS: Record<string, { title: (p: TidyProposal) => string; answers: [Answer, string][] }> = {
  same: { title: () => text.tidy.same, answers: [['merge', text.tidy.merge], ['keep-both', text.tidy.keepBoth]] },
  company: { title: p => text.tidy.seenIn(seenIn(p.memories)), answers: [['move', text.tidy.move], ['leave', text.tidy.leave]] }
}

/** The bridge reports a refused call as an Error whose message ends `409: {…}`. */
const changedAgain = (error: unknown) => error instanceof Error && /(?:^|\s)409: /.test(error.message)

/**
 * The right column's cards (JF-13): "Last night's tidy-up" and "A note was changed in the folder",
 * each shown only when its route has something. A card that cannot be read shows nothing, never
 * an answer it does not understand. `onChanged` is told after an answer that changed the Brain.
 */
export function BrainCards({ workspaceId, onChanged }: { workspaceId: number; onChanged: () => void }) {
  return (
    <>
      <TidyCard onChanged={onChanged} />
      <ChangesCard onChanged={onChanged} workspaceId={workspaceId} />
    </>
  )
}

function useOpen() {
  const socket = useValue(host.state.gateway)
  const connectionId = useValue(host.state.connectionId)

  return { enabled: socket === 'open', connectionId }
}

/** After an answer the Memories changed: the notes on screen are read again. */
function useChanged(onChanged: () => void) {
  const client = useQueryClient()

  return () => {
    void client.invalidateQueries({ queryKey: ['joybot', 'brain', 'notes'] })
    void client.invalidateQueries({ queryKey: ['joybot', 'brain', 'map'] })
    onChanged()
  }
}

function Card({ title, waiting, children }: { title: string; waiting: boolean; children: ReactNode }) {
  return (
    <Glass
      aria-label={title}
      className={cn('flex shrink-0 flex-col gap-3 px-5 pt-[18px] pb-4', waiting && 'border-2 border-signal')}
      data-waiting={waiting}
      role="region"
    >
      <h2 className="font-display text-title font-semibold">{title}</h2>
      {children}
    </Glass>
  )
}

function Failure({ said }: { said: null | string }) {
  return said ? (
    <p className="text-small font-semibold text-stop-ink" role="alert">
      {said}
    </p>
  ) : null
}

function TidyCard({ onChanged }: { onChanged: () => void }) {
  const { enabled, connectionId } = useOpen()
  const client = useQueryClient()
  const changed = useChanged(onChanged)
  const key = ['joybot', 'brain', 'tidy', connectionId]
  const tidy = useQuery({ queryKey: key, queryFn: () => brainApi.tidy(), enabled, refetchInterval: REFRESH_MS })
  const [busy, setBusy] = useState<null | number>(null)
  const [failed, setFailed] = useState<null | string>(null)

  const night = tidy.data?.night ?? null
  const proposals = tidy.data?.proposals ?? []

  if (proposals.length === 0 && !(night && night.merged > 0)) {
    return null
  }

  const answer = (proposal: TidyProposal, given: Answer) => {
    setBusy(proposal.id)
    setFailed(null)
    brainApi
      .answerTidy(proposal.id, given, proposal.shown)
      .then((now: Tidy) => {
        client.setQueryData(key, now)
        changed()
      })
      .catch((failure: unknown) => {
        // A Memory changed since the card was drawn: nothing was done; the card is read again.
        if (changedAgain(failure)) {
          setFailed(text.tidy.again)
          void tidy.refetch()
        } else {
          setFailed(refusal(failure) ?? t.brain.states.failed)
        }
      })
      .finally(() => setBusy(null))
  }

  return (
    <Card title={text.tidy.title} waiting={proposals.length > 0}>
      <p className="-mt-2 text-body text-ink-soft">{tidyLine(night, proposals.length)}</p>
      {proposals.map(proposal => {
        const known = ANSWERS[proposal.kind]
        // "Seen in 2 Workspaces" is one Memory's words, found in several places: said once.
        const words = proposal.kind === 'company' ? proposal.memories.slice(0, 1) : proposal.memories

        return (
            <div className="flex flex-col gap-2 rounded-group bg-white/70 px-4 py-3" key={proposal.id}>
              {known && <p className="text-body font-bold">{known.title(proposal)}</p>}
              <ul className="flex flex-col gap-1 border-l-2 border-ink/15 pl-3">
                {words.map(memory => (
                  <li className="text-body break-words" key={memory.id}>
                    {visible(memory.text)}
                  </li>
                ))}
              </ul>
              {known && (
                <div className="flex flex-wrap gap-2 pt-1">
                  {known.answers.map(([given, label], i) => (
                    <Button disabled={busy !== null} key={given} onClick={() => answer(proposal, given)} size="md" variant={i === 0 ? 'primary' : 'outline'}>
                      {label}
                    </Button>
                  ))}
                </div>
              )}
            </div>
        )
      })}
      <Failure said={failed} />
    </Card>
  )
}

function ChangesCard({ workspaceId, onChanged }: { workspaceId: number; onChanged: () => void }) {
  const { enabled, connectionId } = useOpen()
  const client = useQueryClient()
  const changed = useChanged(onChanged)
  const key = ['joybot', 'brain', 'note-changes', connectionId, workspaceId]
  const changes = useQuery({ queryKey: key, queryFn: () => brainApi.noteChanges(workspaceId), enabled, refetchInterval: REFRESH_MS })
  const [busy, setBusy] = useState(false)
  const [failed, setFailed] = useState<null | string>(null)
  // The changes the Owner opened whole, by their digest: a change that differs since is closed again.
  const [opened, setOpened] = useState<ReadonlySet<string>>(new Set())

  const waiting = changes.data ?? []

  if (waiting.length === 0) {
    return null
  }

  const run = (work: () => Promise<NoteChange[]>, brainChanged: boolean) => {
    setBusy(true)
    setFailed(null)
    work()
      .then(now => {
        client.setQueryData(key, now)

        if (brainChanged) {
          changed()
        }
      })
      .catch((failure: unknown) => {
        setFailed(changedAgain(failure) ? text.change.again : (refusal(failure) ?? t.brain.states.failed))
        void changes.refetch()
      })
      .finally(() => setBusy(false))
  }

  const now = new Date()

  return (
    <Card title={text.change.title} waiting>
      {waiting.map(change => {
        // The lines on the screen are the lines "Keep the change" counts: one list for both.
        const drawn = opened.has(change.digest) ? change.lines : change.lines.slice(0, MOST_LINES)
        const hidden = change.lines.length - drawn.length

        return (
          <div className="flex flex-col gap-2" key={change.file}>
            <p className="-mt-1 text-body text-ink-soft">{text.change.when(visible(change.file), timeLabel(change.changedAt, now))}</p>
            <ul className="flex max-h-[360px] flex-col gap-1 overflow-y-auto">
              {drawn.map((line, i) => (
                <li className="text-body break-words" key={i}>
                  {changeLine(line)}
                </li>
              ))}
              {hidden > 0 && (
                <li>
                  <button
                    className="text-small text-ink-soft underline underline-offset-2"
                    onClick={() => setOpened(was => new Set(was).add(change.digest))}
                    type="button"
                  >
                    {text.change.more(hidden)}
                  </button>
                </li>
              )}
            </ul>
            {!change.readable && <p className="text-small text-ink-soft">{text.change.unreadable}</p>}
            <div className="flex flex-wrap gap-2 pt-1">
              {change.readable && (
                <Button
                  disabled={busy || hidden > 0}
                  onClick={() => run(() => brainApi.keepNoteChange(workspaceId, change.file, change.digest, drawn.length), true)}
                  size="md"
                >
                  {text.change.keep}
                </Button>
              )}
              <Button disabled={busy} onClick={() => run(() => brainApi.putNoteBack(workspaceId, change.file), false)} size="md" variant="outline">
                {text.change.putBack}
              </Button>
            </div>
          </div>
        )
      })}
      <Failure said={failed} />
    </Card>
  )
}
