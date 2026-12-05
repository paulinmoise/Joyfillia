// What "New Session" does in a conversation that can only be read (brief 275, part B, slice 4; drawing JF-32; the
// Owner's rulings of 30 November 2026). The person's press is the only start: nothing here runs by itself.
// - An Agent's own chat (the one its row opens): renamed "Earlier conversation with {name}", which frees the title the
//   Agent's chat is found by; then the Agent's chat is opened, and so made anew in the Agent's own folder (step 3,
//   canonical-chat.ts). The old one is kept, out of sight, readable by its id. When the new one does not open, the old
//   one is already renamed: a press again only opens the Agent's chat, and every other way in finds none and makes it.
// - A Workspace's Session: the New Workspace dialog opens; the old Workspace stays as it is.
// - Another old chat of the Agent's, or its own chat once renamed: the Agent's chat is opened.
// The engine keeps every title unique, archived and hidden conversations included (hermes_state_titles.py
// `_resolve_title_conflict`), and refuses a rename to a title another holds; it numbers its own repeats "#2", "#3"
// (`next_title_in_lineage`). So a taken title is followed by the next number, as the engine would, up to MOST_TRIES.
import { t } from './i18n'
import { workspaceOfFolder } from './sessions'

/** Titles tried before the press says it could not start: the plain one, then "#2" to "#9". */
const MOST_TRIES = 9

export interface AfreshDeps {
  staff: readonly { chatSessionId?: null | string; id: string; name: string }[]
  rows: readonly { cwd?: null | string; id: string; profile?: null | string }[]
  workspaces: readonly { folder?: null | string }[]
  rename: (storedId: string, agentId: string, title: string) => Promise<string>
  openAgentChat: (agentId: string) => Promise<void>
  newWorkspace: () => void
}

/** Rejects when it could not start: the box then says so, and nothing more was made. */
export async function startAfresh(storedId: string, deps: AfreshDeps): Promise<void> {
  const own = deps.staff.find(agent => agent.chatSessionId === storedId)

  if (own) {
    await renameAway(storedId, own.id, t.shell.readOnly.earlier(own.name), deps)
    await deps.openAgentChat(own.id)

    return
  }

  const row = deps.rows.find(one => one.id === storedId)

  if (!row) {
    throw new Error('this conversation is not listed')
  }

  if (workspaceOfFolder(row.cwd, deps.workspaces)) {
    deps.newWorkspace()

    return
  }

  await deps.openAgentChat((row.profile ?? '').trim() || 'default')
}

async function renameAway(storedId: string, agentId: string, title: string, deps: AfreshDeps): Promise<void> {
  let last: unknown = null

  for (let n = 1; n <= MOST_TRIES; n++) {
    try {
      await deps.rename(storedId, agentId, n === 1 ? title : `${title} #${n}`)

      return
    } catch (error) {
      last = error
    }
  }

  throw last instanceof Error ? last : new Error('the old conversation could not be renamed')
}
