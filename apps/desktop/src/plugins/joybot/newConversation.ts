// Where a new conversation starts (brief 296, item 4; the Owner's answers 16 of 30 November 2026 and send-back 1).
// Joyfillia asks main for a folder for every conversation it starts, and main refuses a create that names none (brief
// 275, slice 4). The engine's own new-conversation screen knows no Joyfillia Workspace, so it could only end in that
// refusal. Every way of starting a conversation asks `startNewConversation` first (a grep of it lists them), and
// Joyfillia's own answer decides, the one the "New Session" button uses:
// - a Workspace with a folder is the one the list shows (the sidebar publishes it: `setOpenWorkspace`): a new Session
//   starts there, with that Workspace's first Member, exactly as the quick action "New Session" does, whatever the pane
//   shows (an Agent's own chat included);
// - otherwise (Home, or a Workspace with no folder) the Chief of Staff's chat opens. `openAgentChat` resumes an
//   existing chat and creates a missing one in the Agent's own folder (canonical-chat.ts `agentFolderFields`), never
//   with none.
// The engine's own start runs only when the plugin has bound nothing (the engine's own tests). This file imports
// nothing, so the engine's files can ask it without loading the plugin's SDK. Bound once from the plugin's `register`.

interface Entry {
  /** Opens the Chief of Staff's chat. Tells the person itself when it cannot; never rejects. */
  open: () => Promise<void>
  /** Sends words into that chat as if typed there. Rejects when they could not be sent. */
  send: (text: string) => Promise<void>
  /** Starts a new Session in a Workspace's folder with an Agent: `startSession`, never a create with no folder. With
   *  `words` they are put in the new Session's message box, not sent. */
  startIn: (folder: string, agentId: string, words?: string) => void
}

/** The Workspace the list shows, when it has a folder, and the Agent a new Session there starts with. */
export interface OpenWorkspace {
  agentId: string
  folder: string
}

let entry: Entry | null = null
let workspace: null | OpenWorkspace = null

export function bindChiefChat(next: Entry | null): void {
  entry = next
}

/** Called by the sidebar, which is on screen whichever page is open; null when no Workspace with a folder is shown. */
export function setOpenWorkspace(next: null | OpenWorkspace): void {
  workspace = next
}

/** Starts a new conversation: in the open Workspace, else the Chief of Staff's chat. Only when nothing is bound does
 *  `startEngine` (the engine's own start) run. */
export function startNewConversation(startEngine: () => void): void {
  if (!entry) {
    startEngine()
  } else if (workspace) {
    entry.startIn(workspace.folder, workspace.agentId)
  } else {
    void entry.open()
  }
}

/** What a start that carries words did with them. */
export type StartedWith<T> =
  | { kind: 'chief' } // sent to the Chief of Staff's chat
  | { kind: 'draft' } // put in the message box of a new Session, not sent
  | { kind: 'engine'; value: T } // the engine's own create ran

/** The same for a start that carries words (the quick entry). */
export async function startNewConversationWith<T>(text: string, startEngine: () => Promise<T>): Promise<StartedWith<T>> {
  if (!entry) {
    return { kind: 'engine', value: await startEngine() }
  }

  if (workspace) {
    entry.startIn(workspace.folder, workspace.agentId, text)

    return { kind: 'draft' }
  }

  await entry.send(text)

  return { kind: 'chief' }
}
