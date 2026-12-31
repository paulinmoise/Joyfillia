// What an Agent did in the conversation on screen, read from the messages the engine's app holds:
// the commands it ran, and the files it changed. Pure functions only.
// It owns what a refused command is, and what a person reads for it: every view of a command takes
// both from `agentCommands` and never reads the engine's answer itself.

import { t } from './i18n'

/** One command an Agent ran in the terminal, or is running. */
export interface AgentCommand {
  id: string
  command: string
  /** What the command printed. '' while it runs, and for one that printed nothing. */
  output: string
  running: boolean
  /** It ended with an error, or was not let through. */
  failed: boolean
  /** It was not let through, so it never ran: `output` is then Joyfillia's own sentence. */
  refused: boolean
}

interface ToolPart {
  type?: unknown
  toolCallId?: unknown
  toolName?: unknown
  args?: unknown
  result?: unknown
  isError?: unknown
}

const record = (value: unknown): Record<string, unknown> => (value && typeof value === 'object' ? (value as Record<string, unknown>) : {})

const words = (value: unknown): string => (typeof value === 'string' ? value : '')

/** A command's answer. The engine may write a note on the lines after it (a repeated failure, a folder's own
 *  instructions), which leaves the whole as text: the answer is what stands before the note. */
function commandResult(result: unknown): Record<string, unknown> {
  if (typeof result !== 'string') {
    return record(result)
  }

  try {
    return record(JSON.parse(result.split('\n\n', 1)[0]))
  } catch {
    return {}
  }
}

/** Whether the engine answered without running the call: its "BLOCKED" sentence where an error goes, and either
 *  its terminal's own mark (tools/terminal_tool.py) or nothing at all that a run gives (a block before the call).
 *  What a command prints is in `output`, so a command that prints the word is never taken for one. */
function wasRefused(result: Record<string, unknown>): boolean {
  return /^BLOCKED[: ]/.test(words(result.error)) && (result.status === 'blocked' || (result.output === undefined && result.exit_code === undefined))
}

/** Every tool call of the conversation, in the order they were made. */
function toolCalls(messages: readonly unknown[]): ToolPart[] {
  return messages.flatMap(message => {
    const parts = record(message).parts

    return Array.isArray(parts) ? (parts as ToolPart[]).filter(part => record(part).type === 'tool-call') : []
  })
}

/** Whether a tool runs a command: the engine's own terminal, or the plan's program's. */
export const runsCommand = (toolName: unknown): boolean => toolName === 'terminal' || toolName === 'exec_command'

/** Whether a tool changes files: the engine's own two, or the plan's program's. */
export const changesFiles = (toolName: unknown): boolean => toolName === 'write_file' || toolName === 'patch' || toolName === 'apply_patch'

/** A command as the Agent meant it. The plan's program wraps each one in the shell it starts
 *  (`"…pwsh.exe" -Command '…'`): the wrapping is taken off, the command inside is left as it is. */
export function plainCommand(command: string): string {
  const wrapped = /^"?[^"'\n]*(?:pwsh|powershell)(?:\.exe)?"?\s+-Command\s+(['"])(.*)\1\s*$/is.exec(command.trim())

  return (wrapped?.[2] ?? command).trim()
}

/** The files a finished file-changing call changed, as whole paths. None for one that was refused. */
export function pathsChanged(toolName: unknown, args: unknown, result: unknown): string[] {
  const found: unknown[] =
    toolName === 'apply_patch'
      ? // The plan's program names what it changes in the call itself, and says in a line whether it did.
        typeof result === 'string' && /status=completed/.test(result)
        ? (Array.isArray(record(args).changes) ? (record(args).changes as unknown[]) : []).map(change => record(change).path)
        : []
      : Array.isArray(record(result).files_modified)
        ? (record(result).files_modified as unknown[])
        : [record(result).resolved_path]

  return found.filter((path): path is string => typeof path === 'string' && path.trim() !== '').map(path => path.trim())
}

/** The commands the Agent ran, oldest first, the last `most` of them. */
export function agentCommands(messages: readonly unknown[], most = 40): AgentCommand[] {
  return toolCalls(messages)
    .filter(part => runsCommand(part.toolName) && words(record(part.args).command).trim() !== '')
    .slice(-most)
    .map((part, index) => {
      const result = commandResult(part.result)
      const error = words(result.error)
      const refused = wasRefused(result)
      const running = part.result === undefined || part.result === null

      return {
        id: words(part.toolCallId) || `command-${index}`,
        command: plainCommand(words(record(part.args).command)),
        output: refused ? t.shell.panel.terminal.notAllowed : (words(result.output) || error).trimEnd(),
        running,
        failed: !running && (part.isError === true || error !== '' || (typeof result.exit_code === 'number' && result.exit_code !== 0)),
        refused
      }
    })
}

/** The vendor's program a command hands work to, as the screens name it: null for any other command.
 *  The guard decides what a hand-off may do; this only names it for the Owner. */
export function handedTo(command: string): 'Claude Code' | 'Codex' | null {
  if (/(?:^|[\s/\\"'])claude(?:\.exe|\.cmd)?["']?\s(?:.*\s)?(?:-p|--print)(?:\s|$)/s.test(command)) {
    return 'Claude Code'
  }

  return /(?:^|[\s/\\"'])codex(?:\.exe|\.cmd)?["']?\s+(?:exec|e)(?:\s|$)/.test(command) ? 'Codex' : null
}

/** The files the Agent changed with its file tools, each once, as whole paths, first changed first.
 *  A change that was refused or failed changed nothing and is not counted. */
export function changedFiles(messages: readonly unknown[]): string[] {
  const found = new Set<string>()

  for (const part of toolCalls(messages)) {
    if (!changesFiles(part.toolName) || part.isError === true || words(record(part.result).error) !== '') {
      continue
    }

    pathsChanged(part.toolName, part.args, part.result).forEach(path => found.add(path))
  }

  return [...found]
}

/** The last part of a path: the file's own name. */
export function fileName(path: string): string {
  return path.split(/[\\/]/).filter(Boolean).pop() ?? path
}
