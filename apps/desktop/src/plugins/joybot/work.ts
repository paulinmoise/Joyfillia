// What an Agent did in the conversation on screen, read from the messages the engine's app holds:
// the commands it ran, and the files it changed. Pure functions only.

/** One command an Agent ran in the terminal, or is running. */
export interface AgentCommand {
  id: string
  command: string
  /** What the command printed. '' while it runs, and for one that printed nothing. */
  output: string
  running: boolean
  /** It ended with an error, or was not let through. */
  failed: boolean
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
      const result = record(part.result)
      const refused = words(result.error)
      const running = part.result === undefined || part.result === null

      return {
        id: words(part.toolCallId) || `command-${index}`,
        command: plainCommand(words(record(part.args).command)),
        output: (words(result.output) || refused).trimEnd(),
        running,
        failed: !running && (part.isError === true || refused !== '' || (typeof result.exit_code === 'number' && result.exit_code !== 0))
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
