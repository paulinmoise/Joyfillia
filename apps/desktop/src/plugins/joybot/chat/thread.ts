// What the conversation screen needs to know about its own messages, to draw JoyBot's lines in
// it: when a message was said, and what a reply wrote and ran. The conversation screen is Hermes's
// and hands its list of messages in; like `conversations`, this file imports nothing from the app.
import { useSyncExternalStore } from 'react'

import { pathsChanged, plainCommand, runsCommand } from '../work'

/** Hermes's live list of the messages on screen: read it, and be told when it changes. */
export interface MessagesSource {
  get: () => readonly unknown[]
  listen: (listener: () => void) => () => void
}

type Fields = Record<string, unknown>

const fields = (value: unknown): Fields => (value && typeof value === 'object' ? (value as Fields) : {})
const words = (value: unknown): string => (typeof value === 'string' ? value : '')

// One index per list: the list is replaced, never changed, so an index is good for as long as its list is.
const indexes = new WeakMap<object, Map<string, Fields>>()

function messageById(list: readonly unknown[], id: string): Fields | undefined {
  let index = indexes.get(list)

  if (!index) {
    index = new Map(list.map(message => [words(fields(message).id), fields(message)]))
    indexes.set(list, index)
  }

  return index.get(id)
}

/** When a message was said, as the clock on this computer shows it: "14:05". '' when not known. */
export function saidAt(list: readonly unknown[], id: string): string {
  const stamp = messageById(list, id)?.timestamp

  if (typeof stamp !== 'number' || stamp <= 0) {
    return ''
  }

  return new Date(stamp * 1000).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
}

/** The words of one message: its text parts, or its text when it has no parts. '' when not known. */
export function messageText(list: readonly unknown[], id: string): string {
  const message = messageById(list, id)

  if (!message) {
    return ''
  }

  if (Array.isArray(message.parts)) {
    return message.parts
      .map(fields)
      .filter(part => part.type === 'text')
      .map(part => words(part.text))
      .join('\n')
  }

  return words(message.text) || words(message.content)
}

/** What one reply did, counted from its tool calls. */
export interface ReplyWork {
  /** Files it wrote or changed with its file tools, each counted once. */
  wrote: number
  /** Commands it ran in the terminal. */
  ran: number
  /** Other tools it used: reading, searching, remembering. */
  used: number
  /** Calls that did not work, or were not let through. */
  failed: number
  /** What it is doing now, in a few words: '' when it is doing nothing. */
  now: string
}

const NOTHING: ReplyWork = { wrote: 0, ran: 0, used: 0, failed: 0, now: '' }

/** What a running tool call is doing, short enough for one line. */
function doing(toolName: string, args: Fields): string {
  if (runsCommand(toolName)) {
    return `$ ${plainCommand(words(args.command))}`
  }

  if (toolName === 'apply_patch') {
    return 'write a file'
  }

  const path = words(args.path).trim()

  if (toolName === 'write_file' || toolName === 'patch') {
    return path ? `write ${path}` : 'write a file'
  }

  if (toolName === 'read_file') {
    return path ? `read ${path}` : 'read a file'
  }

  return toolName.replace(/_/g, ' ')
}

/**
 * What the reply made of these messages did. A reply can be several messages: its tool calls are
 * counted across all of them. A call with no result yet, in a message that has not ended, is what
 * it is doing now.
 */
export function replyWork(list: readonly unknown[], ids: readonly string[]): ReplyWork {
  const files = new Set<string>()
  const work = { ...NOTHING }

  for (const id of ids) {
    const message = messageById(list, id)
    const parts = message?.parts

    if (!message || !Array.isArray(parts)) {
      continue
    }

    for (const raw of parts) {
      const part = fields(raw)

      if (part.type !== 'tool-call') {
        continue
      }

      const toolName = words(part.toolName)
      const result = fields(part.result)

      if (part.result === undefined || part.result === null) {
        // Only the reply still being written is doing anything: an old call with no answer is just unfinished.
        if (message.completedAt === undefined && list.at(-1) === message) {
          work.now = doing(toolName, fields(part.args))
        }

        continue
      }

      if (part.isError === true || words(result.error) !== '' || (typeof result.exit_code === 'number' && result.exit_code !== 0)) {
        work.failed += 1
      } else if (toolName === 'apply_patch' && pathsChanged(toolName, part.args, part.result).length === 0) {
        // The plan's program says in its answer that the change was not made.
        work.failed += 1
      } else if (toolName === 'apply_patch') {
        pathsChanged(toolName, part.args, part.result).forEach(path => files.add(path))
      } else if (toolName === 'write_file' || toolName === 'patch') {
        const changed = Array.isArray(result.files_modified) ? result.files_modified : [result.resolved_path ?? fields(part.args).path]

        changed.forEach(path => typeof path === 'string' && files.add(path))
      } else if (runsCommand(toolName)) {
        work.ran += 1
      } else {
        work.used += 1
      }
    }
  }

  return { ...work, wrote: files.size }
}

const NO_MESSAGES: readonly unknown[] = []
// Hermes's list, once JoyBot's plugin has handed it over (hermes.tsx). Until then there is nothing to read.
let source: MessagesSource = { get: () => NO_MESSAGES, listen: () => () => {} }
const swaps = new Set<() => void>()

/** Hand over Hermes's live list of the messages on screen. */
export function setMessagesSource(next: MessagesSource): void {
  source = next
  swaps.forEach(swap => swap())
}

function subscribe(listener: () => void): () => void {
  let stop = source.listen(listener)

  // The list was handed over after this part was drawn: listen to the new one, and read it now.
  const swap = () => {
    stop()
    stop = source.listen(listener)
    listener()
  }

  swaps.add(swap)

  return () => {
    swaps.delete(swap)
    stop()
  }
}

/** A value read from Hermes's list of messages. The part that reads it is drawn again only when the value changes. */
export function useFromMessages<T extends boolean | number | string>(read: (list: readonly unknown[]) => T): T {
  const snapshot = () => read(source.get())

  return useSyncExternalStore(subscribe, snapshot, snapshot)
}

// The Owner pressed "Open the terminal" under a reply: the sidebar, which owns the tool panel, is told.
const terminalListeners = new Set<() => void>()

export function askForTerminal(): void {
  terminalListeners.forEach(listener => listener())
}

export function onTerminalAsked(listener: () => void): () => void {
  terminalListeners.add(listener)

  return () => terminalListeners.delete(listener)
}
