// The end of "Save, merge and close all" (brief 364), watched in one place for the whole app (`shell/Sidebar.tsx`):
// the foot that started it is gone once the team is finished. When everything is in, it closes the Boss's Session,
// which only the window can do, and says what was done and what was not. A Session is closed with no other press only
// for a run pressed in this window; it is called closed only once it is seen among the closed ones.
import { useEffect, useState } from 'react'

import type { JoyAgent } from '../agents'
import { useWorkspaces } from '../brain/useBrain'
import { closedConversations, closeSession } from '../hermes'
import { t } from '../i18n'
import { closeAndLand } from '../landing'
import { missionsApi } from '../missions/api'
import { Button } from '../ui/components/Button'
import { Dialog } from '../ui/components/Dialog'

import { CloseStep } from './CloseSteps'
import { type MergeAct, showMergeEnd, takeCloseEnd } from './merging'
import type { TeamAtWork } from './useTeams'

const text = t.team.closeAll

interface Shown {
  act: MergeAct
  closed: boolean
  team: TeamAtWork
}

const isClosed = async (sessionId: string) => (await closedConversations()).some(row => row.id === sessionId)

/** Close the Boss's Session, and look: the app's own close shows a failure itself and never tells its caller. The Owner
 *  lands on a new Session in the folder only when the one that closes is on screen: elsewhere they stay where they are. */
async function closeAndLook({ lead, team }: TeamAtWork, folder: null | string | undefined, onScreen: null | string): Promise<boolean> {
  const conversationId = team.bossSession

  try {
    if (folder && onScreen === conversationId) {
      await closeAndLand({ conversationId, agentId: lead, folder, line: text.allIn })
    } else {
      await closeSession(conversationId)
    }

    return await isClosed(conversationId)
  } catch {
    return false // not closed, or not known: it is said to be open, with a button that closes it
  }
}

/** `onScreen`: the conversation on screen, null while a page of JoyBot's own is: it keeps its focus behind one. */
export function CloseAllKeeper({ onScreen, staff, teams }: { onScreen: null | string; staff: readonly JoyAgent[]; teams: readonly TeamAtWork[] }) {
  const [shown, setShown] = useState<readonly Shown[]>([])
  const workspaces = useWorkspaces()

  useEffect(() => {
    const show = (one: Shown) => setShown(all => [...all, one])

    for (const team of teams) {
      const end = takeCloseEnd(team.team.merge)

      if (!end) {
        continue
      }

      const { act, pressed } = end

      showMergeEnd(team.missionId, act, id => missionsApi.page(id).then(page => page.team?.merge))

      if (act.result?.clash) {
        continue // the clash card above the message box says it
      }

      if (!pressed) {
        // An end from before this window was opened: news only while its Session is still open.
        isClosed(team.team.bossSession)
          .then(closed => !closed && show({ act, closed, team }))
          .catch(() => {
            // Not known: nothing is said of a run nobody here pressed. Its Session is as the list shows it.
          })
      } else if (act.result?.ready) {
        void closeAndLook(team, workspaces.find(one => one.id === team.workspaceId)?.folder, onScreen).then(closed => show({ act, closed, team }))
      } else {
        show({ act, closed: false, team })
      }
    }
  }, [onScreen, teams, workspaces])

  const first = shown[0]

  if (!first) {
    return null
  }

  return (
    <End
      {...first}
      folder={workspaces.find(one => one.id === first.team.workspaceId)?.folder}
      key={first.act.run}
      nameOf={id => staff.find(agent => agent.id === id)?.name || id}
      onClosed={() => setShown(([one, ...others]) => [{ ...one, closed: true }, ...others])}
      onDone={() => setShown(all => all.slice(1))}
      onScreen={onScreen}
    />
  )
}

function End({
  act,
  closed,
  folder,
  nameOf,
  onClosed,
  onDone,
  onScreen,
  team
}: Shown & { folder: null | string | undefined; nameOf: (id: string) => string; onClosed: () => void; onDone: () => void; onScreen: null | string }) {
  const [closing, setClosing] = useState(false)
  const boss = nameOf(team.lead)
  const merged = act.result?.merged ?? []
  const ready = act.result?.ready === true

  const close = async () => {
    setClosing(true)

    if (await closeAndLook(team, folder, onScreen)) {
      onClosed()
    }

    setClosing(false)
  }

  return (
    <Dialog onClose={onDone} title={closed ? text.closedTitle(team.sentence) : text.openTitle(team.sentence)}>
      <ul className="flex flex-col gap-4">
        {act.result?.saved && <CloseStep mark="done" title={text.saved} />}
        {merged.length > 0 && (
          <CloseStep mark="done" title={text.merged(merged.length)}>
            <p className="text-small text-ink-soft">
              {team.team.workers
                .filter(worker => merged.includes(worker.position))
                .map(worker => nameOf(worker.agent))
                .join(', ')}
            </p>
          </CloseStep>
        )}
        {closed ? (
          <CloseStep mark="done" title={text.closed(boss)}>
            <p className="text-small text-ink-soft">{text.stays}</p>
          </CloseStep>
        ) : ready ? (
          <CloseStep mark="needsYou" title={text.stillOpen(boss)} />
        ) : (
          <CloseStep mark="needsYou" title={act.result?.stopped ?? act.refused ?? text.broke}>
            <p className="text-small text-ink-soft">{text.again}</p>
          </CloseStep>
        )}
      </ul>
      <div className="flex justify-end gap-2">
        {ready && !closed && (
          <Button disabled={closing} onClick={() => void close()} size="md" variant="outline">
            {text.closeIt}
          </Button>
        )}
        <Button onClick={onDone} size="md">
          {text.ok}
        </Button>
      </div>
    </Dialog>
  )
}
