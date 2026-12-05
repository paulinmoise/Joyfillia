// What "New Session" does in a conversation that can only be read (brief 275, part B, slice 4; drawing JF-32; the
// Owner's rulings of 30 November 2026; the orchestrator's of 5 December 2026, which replaces "renamed"). The person's
// press is the only start: nothing here runs by itself. It starts from the conversation on screen as the sidebar judged
// it (onScreen.ts), never from the list of Sessions, which an Agent's own chat is not in, and it acts only on the one
// conversation the read-only rule covers: the id the sidebar published (readOnly.ts), started in the home folder.
// - An Agent's own chat (the one its row opens; for the engine, hidden and titled "Bot Chat", its name its identity):
//   1. archived, in the Agent's profile: the engine's own retire, which frees the name, un-hides and archives it,
//      keeping its history and folder (hermes_state_titles.py `_retire_canonical_bot_chat_in_transaction`). The engine
//      refuses any rename of it before that (hermes_state_titles.py:119-128).
//   2. renamed "Earlier conversation with {name}" if it can be. A failed rename never stops the press: untitled, it is
//      kept the same, out of sight, readable by its id.
//   3. the Agent's chat is opened, and so made anew in the Agent's own folder (step 3, canonical-chat.ts), told which
//      chat was just archived: the roster can still name it as the Agent's until it is read again (hermes.tsx).
//   When the new one does not open, the old one is already archived and no longer the Agent's: a press again only opens
//   the Agent's chat. A delivery to the Agent before then makes the engine mint one in the home folder (known issue).
// - A Workspace's Session: the New Workspace dialog opens; the old Workspace stays as it is.
// - Another old chat of the Agent's: the Agent's chat is opened.
// The engine keeps every title unique and refuses a rename to a title another holds, in these words only: "Title '…' is
// already in use by session …" (hermes_state_titles.py:179). On those words the next number is tried, as the engine
// numbers its own repeats ("#2", "#3", `next_title_in_lineage`), up to MOST_TRIES; on any other refusal, none.
// Both answers are pinned on the engine's store by joybot-engine/tests/test_standing_chat_replaced.py.
import { t } from './i18n'
import { type ConversationRow, startedInHome, workspaceOfFolder } from './sessions'

/** Titles tried before the old chat is left untitled: the plain one, then "#2" to "#9". */
const MOST_TRIES = 9

/** The engine's answer when a title is held by another conversation, the one refusal a next number can help. */
const TITLE_TAKEN = 'is already in use by session'

export interface AfreshDeps {
  staff: readonly { chatSessionId?: null | string; id: string; name: string }[]
  workspaces: readonly { folder?: null | string }[]
  /** The stored id the sidebar published as read only (readOnly.ts), and the home folder: the press acts on no other. */
  readOnly: null | string
  home: null | string
  archive: (storedId: string, agentId: string) => Promise<void>
  rename: (storedId: string, agentId: string, title: string) => Promise<string>
  /** `retired`: the Agent's chat just archived here, never the one to open. */
  openAgentChat: (agentId: string, retired?: string) => Promise<void>
  newWorkspace: () => void
}

/** `conversation`: the one on screen (onScreen.ts), null while not known. Rejects when it could not start: the box then
 *  says so, and nothing more was made. */
export async function startAfresh(conversation: ConversationRow | null, deps: AfreshDeps): Promise<void> {
  if (!conversation || conversation.id !== deps.readOnly || !startedInHome(conversation.cwd, deps.home)) {
    throw new Error('this is not the conversation on screen that can only be read')
  }

  const own = deps.staff.find(agent => agent.chatSessionId === conversation.id)

  if (own) {
    await deps.archive(conversation.id, own.id)
    await renameAway(conversation.id, own.id, t.shell.readOnly.earlier(own.name), deps)
    await deps.openAgentChat(own.id, conversation.id)

    return
  }

  if (workspaceOfFolder(conversation.cwd, deps.workspaces)) {
    deps.newWorkspace()

    return
  }

  await deps.openAgentChat((conversation.profile ?? '').trim() || 'default')
}

/** The archived chat's new title, if it can have one: never rejects. */
async function renameAway(storedId: string, agentId: string, title: string, deps: AfreshDeps): Promise<void> {
  for (let n = 1; n <= MOST_TRIES; n++) {
    try {
      await deps.rename(storedId, agentId, n === 1 ? title : `${title} #${n}`)

      return
    } catch (error) {
      if (!(error instanceof Error) || !error.message.includes(TITLE_TAKEN)) {
        return
      }
    }
  }
}
