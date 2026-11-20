import { host, useValue } from '@hermes/plugin-sdk'
import { useState } from 'react'

import { useWorkspaces } from '../brain/useBrain'
import { useSpeaker } from '../conversations'
import { useAgents, useConversationRows } from '../hermes'
import { isFinished } from '../missions/model'
import { useMissions } from '../missions/useMissions'
import { SplitDialog } from '../screens/SplitDialog'
import { workspaceOfFolder } from '../sessions'

import { lastProposal } from './proposal'

/** The replies whose split was already shown, so a closed dialog does not open again by itself. */
const handled = new Set<string>()

/** For tests: every reply as if none had been shown. */
export function forgetHandledReplies(): void {
  handled.clear()
}

/**
 * Above the message box of a Session (brief 016). When the Session's Agent ends a reply with the split
 * the Owner asked for, the dialog "Split this into workers" opens by itself, filled in, once for that
 * reply. A proposal only fills the dialog: nothing starts until the Owner presses Start in it.
 */
export function BossStrip() {
  const conversationId = useValue(host.state.focusedStoredSessionId)
  const messages = useValue(host.state.messages) as readonly unknown[]
  const speaker = useSpeaker(conversationId)
  const rows = useConversationRows()
  const workspaces = useWorkspaces()
  const { agents } = useAgents()
  const { lines, refresh } = useMissions()
  // The reply closed in this Session view. (The set above is for the next time the Session is opened:
  // the compiled render does not see it change.)
  const [closedId, setClosedId] = useState<null | string>(null)

  const found = conversationId ? lastProposal(messages ?? []) : null
  const row = rows.find(one => one.id === conversationId)
  const workspace = workspaceOfFolder(row?.cwd, workspaces)
  const leadsATeam = lines.some(line => line.team?.bossSession === conversationId && !isFinished(line.mission.state))

  if (!conversationId || !found || found.id === closedId || handled.has(found.id) || !speaker || !workspace || leadsATeam) {
    return null
  }

  const close = () => {
    handled.add(found.id)
    setClosedId(found.id)
  }

  return (
    <SplitDialog
      boss={{ id: speaker.id, name: speaker.name || agents.find(agent => agent.id === speaker.id)?.name || speaker.id }}
      onClose={close}
      onStarted={() => {
        close()
        refresh()
      }}
      proposal={found.proposal}
      sessionId={conversationId}
      staff={agents}
      workspace={workspace}
    />
  )
}
