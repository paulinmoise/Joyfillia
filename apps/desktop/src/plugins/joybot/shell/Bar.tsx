import type { ReactNode } from 'react'

import { AccountIcon } from '../account/AccountIcon'
import { useSpeaker } from '../conversations'
import { AgentFace } from '../face'
import { goTo } from '../hermes'
import { todayLine } from '../home'
import { t } from '../i18n'
import { account } from '../i18n/en/account'
import { apps } from '../i18n/en/apps'
import { library } from '../i18n/en/library'
import { plugins } from '../i18n/en/plugins'
import { roadmap } from '../i18n/en/roadmap'
import { vault } from '../i18n/en/vault'
import { PluginsIcon } from '../plugins/PluginsIcon'
import { PluginsTool } from '../plugins/PluginTabs'
import { cn } from '../ui/cn'
import {
  IconBook,
  IconBrain,
  IconFolder,
  IconGrid,
  IconHome,
  IconInbox,
  IconLock,
  IconLoop,
  IconPreview,
  IconSearch,
  IconSettings,
  IconSparkle,
  IconTerminal
} from '../ui/components/icons'

import { setBarSlot } from './barSlot'
import { usePlace } from './place'
import type { Tool as PanelTool } from './ToolPanel'
import { useAllWorkspaces } from './workspaces'

const text = t.shell.bar
const HOME = '/home'
const BRAIN = '/brain'
const APPROVALS = '/approvals'
const SETTINGS = '/joybot-settings'
const AI_ACCOUNTS = '/ai-accounts'
const WELCOME = '/welcome'
const MISSION = '/mission'
const ROADMAP = '/roadmap'
/** Loops (stage 5, 12b). */
const LOOPS = '/loops'
const LIBRARY = '/library'
/** Your account (stage 7, phase 9). */
const ACCOUNT = '/account'
/** The Plugins page (stage 6, phase 5b). */
const PLUGINS = '/plugins'

/** How wide the preview shows the page: the whole panel, or the width of a tablet or a phone. */
export type PreviewSize = 'desktop' | 'phone' | 'tablet'

/** The tools beside the conversation on screen, as the bar offers them. One is shown at a time. */
export interface BarTools {
  /** The tool the panel shows now, if it shows one. */
  shown: PanelTool | null
  /** How many pages there are to preview. The Preview button is shown only when there is one. */
  previews: number
  /** Whether the conversation is in a Workspace: only then are there files to show. */
  files: boolean
  /** Show that tool, or fold the panel away when it is the one showing. */
  onShow: (tool: PanelTool) => void
}

/** The Session on screen, as the bar names it. */
export interface BarSession {
  title: string
  agentId: string
  note?: string
}

/** The Library's line names the Workspace it is in (JF-15); on Home it is in none. */
function LibraryNote() {
  const place = usePlace()
  const workspaces = useAllWorkspaces()

  return library.subtitle(workspaces.find(workspace => workspace.id === place)?.name ?? null)
}

/** What the bar says about the page that is open: a picture, its name, and a few words beside it. */
function useTitle(
  path: string,
  conversationId: null | string,
  session: BarSession | undefined,
  note?: string,
  knows?: string
): { icon: ReactNode; name: string; note?: ReactNode } {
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
      return { icon: tile(<IconInbox size={17} />), name: text.approvals, note: text.inboxNote }

    case BRAIN:
      return { icon: tile(<IconBrain size={17} />), name: text.brain, note: t.brain.knows(knows) }

    case SETTINGS:
      return { icon: tile(<IconSettings size={17} />), name: text.settings }

    case AI_ACCOUNTS:
      return { icon: tile(<IconSparkle size={17} />), name: t.accounts.title, note: t.accounts.subtitle }

    case WELCOME:
      return { icon: tile(<IconHome size={17} />), name: t.shell.product }

    case MISSION:
      return { icon: tile(<IconHome size={17} />), name: text.mission }

    case ROADMAP:
      return { icon: tile(<IconGrid size={17} />), name: roadmap.title, note: roadmap.subtitle }

    case LIBRARY:
      return { icon: tile(<IconBook size={17} />), name: library.title, note: <LibraryNote /> }

    case ACCOUNT:
      return { icon: tile(<AccountIcon size={17} />), name: account.title }

    // Stage 5, 12b: Loops, with its line, as JF-21 draws it.
    case LOOPS:
      return { icon: tile(<IconLoop size={17} />), name: t.loops.title, note: t.loops.subtitle }

    case PLUGINS:
      return { icon: tile(<PluginsIcon size={17} />), name: plugins.title, note: plugins.subtitle }

    // Stage 5, phase 9 (brief 159): the Vault, JF-20.
    case '/vault':
      return { icon: tile(<IconLock size={17} />), name: vault.title, note: vault.subtitle }

    // Stage 5, phase 10b (brief 204): Connected apps, JF-18.
    case '/connected-apps':
      return { icon: tile(<IconGrid size={17} />), name: apps.title, note: apps.subtitle }
  }

  // Anything else in the place of the work is a conversation.
  return speaker
    ? { icon: <AgentFace id={speaker.id} size={34} />, name: speaker.name, ...(note ? { note } : {}) }
    : { icon: tile(<IconHome size={17} />), name: text.session, ...(note ? { note } : {}) }
}

/**
 * The one bar over the work: what is open, and the yellow button for what waits on the Owner.
 * It is fixed to the window, beside the left side, and the window is moved by dragging it.
 * In a narrow window it is two rows, and words give way to pictures: ui/shell.css says when,
 * by the `data-joy-*` marks here. The two wrappers are not boxes of their own in a wide window.
 */
export function Bar({
  conversationId,
  knows,
  note: conversationNote,
  onList,
  onSearch,
  path,
  session,
  tools,
  waiting
}: {
  conversationId: null | string
  /** The Workspace on screen, else the Company: the Brain's page says what it knows (JF-13). */
  knows?: string
  /** A few words beside a conversation named by its Agent: an Agent's own chat that can only be read (JF-32). */
  note?: string
  /** Given while the list is folded away: the bar then offers to bring it back. */
  onList?: () => void
  /** Opens quick actions. */
  onSearch?: () => void
  path: string
  /** Given while a Session is the page. */
  session?: BarSession
  /** Given while a conversation is the page: the tools that go beside it. */
  tools?: BarTools
  waiting: number
}) {
  const { icon, name, note } = useTitle(path, conversationId, session, conversationNote, knows)

  return (
    <header
      className="glass fixed top-3 right-3 left-[calc(var(--joy-left)+24px)] z-30 flex h-[calc(var(--joy-head,78px)-24px)] items-center gap-3 rounded-[27px] pr-[150px] pl-3.5 text-ink [-webkit-app-region:drag]"
      data-joy-bar=""
    >
      {onList && (
        <button
          aria-label={text.list}
          className="flex size-[34px] shrink-0 items-center justify-center rounded-[11px] bg-ink/6 hover:bg-ink/10 [-webkit-app-region:no-drag]"
          data-joy-bar-list=""
          onClick={onList}
          type="button"
        >
          <IconGrid size={16} />
        </button>
      )}
      <div className="contents" data-joy-bar-name="">
        {icon}
        <h1 className="min-w-0 truncate font-display text-title-lg font-semibold tracking-title">{name}</h1>
        {note ? (
          <>
            <span aria-hidden className="h-6 w-px shrink-0 bg-ink/12" data-joy-bar-note="" />
            <span className="min-w-0 flex-1 truncate text-small text-ink-soft" data-joy-bar-note="">
              {note}
            </span>
          </>
        ) : (
          <span className="min-w-0 flex-1" />
        )}
      </div>
      <div className="contents" data-joy-bar-buttons="">
        {/* The open page's own controls, if it has any (the Roadmap's). */}
        <div className="flex shrink-0 items-center gap-2 empty:hidden [-webkit-app-region:no-drag]" data-joy-bar-slot="" ref={setBarSlot} />
        {tools && (
          <div aria-label={text.tools.label} className="flex shrink-0 items-center gap-1.5 [-webkit-app-region:no-drag]" data-joy-bar-tools="" role="group">
            {tools.previews > 0 && (
              <Tool icon={<IconPreview size={17} />} label={text.tools.preview} on={tools.shown === 'preview'} onClick={() => tools.onShow('preview')} />
            )}
            {tools.files && (
              <Tool icon={<IconFolder size={17} />} label={text.tools.files} on={tools.shown === 'files'} onClick={() => tools.onShow('files')} />
            )}
            <Tool icon={<IconTerminal size={17} />} label={text.tools.terminal} on={tools.shown === 'terminal'} onClick={() => tools.onShow('terminal')} />
          </div>
        )}
        {/* Stage 6, phase 5a (brief 125): the Plugins button after the tools, and the boxes out of sight with their dot
            and Stop on every page. Always in this place, so a page change never draws a running box again. */}
        <PluginsTool onShow={tools?.onShow} shown={tools?.shown ?? null} />
        {onSearch && (
          <button
            aria-keyshortcuts="Control+K"
            aria-label={t.shell.quick.title}
            className="flex h-10 shrink-0 items-center gap-2 rounded-field bg-white/70 pr-3.5 pl-3 text-body text-placeholder hover:bg-white [-webkit-app-region:no-drag]"
            data-joy-bar-button=""
            onClick={onSearch}
            type="button"
          >
            <IconSearch className="text-ink" size={16} />
            <span data-joy-word="search">{t.shell.quick.open}</span>
          </button>
        )}
        <button
          aria-current={path === APPROVALS ? 'page' : undefined}
          aria-label={waiting > 0 ? text.waiting(waiting) : text.approvals}
          className={cn(
            'flex h-10 shrink-0 items-center gap-2 rounded-field px-3.5 text-body font-bold [-webkit-app-region:no-drag]',
            // Yellow means "this needs the Owner", and nothing else.
            waiting > 0 ? 'bg-signal text-ink' : 'bg-ink/6 text-ink hover:bg-ink/10'
          )}
          data-joy-bar-button=""
          onClick={() => goTo(APPROVALS)}
          type="button"
        >
          <span data-joy-word="inbox">{text.approvals}</span>
          {waiting === 0 && <IconInbox className="hidden" data-joy-inbox-icon="" size={17} />}
          {waiting > 0 && (
            <span aria-hidden className="flex size-[22px] items-center justify-center rounded-full bg-ink text-caption font-bold text-on-ink">
              {waiting}
            </span>
          )}
        </button>
      </div>
    </header>
  )
}

/** One tool in the bar. The one that is showing is dark and carries its name, as the drawing has it. */
function Tool({ icon, label, on, onClick }: { icon: ReactNode; label: string; on: boolean; onClick: () => void }) {
  return (
    <button
      aria-label={label}
      aria-pressed={on}
      className={cn(
        'flex h-10 shrink-0 items-center justify-center gap-2 rounded-field text-body font-bold',
        on ? 'bg-ink px-3.5 text-on-ink' : 'w-10 bg-ink/6 text-ink hover:bg-ink/10'
      )}
      data-joy-bar-button=""
      onClick={onClick}
      type="button"
    >
      {icon}
      {on && <span data-joy-word="tool">{label}</span>}
    </button>
  )
}
