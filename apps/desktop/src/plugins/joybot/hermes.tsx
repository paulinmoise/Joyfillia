// The one JoyBot file that reaches past the plugin SDK into Hermes's own
// parts: its roster query and its "open this profile's conversation" routine.
// Everything else in this plugin goes through here, so a Hermes update that
// moves those parts is fixed in one place.
import { atom, host, useQuery, useValue } from '@hermes/plugin-sdk'
import { useEffect, useMemo } from 'react'
import { useLocation } from 'react-router'

import { bindAgentFolder, openBotCanonicalChat } from '../hermes-bots/canonical-chat'
import { cachedUnionRoster, useRoster } from '../hermes-bots/data'
import { BotsPane } from '../hermes-bots/roster-pane'

import { asChiefOfStaff, assignFaces, CHIEF_OF_STAFF_ID, type JoyAgent, lookFrom, ownRecord, setFaces, toAgent } from './agents'
import { brainApi, type WorkspaceFile } from './brain/api'
import { startOfToday } from './brain/model'
import { noteAttach } from './brain/useBrain'
import { isJoybotCard } from './cardMarks'
import { type MessagesSource, setMessagesSource } from './chat/thread'
import { useNow } from './clock'
import { setSpeakers } from './conversations'
import { type EngineLiveSession, type EngineProfile, toProfileRows } from './engine'
import { hire, type Hired, type HireDeps, type HireRequest, type Step } from './hiring/hire'
import { t } from './i18n'
import { refusalBefore } from './licence/useLicence'
import { type Look, noteSavedLook, syncLooks, useLooks } from './looks'
import { decideMission as decide, type Done, type MissionDeps, startMission as start } from './missions/actions'
import { type Mission, missionsApi } from './missions/api'
import { bindChiefChat } from './newConversation'
import { plansApi } from './plans/api'
import { type Reach, resolveReach } from './reach'
import { createSender } from './send'
import { type ConversationRow } from './sessions'
import { keysApi } from './settings/keys'
import { staffApi } from './staff/api'
import { type IdentityDeps, tellAgent, tellEveryAgent as tellEach, type Told } from './staff/identity'
import { startSession } from './startSession'
import { type AgentCommand, agentCommands, changedFiles } from './work'

export type { Reach } from './reach'
// Every new Session starts there; kept apart so the chip under a new Session's box can start one without this file (brief 040).
export { startSession } from './startSession'

// JoyBot's lines in the conversation (who spoke when, what a reply wrote and ran) read the
// messages from here: the conversation screen is Hermes's and does not hand them over itself.
if (host.state?.messages) {
  setMessagesSource(host.state.messages as MessagesSource)
}

const REFRESH_MS = 5_000
/** Long enough for a busy engine, short enough that a stuck one is noticed. */
const LIVE_TIMEOUT_MS = 10_000

/** Set once the engine has answered, so a later reconnect reads as lost, not as starting. */
const $reachedBefore = atom(false)

/** True once the Agents have been connected to the Brain for the engine now running. */
let connectedToBrain = false

/** Gives every Agent the Brain add-on and its setting. An Agent hired a moment ago has
 *  neither. What the engine says about each Agent is kept, so the Brain screen can name one
 *  it failed for. A Brain that cannot be reached is not a reason to stop: its screen says so. */
function connectAgentsToBrain(): void {
  void brainApi
    .attachAgents()
    .then(noteAttach)
    .catch(() => {})
}

/** Rows the engine serves on this PC. Agents served from another computer are a later feature. */
type RosterRows = NonNullable<NonNullable<ReturnType<typeof useRoster>['data']>['profiles']>

function localRows(rows: RosterRows | undefined): RosterRows {
  return (rows ?? []).filter(row => !row.remoteSource && !row.ghost && !row.unserved)
}

/** Every Agent on this PC, refreshed every few seconds, with how far that list can be trusted. */
export function useAgents(): { agents: JoyAgent[]; reach: Reach } {
  const socket = useValue(host.state.gateway)
  const connectionId = useValue(host.state.connectionId)
  const reachedBefore = useValue($reachedBefore)
  const roster = useRoster()
  // Ages "working" and "2h" even while the engine's answers stay the same.
  const now = useNow()

  const live = useQuery({
    queryKey: ['joybot', 'live-sessions', connectionId],
    queryFn: async () =>
      (await host.request<{ sessions?: EngineLiveSession[] }>('session.active_list', {}, LIVE_TIMEOUT_MS)).sessions ?? [],
    enabled: socket === 'open',
    refetchInterval: REFRESH_MS
  })

  const reach = resolveReach({
    socket,
    reachedBefore,
    rosterError: roster.isError,
    rosterPending: roster.isPending,
    liveError: live.isError
  })

  useEffect(() => {
    if (reach === 'ready') {
      $reachedBefore.set(true)
    }

    // Once per time the engine comes up, however many screens are listening.
    if (reach !== 'ready') {
      connectedToBrain = false
    } else if (!connectedToBrain) {
      connectedToBrain = true
      connectAgentsToBrain()
    }
  }, [reach])

  const profiles = roster.data?.profiles
  const sessions = live.data
  const looks = useLooks()

  // The looks go where Hermes's own screens can read them too. One saved a moment ago stays
  // on screen until the engine's list, read every few seconds, agrees with it.
  useEffect(() => {
    syncLooks(Object.fromEntries(localRows(profiles).map(row => [row.name, lookFrom(row.ui_meta)])), Date.now())
  }, [profiles])

  const agents = useMemo(() => {
    const { rows, waiting } = toProfileRows(localRows(profiles) as EngineProfile[], sessions ?? [])

    // Before any Agent is drawn: each gets a character of its own.
    setFaces(assignFaces(rows.map(row => ({ id: row.name, saved: looks[row.name]?.mascot ?? ownRecord(row.ui_meta).mascot }))))

    return rows.map(shown => {
      const row = { ...shown, ui_meta: { ...shown.ui_meta, joybot: { ...ownRecord(shown.ui_meta), ...looks[shown.name] } } }
      const agent = toAgent(row, { now, waiting })

      return agent.id === CHIEF_OF_STAFF_ID ? asChiefOfStaff(agent, t.shell.roster.chiefOfStaff) : agent
    })
  }, [profiles, sessions, now, looks])

  // Hermes's conversation screen is told whose each standing conversation is, to head a reply with its Agent.
  useEffect(() => {
    setSpeakers(
      Object.fromEntries(
        agents.flatMap(agent => (agent.chatSessionId ? [[agent.chatSessionId, { id: agent.id, name: agent.name }]] : []))
      )
    )
  }, [agents])

  return { agents, reach }
}

const identityDeps: IdentityDeps = {
  soul: agentId => staffApi.soul(agentId),
  // Hermes's own command for it. A standing conversation keeps its first instructions otherwise.
  refresh: async agentId => {
    const answer = await host.request<{ blocked?: boolean; code?: number }>('cli.exec', {
      argv: ['-p', agentId, 'sessions', 'refresh-prompts', '--json']
    })

    return answer?.blocked === false && answer.code === 0
  },
  write: async (agentId, text) => {
    const answer = await host.request<{ ok?: boolean; applied?: { soul?: boolean } }>('profiles.configure', {
      name: agentId,
      soul: text
    })

    return answer?.ok === true && answer.applied?.soul === true
  }
}

/** Tells an Agent its name, its role and whose Company it works in. A text the Owner wrote
 *  for the Agent is left as it is. Never rejects. */
export function tellAgentWhoItIs(agentId: string): Promise<Told> {
  return tellAgent(agentId, identityDeps)
}

/** The same for several Agents, after the Company's or the Owner's name changed. */
export function tellEveryAgent(agentIds: string[]): Promise<Record<string, Told>> {
  return tellEach(agentIds, identityDeps)
}

/** Gives an Agent the name, character and role the Owner chose. They are kept in the Agent's
 *  own record in the engine, so every screen and every restart shows the same. Rejects when
 *  the engine did not take them. The Agent is then told who it now is; if that fails the
 *  Owner is told, and saving again tries it again. */
export async function saveAgentLook(agentId: string, look: Required<Look> & { role?: string }): Promise<void> {
  const row = localRows(cachedUnionRoster()?.profiles).find(candidate => candidate.name === agentId)

  // The engine replaces JoyBot's part of the record as a whole, so what else is in it goes along.
  const answer = await host.request<{ ok?: boolean; applied?: { ui_meta?: boolean } }>('profiles.configure', {
    name: agentId,
    ui_meta: {
      joybot: {
        ...ownRecord(row?.ui_meta),
        name: look.name,
        mascot: look.mascot,
        ...(look.role === undefined ? {} : { role: look.role })
      }
    }
  })

  if (!answer?.ok || answer.applied?.ui_meta !== true) {
    throw new Error(`the look of ${agentId} was not saved`)
  }

  noteSavedLook(agentId, { name: look.name, mascot: look.mascot }, Date.now())
  void tellAgentWhoItIs(agentId).then(told => {
    if (told === 'failed') {
      host.notify({ kind: 'error', message: t.shell.look.notTold(look.name) })
    }
  })
}

/** Brief 275, slice 3, step 3: an Agent's own chat is created in the Agent's own folder, which the add-on lists
 *  (`brainApi.agentFolder`). Called once, from the plugin's `register`. */
export function bindAgentFolders(): void {
  bindAgentFolder(agentId => brainApi.agentFolder(agentId))
}

/** Brief 296, item 4: a new conversation starts in the Workspace the list shows, or on Home opens the Chief of
 *  Staff's chat (newConversation.ts). Called once, from the plugin's `register`. The words for a chat that will not open are the
 *  roster's own. */
export function bindNewConversation(): void {
  bindChiefChat({
    open: () =>
      openAgentChat(CHIEF_OF_STAFF_ID).catch(() => {
        host.notify({ kind: 'error', message: t.shell.roster.openFailed })
      }),
    send: text => sendToChiefOfStaff(text),
    startIn: (folder, agentId, words) => void startSession(agentId, folder, words)
  })
}

/** Opens one Agent's standing conversation and gives its id. Null when it would not open. `retired`: the Agent's chat
 *  "New Session" has just archived (afresh.ts). */
async function openConversation(agentId: string, retired?: string): Promise<{ openedId: string } | null> {
  // Hermes guards against starting a second conversation while the engine is
  // restarting by looking at the roster row, so hand it the row, not just the name.
  const row = localRows(cachedUnionRoster()?.profiles).find(candidate => candidate.name === agentId)
  // The roster read before the archive can still name the archived chat as the Agent's (its `canonical_session`). Hermes
  // then finds no "Bot Chat" by name and asks the engine about that pointer by `session.info`, which main refuses (not on
  // the socket's list since the Owner's ruling of 30 November 2026), so it opens nothing (the walk of 5 December 2026).
  // The archive is the engine's own answer about that chat, the one Hermes' question would have had: it is gone.
  const pointer = row?.canonical_session
  const stale = Boolean(retired) && (pointer?.id === retired || pointer?.resolved_id === retired)

  return openBotCanonicalChat(row && stale ? { ...row, canonical_session: null } : (row ?? agentId))
}

/** The computer's own "choose a folder" window. Null when the Owner closes it without choosing. */
export async function chooseFolder(title: string): Promise<null | string> {
  // Asked of the desktop app itself, as its own screens do.
  const chosen = await window.hermesDesktop.selectPaths({ title, directories: true, multiple: false })

  return chosen[0] || null
}

/** Finds or creates the Agent's one standing conversation and shows it. Rejects when it does not open. `retired`: the
 *  Agent's chat that "New Session" has just archived, so never the one to open. */
export async function openAgentChat(agentId: string, retired?: string): Promise<void> {
  if (!(await openConversation(agentId, retired))) {
    throw new Error(`the conversation with ${agentId} did not open`)
  }
}

/** True when that conversation is the one on screen. */
export function onScreen(conversationId: string): boolean {
  return host.state.focusedStoredSessionId.get() === conversationId
}

/** True once that conversation is on screen and the engine is running it. Hermes shows a
 *  conversation it has just created a few seconds before that. */
export function connected(conversationId: string): boolean {
  return onScreen(conversationId) && Boolean(host.state.focusedSessionId.get())
}

/** Watches that conversation for a message going out: Hermes marks it as working the
 *  moment one does. Listening, not looking now and then, so a short turn is not missed. */
export function watchForSend(conversationId: string): { taken: () => boolean; stop: () => void } {
  let taken = false

  const check = () => {
    if (onScreen(conversationId) && (host.state.busy.get() || host.state.awaitingResponse.get())) {
      taken = true
    }
  }

  const stops = [host.state.busy.listen(check), host.state.awaitingResponse.listen(check)]

  // Already working on something else: Hermes queues the new message behind it.
  check()

  return { taken: () => taken, stop: () => stops.forEach(stop => stop()) }
}

/** A `send(text)` into one Agent's standing conversation, as if the Owner had typed it there.
 *  If it cannot be sent, the words are left in that conversation's message box. */
function senderTo(agentId: string, notifyFailure: () => void): (text: string) => Promise<void> {
  return createSender({
    open: () => openConversation(agentId),
    ready: connected,
    submit: (conversationId, text) => host.composer.submit(conversationId, text),
    watch: watchForSend,
    saveDraft: (conversationId, text) => host.composer.setDraft(conversationId, text),
    notifyFailure,
    now: () => Date.now(),
    sleep: ms => new Promise(resolve => setTimeout(resolve, ms))
  })
}

/** Sends `text` to the Chief of Staff's conversation as if the Owner had typed it there.
 *  If it cannot be sent, the words are left in that conversation's message box and the Owner is told. */
export const sendToChiefOfStaff = senderTo(CHIEF_OF_STAFF_ID, () =>
  host.notify({ kind: 'error', message: t.home.composer.failed })
)

/** Asks one Agent, in its own conversation, to send a test email to its own inbox. The Agent
 *  finds the address itself, and the send waits for the Owner's Approval like any other.
 *  Rejects when the request did not go out; the Owner has been told by then. */
export function sendTestEmail(agentId: string): Promise<void> {
  return senderTo(agentId, () => host.notify({ kind: 'error', message: t.settings.email.testFailed }))(
    t.settings.email.testRequest
  )
}

/** What a Mission's actions need. `from` is the page that asks: while it is still the one in the
 *  window it says what went wrong itself, so the Owner is told once, not twice. */
function missionDeps(from: string): MissionDeps {
  return {
    start: asked => missionsApi.start(asked),
    accept: id => missionsApi.accept(id),
    sendBack: id => missionsApi.sendBack(id),
    // Nothing is said here when it does not go out: the action says it, with the Mission's number.
    send: (agentId, text) => senderTo(agentId, () => {})(text),
    canAnswer: agentCanAnswer,
    tell: message => {
      if (!stillOn(from)) {
        host.notify({ kind: 'error', message })
      }
    }
  }
}

/** Starts a Mission and sends its brief into the Boss's own conversation, which then opens.
 *  That send is the first thing that costs anything. Never rejects. */
export function startMission(asked: {
  sentence: string
  workspaceId: number
  lead: string
  leadName: string
  model?: string
}): Promise<Done> {
  return start(asked, missionDeps(MISSION_CONTROL))
}

/** The Owner's call on a Mission, then the word of it to the Boss, in the Boss's own
 *  conversation: after Accept, that is where the email waits for Approval. Never rejects. */
export function decideMission(mission: Mission, call: 'accept' | 'send-back', leadName: string): Promise<Done> {
  return decide(mission, call, leadName, missionDeps(MISSION_PAGE))
}

/** One page shows any Mission: Hermes's routes are one fixed word each, so the Mission's number
 *  follows as `?id=`. */
export const MISSION_PAGE = '/mission'
/** Where a Mission is started from. */
const MISSION_CONTROL = '/home'

export function missionPath(id: number): string {
  return `${MISSION_PAGE}?id=${id}`
}

/** The number of the Mission the page in the window is about. Null when it names none. */
export function useMissionId(): null | number {
  const typed = new URLSearchParams(useLocation().search).get('id') ?? ''

  return /^[1-9]\d*$/.test(typed) ? Number(typed) : null
}

/** How long an answer may take to reach the engine: Hermes's own wait for the same call. */
const ANSWER_TIMEOUT_MS = 300_000

interface PendingPrompt {
  request_id: string
  description?: string
}

/** The last line of the engine's card names the request it is for (`REQUEST_LINE` in
 *  joybot-engine/addon/joybot/outside.py). Hermes lists a waiting card by its text alone. */
const REQUEST_LINE = 'Request '

/** The question in that conversation that belongs to `request`, found by the request's own
 *  number on the card's last line. Never by its wording, and never "the only one waiting":
 *  another send's card would then be answered with a yes meant for this one. The engine writes
 *  that line after everything an Agent wrote, so only the last line counts. Hermes's own
 *  questions (a dangerous command) wait in the same place and are never answered from here. */
function promptFor(request: { id: string }, pending: PendingPrompt[]): PendingPrompt | undefined {
  return pending.find(prompt => {
    const card = prompt.description ?? ''

    return (
      isJoybotCard(card) &&
      card.trimEnd().split('\n').at(-1) === REQUEST_LINE + request.id
    )
  })
}

/** Gives the Owner's yes ('once') or no ('deny') to a request an Agent is waiting on, from any
 *  screen. Resolves false when the engine took no answer: the request was answered or lost
 *  meanwhile, or this window never saw it arrive. The conversation is then the place to answer. */
export async function answerApproval(
  request: { agentId: string; id: string; sessionId: string },
  choice: 'deny' | 'once'
): Promise<boolean> {
  // Hermes reads a missing profile as the first Agent.
  const profile = request.agentId === CHIEF_OF_STAFF_ID ? undefined : request.agentId
  const where = { session_id: request.sessionId, profile }

  try {
    const pending = await host.request<{ approvals?: PendingPrompt[] }>('approval.pending', where)
    const prompt = promptFor(request, pending.approvals ?? [])

    if (!prompt) {
      return false
    }

    const answer = await host.request<{ status?: string }>(
      'approval.respond',
      { session_id: request.sessionId, request_id: prompt.request_id, choice, profile },
      ANSWER_TIMEOUT_MS
    )

    return answer?.status === 'resolved'
  } catch {
    return false
  }
}

/** The stored id of the conversation on screen, or null. */
export function useOpenConversationId(): null | string {
  return useValue(host.state.focusedStoredSessionId)
}

/** The engine's own record of one stored conversation, by its id, in `profile`: its folder and its Agent. Hidden ones
 *  too: an Agent's own chat is never in `useConversationRows` (brief 275, part B, by hand). */
export async function storedConversation(storedId: string, profile: null | string): Promise<ConversationRow> {
  const record = await host.sessionRecord(storedId, profile)

  return { id: storedId, cwd: typeof record.cwd === 'string' ? record.cwd : null, profile: typeof record.profile === 'string' ? record.profile : null }
}

/** That record, while `wanted`: null until it is read, and when it cannot be. Read again now and then, as the list is.
 *  One per stored id: the profile it is asked in changes when the roster stops naming the chat as an Agent's (after
 *  "New Session" archived it), and a new key would leave it unknown, and the read-only box gone, while it is read again
 *  (the walk of 5 December 2026). With no profile, the app reads it where it knows the chat is (`host.sessionRecord`). */
export function useStoredConversation(storedId: null | string, profile: null | string, wanted: boolean): ConversationRow | null {
  const query = useQuery({
    queryKey: ['joybot', 'stored-conversation', storedId],
    queryFn: () => storedConversation(storedId as string, profile),
    enabled: wanted && storedId !== null,
    staleTime: 30_000
  })

  return wanted ? (query.data ?? null) : null
}

/** Every conversation the engine's app holds, each with its folder and its Agent. A Workspace's
 *  Sessions are worked out from these (see sessions.ts). */
export function useConversationRows(): ConversationRow[] {
  return useValue(host.state.sessions) as ConversationRow[]
}

/** What the engine's app itself knows each conversation to be doing, by conversation, in the
 *  engine's words for running work: 'working', 'waiting' for one that waits for the Owner, and
 *  'unread' for one that finished while the Owner looked elsewhere.
 *  The app hears of every turn as it starts and ends, so this is known at once. */
const $activity = atom<Record<string, string>>({})

const inEnginesWords = (states: Record<string, string>): Record<string, string> =>
  Object.fromEntries(
    Object.entries(states).flatMap(([id, state]): [string, string][] =>
      state === 'working' || state === 'stalled' || state === 'background'
        ? [[id, 'working']]
        : state === 'needs-input'
          ? [[id, 'waiting']]
          : state === 'unread'
            ? [[id, 'unread']]
            : []
    )
  )

void host
  .sessionActivity?.()
  .then(source => {
    $activity.set(inEnginesWords(source.get()))
    source.listen(states => $activity.set(inEnginesWords(states)))
  })
  .catch(() => {
    // The engine's own answer below is then all there is.
  })

/** What each conversation is doing, by conversation: the engine's word on running work (the same
 *  question `useAgents` asks, so both share one answer), with what the engine's app knows laid
 *  over it. */
export function useLiveStatuses(): Record<string, string> {
  const socket = useValue(host.state.gateway)
  const connectionId = useValue(host.state.connectionId)

  const live = useQuery({
    queryKey: ['joybot', 'live-sessions', connectionId],
    queryFn: async () =>
      (await host.request<{ sessions?: EngineLiveSession[] }>('session.active_list', {}, LIVE_TIMEOUT_MS)).sessions ?? [],
    enabled: socket === 'open',
    refetchInterval: REFRESH_MS
  })

  const activity = useValue($activity)

  return useMemo(
    () => ({ ...Object.fromEntries((live.data ?? []).map(session => [session.session_key, session.status])), ...activity }),
    [live.data, activity]
  )
}

/** Whether a sound plays when an Agent finishes. */
export function useFinishSound(): boolean {
  return useValue(host.finishSound.on)
}

export function setFinishSound(on: boolean): void {
  host.finishSound.set(on)
}

/** The tools beside a conversation: whether they are showing, and how many pages there are to preview. */
export function useToolPanel(): { open: boolean; previews: number } {
  return { open: useValue(host.toolPanel.open), previews: useValue(host.toolPanel.previews) }
}

/** Show or fold the side the engine's app keeps for its own tools. JoyBot keeps it folded: its own panel shows them. */
export function showToolPanel(open: boolean): void {
  host.toolPanel.setOpen(open)
}

const NO_FILES: WorkspaceFile[] = []

/** The files of a Workspace's folder, asked for only while they are wanted. Empty until known. */
export function useWorkspaceFiles(workspaceId: number | undefined, wanted: boolean): WorkspaceFile[] {
  const listed = useQuery({
    queryKey: ['joybot', 'files', workspaceId],
    queryFn: () => brainApi.files(workspaceId as number),
    enabled: wanted && workspaceId !== undefined
  })

  return listed.data?.files ?? NO_FILES
}

/** What the conversation on screen has open to look at: pages, and files opened as a page. */
export function useToolTabs(): { id: string; label: string; url: string; web: boolean }[] {
  return useValue(host.toolPanel.tabs)
}

/** What the Agent did in the conversation on screen: its commands, and the files it changed. */
export function useAgentWork(): { changed: string[]; commands: AgentCommand[] } {
  const messages = useValue(host.state.messages)

  return useMemo(() => ({ changed: changedFiles(messages), commands: agentCommands(messages) }), [messages])
}

/** Say whether the Owner's own terminal is wanted: the engine's app then draws it in the panel. */
export function wantTerminal(wanted: boolean): void {
  void host.toolPanel.setTerminal(wanted).catch(() => {
    // The panel then shows the Agent's commands alone.
  })
}

/** Open a file of the computer as a page to preview. Resolves false when it cannot be shown. */
export function openAsPage(path: string, folder?: string): Promise<boolean> {
  return host.toolPanel.openFile(path, folder).catch(() => false)
}

/** Put words in the message box of the conversation on screen, after what is there. */
export function putInMessageBox(words: string): Promise<boolean> {
  return host.composer.insertText(null, words, { mode: 'inline' })
}

/**
 * Take a picture of the page the preview in `panel` shows and put it in the message box, as if
 * the Owner had pasted it there: he then sends it with his own words. Resolves false when there
 * is no page to take, or the picture could not be taken or given to the box.
 */
export async function sendPicture(panel: HTMLElement): Promise<boolean> {
  const view = panel.querySelector('webview') as (HTMLElement & { getWebContentsId?: () => number }) | null
  const viewId = view?.getWebContentsId?.()
  const capture = window.hermesDesktop.capturePreview
  const box = document.querySelector<HTMLElement>("[data-slot='composer-rich-input']")

  if (typeof viewId !== 'number' || !capture || !box) {
    return false
  }

  try {
    const picture = await (await fetch(await capture({ webContentsId: viewId }))).blob()
    const carried = new DataTransfer()

    carried.items.add(new File([picture], 'preview.png', { type: 'image/png' }))
    box.focus()
    box.dispatchEvent(new ClipboardEvent('paste', { bubbles: true, cancelable: true, clipboardData: carried }))

    return true
  } catch {
    return false
  }
}

/** Give a Session another name. Resolves with the name the engine kept. */
export function renameSessionTo(conversationId: string, agentId: string, title: string): Promise<string> {
  return host.renameSession(conversationId, title, agentId)
}

/** Archive a stored conversation in the Agent's profile, and reject when the engine refuses: for an Agent's own chat,
 *  the engine's own retire of its name (brief 275, part B, "New Session"). */
export function archiveConversationIn(conversationId: string, agentId: string): Promise<void> {
  return host.archiveSessionIn(conversationId, agentId)
}

/** Close a Session: the engine keeps it, and it leaves the list. */
export function closeSession(conversationId: string): Promise<void> {
  return host.archiveSession(conversationId)
}

/** Every conversation the engine keeps closed, each with its folder and its Agent. */
export async function closedConversations(): Promise<ConversationRow[]> {
  return (await host.archivedSessions()) as ConversationRow[]
}

/** Open a closed Session again: it goes back on the list, and is shown. Rejects when it does not. */
export async function reopenSession(conversationId: string, agentId: string): Promise<void> {
  await host.unarchiveSession(conversationId, agentId === CHIEF_OF_STAFF_ID ? null : agentId)
  await openSession(conversationId, agentId)
}

/** Show a Session that already exists. Rejects when it does not open. */
export async function openSession(conversationId: string, agentId: string): Promise<void> {
  await host.openSession(conversationId, { profile: agentId, keepAllProfilesScope: true })
}

/**
 * What the Owner types while an Agent works waits its turn. New conversations are made that way
 * (the add-on's settings). A conversation made earlier keeps the setting it was made with, which
 * cuts the Agent short, so each conversation that comes on screen is asked once and put right.
 * It is the engine's own per-conversation setting, the one its message box reads.
 */
export async function waitYourTurn(runningConversationId: string): Promise<boolean> {
  const asked = await host.request<{ value?: unknown }>('config.get', { key: 'busy', session_id: runningConversationId })

  if (asked?.value !== 'interrupt') {
    return false
  }

  await host.request('config.set', { key: 'busy', value: 'queue', session_id: runningConversationId })

  return true
}

/** The engine's own id for the conversation on screen while it is running: null before its first message. */
export function useRunningConversationId(): null | string {
  return useValue(host.state.focusedSessionId)
}

/** Whether a model is connected that this Agent can use: the engine's own check before a first message. */
export async function agentCanAnswer(agentId: string): Promise<boolean> {
  return (await host.request<{ ok?: boolean }>('setup.runtime_check', { profile: agentId }))?.ok === true
}

/** Why a model key was not kept: the provider does not know it ('refused'), or the provider could
 *  not be asked ('unchecked'). It never carries the key. */
export class KeyNotTaken extends Error {
  constructor(readonly why: 'refused' | 'unchecked') {
    super(`the model key was ${why}`)
    this.name = 'KeyNotTaken'
  }
}

/** The first run's "connect a model": the Owner's key is checked with its provider, goes to the engine's own key store, the
 *  Company starts on the low-cost starter model, and the answer is whether the Chief of Staff can
 *  now answer. Rejects when the key or the model was not taken. */
export async function connectStarterModel(key: string): Promise<boolean> {
  // A key the provider does not know is not kept: a typing mistake would otherwise only show as an
  // error in the Owner's first conversation.
  const checked = await keysApi.checkStarterKey(key)

  if (checked !== 'ok') {
    throw new KeyNotTaken(checked)
  }

  await keysApi.connectStarterModel(key)
  // Brief 275, slice 2, the Owner's ruling of 30 November 2026: the engine is not asked to read its keys again
  // (`reload.env`, refused by main's relay). A key saved here reaches the first Agent's next turn without it.

  return agentCanAnswer(CHIEF_OF_STAFF_ID)
}

const $hiring = atom(false)

/** Opens the dialog for adding an Agent. `HireAgentHost` must be mounted somewhere. */
export function openHireAgent(): void {
  $hiring.set(true)
}

export function closeHireAgent(): void {
  $hiring.set(false)
}

/** True while the Owner is hiring an Agent. The sidebar shows JoyBot's hire dialog then. */
export function useHiring(): boolean {
  return useValue($hiring)
}

const hireDeps: HireDeps = {
  // Free's limit on Agents (stage 7): a check before the Agent is made, not a wall.
  mayHire: () => refusalBefore('agents'),
  soulFor: (name, role) => staffApi.soulFor(name, role),
  // A new Agent, not a copy of the first one: the engine gives it the first Agent's model and
  // keys, and none of its notes. `no_alias`: no command named after the Agent is left on the PC.
  create: async (id, soul, role) => {
    const answer = await host.request<{ ok?: boolean }>('profiles.create', { name: id, description: role, soul, no_alias: true })

    if (answer?.ok !== true) {
      throw new Error(`${id} was not created`)
    }
  },
  record: async (id, own) => {
    const answer = await host.request<{ ok?: boolean; applied?: { ui_meta?: boolean } }>('profiles.configure', {
      name: id,
      ui_meta: { joybot: own }
    })

    if (!answer?.ok || answer.applied?.ui_meta !== true) {
      throw new Error(`the record of ${id} was not written`)
    }
  },
  dropInheritedKey: async id => {
    if (await keysApi.agentMail(id)) {
      await keysApi.removeAgentMail(id)
    }
  },
  attach: async () => {
    const report = await brainApi.attachAgents()

    noteAttach(report)

    return report.failed.map(failed => failed.agent)
  },
  joinWorkspace: async (workspaceId, id) => {
    const summary = await brainApi.summary(new Date().toISOString())
    const workspace = summary.reachable ? summary.workspaces.find(candidate => candidate.id === workspaceId) : undefined

    if (!workspace) {
      throw new Error(`Workspace ${workspaceId} could not be read`)
    }

    if (!workspace.memberIds.includes(id)) {
      await brainApi.saveWorkspace(workspaceId, { memberIds: [...workspace.memberIds, id] })
    }
  },
  startThinking: async id => {
    const plans = await plansApi.plans(startOfToday(new Date()))

    // The engine gives a new Agent the first Agent's model, which may not be how new Agents start.
    if (plans.agents[id] && plans.agents[id].on !== plans.newAgents) {
      await plansApi.setThinks(id, plans.newAgents)
    }
  },
  canAnswer: agentCanAnswer,
  // Nothing is said when the hello does not go out: the words are left in the Agent's message box.
  hello: id =>
    senderTo(id, () => {})(t.hiring.hello).then(
      () => true,
      () => false
    )
}

/** Hires an Agent, or finishes a hire that broke off (`from: 'record'`). Never rejects. */
export function hireAgent(
  request: HireRequest,
  options: { from?: 'record' | 'text'; onStep?: (step: Step) => void } = {}
): Promise<Hired> {
  return hire(request, hireDeps, options)
}

/** Hermes's own roster, running where nobody can see, focus or click it. JoyBot's sidebar
 *  replaces what it shows, but it also keeps Hermes's record of the roster up to date, which
 *  the conversation screen reads for an Agent's name and face. */
export function RosterKeeper() {
  return (
    <div aria-hidden hidden inert>
      <BotsPane />
    </div>
  )
}

/** Shows a folder in the computer's own file window. False when it is not there any more. */
export async function showFolder(folder: string): Promise<boolean> {
  try {
    return (await window.hermesDesktop?.revealPath?.(folder)) === true
  } catch {
    return false
  }
}

/** The page the window is on, such as `/home`. */
export function useCurrentPath(): string {
  return useLocation().pathname
}

export function goTo(path: string): void {
  host.navigate(path)
}

/** True while `path` is the page in the window. Asked after something slow, when the Owner may have moved on. */
export function stillOn(path: string): boolean {
  return window.location.hash.replace(/^#/, '').split(/[?#]/)[0] === path
}
