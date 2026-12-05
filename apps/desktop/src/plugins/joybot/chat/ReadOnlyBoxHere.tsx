import { startAfresh } from '../afresh'
import { useHomeFolder } from '../brain/useBrain'
import { archiveConversationIn, openAgentChat, renameSessionTo, useAgents } from '../hermes'
import { useConversationOnScreen } from '../onScreen'
import { $readOnlyConversation } from '../readOnly'
import { askNewWorkspace } from '../shell/place'
import { useAllWorkspaces } from '../shell/workspaces'

import { ReadOnlyBox } from './ReadOnlyBox'

/**
 * The box the plugin binds in place of the message box of a conversation that can only be read (readOnly.ts; brief
 * 275, part B, slices 3 and 4). Its "New Session" starts afresh with what is on screen when it is pressed: the staff,
 * the conversation as the sidebar judged it read only (onScreen.ts, the same fact), and the Workspaces (afresh.ts).
 */
export function ReadOnlyBoxHere({ storedId }: { storedId: string }) {
  const { agents } = useAgents()
  const conversation = useConversationOnScreen(storedId)
  const workspaces = useAllWorkspaces()
  const home = useHomeFolder()

  return (
    <ReadOnlyBox
      onNewSession={() =>
        startAfresh(conversation, {
          staff: agents,
          // Read at the press: only the conversation the sidebar marks read only now is acted on.
          readOnly: $readOnlyConversation.get(),
          home,
          archive: archiveConversationIn,
          workspaces,
          rename: renameSessionTo,
          openAgentChat,
          newWorkspace: askNewWorkspace
        })
      }
    />
  )
}
