// The one GwizaBot file that reaches past the plugin SDK into Hermes's own
// parts: its roster query, its "open this profile's conversation" routine and
// its new-profile dialog. Everything else in this plugin goes through here, so
// a Hermes update that moves those parts is fixed in one place.
import { atom, host, useQuery, useValue } from '@hermes/plugin-sdk'
import { useMemo } from 'react'
import { useLocation } from 'react-router'

import { openBotCanonicalChat } from '../hermes-bots/canonical-chat'
import { CreateAgentDialog } from '../hermes-bots/create-dialog'
import { useRoster } from '../hermes-bots/data'

import { asChiefOfStaff, type GwizaAgent, toAgent } from './agents'
import { type EngineLiveSession, type EngineProfile, toProfileRows } from './engine'
import { t } from './i18n'

/** The engine's first profile, which GwizaBot presents as the Chief of Staff. */
const CHIEF_OF_STAFF_ID = 'default'
const REFRESH_MS = 5_000

/** Whether the screens can talk to the engine that runs the Agents. */
export type Reach = 'connecting' | 'ready' | 'lost'

export function useReach(): Reach {
  const socket = useValue(host.state.gateway)

  return socket === 'open' ? 'ready' : socket === 'idle' || socket === 'connecting' ? 'connecting' : 'lost'
}

/** Every Agent on this PC, refreshed every few seconds, with how reachable the engine is. */
export function useAgents(): { agents: GwizaAgent[]; reach: Reach } {
  const socket = useReach()
  const connectionId = useValue(host.state.connectionId)
  const roster = useRoster()

  const live = useQuery({
    queryKey: ['gwizabot', 'live-sessions', connectionId],
    queryFn: async () => (await host.request<{ sessions?: EngineLiveSession[] }>('session.active_list')).sessions ?? [],
    enabled: socket === 'ready',
    refetchInterval: REFRESH_MS
  })

  const profiles = roster.data?.profiles
  const sessions = live.data

  const agents = useMemo(() => {
    // Agents served from another computer are a later feature; the lean build lists this PC's only.
    const local = (profiles ?? []).filter(row => !row.remoteSource && !row.ghost && !row.unserved) as EngineProfile[]
    const { rows, waiting } = toProfileRows(local, sessions ?? [])
    const now = Date.now()

    return rows.map(row => {
      const agent = toAgent(row, { now, waiting })

      return agent.id === CHIEF_OF_STAFF_ID ? asChiefOfStaff(agent, t.shell.roster.chiefOfStaff) : agent
    })
  }, [profiles, sessions])

  const reach: Reach = socket !== 'ready' ? socket : roster.isError ? 'lost' : roster.isPending ? 'connecting' : 'ready'

  return { agents, reach }
}

/** Finds or creates the Agent's one standing conversation and shows it. */
export async function openAgentChat(agentId: string): Promise<void> {
  await openBotCanonicalChat(agentId)
}

const FOCUS_WAIT_MS = 8_000
const FOCUS_POLL_MS = 100

/** Opens the Chief of Staff's conversation and sends `text` there as if the Owner had typed it. */
export async function sendToChiefOfStaff(text: string): Promise<void> {
  const opened = await openBotCanonicalChat(CHIEF_OF_STAFF_ID)

  if (!opened) {
    throw new Error("the Chief of Staff's conversation did not open")
  }

  // The message goes through the conversation's own message box, which exists
  // only once that conversation is the one on screen.
  const deadline = Date.now() + FOCUS_WAIT_MS

  while (host.state.focusedStoredSessionId.get() !== opened.openedId) {
    if (Date.now() > deadline) {
      throw new Error("the Chief of Staff's conversation did not come to the front")
    }

    await new Promise(resolve => setTimeout(resolve, FOCUS_POLL_MS))
  }

  if (!host.composer.submit(null, text)) {
    throw new Error('the message box refused the message')
  }
}

const $hiring = atom(false)

/** Opens the dialog for adding an Agent. `HireAgentHost` must be mounted somewhere. */
export function openHireAgent(): void {
  $hiring.set(true)
}

/** Hermes's own new-profile dialog, shown when `openHireAgent` is called. Its
 *  wording is still Hermes's; GwizaBot's own hiring flow replaces it later. */
export function HireAgentHost() {
  const open = useValue($hiring)
  const roster = useRoster()

  return <CreateAgentDialog onClose={() => $hiring.set(false)} open={open} roster={roster.data?.profiles ?? []} />
}

/** The page the window is on, such as `/mission-control`. */
export function useCurrentPath(): string {
  return useLocation().pathname
}

export function goTo(path: string): void {
  host.navigate(path)
}
