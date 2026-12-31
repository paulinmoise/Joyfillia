import { PreviewTab, TerminalPanel } from '@hermes/plugin-sdk'
import { type ReactNode, Suspense, useEffect, useRef, useState } from 'react'

import type { JoyAgent } from '../agents'
import type { Workspace } from '../brain/api'
import { sendPicture, useAgentWork, useToolTabs, wantTerminal } from '../hermes'
import { t } from '../i18n'
import { plugins as pluginWords } from '../i18n/en/plugins'
import { stopPlugin } from '../plugins/api'
import { IconStop, pluginHeading, PluginTabs, usePluginsOpen } from '../plugins/PluginTabs'
import { ShareDialog } from '../share/ShareDialog'
import type { TeamAtWork } from '../team/useTeams'
import { cn } from '../ui/cn'
import { Button } from '../ui/components/Button'
import { IconClose, IconFill, IconPicture } from '../ui/components/icons'
import { type AgentCommand, handedTo } from '../work'

import type { PreviewSize } from './Bar'
import { IconComment, useEngineComments } from './Comments'
import { FilesPanel } from './FilesPanel'
import { PreviewBoard, type PreviewView } from './PreviewBoard'
import { PanelPlaces } from './SaveAndShare'
import { TeamFoot, TeamPanes } from './TeamPanes'

const text = t.shell.panel

/** The tools the panel shows, one at a time. `plugin` is stage 6's (phase 5a): the plugins open as tabs. */
export type Tool = 'files' | 'plugin' | 'preview' | 'terminal'

const SIZES: readonly PreviewSize[] = ['desktop', 'tablet', 'phone']
const VIEWS: readonly PreviewView[] = ['one', 'board']

/** The Agent of the conversation the panel is beside, as its heading and foot name it. */
export interface PanelAgent {
  name: string
  working: boolean
  /** The class that paints a dot in the Agent's colour. */
  dot: string
}

/**
 * The tool panel: one sheet of glass beside the conversation, showing the preview, the files or
 * the terminal. It is fixed to the window, right of the conversation (ui/shell.css keeps that
 * room free), and can fill the place of the work. What is inside each tool is the engine app's
 * own preview and terminal, and JoyBot's own list of the Workspace's files.
 */
export function ToolPanel({
  agent,
  file,
  filled,
  onClose,
  onFill,
  onSize,
  onTool,
  size,
  staff = [],
  team,
  tool,
  workspace
}: {
  agent: PanelAgent
  /** A file for the Files tool to show at once, by its path from the Workspace's folder. */
  file?: null | string
  filled: boolean
  onClose: () => void
  onFill: (filled: boolean) => void
  onSize: (size: PreviewSize) => void
  /** Go to another tool: a file opened as a page is shown in the preview. */
  onTool: (tool: Tool) => void
  size: PreviewSize
  /** Every Agent, to name a team's workers. */
  staff?: JoyAgent[]
  /** The team whose Boss is this conversation's Agent, while it is at work (brief 016). */
  team?: TeamAtWork
  tool: Tool
  /** The Workspace the conversation works in, when it is in one. */
  workspace?: Workspace
}) {
  const sheet = useRef<HTMLElement>(null)
  const work = useAgentWork()
  const tabs = useToolTabs()
  const pages = tabs.filter(tab => tab.web)
  const [pageId, setPageId] = useState<null | string>(null)
  const [pictured, setPictured] = useState<'failed' | 'sent' | null>(null)
  // One page, or every page side by side (phase 10). The board's title press picks the one page.
  const [view, setView] = useState<PreviewView>('one')
  const boardShown = view === 'board'
  // Share to the web (D3, JF-28), opened from "Share" on the preview's bar (JF-09) for the Workspace's folder.
  const [sharing, setSharing] = useState(false)
  // The plugin shown, named by the shelf's list (phase 5a); never by its page.
  const plugin = pluginHeading(usePluginsOpen())
  // The page that was opened last is the one shown, until the Owner picks another.
  const page = pages.find(found => found.id === pageId) ?? pages.at(-1)
  const newest = pages.at(-1)?.id
  // The engine's own comment mode in the page shown alone (phase 11): read and driven from the header and the strip.
  const [previewPlace, setPreviewPlace] = useState<HTMLElement | null>(null)
  const comments = useEngineComments(previewPlace)

  // Whether the Files tool shows Save and share in place of the files: its heading then says so.
  const [savesShown, setSavesShown] = useState(false)
  // The places Save and share draws into, outside the white card: set by React once they are drawn.
  const [headingPlace, setHeadingPlace] = useState<HTMLElement | null>(null)
  const [footPlace, setFootPlace] = useState<HTMLElement | null>(null)

  useEffect(() => setSavesShown(false), [tool, workspace?.id])
  useEffect(() => setPageId(null), [newest])
  useEffect(() => setPictured(null), [tool, page?.id])

  // The Owner's own terminal is the engine app's: it is asked for while this tool is the one shown.
  // The app draws it over the last place that asked for it, and its own hidden side asks too when
  // the terminal is first wanted: so the place in this panel is made again a moment later.
  const [place, setPlace] = useState(0)

  // A Boss's Terminal shows its team's panes, not the Owner's own terminal.
  const teamShown = tool === 'terminal' && team ? team : null

  useEffect(() => {
    if (tool !== 'terminal' || teamShown) {
      return
    }

    wantTerminal(true)

    const again = window.setTimeout(() => setPlace(now => now + 1), 700)

    return () => window.clearTimeout(again)
  }, [tool, teamShown])

  const picture = () => {
    setPictured(null)

    if (sheet.current) {
      void sendPicture(sheet.current).then(sent => setPictured(sent ? 'sent' : 'failed'))
    }
  }

  const heading = {
    preview: { title: text.preview.title, note: text.preview.note(agent.name) },
    files:
      savesShown && workspace?.folder
        ? { title: text.files.saves.title, note: text.files.saves.note }
        : { title: text.files.title, note: workspace?.folder ? text.files.note : text.files.noWorkspace },
    terminal: { title: text.terminal.title, note: text.terminal.note },
    plugin: { title: plugin.title, note: plugin.note }
  }[tool]

  // Save and share draws "Get the latest" into the heading and its foot below the card (JF-11).
  const savesOpen = tool === 'files' && savesShown && Boolean(workspace?.folder)

  return (
    <section
      aria-label={text.label(heading.title)}
      className={cn(
        'glass-hero fixed top-[90px] right-3 bottom-3 z-[3] flex min-w-0 flex-col rounded-card text-ink',
        filled ? 'left-[calc(var(--joy-left)+6px)]' : 'left-[calc(100vw-var(--joy-right)+6px)]'
      )}
      data-joy-tool-panel={tool}
      ref={sheet}
    >
      <header className="flex h-[62px] shrink-0 items-center gap-3 pr-3.5 pl-5">
        <h2 className="shrink-0 font-display text-title-lg font-semibold tracking-title">{heading.title}</h2>
        <p className="min-w-0 flex-1 truncate pt-1 text-small text-ink-soft">{heading.note}</p>
        {tool === 'preview' && page && (
          <>
            <Choice
              label={t.shell.bar.tools.sizes}
              onPick={onSize}
              options={SIZES.map(option => ({ value: option, words: t.shell.bar.tools.size[option] }))}
              value={size}
            />
            <Choice
              label={text.preview.views}
              onPick={setView}
              options={VIEWS.map(option => ({ value: option, words: text.preview.view[option] }))}
              value={view}
            />
            {!boardShown && (
              <Button className="gap-1.5" onClick={picture} variant="outline">
                <IconPicture size={15} />
                {text.preview.picture}
              </Button>
            )}
            {!boardShown && comments.ready && (
              <Button
                aria-pressed={comments.on}
                className="gap-1.5"
                onClick={() => {
                  setPictured(null)
                  comments.toggle()
                }}
                variant={comments.on ? 'primary' : 'outline'}
              >
                <IconComment size={15} />
                {text.preview.comment}
              </Button>
            )}
          </>
        )}
        {tool === 'preview' && workspace?.folder && (
          <Button onClick={() => setSharing(true)} variant="outline">
            {text.preview.share}
          </Button>
        )}
        <div className="contents" ref={setHeadingPlace} />
        {tool === 'plugin' && plugin.id !== null && (
          <HeadButton label={pluginWords.tab.stop(plugin.title)} onClick={() => plugin.id !== null && stopPlugin(plugin.id, workspace?.id)}>
            <IconStop size={14} />
          </HeadButton>
        )}
        <HeadButton label={filled ? text.unfill : text.fill} onClick={() => onFill(!filled)} pressed={filled}>
          <IconFill size={16} />
        </HeadButton>
        <HeadButton label={text.close} onClick={onClose}>
          <IconClose size={15} />
        </HeadButton>
      </header>

      <div className="mx-3.5 flex min-h-0 flex-1 flex-col overflow-hidden rounded-group border-[1.5px] border-white bg-white/70" data-joy-tool-card="">
        {tool === 'preview' &&
          (page && boardShown ? (
            <PreviewBoard
              onPick={pageId => {
                setPageId(pageId)
                setView('one')
              }}
              pages={pages}
              size={size}
            />
          ) : page ? (
            <>
              {pages.length > 1 && (
                <div aria-label={text.preview.pages} className="flex shrink-0 gap-1 overflow-x-auto border-b border-ink/8 p-1.5" role="tablist">
                  {pages.map(found => (
                    <button
                      aria-selected={found.id === page.id}
                      className={cn(
                        'h-8 max-w-[220px] shrink-0 truncate rounded-chip px-3 text-small font-bold',
                        found.id === page.id ? 'bg-ink text-on-ink' : 'bg-ink/6 hover:bg-ink/10'
                      )}
                      key={found.id}
                      onClick={() => setPageId(found.id)}
                      role="tab"
                      type="button"
                    >
                      {found.label}
                    </button>
                  ))}
                </div>
              )}
              {comments.count > 0 && (
                <section
                  aria-label={text.preview.commentStrip}
                  className="flex h-12 shrink-0 items-center gap-2 border-b border-ink/8 bg-ink/4 pr-2 pl-4"
                  data-joy-comment-strip=""
                >
                  <p className="min-w-0 flex-1 truncate text-small font-bold">{text.preview.comments(comments.count)}</p>
                  <Button
                    onClick={() => {
                      setPictured(null)
                      comments.send()
                    }}
                  >
                    {text.preview.sendTo(agent.name)}
                  </Button>
                  <Button onClick={comments.clear} variant="outline">
                    {text.preview.clear}
                  </Button>
                </section>
              )}
              <div className="flex min-h-0 flex-1 flex-col" data-joy-preview="" ref={setPreviewPlace}>
                <Suspense fallback={<Quiet>{text.loading}</Quiet>}>
                  <PreviewTab key={page.id} tabId={page.id} />
                </Suspense>
              </div>
            </>
          ) : (
            <Quiet>{text.preview.none}</Quiet>
          ))}

        {tool === 'plugin' && <PluginTabs workspace={workspace?.id} />}

        {tool === 'files' &&
          (workspace?.folder ? (
            <PanelPlaces.Provider value={{ heading: headingPlace, foot: savesOpen ? footPlace : null }}>
              <FilesPanel changed={work.changed} onPage={() => onTool('preview')} onView={setSavesShown} open={file} workspace={workspace} />
            </PanelPlaces.Provider>
          ) : (
            <Quiet>{text.files.noWorkspace}</Quiet>
          ))}

        {teamShown && (
          <TeamPanes
            boss={
              <div aria-label={text.terminal.theirs(agent.name)} aria-live="polite" role="log">
                <CommandLines agent={agent} commands={work.commands} />
              </div>
            }
            bossDot={agent.dot}
            bossName={agent.name}
            staff={staff}
            team={teamShown}
          />
        )}

        {tool === 'terminal' && !teamShown && (
          <div className="flex min-h-0 flex-1 flex-col gap-2.5 bg-canvas/40 p-2.5">
            <Commands agent={agent} commands={work.commands} />
            {/* On the skin's own light surface: the engine app's terminal takes its colours from the skin. */}
            <div className="flex min-h-0 flex-[1.2] flex-col overflow-hidden rounded-row border-[1.5px] border-white bg-white" data-joy-terminal="">
              <p className="flex h-9 shrink-0 items-center gap-2 px-3.5 text-small">
                <span aria-hidden className="size-2 rounded-full bg-ok" />
                <span className="font-bold">{text.terminal.yours}</span>
                {workspace?.folder && <span className="text-ink-soft">{text.terminal.yoursNote}</span>}
              </p>
              <div className="flex min-h-0 flex-1">
                <Suspense fallback={<Quiet>{text.loading}</Quiet>}>
                  <TerminalPanel key={place} />
                </Suspense>
              </div>
            </div>
          </div>
        )}
      </div>

      {savesOpen ? (
        <footer className="flex h-[62px] shrink-0 items-center pr-3.5 pl-5" ref={setFootPlace} />
      ) : (
        <footer className="flex h-[50px] shrink-0 items-center gap-3 pr-5 pl-5 text-small">
          {teamShown ? (
            <TeamFoot staff={staff} team={teamShown} />
          ) : (
            <>
              <span aria-hidden className={cn('size-2 shrink-0 rounded-full', agent.working ? agent.dot : 'bg-ink/25')} />
              <p className="min-w-0 flex-1 truncate" role="status">
                {pictured
                  ? pictured === 'sent'
                    ? text.preview.sent
                    : text.preview.failed
                  : comments.handed === 'sent'
                    ? text.preview.commentsPut
                    : comments.handed === 'refused'
                      ? text.preview.commentsRefused
                      : agent.working ? text.working(agent.name) : text.ready(agent.name)}
              </p>
              {work.changed.length > 0 && <span className="shrink-0 text-ink-soft">{text.changed(work.changed.length)}</span>}
            </>
          )}
        </footer>
      )}
      {sharing && workspace?.folder && (
        <ShareDialog
          chosen={null}
          onClose={() => setSharing(false)}
          subtitle={text.preview.shareWhat(workspace.name)}
          title={workspace.name}
          workspaceId={workspace.id}
        />
      )}
    </section>
  )
}

/** A choice of a few in the header, as a row of radio buttons: the sizes, and One page or Board. */
function Choice<Value extends string>({
  label,
  onPick,
  options,
  value
}: {
  label: string
  onPick: (value: Value) => void
  options: readonly { value: Value; words: string }[]
  value: Value
}) {
  return (
    <div aria-label={label} className="flex h-9 shrink-0 items-center rounded-field bg-ink/6 p-0.5" role="radiogroup">
      {options.map(option => (
        <button
          aria-checked={value === option.value}
          className={cn('h-8 rounded-[11px] px-2.5 text-small font-bold', value === option.value ? 'bg-white shadow-sm' : 'text-ink-soft')}
          key={option.value}
          onClick={() => onPick(option.value)}
          role="radio"
          type="button"
        >
          {option.words}
        </button>
      ))}
    </div>
  )
}

function HeadButton({ children, label, onClick, pressed }: { children: ReactNode; label: string; onClick: () => void; pressed?: boolean }) {
  return (
    <button
      aria-label={label}
      aria-pressed={pressed}
      className={cn(
        'flex size-9 shrink-0 items-center justify-center rounded-field',
        pressed ? 'bg-ink text-on-ink' : 'bg-ink/6 text-ink hover:bg-ink/10'
      )}
      onClick={onClick}
      type="button"
    >
      {children}
    </button>
  )
}

function Quiet({ children }: { children: ReactNode }) {
  return <p className="m-auto max-w-[320px] px-6 py-10 text-center text-body text-ink-soft">{children}</p>
}

/** The Agent's own commands in this conversation, as they run: a dark card, the newest at the foot. */
function Commands({ agent, commands }: { agent: PanelAgent; commands: AgentCommand[] }) {
  return (
    <div className="flex min-h-0 flex-1 flex-col overflow-hidden rounded-row bg-ink text-on-ink">
      <p className="flex h-9 shrink-0 items-center gap-2 px-3.5 text-small">
        <span aria-hidden className={cn('size-2 rounded-full', agent.working ? agent.dot : 'bg-on-ink-muted')} />
        <span className="font-bold">{text.terminal.theirs(agent.name)}</span>
      </p>
      <div aria-label={text.terminal.theirs(agent.name)} aria-live="polite" className="min-h-0 flex-1 overflow-y-auto px-3.5 pb-3 font-mono text-small leading-[19px]" role="log">
        <CommandLines agent={agent} commands={commands} />
      </div>
    </div>
  )
}

/** The commands themselves, following the newest as a terminal does. */
function CommandLines({ agent, commands }: { agent: PanelAgent; commands: AgentCommand[] }) {
  const foot = useRef<HTMLDivElement>(null)
  const last = commands.at(-1)
  const lastKey = last ? `${last.id}:${last.running}:${last.output.length}` : ''

  useEffect(() => {
    foot.current?.scrollIntoView?.({ block: 'end' })
  }, [lastKey])

  return (
    <>
      {commands.length === 0 && <p className="font-sans text-on-ink-muted">{text.terminal.none(agent.name)}</p>}
      {commands.map(command => (
        <div className="pb-1.5" key={command.id}>
          {handedTo(command.command) && (
            <p className="pt-1 font-sans text-caption font-bold text-on-ink-muted">{text.terminal.handoff(handedTo(command.command) ?? '')}</p>
          )}
          <p className="break-all whitespace-pre-wrap">
            <span className="text-on-ink-muted">$ </span>
            {command.command}
            {command.running && <span className="ml-2 font-sans text-caption font-bold text-on-ink-muted">{text.terminal.running}</span>}
            {command.failed && (
              <span className="ml-2 rounded-tag bg-white/16 px-1.5 font-sans text-caption font-bold">{command.refused ? text.terminal.refused : text.terminal.failed}</span>
            )}
          </p>
          {command.output && <pre className="max-h-[168px] overflow-y-auto break-all whitespace-pre-wrap text-on-ink-muted">{command.output}</pre>}
        </div>
      ))}
      <div ref={foot} />
    </>
  )
}
