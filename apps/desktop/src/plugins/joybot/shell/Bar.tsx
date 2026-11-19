import type { ReactNode } from 'react'

import { useSpeaker } from '../conversations'
import { AgentFace } from '../face'
import { goTo } from '../hermes'
import { t } from '../i18n'
import { todayLine } from '../missionControl'
import { cn } from '../ui/cn'
import { IconApprovals, IconBrain, IconGrid, IconHome, IconSettings } from '../ui/components/icons'

const text = t.shell.bar
const HOME = '/mission-control'
const BRAIN = '/brain'
const APPROVALS = '/approvals'
const SETTINGS = '/joybot-settings'
const WELCOME = '/welcome'
const MISSION = '/mission'

/** The Session on screen, as the bar names it. */
export interface BarSession {
  title: string
  agentId: string
  note?: string
}

/** What the bar says about the page that is open: a picture, its name, and a few words beside it. */
function useTitle(
  path: string,
  conversationId: null | string,
  session: BarSession | undefined
): { icon: ReactNode; name: string; note?: string } {
  const speaker = useSpeaker(conversationId)

  const tile = (icon: ReactNode) => (
    <span className="flex size-[34px] shrink-0 items-center justify-center rounded-[11px] bg-ink text-on-ink">{icon}</span>
  )

  // A Session, new or not, is named by itself: its page is the conversation's.
  if (session) {
    return { icon: <AgentFace id={session.agentId} size={34} />, name: session.title, note: session.note }
  }

  switch (path) {
    case HOME:
      return { icon: tile(<IconHome size={17} />), name: text.home, note: todayLine(new Date()) }

    case APPROVALS:
      return { icon: tile(<IconApprovals size={17} />), name: text.approvals }

    case BRAIN:
      return { icon: tile(<IconBrain size={17} />), name: text.brain }

    case SETTINGS:
      return { icon: tile(<IconSettings size={17} />), name: text.settings }

    case WELCOME:
      return { icon: tile(<IconHome size={17} />), name: t.shell.product }

    case MISSION:
      return { icon: tile(<IconHome size={17} />), name: text.mission }
  }

  // Anything else in the place of the work is a conversation.
  return speaker
    ? { icon: <AgentFace id={speaker.id} size={34} />, name: speaker.name }
    : { icon: tile(<IconHome size={17} />), name: text.session }
}

/**
 * The one bar over the work: what is open, and the yellow button for what waits on the Owner.
 * It is fixed to the window, beside the left side, and the window is moved by dragging it.
 */
export function Bar({
  conversationId,
  onList,
  path,
  session,
  waiting
}: {
  conversationId: null | string
  /** Given while the list is folded away: the bar then offers to bring it back. */
  onList?: () => void
  path: string
  /** Given while a Session is the page. */
  session?: BarSession
  waiting: number
}) {
  const { icon, name, note } = useTitle(path, conversationId, session)

  return (
    <header
      className="glass fixed top-3 right-3 left-[calc(var(--joy-left)+24px)] z-30 flex h-[54px] items-center gap-3 rounded-[27px] pr-[150px] pl-3.5 text-ink [-webkit-app-region:drag]"
      data-joy-bar=""
    >
      {onList && (
        <button
          aria-label={text.list}
          className="flex size-[34px] shrink-0 items-center justify-center rounded-[11px] bg-ink/6 hover:bg-ink/10 [-webkit-app-region:no-drag]"
          onClick={onList}
          type="button"
        >
          <IconGrid size={16} />
        </button>
      )}
      {icon}
      <h1 className="min-w-0 truncate font-display text-title-lg font-semibold tracking-title">{name}</h1>
      {note && (
        <>
          <span aria-hidden className="h-6 w-px shrink-0 bg-ink/12" />
          <span className="min-w-0 flex-1 truncate text-small text-ink-soft">{note}</span>
        </>
      )}
      <span className="min-w-0 flex-1" />
      <button
        aria-current={path === APPROVALS ? 'page' : undefined}
        aria-label={waiting > 0 ? text.waiting(waiting) : text.approvals}
        className={cn(
          'flex h-10 shrink-0 items-center gap-2 rounded-field px-3.5 text-body font-bold [-webkit-app-region:no-drag]',
          // Yellow means "this needs the Owner", and nothing else.
          waiting > 0 ? 'bg-signal text-ink' : 'bg-ink/6 text-ink hover:bg-ink/10'
        )}
        onClick={() => goTo(APPROVALS)}
        type="button"
      >
        {text.approvals}
        {waiting > 0 && (
          <span aria-hidden className="flex size-[22px] items-center justify-center rounded-full bg-ink text-caption font-bold text-on-ink">
            {waiting}
          </span>
        )}
      </button>
    </header>
  )
}
