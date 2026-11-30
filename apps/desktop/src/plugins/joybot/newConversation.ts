// A new conversation with no folder (brief 296, item 4; the Owner's answer 16 of 30 November 2026). Joyfillia asks
// main for a folder for every conversation it starts, and main refuses a create that names none (brief 275, slice 4).
// On Home no Workspace is chosen, so the engine's own new-conversation screen could only end in that refusal. There
// the person gets the Chief of Staff's chat instead; inside a Workspace the engine's start runs as it always did.
//
// The test is the one the engine's start uses for its own folder (`resolveNewSessionCwd`, through `host.newChatHasNoFolder`), so the two cannot disagree:
// what would be created with no folder is exactly what is sent to the Chief of Staff's chat. Every way of starting a
// new conversation asks `startNewConversation` first (a grep of `startNewConversation` lists them). The Chief of Staff's
// chat is opened by `openAgentChat`, which resumes an existing chat and creates a missing one in the Agent's own folder
// (canonical-chat.ts `agentFolderFields`), never with none. Bound once from the plugin's `register`. This file imports
// nothing, so the engine's own files can ask it without loading the plugin's SDK (the engine's tests mock parts of it).

interface ChiefChat {
  /** True when a conversation started now would have no folder (`host.newChatHasNoFolder`). */
  noFolder: () => boolean
  /** Opens the Chief of Staff's chat. Tells the person itself when it cannot; never rejects. */
  open: () => Promise<void>
  /** Sends words into that chat as if typed there. Rejects when they could not be sent. */
  send: (text: string) => Promise<void>
}

let chief: ChiefChat | null = null

export function bindChiefChat(next: ChiefChat | null): void {
  chief = next
}

/** True when a conversation started now would have no folder, and so goes to the Chief of Staff's chat. */
function goesToChief(): boolean {
  return chief !== null && chief.noFolder()
}

/** Starts a new conversation the way `startEngine` does, unless that would have no folder: then it opens the Chief of
 *  Staff's chat and `startEngine` does not run. */
export function startNewConversation(startEngine: () => void): void {
  if (chief && goesToChief()) {
    void chief.open()

    return
  }

  startEngine()
}

/** The same for a start that carries words (the quick entry): with no folder the words go to the Chief of Staff's chat
 *  and the answer is null; otherwise `startEngine` runs and its answer is given back. */
export async function startNewConversationWith<T>(text: string, startEngine: () => Promise<T>): Promise<null | T> {
  if (chief && goesToChief()) {
    await chief.send(text)

    return null
  }

  return startEngine()
}
