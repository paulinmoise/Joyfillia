// A Workspace's saved prompts for the screens. Asked of the engine directly and not through a query
// client, like the count beside "Roadmap": a new Session's page is drawn where none may exist. A call
// that fails reads as "no prompts", never as an error on a page that did not ask for them.
import { host } from '@hermes/plugin-sdk'
import { useEffect, useState, useSyncExternalStore } from 'react'

import { brainApi, type Workspace } from '../brain/api'
import { startOfToday } from '../brain/model'
import { type ConversationRow, workspaceOfFolder } from '../sessions'
import type { Place } from '../shell/place'

import { onPromptsChanged, type Prompt, promptsApi, promptsChanges } from './api'

const NONE: Prompt[] = []

/** The engine's Workspaces now. Rejects when the engine cannot be reached. */
async function workspacesNow(): Promise<Workspace[]> {
  const summary = await brainApi.summary(startOfToday(new Date()))

  return summary.reachable ? summary.workspaces : []
}

/** What `ask` answered for `key`, undefined until it has. A new key forgets the old answer; a failed call leaves none.
 *  A new `again` asks once more, and the old answer stands until the new one is in. */
function useAnswer<T>(key: string, ask: (() => Promise<T>) | null, again = 0): T | undefined {
  const [answer, setAnswer] = useState<null | { key: string; value: T }>(null)

  useEffect(() => {
    if (!ask) {
      return
    }

    let live = true

    ask().then(
      value => live && setAnswer({ key, value }),
      () => {} // nothing is shown; the screen that needs the engine says so itself
    )

    return () => {
      live = false
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps -- `key` names everything `ask` reads
  }, [key, again])

  return answer?.key === key ? answer.value : undefined
}

/** The Workspace whose folder holds `folder`. */
export function useWorkspaceOfFolder(folder: null | string | undefined): undefined | Workspace {
  return useAnswer(`folder:${folder ?? ''}`, folder ? async () => workspaceOfFolder(folder, await workspacesNow()) : null)
}

/** The Workspace the list shows. None while the list shows Home. */
export function useWorkspaceOfPlace(place: Place): undefined | Workspace {
  return useAnswer(
    `place:${place}`,
    place === 'home' ? null : async () => (await workspacesNow()).find(workspace => workspace.id === place)
  )
}

/** That Workspace's prompts, the newest first. None until the engine has answered, and none with no Workspace. */
export function useWorkspacePrompts(workspaceId: null | number | undefined): Prompt[] {
  const changes = useSyncExternalStore(onPromptsChanged, promptsChanges, promptsChanges)

  return useAnswer(`prompts:${workspaceId ?? ''}`, workspaceId ? () => promptsApi.list(workspaceId) : null, changes) ?? NONE
}

/** The Workspace the conversation on screen works in, by its folder; failing that, the one the list shows. */
export async function workspaceOfOpenSession(place: Place): Promise<undefined | Workspace> {
  const openId = host.state.focusedStoredSessionId.get()
  const cwd = (host.state.sessions.get() as ConversationRow[]).find(row => row.id === openId)?.cwd
  const workspaces = await workspacesNow()

  return workspaceOfFolder(cwd, workspaces) ?? (place === 'home' ? undefined : workspaces.find(workspace => workspace.id === place))
}
