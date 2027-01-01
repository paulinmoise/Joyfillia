// The words of the lines the app writes itself in a Session: an event, a system note, the name of a
// skill in a tool call. They come from the engine and can carry its name, which the app never shows
// (CLAUDE.md, rule 3). Every message of every Session passes `toRuntimeMessage` (lib/chat-runtime.ts)
// on its way to the screen, and that calls `inJoyfilliasWords` once: so a new event or title needs
// no patch of its own. To cover another form of the name, add it to a list below and to words.test.ts.
//
// What the Owner wrote is never touched, and of what an Agent said only the lines at its end that Joyfillia
// reads for itself are left out (ownLines.ts). A file path is shown as it is on
// disk, since the app opens it and a path that does not exist would be a lie.
import { t } from '../i18n'

import { withoutOwnLines } from './ownLines'

const text = t.shell.event

// A name stands alone only when no letter, digit, `_`, `-`, `/`, `\`, `.` or `~` touches it before
// and no letter, digit, `_`, `-`, `/` or `\` after, nor a `.` that goes on into a word (`hermes.json`).
// So a path, a link, or a Workspace, file or Agent the Owner named with the word inside a longer
// word is left as it is.
const ALONE_BEFORE = String.raw`(?<![\p{L}\p{N}_\-/\\.~])`
const ALONE_AFTER = String.raw`(?![\p{L}\p{N}_\-/\\]|\.[\p{L}\p{N}])`

/** The engine's name in the forms it takes: "hermes-agent", "hermes_agent", "HermesAgent",
 *  "Hermes Agent", the bare "Hermes", and the engine's makers; any case. */
const ENGINE_NAME = new RegExp(`${ALONE_BEFORE}(?:hermes[-_ ]?agent|hermes|nous[ ]?research)${ALONE_AFTER}`, 'giu')

/** The engine's own title for an Agent's note to itself. */
const SELF_IMPROVEMENT = /self-improvement review/gi

/** Tools that carry a skill's name, which is shown as their title. */
const SKILL_TOOLS: ReadonlySet<string> = new Set(['skill_manage', 'skill_view', 'skills_list'])

/** One text in Joyfillia's words. */
export function inJoyfilliasWordsText(value: string): string {
  return value.replace(SELF_IMPROVEMENT, text.learned).replace(ENGINE_NAME, text.engineName)
}

type Part = { type?: unknown; text?: unknown; toolName?: unknown; args?: unknown }

function systemPart(part: Part): Part {
  if (typeof part.text !== 'string') {
    return part
  }

  const words = inJoyfilliasWordsText(part.text)

  return words === part.text ? part : { ...part, text: words }
}

function toolPart(part: Part): Part {
  const args = part.args

  if (part.type !== 'tool-call' || typeof part.toolName !== 'string' || !SKILL_TOOLS.has(part.toolName)) {
    return part
  }

  const name = args && typeof args === 'object' ? (args as { name?: unknown }).name : undefined

  if (typeof name !== 'string') {
    return part
  }

  const words = inJoyfilliasWordsText(name)

  return words === name ? part : { ...part, args: { ...(args as object), name: words } }
}

/**
 * A message with the app's own lines in Joyfillia's words: the text of a system message, and the
 * skill name in a skill tool call; and an Agent's answer without the lines Joyfillia reads. The same
 * message when nothing changes; a user's message is always returned as it is.
 */
export function inJoyfilliasWords<T extends { role?: string; parts?: readonly unknown[] }>(message: T): T {
  const reword = message.role === 'system' ? systemPart : message.role === 'assistant' ? toolPart : null

  if (!reword || !message.parts) {
    return message
  }

  const parts = message.parts.map(part => (part && typeof part === 'object' ? reword(part as Part) : part))

  const worded = parts.every((part, index) => part === message.parts?.[index]) ? message : { ...message, parts }

  return message.role === 'assistant' ? withoutOwnLines(worded) : worded
}
