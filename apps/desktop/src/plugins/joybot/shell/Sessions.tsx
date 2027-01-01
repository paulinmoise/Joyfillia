import { type FormEvent, Fragment, useEffect, useState } from 'react'

import { CHIEF_OF_STAFF_ID, type JoyAgent } from '../agents'
import { brainApi, type Workspace } from '../brain/api'
import { useDraftTitle } from '../chat/GuidedSession'
import { askForTerminal } from '../chat/thread'
import { useDraftSession } from '../draft'
import { AgentFace } from '../face'
import {
  closedConversations,
  openSession,
  renameSessionTo,
  reopenSession,
  startSession,
  useConversationRows,
  useLiveStatuses
} from '../hermes'
import { t } from '../i18n'
import { closeFromList } from '../landing'
import { openGetPro } from '../licence/proDialog'
import { closedIn, type ConversationRow, inFolder, inOwnersOrder, moved, type Session, sessionsIn } from '../sessions'
import { type Team, workerState } from '../team/api'
import { reportsOfSession, useTeamReports, waitingOf } from '../team/reports'
import { teamOfSession, useTeams } from '../team/useTeams'
import { cn } from '../ui/cn'
import { AGENT_BG } from '../ui/components/agentColor'
import { AlertBadge, SectionLabel, StatusDot } from '../ui/components/Badge'
import { IconCheck, IconChevronDown, IconMore, IconPlus } from '../ui/components/icons'
import { Mascot } from '../ui/mascots/Mascot'

import { noteSavedWorkspace } from './workspaces'

const text = t.shell.sessions
/** The page of a conversation that has not had its first message yet. */
const NEW_CONVERSATION = '/'

/**
 * The Sessions of one Workspace: each a conversation with one Agent in the Workspace's folder.
 * The "+" starts one. With several Agents to choose from, it asks which.
 */
export function Sessions({
  openId,
  path,
  staff,
  workspace
}: {
  /** The conversation on screen, if one is. */
  openId: null | string
  path: string
  /** Every Agent, as the list shows them. */
  staff: JoyAgent[]
  workspace: Workspace
}) {
  const rows = useConversationRows()
  const live = useLiveStatuses()
  const draft = useDraftSession()
  const teams = useTeams()
  const teamReports = useTeamReports()
  const [folded, setFolded] = useState(false)
  const [choosing, setChoosing] = useState(false)
  const [failed, setFailed] = useState<null | string>(null)
  // The Session whose small menu is open, the one being renamed with what is typed, and one just closed.
  const [menuFor, setMenuFor] = useState<null | string>(null)
  const [renaming, setRenaming] = useState<null | { id: string; name: string }>(null)
  const [closed, setClosed] = useState<ReadonlySet<string>>(new Set())
  const [actionFailed, setActionFailed] = useState<null | string>(null)
  const [notClosed, setNotClosed] = useState<null | string>(null)
  // Free's sentence when the Owner pressed "+" and this Workspace has all the open Sessions Free allows.
  const [full, setFull] = useState<null | string>(null)

  // The Owner's order while a move is on its way to the store, the row a dragged one is over, and
  // the closed Sessions: the engine's list of them, whether it is unfolded, and one being opened again.
  const [ownOrder, setOwnOrder] = useState<null | string[]>(null)
  const [dragging, setDragging] = useState<null | string>(null)
  const [over, setOver] = useState<null | string>(null)
  const [archived, setArchived] = useState<ConversationRow[]>([])
  const [showClosed, setShowClosed] = useState(false)
  const [reopened, setReopened] = useState<ReadonlySet<string>>(new Set())

  const standing = new Set(staff.map(agent => agent.chatSessionId).filter((id): id is string => Boolean(id)))

  // A Session leaves the list the moment it is closed, before the engine's list says so.
  const sessions = inOwnersOrder(
    sessionsIn(workspace.folder, rows, { live, standing }).filter(session => !closed.has(session.id)),
    ownOrder ?? workspace.sessionOrder ?? []
  )

  // The sentence goes away with the count that caused it: a Session closed makes room.
  useEffect(() => setFull(null), [sessions.length, workspace.id])

  const closedSessions = closedIn(workspace.folder, archived, standing).filter(session => !reopened.has(session.id))
  const closedCount = closed.size

  // The closed ones are asked for when the list is first shown, and again after each close.
  useEffect(() => {
    let current = true

    closedConversations()
      .then(found => current && setArchived(found))
      .catch(() => {
        // Not known: the list of closed Sessions is then not offered.
      })

    return () => {
      current = false
    }
  }, [workspace.id, closedCount])

  // What the store says is the order again once it has caught up with a move.
  // (Compared as text: the store's answer is a new list every few seconds, changed or not.)
  const storedOrder = (workspace.sessionOrder ?? []).join(' ')

  useEffect(() => setOwnOrder(null), [workspace.id, storedOrder])
  // A Session that was just started is on the list before it has a first message.
  const starting = path === NEW_CONVERSATION && draft && inFolder(draft.folder, workspace.folder) ? draft : null
  const startingTitle = useDraftTitle(starting)
  const members = staff.filter(agent => workspace.memberIds.includes(agent.id))
  // A Workspace nobody was added to yet can still be worked in: any Agent may start.
  const candidates = members.length > 0 ? members : staff

  const start = async (agent: JoyAgent) => {
    setChoosing(false)

    if (!workspace.folder) {
      return
    }

    // `startSession` checks Free's limit; it gives the sentence back when there is no room for one more.
    const refused = await startSession(agent.id, workspace.folder)

    if (refused) {
      setFull(refused)

      return
    }

    setFull(null)

    // An Agent that works in a Workspace reads and writes its memory. The Chief of Staff belongs to the whole Company.
    if (agent.id !== CHIEF_OF_STAFF_ID && !workspace.memberIds.includes(agent.id)) {
      brainApi
        .saveWorkspace(workspace.id, { memberIds: [...workspace.memberIds, agent.id] })
        .then(noteSavedWorkspace)
        .catch(() => {
          // The Session still starts. The Owner can add the Agent in the Brain.
        })
    }
  }

  const add = () => {
    if (candidates.length === 1) {
      void start(candidates[0])
    } else {
      setChoosing(open => !open)
    }
  }

  const open = (session: Session) => {
    setFailed(null)
    openSession(session.id, session.agentId).catch(() => setFailed(session.id))
  }

  const nameOf = (agentId: string) => staff.find(agent => agent.id === agentId)?.name ?? agentId

  /** A worker is watched in its Boss's Session, in the Terminal tool. */
  const openWorker = (session: Session) => {
    setFailed(null)
    openSession(session.id, session.agentId)
      .then(askForTerminal)
      .catch(() => setFailed(session.id))
  }

  const saveName = (event: FormEvent, session: Session) => {
    event.preventDefault()

    const name = renaming?.name.trim() ?? ''

    setRenaming(null)

    if (!name || name === session.title) {
      return
    }

    setActionFailed(null)
    renameSessionTo(session.id, session.agentId, name).catch(() => setActionFailed(session.id))
  }

  /** Put a Session where another is (or last), show it at once and keep it. */
  const move = (id: string, before: null | string) => {
    const ids = sessions.map(session => session.id)
    const next = moved(ids, id, before)

    setMenuFor(null)
    setDragging(null)
    setOver(null)

    if (next.join() === ids.join()) {
      return
    }

    setActionFailed(null)
    setOwnOrder(next)
    brainApi
      .saveSessionOrder(workspace.id, next)
      .then(noteSavedWorkspace)
      .catch(() => {
        setOwnOrder(null)
        setActionFailed(id)
      })
  }

  const step = (session: Session, by: -1 | 1) => {
    const ids = sessions.map(found => found.id)
    const at = ids.indexOf(session.id)
    // One up: before the one above. One down: before the one after the next, or last.
    const before = by === -1 ? ids[at - 1] : (ids[at + 2] ?? null)

    if (by === -1 ? at > 0 : at < ids.length - 1) {
      move(session.id, before ?? null)
    }
  }

  const reopen = (session: Session) => {
    setActionFailed(null)
    setReopened(now => new Set(now).add(session.id))
    reopenSession(session.id, session.agentId).catch(() => {
      setReopened(now => new Set([...now].filter(id => id !== session.id)))
      setActionFailed(session.id)
    })
  }

  const close = async (session: Session) => {
    const onScreen = openId === session.id && !starting

    setMenuFor(null)
    setActionFailed(null)
    setNotClosed(null)
    setClosed(now => new Set(now).add(session.id))

    const done = await closeFromList({ conversationId: session.id, agentId: session.agentId, folder: workspace.folder ?? '', onScreen })

    // It did not close: it comes back, and says so.
    if (!done) {
      setClosed(now => new Set([...now].filter(id => id !== session.id)))
      setNotClosed(session.id)
    }
  }

  return (
    <div className="mx-2 flex shrink-0 flex-col border-t border-ink/8 pt-2 pb-1">
      <div className="flex shrink-0 items-center gap-1 pr-1 pl-1.5">
        <button
          aria-expanded={!folded}
          aria-label={folded ? t.shell.list.unfold(text.title) : t.shell.list.fold(text.title)}
          className="flex h-8 min-w-0 flex-1 items-center gap-1.5 rounded-row text-left"
          onClick={() => setFolded(now => !now)}
          type="button"
        >
          <IconChevronDown className={cn('shrink-0 text-ink-quiet', folded && '-rotate-90')} size={14} />
          <SectionLabel className="min-w-0 flex-1 truncate">{text.title}</SectionLabel>
        </button>
        {workspace.folder && candidates.length > 0 && (
          <button
            aria-expanded={candidates.length > 1 ? choosing : undefined}
            aria-label={text.add}
            className="flex size-8 shrink-0 items-center justify-center rounded-tile hover:bg-ink/6"
            onClick={add}
            type="button"
          >
            <IconPlus size={16} />
          </button>
        )}
      </div>

      {full && (
        <p className="mb-1 flex flex-col items-start gap-1 rounded-row bg-white/55 px-2.5 py-2 text-small text-ink-soft" role="status">
          {full}
          <button className="font-bold text-ink underline decoration-1" onClick={() => openGetPro(full)} type="button">
            {t.licence.getPro}
          </button>
        </p>
      )}

      {choosing && (
        <div aria-label={text.withWhom} className="mb-1 flex flex-col gap-0.5 rounded-row bg-white/55 p-1" role="menu">
          {candidates.map(agent => (
            <button
              className="flex h-9 items-center gap-2 rounded-row px-2 text-left text-body font-semibold hover:bg-ink/6"
              key={agent.id}
              onClick={() => void start(agent)}
              role="menuitem"
              type="button"
            >
              <Mascot name={agent.mascot} size={24} />
              <span className="min-w-0 flex-1 truncate">{agent.name}</span>
            </button>
          ))}
        </div>
      )}

      {!folded && (
        <ul className="flex flex-col gap-0.5">
          {starting && (
            <li>
              <span aria-current="true" className="flex h-10 items-center gap-2.5 rounded-row bg-white/70 px-2 shadow-sm">
                <AgentFace id={starting.agentId} size={26} />
                <span className="min-w-0 flex-1 truncate text-body-lg font-bold">{startingTitle}</span>
                <span className="shrink-0 text-small text-ink-quiet">{text.state.fresh}</span>
              </span>
            </li>
          )}
          {sessions.map(session => {
            const isOpen = openId === session.id && !starting
            const name = session.title || text.untitled

            if (renaming?.id === session.id) {
              return (
                <li key={session.id}>
                  <form className="flex h-10 items-center gap-2 rounded-row bg-white/70 px-2 shadow-sm" onSubmit={event => saveName(event, session)}>
                    <AgentFace id={session.agentId} size={26} />
                    <input
                      aria-label={text.newName}
                      autoFocus
                      className="min-w-0 flex-1 bg-transparent text-body-lg font-bold outline-none"
                      maxLength={80}
                      onChange={event => setRenaming({ id: session.id, name: event.target.value })}
                      onKeyDown={event => event.key === 'Escape' && setRenaming(null)}
                      value={renaming.name}
                    />
                    <button aria-label={text.saveName} className="flex size-7 shrink-0 items-center justify-center rounded-tile hover:bg-ink/6" type="submit">
                      <IconCheck size={15} />
                    </button>
                  </form>
                </li>
              )
            }

            const team = teamOfSession(teams, session.id)?.team

            return (
              <Fragment key={session.id}>
              <li
                className={cn('group/session relative', over === session.id && dragging !== session.id && 'border-t-2 border-ink')}
                draggable
                onDragEnd={() => {
                  setDragging(null)
                  setOver(null)
                }}
                onDragOver={event => {
                  if (dragging) {
                    event.preventDefault()
                    setOver(session.id)
                  }
                }}
                onDragStart={event => {
                  event.dataTransfer.effectAllowed = 'move'
                  setDragging(session.id)
                }}
                onDrop={event => {
                  event.preventDefault()

                  if (dragging) {
                    move(dragging, session.id)
                  }
                }}
              >
                <button
                  aria-current={isOpen ? 'true' : undefined}
                  aria-label={text.open(name, nameOf(session.agentId), text.state[session.state === 'needs-owner' ? 'needsOwner' : session.state])}
                  className={cn(
                    'flex h-10 w-full items-center gap-2.5 rounded-row px-2 text-left',
                    session.state === 'needs-owner' ? 'bg-signal/26 hover:bg-signal/36' : isOpen ? 'bg-white/70 shadow-sm' : 'hover:bg-ink/6'
                  )}
                  onClick={() => open(session)}
                  type="button"
                >
                  <AgentFace id={session.agentId} size={26} />
                  <span className={cn('min-w-0 flex-1 truncate text-body-lg', isOpen || session.state !== 'idle' ? 'font-bold' : 'font-semibold')}>
                    {failed === session.id ? t.shell.roster.openFailed : name}
                  </span>
                  {team && <span className="shrink-0 rounded-chip bg-ink px-1.5 py-0.5 text-[10px] font-bold tracking-wide text-canvas">{t.team.list.boss}</span>}
                  {team && !isOpen && waitingOf(reportsOfSession(teamReports, session.id)) > 0 && (
                    <span
                      aria-label={t.team.reports.waiting(waitingOf(reportsOfSession(teamReports, session.id)))}
                      className="shrink-0 rounded-chip bg-signal/40 px-1.5 py-0.5 text-[10px] font-bold text-ink"
                    >
                      {waitingOf(reportsOfSession(teamReports, session.id))}
                    </span>
                  )}
                  {session.state === 'needs-owner' ? (
                    <AlertBadge />
                  ) : session.state === 'working' ? (
                    <StatusDot className={AGENT_BG[staff.find(agent => agent.id === session.agentId)?.mascot ?? 'frank']} />
                  ) : (
                    session.state === 'ready' && <span className="shrink-0 text-small text-ink-quiet">{text.state.ready}</span>
                  )}
                </button>
                {/* Shown on hover and to the keyboard; it sits over the row's right end, not inside the row's button. */}
                <button
                  aria-expanded={menuFor === session.id}
                  aria-label={text.more(name)}
                  className={cn(
                    'absolute top-1/2 right-1.5 flex size-7 -translate-y-1/2 items-center justify-center rounded-chip bg-canvas text-ink shadow-sm group-hover/session:opacity-100 focus-visible:opacity-100',
                    menuFor === session.id ? 'opacity-100' : 'opacity-0'
                  )}
                  onClick={() => setMenuFor(now => (now === session.id ? null : session.id))}
                  type="button"
                >
                  <IconMore size={15} />
                </button>
                {menuFor === session.id && (
                  <div className="mt-0.5 mb-1 flex gap-1 rounded-row bg-white/55 p-1" role="menu">
                    <button
                      className="h-8 flex-1 rounded-row text-small font-bold hover:bg-ink/6"
                      onClick={() => {
                        setMenuFor(null)
                        setRenaming({ id: session.id, name: session.title })
                      }}
                      role="menuitem"
                      type="button"
                    >
                      {text.rename}
                    </button>
                    <button
                      aria-label={text.moveUp(name)}
                      className="h-8 flex-1 rounded-row text-small font-bold hover:bg-ink/6 disabled:opacity-40"
                      disabled={sessions[0]?.id === session.id}
                      onClick={() => step(session, -1)}
                      role="menuitem"
                      type="button"
                    >
                      {text.up}
                    </button>
                    <button
                      aria-label={text.moveDown(name)}
                      className="h-8 flex-1 rounded-row text-small font-bold hover:bg-ink/6 disabled:opacity-40"
                      disabled={sessions.at(-1)?.id === session.id}
                      onClick={() => step(session, 1)}
                      role="menuitem"
                      type="button"
                    >
                      {text.down}
                    </button>
                    <button className="h-8 flex-1 rounded-row text-small font-bold hover:bg-ink/6" onClick={() => void close(session)} role="menuitem" type="button">
                      {text.close}
                    </button>
                  </div>
                )}
                {(actionFailed === session.id || notClosed === session.id) && (
                  <p className="px-2 pb-1 text-small font-semibold text-stop-ink" role="alert">
                    {notClosed === session.id ? text.notClosed : text.failed}
                  </p>
                )}
              </li>
              {team && <Workers boss={name} onOpen={() => openWorker(session)} staff={staff} team={team} />}
              </Fragment>
            )
          })}
          {sessions.length === 0 && !starting && <li className="px-2 py-1.5 text-small text-ink-quiet">{workspace.folder ? text.none : text.needsFolder}</li>}
        </ul>
      )}

      {!folded && closedSessions.length > 0 && (
        <>
          <button
            aria-expanded={showClosed}
            className="mt-0.5 flex h-8 items-center gap-1.5 rounded-row px-2 text-left text-small font-semibold text-ink-quiet hover:bg-ink/6"
            onClick={() => setShowClosed(now => !now)}
            type="button"
          >
            <IconChevronDown className={cn('shrink-0', !showClosed && '-rotate-90')} size={13} />
            {text.closed(closedSessions.length)}
          </button>
          {showClosed && (
            <ul aria-label={text.closedList} className="flex max-h-[176px] flex-col gap-0.5 overflow-y-auto">
              {closedSessions.map(session => {
                const name = session.title || text.untitled

                return (
                  <li className="flex h-9 items-center gap-2.5 rounded-row px-2" key={session.id}>
                    <AgentFace id={session.agentId} size={22} />
                    <span className="min-w-0 flex-1 truncate text-body text-ink-soft">{actionFailed === session.id ? text.failed : name}</span>
                    <button
                      aria-label={text.reopen(name)}
                      className="h-7 shrink-0 rounded-chip bg-ink/6 px-2 text-small font-bold hover:bg-ink/10"
                      onClick={() => reopen(session)}
                      type="button"
                    >
                      {text.again}
                    </button>
                  </li>
                )
              })}
            </ul>
          )}
        </>
      )}
    </div>
  )
}

/** The workers of a Boss's team, folded under its Session: each one's job and how far it is. */
function Workers({ boss, onOpen, staff, team }: { boss: string; onOpen: () => void; staff: JoyAgent[]; team: Team }) {
  const words = t.team.list

  return (
    <li>
      <ul aria-label={words.workersOf(boss)} className="ml-5 flex flex-col gap-0.5 border-l border-ink/12 pl-2">
        {team.workers.map(worker => {
          const name = staff.find(agent => agent.id === worker.agent)?.name ?? worker.agent
          const state = workerState(worker)

          return (
            <li key={worker.position}>
              <button
                aria-label={words.worker(name, worker.title, words.status[state])}
                className={cn('flex h-8 w-full items-center gap-2 rounded-row px-2 text-left', state === 'needsYou' ? 'bg-signal/26 hover:bg-signal/36' : 'hover:bg-ink/6')}
                onClick={onOpen}
                type="button"
              >
                <AgentFace id={worker.agent} size={20} />
                <span className={cn('min-w-0 flex-1 truncate text-body', state === 'thrownAway' ? 'text-ink-quiet line-through' : 'font-semibold')}>{worker.title}</span>
                {state === 'needsYou' ? (
                  <AlertBadge />
                ) : state === 'working' ? (
                  <StatusDot className={AGENT_BG[staff.find(agent => agent.id === worker.agent)?.mascot ?? 'frank']} />
                ) : state === 'merged' || state === 'done' ? (
                  <IconCheck className={state === 'done' ? 'text-ink-quiet' : 'text-ink'} size={14} />
                ) : (
                  <span className="shrink-0 text-small text-ink-quiet">{words.status[state]}</span>
                )}
              </button>
            </li>
          )
        })}
      </ul>
    </li>
  )
}
