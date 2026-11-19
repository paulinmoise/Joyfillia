import { useState } from 'react'

import { CHIEF_OF_STAFF_ID, type JoyAgent } from '../agents'
import { brainApi, type Workspace } from '../brain/api'
import { useDraftSession } from '../draft'
import { AgentFace } from '../face'
import { openSession, startSession, useConversationRows, useLiveStatuses } from '../hermes'
import { t } from '../i18n'
import { inFolder, type Session, sessionsIn } from '../sessions'
import { cn } from '../ui/cn'
import { AGENT_BG } from '../ui/components/agentColor'
import { AlertBadge, SectionLabel, StatusDot } from '../ui/components/Badge'
import { IconChevronDown, IconPlus } from '../ui/components/icons'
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
  const [folded, setFolded] = useState(false)
  const [choosing, setChoosing] = useState(false)
  const [failed, setFailed] = useState<null | string>(null)

  const standing = new Set(staff.map(agent => agent.chatSessionId).filter((id): id is string => Boolean(id)))
  const sessions = sessionsIn(workspace.folder, rows, { live, standing })
  // A Session that was just started is on the list before it has a first message.
  const starting = path === NEW_CONVERSATION && draft && inFolder(draft.folder, workspace.folder) ? draft : null
  const members = staff.filter(agent => workspace.memberIds.includes(agent.id))
  // A Workspace nobody was added to yet can still be worked in: any Agent may start.
  const candidates = members.length > 0 ? members : staff

  const start = (agent: JoyAgent) => {
    setChoosing(false)

    if (!workspace.folder) {
      return
    }

    startSession(agent.id, workspace.folder)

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
      start(candidates[0])
    } else {
      setChoosing(open => !open)
    }
  }

  const open = (session: Session) => {
    setFailed(null)
    openSession(session.id, session.agentId).catch(() => setFailed(session.id))
  }

  const nameOf = (agentId: string) => staff.find(agent => agent.id === agentId)?.name ?? agentId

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

      {choosing && (
        <div aria-label={text.withWhom} className="mb-1 flex flex-col gap-0.5 rounded-row bg-white/55 p-1" role="menu">
          {candidates.map(agent => (
            <button
              className="flex h-9 items-center gap-2 rounded-row px-2 text-left text-body font-semibold hover:bg-ink/6"
              key={agent.id}
              onClick={() => start(agent)}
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
                <span className="min-w-0 flex-1 truncate text-body-lg font-bold">{text.fresh}</span>
                <span className="shrink-0 text-small text-ink-quiet">{text.state.fresh}</span>
              </span>
            </li>
          )}
          {sessions.map(session => {
            const isOpen = openId === session.id && !starting
            const name = session.title || text.untitled

            return (
              <li key={session.id}>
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
                  {session.state === 'needs-owner' ? (
                    <AlertBadge />
                  ) : session.state === 'working' ? (
                    <StatusDot className={AGENT_BG[staff.find(agent => agent.id === session.agentId)?.mascot ?? 'frank']} />
                  ) : (
                    session.state === 'ready' && <span className="shrink-0 text-small text-ink-quiet">{text.state.ready}</span>
                  )}
                </button>
              </li>
            )
          })}
          {sessions.length === 0 && !starting && <li className="px-2 py-1.5 text-small text-ink-quiet">{workspace.folder ? text.none : text.needsFolder}</li>}
        </ul>
      )}
    </div>
  )
}
