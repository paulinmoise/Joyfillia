import { host, useValue } from '@hermes/plugin-sdk'
import { useState } from 'react'

import { useWorkspaces } from '../brain/useBrain'
import { useSpeaker } from '../conversations'
import { goTo, missionPath, useAgents, useConversationRows } from '../hermes'
import { t } from '../i18n'
import { SplitDialog } from '../screens/SplitDialog'
import { workspaceOfFolder } from '../sessions'
import { Button } from '../ui/components/Button'

import { lastProposal } from './proposal'

const text = t.team.fromHome
/** The Chief of Staff, as the engine names its first Agent. */
const CHIEF_OF_STAFF = 'default'

/** The replies whose card was answered, so a card set aside does not come back. */
const handled = new Set<string>()

/** For tests: every reply as if no card had been answered. */
export function forgetHandledCards(): void {
  handled.clear()
}

/**
 * Above the message box of the Chief of Staff's own conversation, where the box on Home sends (brief 040).
 * When its last reply proposes a team in a Workspace that exists (`IN:` after the split, the layout every
 * Agent knows), a card asks: "This is a job for a team. Start a Mission in <the Workspace>?". The card is
 * made from an Agent's words: nothing starts until the Owner presses it, and the press only opens the
 * built dialog "Split this into workers", filled in, for him to read and change. Its own "Start" is the
 * only thing that starts a team, with the Chief of Staff as Boss.
 */
export function MissionCard() {
  const conversationId = useValue(host.state.focusedStoredSessionId)
  const messages = useValue(host.state.messages) as readonly unknown[]
  const speaker = useSpeaker(conversationId)
  const rows = useConversationRows()
  const workspaces = useWorkspaces()
  const { agents } = useAgents()
  const [answered, setAnswered] = useState<null | string>(null)
  const [open, setOpen] = useState(false)

  const found = conversationId ? lastProposal(messages ?? []) : null
  const row = rows.find(one => one.id === conversationId)
  const named = found?.proposal.workspace?.trim().toLowerCase()
  const workspace = named ? workspaces.find(one => one.name.trim().toLowerCase() === named) : undefined

  // A Session inside a Workspace has its own split (BossStrip); this card is for the conversation Home sends to.
  if (
    !conversationId ||
    !found ||
    !workspace ||
    speaker?.id !== CHIEF_OF_STAFF ||
    workspaceOfFolder(row?.cwd, workspaces) ||
    found.id === answered ||
    handled.has(found.id)
  ) {
    return null
  }

  const done = () => {
    handled.add(found.id)
    setAnswered(found.id)
    setOpen(false)
  }

  const name = (id: string) => agents.find(agent => agent.id === id)?.name || id
  const boss = { id: CHIEF_OF_STAFF, name: speaker.name || name(CHIEF_OF_STAFF) }

  if (open) {
    return (
      <SplitDialog
        boss={boss}
        onClose={done}
        onStarted={missionId => {
          done()
          goTo(missionPath(missionId))
        }}
        proposal={found.proposal}
        sessionId={conversationId}
        staff={agents}
        workspace={workspace}
      />
    )
  }

  return (
    <section
      aria-label={text.title(workspace.name)}
      className="mx-auto mb-2 flex w-full max-w-[720px] flex-col gap-2 rounded-group bg-white/80 px-5 py-4"
    >
      <p className="text-body-lg font-bold">{text.title(workspace.name)}</p>
      <ul className="flex flex-col gap-0.5 text-body text-ink-soft">
        {found.proposal.workers.map(worker => (
          <li key={worker.agent}>{text.worker(name(worker.agent), worker.job)}</li>
        ))}
      </ul>
      <p className="text-small text-ink-quiet">{text.lead}</p>
      <div className="flex gap-2">
        <Button onClick={() => setOpen(true)} size="md">
          {text.setUp}
        </Button>
        <Button onClick={done} size="md" variant="outline">
          {text.notNow}
        </Button>
      </div>
    </section>
  )
}
