// What a saved prompt needs on screen, as plain functions: which are the newest, the name offered
// when a message is saved, and the words of a message. Nothing here sends anything.
import type { Prompt } from './api'

/** How many saved prompts join the "Ways to start" of a new Session. */
export const MOST_STARTS = 4
const MOST_NAME = 40
const MOST_HINT = 60
/** The name of a prompt made from a message with no words to take one from. */
export const PLAIN_NAME = 'Saved prompt'

/** The newest saved first, as many as the ways to start hold. */
export function newest(prompts: readonly Prompt[], count = MOST_STARTS): Prompt[] {
  return [...prompts].sort((a, b) => (a.createdAt === b.createdAt ? b.id - a.id : a.createdAt < b.createdAt ? 1 : -1)).slice(0, count)
}

/** The list without that prompt, and the one the keyboard goes to: the next row, or the last, or none. */
export function without(prompts: readonly Prompt[], id: number): { left: Prompt[]; next: Prompt | undefined } {
  const left = prompts.filter(prompt => prompt.id !== id)

  return { left, next: left[Math.min(prompts.findIndex(prompt => prompt.id === id), left.length - 1)] }
}

const oneLine = (words: string) => words.replace(/\s+/g, ' ').trim()

/** The name offered for a message: its first line, cut at a word when long. The Owner may change it. */
export function suggestedName(words: string): string {
  const line = oneLine(words.trim().split(/\r?\n/, 1)[0] ?? '')

  if (!line) {
    return PLAIN_NAME
  }

  if (line.length <= MOST_NAME) {
    return line
  }

  const cut = line.slice(0, MOST_NAME + 1)
  const atWord = cut.lastIndexOf(' ')

  return `${(atWord > 0 ? cut.slice(0, atWord) : line.slice(0, MOST_NAME)).trimEnd()}…`
}

/** A prompt's words on one line, for the row in quick actions. */
export function quickHint(words: string): string {
  const line = oneLine(words)

  return line.length <= MOST_HINT ? line : `${line.slice(0, MOST_HINT)}…`
}

type Fields = Record<string, unknown>

const fields = (value: unknown): Fields => (value && typeof value === 'object' ? (value as Fields) : {})

/** The text parts of one message of the conversation, joined. '' when it is not there or has none. */
export function textOfMessage(list: readonly unknown[], id: string): string {
  const parts = fields(list.find(message => fields(message).id === id)).parts

  if (!Array.isArray(parts)) {
    return ''
  }

  return parts
    .map(fields)
    .filter(part => part.type === 'text' && typeof part.text === 'string')
    .map(part => part.text as string)
    .join('\n')
}
