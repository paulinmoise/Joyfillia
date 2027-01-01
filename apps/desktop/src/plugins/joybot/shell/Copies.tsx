import { useQuery } from '@hermes/plugin-sdk'
import { type ReactNode, useState } from 'react'

import { useWorkspaces } from '../brain/useBrain'
import { AgentFace } from '../face'
import { sizeLabel } from '../files'
import { onScreen, openSession, reopenSession, useAgents, useConversationRows } from '../hermes'
import { NoAnswer, whenLabel } from '../history'
import { t } from '../i18n'
import { closeAndSay } from '../landing'
import type { ConversationRow } from '../sessions'
import { size as largeSize } from '../settings/Help'
import { Tag } from '../ui/components/Badge'
import { Button } from '../ui/components/Button'
import { Dialog } from '../ui/components/Dialog'
import { IconFile } from '../ui/components/icons'

import { copiesList, type CopiesRead, type FolderCopy, held, isSession, type SessionFound, type Whose } from './copiesList'

const text = t.copies
/** Slower than the rest of Save and share: each copy is looked at on the disk. */
const REFRESH_MS = 30_000
const MB = 1024 ** 2

const said = (error: unknown, ours: string) => (error instanceof Error && !(error instanceof NoAnswer) && error.message ? error.message : ours)

/** Runs one press, shows why it failed, and reads the list again whatever came of it. */
type Act = (what: string, work: () => Promise<null | string | void>, ours?: string) => Promise<void>

/**
 * The part "Copies" of Save and share (brief 365): each copy of the folder with whose it is, what it holds that the
 * folder does not, its age and size, its Session, and "Throw it away" after a question; and the copies the engine's
 * tidy-up put away, to bring back. A folder with no copy shows nothing.
 */
export function Copies({ workspaceId }: { workspaceId: number }) {
  const list = useQuery({
    queryKey: ['joybot', 'history', 'copies', workspaceId],
    queryFn: () => copiesList.read(workspaceId),
    refetchInterval: REFRESH_MS
  })

  const [doing, setDoing] = useState<null | string>(null)
  const [message, setMessage] = useState<null | string>(null)

  const act: Act = async (what, work, ours = text.noAnswer) => {
    setDoing(what)
    setMessage(null)

    try {
      setMessage((await work()) ?? null)
    } catch (error) {
      setMessage(said(error, ours))
    }

    await list.refetch()
    setDoing(null)
  }

  const read = list.data
  const count = read ? read.copies.length + read.putAway.length : 0

  if (count === 0 && !message && !(list.isError && !read)) {
    return null
  }

  return (
    <section aria-label={text.title} className="flex shrink-0 flex-col border-b border-ink/8 px-5 pt-4 pb-3">
      <div className="flex items-center justify-between">
        <h3 className="text-strong font-bold">{text.title}</h3>
        {count > 0 && <span className="text-small text-ink-quiet">{text.count(count)}</span>}
      </div>
      {!read && <p className="py-1 text-small text-ink-soft">{said(list.error, text.notRead)}</p>}
      {message && (
        <p className="py-1 text-small font-semibold text-stop-ink" role="alert">
          {message}
        </p>
      )}
      {read && count > 0 && (
        <>
          <p className="text-small">{text.note}</p>
          <Rows act={act} doing={doing} read={read} workspaceId={workspaceId} />
        </>
      )}
    </section>
  )
}

/** What a row says of the one a copy belongs to. */
interface Owner {
  title: string
  /** Whether `title` is the Session's or the worker's own, and not ours for one that has none. */
  named: boolean
  /** The Agent whose face stands on the row; none for a copy with no Session. */
  agentId: null | string
  line: string
  session: null | { closed: boolean; row: ConversationRow }
}

const agentOf = (row: ConversationRow) => (row.profile ?? '').trim() || 'default'

/** Whose each copy is, in the words of its row: joined from the add-on's answer, the staff, and the engine's conversations. */
function useOwners(read: CopiesRead): (whose: Whose) => Owner {
  const { agents } = useAgents()
  const rows = useConversationRows()
  const agentIds = agents.map(agent => agent.id)
  const sessionIds = [...read.copies, ...read.putAway].flatMap(({ whose }) => (whose?.sessionId ? [whose.sessionId] : []))
  const missing = [...new Set(sessionIds)].filter(id => !rows.some(row => isSession(row, id))).sort()

  const looked = useQuery({
    queryKey: ['joybot', 'sessions-of-copies', missing, agentIds],
    queryFn: () => copiesList.sessions(missing, agentIds),
    enabled: missing.length > 0 && agents.length > 0,
    refetchInterval: REFRESH_MS
  })

  const sessionOf = (id: string): null | SessionFound => {
    const row = rows.find(one => isSession(one, id))

    return row ? { is: 'open', row } : (looked.data?.[id] ?? (looked.isError ? { is: 'not known' } : null))
  }

  const nameOf = (id: string) => agents.find(agent => agent.id === id)?.name ?? id

  return whose => {
    if (!whose) {
      return { title: text.noSession, named: false, agentId: null, line: text.nobody, session: null }
    }

    const found = whose.sessionId ? sessionOf(whose.sessionId) : null
    const session = found && 'row' in found ? { closed: found.is === 'closed', row: found.row } : null

    if (whose.kind === 'worker') {
      const title = whose.title.trim()

      return { title: title || text.ofWorker, named: title !== '', agentId: whose.agent, line: text.worker(nameOf(whose.agent)), session }
    }

    if (session) {
      const agentId = agentOf(session.row)
      const title = (session.row.title ?? '').trim() || (session.row.preview ?? '').trim()

      return { title: title || text.ofSession, named: title !== '', agentId, line: text.sessionWith(nameOf(agentId)), session }
    }

    return found?.is === 'gone'
      ? { title: text.noSession, named: false, agentId: null, line: text.sessionGone, session }
      : { title: text.ofSession, named: false, agentId: null, line: found ? text.sessionNotRead : '', session }
  }
}

function Rows({ act, doing, read, workspaceId }: { act: Act; doing: null | string; read: CopiesRead; workspaceId: number }) {
  const ownerOf = useOwners(read)
  const workspace = useWorkspaces().find(one => one.id === workspaceId)
  const [asking, setAsking] = useState<FolderCopy | null>(null)
  const now = new Date()

  // The question speaks of what the copy holds at the press, not of what the list said up to 30 seconds ago.
  const ask = (name: string) =>
    act(
      `ask:${name}`,
      async () => {
        const one = (await copiesList.read(workspaceId)).copies.find(copy => copy.name === name)

        if (!one) {
          return text.notThere
        }

        setAsking(one.usable ? one : null)
      },
      text.notRead
    )

  const throwAway = (copy: FolderCopy) => {
    const { session } = ownerOf(copy.whose)

    setAsking(null)
    void act(`throw:${copy.name}`, async () => {
      await copiesList.throwAway(workspaceId, copy)

      // Its own Session has nowhere to work now, so it is closed, as on its strip. A worker's Session here is its Boss's.
      if (copy.whose?.kind === 'session' && session && !session.closed) {
        const done = await closeAndSay({
          conversationId: session.row.id,
          agentId: agentOf(session.row),
          folder: workspace?.folder ?? '',
          onScreen: Boolean(workspace?.folder) && onScreen(session.row.id),
          line: workspace && t.shell.onACopy.thrownAway(workspace.name)
        })

        return done ? null : text.notClosed
      }
    })
  }

  return (
    <>
      <ul aria-label={text.title} className="flex flex-col">
        {read.copies.map(copy => (
          <CopyRow act={act} busy={doing !== null} copy={copy} key={copy.name} now={now} onThrowAway={() => void ask(copy.name)} owner={ownerOf(copy.whose)} />
        ))}
        {read.putAway.map(copy => {
          const owner = ownerOf(copy.whose)

          return (
            <Row
              actions={
                <Press
                  disabled={doing !== null}
                  label={doing === `back:${copy.id}` ? text.bringingBack : text.bringBack}
                  onPress={() => void act(`back:${copy.id}`, () => copiesList.bringBack(workspaceId, copy.id))}
                />
              }
              facts={[owner.line, copy.putAwayAt ? text.putAway(whenLabel(copy.putAwayAt, now)) : '']}
              key={copy.id}
              owner={owner}
              tag={<Tag tone="info">{text.holds.work}</Tag>}
            />
          )
        })}
      </ul>
      {asking && <Question copy={asking} onKeep={() => setAsking(null)} onYes={() => throwAway(asking)} owner={ownerOf(asking.whose)} />}
    </>
  )
}

interface CopyRowProps {
  act: Act
  busy: boolean
  copy: FolderCopy
  now: Date
  onThrowAway: () => void
  owner: Owner
}

function CopyRow({ act, busy, copy, now, onThrowAway, owner }: CopyRowProps) {
  const { session } = owner
  const holds = held(copy)

  const open = ({ closed, row }: NonNullable<Owner['session']>) =>
    act(`open:${copy.name}`, () => (closed ? reopenSession : openSession)(row.id, agentOf(row)), text.notOpened)

  return (
    <Row
      actions={
        <>
          {session && <Press disabled={busy} label={text.open} onPress={() => void open(session)} />}
          {copy.usable && <Press disabled={busy} label={text.throwAway} onPress={onThrowAway} />}
        </>
      }
      facts={[owner.line, copy.madeAt ? text.made(whenLabel(copy.madeAt, now)) : '', copy.usable ? sizeOf(copy.size) : '']}
      note={noteOf(copy)}
      owner={owner}
      tag={<Tag tone={holds === 'work' ? 'info' : 'quiet'}>{text.holds[holds]}</Tag>}
    />
  )
}

function Question({ copy, onKeep, onYes, owner }: { copy: FolderCopy; onKeep: () => void; onYes: () => void; owner: Owner }) {
  return (
    <Dialog onClose={onKeep} title={owner.named ? text.ask.title(owner.title) : text.ask.titleUnnamed}>
      <p className="text-body">{whatItHolds(copy)}</p>
      <div className="flex justify-end gap-2">
        <Button onClick={onKeep} variant="outline">
          {text.ask.no}
        </Button>
        <Button onClick={onYes}>{text.ask.yes}</Button>
      </div>
    </Dialog>
  )
}

function Row({ actions, facts, note, owner, tag }: { actions: ReactNode; facts: string[]; note?: string; owner: Owner; tag: ReactNode }) {
  return (
    <li className="flex items-start gap-3 py-2.5">
      <span className="flex size-9 shrink-0 items-center justify-center">
        {owner.agentId ? (
          <AgentFace id={owner.agentId} size={34} />
        ) : (
          <span className="flex size-9 items-center justify-center rounded-tile bg-ink/6">
            <IconFile size={15} />
          </span>
        )}
      </span>
      <div className="flex min-w-0 flex-1 flex-col">
        <span className="truncate text-body font-bold">{owner.title}</span>
        <span className="text-small text-ink-soft">{text.facts(facts.filter(Boolean))}</span>
        {note && <span className="text-small text-ink-soft">{note}</span>}
        <span className="flex flex-wrap gap-4 pt-0.5">{actions}</span>
      </div>
      {tag}
    </li>
  )
}

function Press({ disabled, label, onPress }: { disabled: boolean; label: string; onPress: () => void }) {
  return (
    <button className="text-small font-bold underline underline-offset-2 disabled:opacity-40" disabled={disabled} onClick={onPress} type="button">
      {label}
    </button>
  )
}

/** The line under a row: why a merge would refuse the copy, before what it would bring in, which is said only when both are known. */
function noteOf(copy: FolderCopy): string | undefined {
  if (!copy.usable) {
    return text.notUsable
  }

  return copy.notMerged ?? (copy.leftItsBranch ? (copy.unsaved === null ? text.leftNotKnown : text.leftItsBranch) : undefined)
}

function sizeOf(size: FolderCopy['size']): string {
  if (!size) {
    return text.counting
  }

  const label = size.bytes < MB ? sizeLabel(size.bytes) : largeSize(size.bytes)

  return size.more ? text.moreThan(label) : label
}

/** What the question says a copy holds. Nothing is said to be empty that is not known to be. */
function whatItHolds(copy: FolderCopy): string {
  const { ask } = text

  const saying = {
    work: () => [
      ask.work(
        ask.and([
          ...(copy.unmerged ? [ask.saves(copy.unmerged)] : []),
          ...(copy.unsaved ? [ask.changes] : []),
          ...(copy.ownHistory ? [ask.ownHistory(copy.ownHistory)] : []),
          ...(copy.leftOut ? [ask.leftOut] : [])
        ])
      ),
      ...([copy.unmerged, copy.unsaved, copy.leftOut].includes(null) ? [ask.maybeMore] : []),
      ask.lost
    ],
    'left out': () => [ask.onlyLeftOut],
    'not known': () => [ask.notKnown],
    nothing: () => [ask.nothing]
  }

  return [...saying[held(copy)](), ask.folderStays].join(' ')
}
