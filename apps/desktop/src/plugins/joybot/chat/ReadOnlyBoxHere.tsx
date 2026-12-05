import { startAfresh } from '../afresh'
import { openAgentChat, renameSessionTo, useAgents, useConversationRows } from '../hermes'
import { askNewWorkspace } from '../shell/place'
import { useAllWorkspaces } from '../shell/workspaces'

import { ReadOnlyBox } from './ReadOnlyBox'

/**
 * The box the plugin binds in place of the message box of a conversation that can only be read (readOnly.ts; brief
 * 275, part B, slices 3 and 4). Its "New Session" starts afresh with what is on screen when it is pressed: the staff,
 * the conversations and the Workspaces (afresh.ts).
 */
export function ReadOnlyBoxHere({ storedId }: { storedId: string }) {
  const { agents } = useAgents()
  const rows = useConversationRows()
  const workspaces = useAllWorkspaces()

  return (
    <ReadOnlyBox
      onNewSession={() =>
        startAfresh(storedId, {
          staff: agents,
          rows,
          workspaces,
          rename: renameSessionTo,
          openAgentChat,
          newWorkspace: askNewWorkspace
        })
      }
    />
  )
}
