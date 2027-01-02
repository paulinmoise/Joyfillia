import { type ReactNode, useEffect, useRef, useState } from 'react'

import { type JoyAgent, placeInWorkspaces, workspaceTint, wornBy } from '../agents'
import { isHistoryHold } from '../books/api'
import { useInbox } from '../books/inbox'
import { dollars, spentLabel } from '../books/model'
import { useApprovalReminders } from '../books/reminders'
import { useApprovals, useSpend } from '../books/useBooks'
import type { Workspace } from '../brain/api'
import { visible } from '../brain/notes'
import { useHomeFolder } from '../brain/useBrain'
import { useDraftTitle } from '../chat/GuidedSession'
import { onTerminalAsked } from '../chat/thread'
import { setOwnerName, setSessionSpeakers } from '../conversations'
import { setDraftSession, useDraftSession } from '../draft'
import {
  closeHireAgent,
  goTo,
  hireAgent,
  openAgentChat,
  openAsPage,
  openHireAgent,
  openSession,
  RosterKeeper,
  showFolder,
  showToolPanel,
  startSession,
  useAgents,
  useAgentWork,
  useConversationRows,
  useCurrentPath,
  useHiring,
  useLiveStatuses,
  useOpenConversationId,
  useRunningConversationId,
  useToolPanel,
  useWorkspaceFiles,
  waitYourTurn
} from '../hermes'
import { HireDialog } from '../hiring/HireDialog'
import { t } from '../i18n'
import { account } from '../i18n/en/account'
import { apps as appsText } from '../i18n/en/apps'
import { library as libraryText } from '../i18n/en/library'
import { roadmap as roadmapText } from '../i18n/en/roadmap'
import { vault as vaultText } from '../i18n/en/vault'
import { useLoopsToday } from '../loops/client'
import { setOpenWorkspace } from '../newConversation'
import { useConversationOnScreen } from '../onScreen'
import { setReadOnlyConversation } from '../readOnly'
import { useInProgress } from '../roadmap/useRoadmap'
import { AgentLookDialog } from '../screens/AgentLookDialog'
import { NewWorkspaceDialog } from '../screens/NewWorkspaceDialog'
import { sessionsIn, startedInHome, waitingPlaces, workspaceOfFolder } from '../sessions'
import { useSetupDone } from '../setup/useSetup'
import { useCompany } from '../staff/useCompany'
import { CloseAllKeeper } from '../team/CloseAllKeeper'
import { teamOfSession, useTeams } from '../team/useTeams'
import { cn } from '../ui/cn'
import { AGENT_BG, AGENT_ON } from '../ui/components/agentColor'
import { AlertBadge, CountBadge, SectionLabel, StatusDot } from '../ui/components/Badge'
import { Button } from '../ui/components/Button'
import { Glass } from '../ui/components/Glass'
import {
  IconBook,
  IconBrain,
  IconChevronDown,
  IconFile,
  IconFolder,
  IconGrid,
  IconHome,
  IconInbox,
  IconLock,
  IconLoop,
  IconPencil,
  IconPlus,
  IconSettings,
  IconSparkle,
  IconTerminal
} from '../ui/components/icons'
import { Mascot } from '../ui/mascots/Mascot'
import { MASCOT_NAMES, type MascotName } from '../ui/mascots/names'
import { fileName } from '../work'

import { Bar, type BarSession, type BarTools, type PreviewSize } from './Bar'
import { onFileAsked } from './filesDoor'
import { useNarrow } from './narrow'
import { onAskedNewWorkspace, onAskedToShow, type Place, setPlace, showPlace, usePlace } from './place'
import { type QuickAction, QuickActions } from './QuickActions'
import { Sessions } from './Sessions'
import { type Tool, ToolPanel } from './ToolPanel'
import { noteSavedWorkspace, useAllWorkspaces } from './workspaces'

const text = t.shell
/** How long after a conversation comes on screen the pages in it are taken as already seen, not as just written. */
export const SETTLE_MS = 4_000
const HOME = '/home'
const BRAIN = '/brain'
const ROADMAP = '/roadmap'
const LIBRARY = '/library'
const APPROVALS = '/approvals'
const SETTINGS = '/joybot-settings'
const AI_ACCOUNTS = '/ai-accounts'
const WELCOME = '/welcome'
/** Your account (stage 7, phase 9), opened from the Owner's round picture at the foot. */
const ACCOUNT = '/account'
/** Loops (stage 5, phase 12b). */
const LOOPS = '/loops'
/** Stage 5, phase 9 (brief 159). */
const VAULT = '/vault'
/** Stage 5, phase 10b (brief 204). */
const APPS = '/connected-apps'
/** JoyBot's own pages. Anything else in the main area is a conversation. */
const PAGES = [HOME, BRAIN, ROADMAP, APPROVALS, SETTINGS, AI_ACCOUNTS, WELCOME, ACCOUNT, LOOPS, VAULT, APPS]
/** A Workspace with no Agent yet still gets a colour: one of the characters', by its place in the list. */
const TILE_TINTS: readonly MascotName[] = MASCOT_NAMES.filter(name => name !== 'stella' && name !== 'helper')

/** The left side of the window: the rail of Workspaces, the list of the chosen place, and the Owner. */
export default function JoySidebar() {
  const { agents, reach } = useAgents()
  const hiring = useHiring()
  const path = useCurrentPath()
  const conversationId = useOpenConversationId()
  const teams = useTeams()
  const requests = useApprovals().waiting
  // Everything in Needs you, once the Inbox is known; until then, the requests that wait. The same
  // Agents as the Inbox page asks about, so both share one answer from the engine.
  const { inbox } = useInbox(agents.filter(agent => agent.state === 'needs-owner').map(agent => agent.id))
  const needing = inbox ? inbox.needsYou.count : requests.length
  const workspaces = useAllWorkspaces()
  // 'new' while a Workspace is being made; a Workspace while it is being given its folder.
  const [making, setMaking] = useState<'new' | null | Workspace>(null)

  // "New Session" in a Workspace's Session that can only be read asks for a new Workspace (brief 275, part B, slice 4).
  useEffect(() => onAskedNewWorkspace(() => setMaking('new')), [])
  const company = useCompany()
  const { spend } = useSpend()
  const chosen = usePlace()
  // In a narrow window the list folds away; the bar's button lays it over the work until something is chosen.
  const narrow = useNarrow()
  const [listOpen, setListOpen] = useState(false)
  // An Agent with a request on the list is waiting for the Owner, whatever the engine reports
  // about its conversation: it lists only the first Agent's conversations as waiting.
  const asking = new Set(requests.filter(request => !isHistoryHold(request)).map(request => request.agentId))

  const staff = placeInWorkspaces(
    agents.map(agent => (asking.has(agent.id) ? { ...agent, state: 'needs-owner' as const, status: text.roster.asking } : agent)),
    workspaces
  )

  // A Workspace that was deleted is no place to be: the list falls back to Home.
  const workspace = chosen === 'home' ? undefined : workspaces.find(candidate => candidate.id === chosen)
  const place: Place = workspace ? workspace.id : 'home'
  const shown = workspace ? staff.filter(agent => workspace.memberIds.includes(agent.id)) : staff

  // Lives here because the sidebar is on screen whichever page is open.
  useApprovalReminders()

  // An Owner who has not been through the first run starts there, not on an empty Home.
  // Only from Home: the first run itself sends them to the engine's page for keys.
  const setUp = useSetupDone()

  useEffect(() => {
    setListOpen(false)
  }, [narrow, path, conversationId])

  // Choosing a Workspace, on the rail or on Home, brings its list out when the window keeps it folded.
  useEffect(() => onAskedToShow(() => setListOpen(true)), [])

  // What is typed while an Agent works waits its turn, in a conversation made before that was the rule too.
  const running = useRunningConversationId()

  useEffect(() => {
    if (running) {
      waitYourTurn(running).catch(() => {
        // The conversation keeps the setting it has. It is asked again the next time it comes on screen.
      })
    }
  }, [running])

  // A Session is new only while its empty page is open: once another page is, it is forgotten,
  // so a conversation started some other way never opens as that Session.
  useEffect(() => {
    if (path !== '/') {
      setDraftSession(null)
    }
  }, [path])

  useEffect(() => {
    if (setUp === false && path === HOME) {
      goTo(WELCOME)
    }
  }, [setUp, path])

  // Anything short of a live answer from the engine is an old list and must look like one.
  const stale = reach !== 'ready'
  // A conversation keeps its focus behind JoyBot's own pages, so only mark a row while a conversation is the page.
  const openId = PAGES.includes(path) ? null : conversationId
  // A Company that was never named has an empty name, not a missing one.
  const placeName = workspace?.name || company?.name || text.product
  const budget = spend?.budgets.companyPerDay ?? null

  // What the bar calls the page while a Session is on it. An Agent's standing conversation is named by the Agent.
  const rows = useConversationRows()

  // Which Workspace each waiting request is in, by its Session's folder: the "!" goes only there (brief 140).
  const waitingIn = waitingPlaces(
    requests.filter(request => !isHistoryHold(request)),
    rows,
    workspaces
  )

  const draft = useDraftSession()
  const draftTitle = useDraftTitle(draft)
  const nameOf = (agentId: string) => staff.find(agent => agent.id === agentId)?.name ?? agentId
  const openRow = openId ? rows.find(row => row.id === openId) : undefined
  // Brief 275, part B, slice 3 (JF-32): the conversation on screen, started in the home folder, can only be read. The bar
  // says so beside its name, and the composer draws Joyfillia's box in place of its message box (readOnly.ts). A
  // conversation in any other folder keeps its message box, also when main refuses it (the orchestrator, answer 3).
  // Where it was started is onScreen.ts's: an Agent's own chat is not in `rows` (part B, by hand).
  const home = useHomeFolder()
  const onScreenNow = useConversationOnScreen(openId)
  const readOnlyId = onScreenNow && startedInHome(onScreenNow.cwd, home) ? onScreenNow.id : null

  useEffect(() => {
    setReadOnlyConversation(readOnlyId)
  }, [readOnlyId])

  // The conversation screen is told who speaks in each Session, and what the Owner is called,
  // to start every line with a face and a name.
  const speakersKey = rows.map(row => `${row.id}:${row.profile ?? ''}`).join('|') + '#' + staff.map(agent => `${agent.id}:${agent.name}`).join('|')

  useEffect(() => {
    setSessionSpeakers(
      Object.fromEntries(
        rows.map(row => {
          const agentId = (row.profile ?? '').trim() || 'default'

          return [row.id, { id: agentId, name: staff.find(agent => agent.id === agentId)?.name ?? agentId }]
        })
      )
    )
    // eslint-disable-next-line react-hooks/exhaustive-deps -- the key holds everything the list is made from
  }, [speakersKey])

  useEffect(() => {
    setOwnerName(company?.owner ?? '')
  }, [company?.owner])

  // The empty message box names the Agent it goes to (ui/chat.css draws these words in it).
  // A Session that was just started, an Agent's standing conversation, or a Session.
  const speaking =
    path === '/' && draft
      ? draft.agentId
      : openId
        ? (staff.find(agent => agent.chatSessionId === openId)?.id ?? (openRow ? (openRow.profile ?? '').trim() || 'default' : null))
        : null

  // An Agent is at work here when this conversation is, or, in its standing conversation, when the Agent is.
  const liveNow = useLiveStatuses()
  const standingHere = openId !== null && staff.some(agent => agent.chatSessionId === openId)

  const working = speaking
    ? (openId !== null && liveNow[openId] === 'working') || ((standingHere || !openId) && staff.find(agent => agent.id === speaking)?.state === 'working')
    : false

  const boxWords = speaking ? (working ? text.box.message(nameOf(speaking)) : text.box.tell(nameOf(speaking))) : ''

  // The tools beside a conversation: the preview, the files and the terminal. They are offered
  // while a conversation is the page, and fold away on JoyBot's own pages.
  const panel = useToolPanel()
  const [previewSize, setPreviewSize] = useState<PreviewSize>('desktop')
  // The tool the panel shows, if any, and whether the panel fills the place of the work.
  const [tool, setTool] = useState<null | Tool>(null)
  const [filled, setFilled] = useState(false)
  const conversing = speaking !== null
  // The Workspace the conversation on screen works in: its folder holds the conversation's folder.
  const workingIn = workspaceOfFolder(path === '/' && draft ? draft.folder : openRow?.cwd, workspaces)

  const tools: BarTools | undefined = conversing
    ? {
        shown: tool,
        previews: panel.previews,
        files: Boolean(workingIn?.folder),
        onShow: next => {
          setTool(now => (now === next ? null : next))
          setFilled(false)
        }
      }
    : undefined

  // A page the Agent writes while its conversation is on screen is opened to preview at once: the
  // Owner asked for a page and should see it, whether or not the Agent thought to show it. What
  // was written before the conversation came on screen is not opened again: for a few moments
  // after it comes on screen, the pages it holds are taken as already seen.
  const { changed } = useAgentWork()
  // (Joined with a character no path holds, to be one value that changes when a page is added.)
  const pagesKey = changed.filter(file => /\.html?$/i.test(file)).join('|')
  const onScreen = conversing ? (openId ?? 'new') : null
  const pagesSeen = useRef<{ conversation: null | string; pages: Set<string>; since: number }>({ conversation: null, pages: new Set(), since: 0 })
  const folderHere = workingIn?.folder ?? undefined

  useEffect(() => {
    const pages = pagesKey ? pagesKey.split('|') : []
    const seen = pagesSeen.current

    if (seen.conversation !== onScreen) {
      // Another conversation is on screen: what it holds now is what was there before.
      seen.conversation = onScreen
      seen.pages = new Set(pages)
      seen.since = Date.now()

      return
    }

    const fresh = pages.filter(file => !seen.pages.has(file))

    fresh.forEach(file => seen.pages.add(file))

    if (fresh.length === 0 || Date.now() - seen.since < SETTLE_MS) {
      return
    }

    // The front page if it is one of them, else the one written last.
    void openAsPage(fresh.find(file => /(^|[\\/])index\.html?$/i.test(file)) ?? (fresh.at(-1) as string), folderHere)
  }, [pagesKey, onScreen, folderHere])

  // A tool panel is shown only when it has something to show: it opens by itself when the Agent
  // first makes a page, and a new Session starts with the conversation alone.
  const somethingToShow = conversing && panel.previews > 0

  useEffect(() => {
    if (somethingToShow) {
      setTool('preview')
    }
  }, [somethingToShow])

  const fresh = path === '/' && draft !== null

  useEffect(() => {
    if (fresh) {
      setTool(null)
      setFilled(false)
    }
  }, [fresh])

  // Files are shown for a Session in a Workspace only: another conversation has none to show.
  const noFiles = tool === 'files' && !workingIn?.folder
  // The same for the preview: a conversation with no page has nothing to preview, and the panel
  // that was showing another conversation's page folds away.
  const noPage = conversing && tool === 'preview' && panel.previews === 0

  useEffect(() => {
    if (noFiles || noPage) {
      setTool(null)
      setFilled(false)
    }
  }, [noFiles, noPage])

  // The tools are drawn in JoyBot's own panel, so the side the engine's app keeps for them stays folded.
  useEffect(() => {
    if (panel.open) {
      showToolPanel(false)
    }
  }, [panel.open])

  // A file the Owner went to from quick actions: the Files tool shows it once a conversation in
  // its Workspace is on screen.
  const [goingTo, setGoingTo] = useState<null | { path: string; workspaceId: number }>(null)
  const [shownFile, setShownFile] = useState<null | string>(null)
  const arrived = goingTo !== null && conversing && workingIn?.id === goingTo.workspaceId

  useEffect(() => {
    if (arrived && goingTo) {
      setShownFile(goingTo.path)
      setTool('files')
      setGoingTo(null)
    }
  }, [arrived, goingTo])

  // "Open the terminal" under a reply in the conversation.
  useEffect(() => onTerminalAsked(() => setTool('terminal')), [])

  // The conversation leaves the panel its room (ui/shell.css reads this).
  const beside = conversing && tool !== null

  useEffect(() => {
    const root = document.documentElement

    if (beside) {
      root.style.setProperty('--joy-right', 'clamp(420px, 40vw, 720px)')
    } else {
      root.style.removeProperty('--joy-right')
    }

    // A panel that fills the place of the work is glass: the conversation must not show through it.
    root.toggleAttribute('data-joy-filled', beside && filled)
  }, [beside, filled])

  // Quick actions: Ctrl K from anywhere, and the Search button in the bar.
  const [quick, setQuick] = useState(false)
  const live = liveNow

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if ((event.ctrlKey || event.metaKey) && !event.altKey && !event.shiftKey && event.key.toLowerCase() === 'k') {
        // Before the engine app's own box for the same keys.
        event.preventDefault()
        event.stopImmediatePropagation()
        setQuick(open => !open)
      }
    }

    window.addEventListener('keydown', onKey, true)

    return () => window.removeEventListener('keydown', onKey, true)
  }, [])

  // The files quick actions can go to: those of the Workspace the conversation on screen works in,
  // else of the one the list shows. Asked for only while quick actions are open.
  const filesPlace = workingIn?.folder ? workingIn : workspace?.folder ? workspace : undefined
  const placeFiles = useWorkspaceFiles(filesPlace?.id, quick)

  // The Workspace a new Session would start in: the one the list shows, else the first that has a folder.
  const sessionPlace = workspace?.folder ? workspace : workspaces.find(candidate => candidate.folder)

  const sessionAgent = sessionPlace
    ? (staff.find(agent => sessionPlace.memberIds.includes(agent.id)) ?? staff[0])
    : undefined

  // Every way of starting a conversation (Ctrl+N and the rest, newConversation.ts) starts it in the Workspace the list
  // shows, with the Agent the quick action above would use; with none shown it opens the Chief of Staff's chat.
  const newInFolder = workspace?.folder
  const newWith = workspace ? (staff.find(agent => workspace.memberIds.includes(agent.id)) ?? staff[0]) : undefined
  const newAgentId = newWith?.id

  useEffect(() => {
    setOpenWorkspace(newInFolder && newAgentId ? { agentId: newAgentId, folder: newInFolder } : null)

    return () => setOpenWorkspace(null)
  }, [newInFolder, newAgentId])

  const standing = new Set(staff.map(agent => agent.chatSessionId).filter((id): id is string => Boolean(id)))
  const stateWord = { working: text.sessions.state.working, 'needs-owner': text.sessions.state.needsOwner, ready: text.sessions.state.ready, idle: '' }

  const actions: QuickAction[] = [
    ...(sessionPlace?.folder && sessionAgent
      ? [
          {
            id: 'new-session',
            kind: 'do' as const,
            icon: <IconPlus size={17} />,
            label: text.quick.newSession,
            hint: text.quick.newSessionHint(sessionAgent.name, sessionPlace.name),
            run: () => {
              setPlace(sessionPlace.id)
              startSession(sessionAgent.id, sessionPlace.folder as string)
            }
          }
        ]
      : []),
    { id: 'new-workspace', kind: 'do', icon: <IconFolder size={17} />, label: text.quick.newWorkspace, hint: text.quick.newWorkspaceHint, run: () => setMaking('new') },
    ...(conversing
      ? [{ id: 'terminal', kind: 'do' as const, icon: <IconTerminal size={17} />, label: text.quick.terminal, hint: text.quick.terminalHint, run: () => setTool('terminal') }]
      : []),
    { id: 'hire', kind: 'do', icon: <IconPlus size={17} />, label: text.quick.hire, hint: text.quick.hireHint, run: openHireAgent },
    ...workspaces.flatMap(place =>
      sessionsIn(place.folder, rows, { live, standing }).map(found => ({
        id: `session-${found.id}`,
        kind: 'goto' as const,
        icon: <Mascot name={staff.find(agent => agent.id === found.agentId)?.mascot ?? 'frank'} size={20} />,
        label: found.title || text.sessions.untitled,
        hint: text.quick.session(nameOf(found.agentId), stateWord[found.state]),
        run: () => {
          setPlace(place.id)
          openSession(found.id, found.agentId).catch(() => {
            // It stays in the list, where opening it says what went wrong.
          })
        }
      }))
    ),
    ...staff.map(agent => ({
      id: `agent-${agent.id}`,
      kind: 'goto' as const,
      icon: <Mascot name={agent.mascot} size={20} />,
      label: agent.name,
      hint: text.quick.conversation(agent.role),
      run: () => {
        openAgentChat(agent.id).catch(() => {
          // The row in the list says so when a conversation will not open.
        })
      }
    })),
    { id: 'home', kind: 'goto', icon: <IconHome size={17} />, label: text.quick.home, hint: text.quick.homeHint(requests.length), run: () => goTo(HOME) },
    { id: 'approvals', kind: 'goto', icon: <IconInbox size={17} />, label: text.quick.approvals, run: () => goTo(APPROVALS) },
    { id: 'brain', kind: 'goto', icon: <IconBrain size={17} />, label: text.quick.brain, run: () => goTo(BRAIN) },
    { id: 'settings', kind: 'goto', icon: <IconSettings size={17} />, label: text.quick.settings, run: () => goTo(SETTINGS) },
    {
      id: 'ai-accounts',
      kind: 'goto',
      icon: <IconSparkle size={17} />,
      label: text.quick.accounts,
      hint: text.quick.accountsHint,
      run: () => goTo(AI_ACCOUNTS)
    },
    // Stage 5, phase 9 (brief 159): the Vault.
    { id: 'vault', kind: 'goto', icon: <IconLock size={17} />, label: vaultText.quick.label, hint: vaultText.quick.hint, run: () => goTo(VAULT) },
    // Stage 5, phase 10b (brief 204): Connected apps.
    { id: 'connected-apps', kind: 'goto', icon: <IconGrid size={17} />, label: appsText.quick.label, hint: appsText.quick.hint, run: () => goTo(APPS) }
  ]

  // A file is shown in the Files tool, beside a conversation in its Workspace: the one on screen,
  // else the Workspace's first Session. A Workspace with no Session yet has nowhere to show one.
  const fileHome = filesPlace
    ? workingIn?.id === filesPlace.id && conversing
      ? 'here'
      : sessionsIn(filesPlace.folder, rows, { live, standing })[0]
    : undefined

  // A screen with no tool panel (the Brain) asks to show a file of a Workspace: the same road as a file found in
  // quick actions. No Session of that Workspace: the answer is no, and the screen does what it did before.
  const answerFile = useRef<(workspaceId: number, file: string) => boolean>(() => false)

  answerFile.current = (workspaceId, file) => {
    const place = workspaces.find(candidate => candidate.id === workspaceId)

    if (!place?.folder) {
      return false
    }

    if (conversing && workingIn?.id === place.id) {
      setShownFile(file)
      setTool('files')
      setPlace(place.id)

      return true
    }

    const session = sessionsIn(place.folder, rows, { live, standing })[0]

    if (!session) {
      return false
    }

    setPlace(place.id)
    setGoingTo({ path: file, workspaceId: place.id })
    openSession(session.id, session.agentId).catch(() => setGoingTo(null))

    return true
  }

  useEffect(() => onFileAsked((workspaceId, file) => answerFile.current(workspaceId, file)), [])

  const fileActions: QuickAction[] =
    filesPlace && fileHome
      ? placeFiles.map(found => ({
          id: `file-${found.path}`,
          kind: 'goto' as const,
          icon: <IconFile size={17} />,
          label: visible(found.path),
          sought: found.path,
          hint: text.quick.file(filesPlace.name),
          run: () => {
            setPlace(filesPlace.id)
            setGoingTo({ path: found.path, workspaceId: filesPlace.id })

            if (fileHome !== 'here') {
              openSession(fileHome.id, fileHome.agentId).catch(() => setGoingTo(null))
            }
          }
        }))
      : []

  // How wide the preview shows the page (ui/shell.css reads this).
  useEffect(() => {
    const root = document.documentElement

    if (previewSize === 'desktop') {
      root.style.removeProperty('--joy-preview-width')
    } else {
      root.style.setProperty('--joy-preview-width', previewSize === 'tablet' ? '820px' : '390px')
    }
  }, [previewSize])

  useEffect(() => {
    const root = document.documentElement

    if (boxWords) {
      root.style.setProperty('--joy-box-words', JSON.stringify(boxWords))
    } else {
      root.style.removeProperty('--joy-box-words')
    }
  }, [boxWords])

  const session: BarSession | undefined =
    path === '/' && draft
      ? {
          title: draftTitle,
          agentId: draft.agentId,
          note: text.sessions.readyIn(nameOf(draft.agentId), workspaceOfFolder(draft.folder, workspaces)?.name ?? '')
        }
      : openRow && !staff.some(agent => agent.chatSessionId === openRow.id)
        ? {
            // As the list names it: a Session with no title yet goes by its first words.
            title: (openRow.title ?? '').trim() || (openRow.preview ?? '').trim() || text.sessions.untitled,
            agentId: (openRow.profile ?? '').trim() || 'default',
            note: readOnlyId ? text.readOnly.note : text.sessions.with(nameOf((openRow.profile ?? '').trim() || 'default'))
          }
        : undefined

  const list = (
    <div className="flex min-w-0 flex-1 flex-col">
      <h2 className="truncate px-4 pt-[18px] pb-3 font-display text-[20px] leading-7 font-semibold tracking-title">{placeName}</h2>

      {place === 'home' && spend && (
        <div className="mx-4 flex flex-col gap-2 border-t border-ink/8 py-3">
          <div className="flex items-baseline justify-between gap-2 text-small">
            <span className="font-bold">{text.list.spentToday}</span>
            <span className="min-w-0 truncate text-ink-soft">
              <span className="font-bold text-ink">{spentLabel(spend.company, spend.unpricedCalls, spend.onPlanCalls)}</span>
              {budget !== null && ` ${text.list.of(dollars(budget))}`}
            </span>
          </div>
          {budget !== null && budget > 0 && (
            <span aria-hidden className="h-1 overflow-hidden rounded-full bg-ink/8">
              <span className="block h-full rounded-full bg-ink" style={{ width: `${Math.min(100, (spend.company / budget) * 100)}%` }} />
            </span>
          )}
        </div>
      )}

      <nav aria-label={text.nav.label} className="mx-2 flex flex-col gap-0.5 border-t border-ink/8 py-2">
        {place === 'home' && (
          <>
            <NavItem active={path === HOME} icon={<IconHome size={16} />} label={text.nav.home} onClick={() => goTo(HOME)} />
            <NavItem
              active={path === APPROVALS}
              icon={<IconInbox size={16} />}
              label={text.nav.approvals}
              onClick={() => goTo(APPROVALS)}
              trailing={
                needing > 0 && (
                  <span aria-label={text.nav.waiting(needing)} role="img">
                    <CountBadge size={22}>{needing}</CountBadge>
                  </span>
                )
              }
            />
            {/* Stage 5, phase 12b: Loops, with how many run today. */}
            <LoopsItem active={path === LOOPS} />
          </>
        )}
        {workspace && <RoadmapItem active={path === ROADMAP} workspaceId={workspace.id} />}
        <NavItem active={path === BRAIN} icon={<IconBrain size={16} />} label={text.nav.brain} onClick={() => goTo(BRAIN)} />
        {workspace?.folder && <FolderRow folder={workspace.folder} onChange={() => setMaking(workspace)} />}
      </nav>

      {workspace && !workspace.folder && (
        <div className="mx-2 mb-2 flex flex-col items-start gap-2 rounded-row bg-signal/26 px-3 py-2.5">
          <p className="text-small font-semibold">{text.list.noFolder}</p>
          <Button onClick={() => setMaking(workspace)}>{text.list.giveFolder}</Button>
        </div>
      )}

      {workspace && <Sessions openId={openId} path={path} staff={staff} workspace={workspace} />}

      {reach !== 'ready' && (
        <p className="px-4 pb-1 text-small text-ink-soft" role="status">
          {reach === 'connecting' ? text.roster.starting : text.roster.lost}
        </p>
      )}

      <Staff
        agents={shown}
        empty={reach === 'ready' && agents.length === 0}
        everyone={agents}
        label={text.list.label(placeName)}
        openId={openId}
        stale={stale}
      />
    </div>
  )

  return (
    <div className="canvas-paper flex h-full min-h-0 w-full flex-col p-3 pr-0 text-ink">
      {/* Drawn from here because this side is on screen whichever page is open; it is fixed to the window. */}
      <Bar
        conversationId={openId}
        knows={workspace?.name || company?.name}
        note={readOnlyId && standingHere ? text.readOnly.note : undefined}
        onList={narrow ? () => setListOpen(open => !open) : undefined}
        onSearch={() => setQuick(true)}
        path={path}
        session={session}
        tools={tools}
        waiting={needing}
      />
      {conversing && tool && speaking && (
        <ToolPanel
          agent={{
            name: nameOf(speaking),
            working,
            dot: AGENT_BG[staff.find(agent => agent.id === speaking)?.mascot ?? 'frank']
          }}
          file={shownFile}
          filled={filled}
          onClose={() => {
            setTool(null)
            setFilled(false)
          }}
          onFill={setFilled}
          onSize={setPreviewSize}
          onTool={setTool}
          size={previewSize}
          staff={staff}
          team={teamOfSession(teams, openId)}
          tool={tool}
          workspace={workingIn}
        />
      )}
      <Glass className="flex min-h-0 flex-1 flex-col overflow-hidden" level="hero">
        <div className="flex min-h-0 flex-1">
          <nav
            aria-label={text.rail.label}
            className="flex w-[78px] shrink-0 flex-col items-center gap-3 overflow-y-auto border-r border-ink/8 py-3 [scrollbar-width:none]"
          >
            <RailTile
              active={place === 'home'}
              label={text.rail.home}
              onClick={() => {
                setPlace('home')
                goTo(HOME)
              }}
            >
              <span className="flex size-[46px] items-center justify-center rounded-[14px] bg-white/80 shadow-sm">
                <Mascot name="stella" size={32} />
              </span>
            </RailTile>
            {workspaces.length > 0 && <span aria-hidden className="h-0.5 w-6 shrink-0 rounded-full bg-ink/10" />}
            {workspaces.map((item, index) => (
              <WorkspaceTile
                active={place === item.id}
                agents={staff.filter(agent => item.memberIds.includes(agent.id))}
                asked={waitingIn.workspaceIds.has(item.id)}
                askedElsewhere={waitingIn.agentIds}
                fallback={TILE_TINTS[index % TILE_TINTS.length]}
                key={item.id}
                onChoose={() => {
                  showPlace(item.id)

                  // A Workspace from before folders asks for its folder when it is opened.
                  if (!item.folder) {
                    setMaking(item)
                  }
                }}
                workspace={item}
              />
            ))}
            <button
              aria-label={text.rail.add}
              className="flex size-[46px] shrink-0 items-center justify-center rounded-full border-[1.5px] border-dashed border-ink/25 text-ink hover:bg-ink/6"
              onClick={() => setMaking('new')}
              type="button"
            >
              <IconPlus size={18} />
            </button>
          </nav>

          {!narrow && list}
        </div>

        {narrow ? (
          // The Owner's round picture opens Your account here too (D1, JF-09); Settings is in Quick actions.
          <button
            aria-current={path === ACCOUNT ? 'page' : undefined}
            aria-label={account.title}
            className="mx-auto mb-3 flex size-10 shrink-0 items-center justify-center rounded-full bg-ink text-small font-bold text-on-ink"
            onClick={() => goTo(ACCOUNT)}
            type="button"
          >
            {(company?.owner || text.foot.owner).charAt(0).toUpperCase()}
          </button>
        ) : (
          <div className="m-2 mt-0 flex shrink-0 items-center gap-2.5 rounded-group bg-white/45 px-2.5 py-2">
            {/* The Owner's round picture and name open Your account (D1, JF-26). */}
            <button
              aria-current={path === ACCOUNT ? 'page' : undefined}
              aria-label={account.title}
              className={cn('-m-1 flex min-w-0 flex-1 items-center gap-2.5 rounded-tile p-1 text-left', path === ACCOUNT ? 'bg-ink/8' : 'hover:bg-ink/6')}
              onClick={() => goTo(ACCOUNT)}
              type="button"
            >
              <span aria-hidden className="flex size-9 shrink-0 items-center justify-center rounded-full bg-ink text-small font-bold text-on-ink">
                {(company?.owner || text.foot.owner).charAt(0).toUpperCase()}
              </span>
              <span className="flex min-w-0 flex-1 flex-col">
                <span className="truncate text-body leading-[19px] font-bold">{company?.owner || text.foot.owner}</span>
                {company?.name && <span className="truncate text-caption text-ink-quiet">{company.name}</span>}
              </span>
            </button>
            <button
              aria-current={path === LIBRARY ? 'page' : undefined}
              aria-label={libraryText.tile}
              className={cn(
                'flex size-9 shrink-0 items-center justify-center rounded-tile',
                path === LIBRARY ? 'bg-ink text-on-ink' : 'bg-ink/6 hover:bg-ink/10'
              )}
              onClick={() => goTo(LIBRARY)}
              type="button"
            >
              <IconBook size={16} />
            </button>
            <button
              aria-current={path === SETTINGS ? 'page' : undefined}
              aria-label={text.nav.settings}
              className={cn(
                'flex size-9 shrink-0 items-center justify-center rounded-tile',
                path === SETTINGS ? 'bg-ink text-on-ink' : 'bg-ink/6 hover:bg-ink/10'
              )}
              onClick={() => goTo(SETTINGS)}
              type="button"
            >
              <IconSettings size={16} />
            </button>
          </div>
        )}
      </Glass>
      {narrow && listOpen && (
        <>
          <button
            aria-label={text.list.close}
            className="fixed inset-0 z-40 cursor-default"
            onClick={() => setListOpen(false)}
            type="button"
          />
          <Glass className="fixed top-3 bottom-3 left-[96px] z-50 flex w-[272px] flex-col overflow-hidden" level="hero">
            {list}
          </Glass>
        </>
      )}
      {quick && <QuickActions actions={actions} files={fileActions} onClose={() => setQuick(false)} speaking={speaking} />}
      {making && (
        <NewWorkspaceDialog
          onClose={() => setMaking(null)}
          onSaved={saved => {
            noteSavedWorkspace(saved)
            setPlace(saved.id)
          }}
          workspace={making === 'new' ? undefined : making}
        />
      )}
      {hiring && <HireDialog onClose={closeHireAgent} />}
      <RosterKeeper />
      <CloseAllKeeper onScreen={openId} staff={agents} teams={teams} />
    </div>
  )
}

/** One tile on the rail, with the bar that marks the place the list shows. */
function RailTile({ active, children, label, onClick }: { active: boolean; children: ReactNode; label: string; onClick: () => void }) {
  return (
    <button
      aria-current={active ? 'true' : undefined}
      aria-label={label}
      className="relative flex shrink-0 items-center justify-center rounded-full"
      onClick={onClick}
      type="button"
    >
      {active && <span aria-hidden className="absolute top-1/2 -left-4 h-7 w-1 -translate-y-1/2 rounded-full bg-ink" />}
      {children}
    </button>
  )
}

/** A Workspace on the rail: its first letter, a "!" when something there needs the Owner, a dot when an Agent is at work. */
function WorkspaceTile({
  active,
  agents,
  asked,
  askedElsewhere,
  fallback,
  onChoose,
  workspace
}: {
  active: boolean
  agents: JoyAgent[]
  /** A waiting request is in a Session of this Workspace. */
  asked: boolean
  /** The Agents whose waiting requests are all placed in a Workspace: they mark only that one. */
  askedElsewhere: ReadonlySet<string>
  fallback: MascotName
  onChoose: () => void
  workspace: Workspace
}) {
  // The colour the Owner picked, else that of one of its Agents, else one by its place in the list.
  const picked = (MASCOT_NAMES as readonly string[]).includes(workspace.tint ?? '') ? (workspace.tint as MascotName) : undefined
  const tint = picked ?? workspaceTint(agents) ?? fallback
  const needsOwner = asked || agents.some(agent => agent.state === 'needs-owner' && !askedElsewhere.has(agent.id))
  const working = agents.some(agent => agent.state === 'working')

  return (
    <RailTile active={active} label={workspace.name} onClick={onChoose}>
      <span
        className={cn(
          'flex size-[46px] items-center justify-center rounded-full font-display text-[19px] font-semibold',
          AGENT_BG[tint],
          AGENT_ON[tint],
          active && 'ring-[3px] ring-white/90'
        )}
      >
        {workspace.name.charAt(0).toUpperCase()}
      </span>
      {needsOwner && (
        <AlertBadge className="absolute -top-0.5 -right-0.5 ring-2 ring-white/80" label={text.rail.needsYou(workspace.name)} />
      )}
      {working && (
        <StatusDot
          aria-label={text.rail.working(workspace.name)}
          className="absolute right-0 bottom-0 size-3 bg-ok ring-2 ring-white/80"
          role="img"
        />
      )}
    </RailTile>
  )
}

function NavItem({
  active,
  icon,
  label,
  onClick,
  trailing
}: {
  active: boolean
  icon: ReactNode
  label: string
  onClick: () => void
  trailing?: ReactNode
}) {
  return (
    <button
      aria-current={active ? 'page' : undefined}
      className={cn(
        'flex h-10 shrink-0 items-center gap-2.5 rounded-row px-2.5 text-left',
        active ? 'bg-white/70 shadow-sm' : 'hover:bg-ink/6'
      )}
      onClick={onClick}
      type="button"
    >
      <span className="flex size-5 shrink-0 items-center justify-center text-ink">{icon}</span>
      <span className={cn('flex-1 text-body-lg', active ? 'font-bold' : 'font-semibold')}>{label}</span>
      {trailing}
    </button>
  )
}

/** Loops, with how many of them run today (stage 5, phase 12b). */
export function LoopsItem({ active }: { active: boolean }) {
  const today = useLoopsToday()

  return (
    <NavItem
      active={active}
      icon={<IconLoop size={16} />}
      label={t.loops.nav}
      onClick={() => goTo(LOOPS)}
      trailing={today > 0 && <span className="text-body text-ink-quiet">{t.loops.today(today)}</span>}
    />
  )
}

/** The Workspace's Roadmap, with how many of its cards are In progress. */
function RoadmapItem({ active, workspaceId }: { active: boolean; workspaceId: number }) {
  const busy = useInProgress(workspaceId)

  return (
    <NavItem
      active={active}
      icon={<IconGrid size={16} />}
      label={roadmapText.nav}
      onClick={() => goTo(ROADMAP)}
      trailing={busy > 0 && <span className="text-body text-ink-quiet">{roadmapText.inProgress(busy)}</span>}
    />
  )
}

/** The Workspace's folder: its name, its place on the computer, a press to open it, and a way to choose another. */
function FolderRow({ folder, onChange }: { folder: string; onChange: () => void }) {
  const [gone, setGone] = useState(false)
  const name = fileName(folder)

  return (
    <div className="flex flex-col">
      <div className="flex items-center gap-1">
        <button
          aria-label={text.list.folder(name)}
          className="flex h-10 min-w-0 flex-1 items-center gap-2.5 rounded-row px-2.5 text-left hover:bg-ink/6"
          onClick={() => void showFolder(folder).then(shown => setGone(!shown))}
          type="button"
        >
          <span className="flex size-5 shrink-0 items-center justify-center text-ink">
            <IconFolder size={16} />
          </span>
          <span className="min-w-0 flex-1 truncate text-body-lg font-semibold">{name}</span>
          <span className="shrink-0 text-small text-ink-quiet">{text.list.showFolder}</span>
        </button>
        <button
          aria-label={text.list.changeFolder}
          className="flex size-8 shrink-0 items-center justify-center rounded-full text-ink-quiet hover:bg-ink/6 hover:text-ink"
          onClick={onChange}
          type="button"
        >
          <IconPencil size={14} />
        </button>
      </div>
      <p className="truncate px-2.5 pb-1 text-caption text-ink-quiet">{folder}</p>
      {gone && (
        <p className="px-2.5 pb-1.5 text-small font-semibold" role="alert">
          {text.list.folderGone}
        </p>
      )}
    </div>
  )
}

/** The staff of the chosen place, under a heading that folds. */
function Staff({
  agents,
  everyone,
  empty,
  label,
  openId,
  stale
}: {
  agents: JoyAgent[]
  /** Every Agent of the Company, also those not in this list: no two wear the same character. */
  everyone: JoyAgent[]
  empty: boolean
  label: string
  openId: null | string
  stale: boolean
}) {
  const [folded, setFolded] = useState(false)

  return (
    <div className="mx-2 flex min-h-0 flex-1 flex-col border-t border-ink/8 pt-2">
      <div className="flex shrink-0 items-center gap-1 pr-1 pl-1.5">
        <button
          aria-expanded={!folded}
          aria-label={folded ? text.list.unfold(text.list.staff) : text.list.fold(text.list.staff)}
          className="flex h-8 min-w-0 flex-1 items-center gap-1.5 rounded-row text-left"
          onClick={() => setFolded(now => !now)}
          type="button"
        >
          <IconChevronDown className={cn('shrink-0 text-ink-quiet', folded && '-rotate-90')} size={14} />
          <SectionLabel className="min-w-0 flex-1 truncate">{text.list.staff}</SectionLabel>
        </button>
        {!empty && (
          <button
            aria-label={text.roster.hire}
            className="flex size-8 shrink-0 items-center justify-center rounded-tile hover:bg-ink/6"
            onClick={openHireAgent}
            type="button"
          >
            <IconPlus size={16} />
          </button>
        )}
      </div>

      {!folded && (
        <nav
          aria-label={label}
          className={cn('flex min-h-0 flex-1 flex-col gap-0.5 overflow-y-auto pb-2 [scrollbar-width:none]', stale && 'opacity-50')}
          data-stale={stale}
        >
          {agents.map(agent => (
            <AgentRow agent={agent} everyone={everyone} key={agent.id} open={openId !== null && agent.chatSessionId === openId} />
          ))}

          {empty && (
            <div className="flex flex-col items-start gap-2.5 px-2 py-2">
              <p className="text-body font-semibold">{text.roster.none}</p>
              <Button onClick={openHireAgent}>{text.roster.hireFirst}</Button>
            </div>
          )}
        </nav>
      )}
    </div>
  )
}

function AgentRow({ agent, everyone, open: isOpen }: { agent: JoyAgent; everyone: JoyAgent[]; open: boolean }) {
  const [failed, setFailed] = useState(false)
  const [customising, setCustomising] = useState(false)
  const [finishing, setFinishing] = useState<'failed' | 'idle' | 'running'>('idle')
  const needsOwner = agent.state === 'needs-owner'
  const working = agent.state === 'working'

  const open = () => {
    setFailed(false)
    openAgentChat(agent.id).catch(() => setFailed(true))
  }

  // A hire that broke off: every step after the Agent was created can be run again.
  const finish = () => {
    if (!agent.hiring || finishing === 'running') {
      return
    }

    setFinishing('running')
    hireAgent(
      { id: agent.id, name: agent.name, role: agent.role, mascot: agent.mascot, workspaceId: agent.hiring.workspaceId },
      { from: 'record' }
    )
      .then(hired => setFinishing(hired.ok ? 'idle' : 'failed'))
      .catch(() => setFinishing('failed'))
  }

  const hiringStatus = !agent.hiring
    ? null
    : finishing === 'failed'
      ? t.hiring.finishFailed
      : finishing === 'running'
        ? t.hiring.finishing
        : t.hiring.notFinished

  return (
    <div
      className={cn(
        'group/agent relative flex h-11 shrink-0 rounded-row',
        needsOwner ? 'bg-signal/26 hover:bg-signal/36' : isOpen ? 'bg-ink/6' : 'hover:bg-ink/6'
      )}
    >
    <button
      aria-current={isOpen ? 'true' : undefined}
      className={cn('flex min-w-0 flex-1 items-center gap-2.5 rounded-row pl-2 text-left', working ? 'pr-3.5' : 'pr-2.5')}
      onClick={open}
      type="button"
    >
      <Mascot mood={needsOwner ? 'waiting' : working ? 'working' : 'idle'} name={agent.mascot} size={38} />
      <span className="flex min-w-0 flex-1 flex-col gap-px">
        <span className="flex items-baseline gap-1.5">
          <span className="min-w-0 truncate text-body leading-[19px] font-bold">{agent.name}</span>
          <span className="min-w-0 flex-1 truncate text-small leading-[19px] text-ink-quiet">{agent.role}</span>
          {/* The time sits on the name line so the status below keeps the full width. */}
          {agent.state === 'idle' && agent.lastActive && (
            <span className="shrink-0 text-caption text-ink-quiet">{agent.lastActive}</span>
          )}
        </span>
        <span
          className={cn(
            'truncate text-small leading-[17px]',
            failed || needsOwner || hiringStatus ? 'font-bold text-ink' : 'text-ink-quiet'
          )}
        >
          {failed ? text.roster.openFailed : (hiringStatus ?? agent.status)}
        </span>
      </span>
      {needsOwner ? <AlertBadge label={text.roster.needsYou} /> : working && <StatusDot className={AGENT_BG[agent.mascot]} />}
    </button>
      {agent.hiring ? (
        <button
          aria-label={t.hiring.finishLabel(agent.name)}
          className="absolute top-1/2 right-1.5 flex h-7 -translate-y-1/2 items-center rounded-chip bg-ink px-2.5 text-caption font-bold text-on-ink disabled:opacity-60"
          disabled={finishing === 'running'}
          onClick={finish}
          type="button"
        >
          {t.hiring.finish}
        </button>
      ) : (
        <>
          {/* Shown on hover and to the keyboard; it sits over the row's right end, not inside the row's button. */}
          <button
            aria-label={text.look.open(agent.name)}
            className="absolute top-1/2 right-1.5 flex size-7 -translate-y-1/2 items-center justify-center rounded-chip bg-canvas text-ink opacity-0 shadow-sm group-hover/agent:opacity-100 focus-visible:opacity-100"
            onClick={() => setCustomising(true)}
            type="button"
          >
            <IconPencil size={15} />
          </button>
        </>
      )}
      {customising && <AgentLookDialog agent={agent} onClose={() => setCustomising(false)} worn={wornBy(everyone, agent.id)} />}
    </div>
  )
}
