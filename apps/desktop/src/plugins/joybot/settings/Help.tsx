// Help in Settings: memory in use, and a report to copy (stage 7, phase 5). The add-on owns both
// (`health.py`, `GET /health/memory` and `GET /health/report`): which processes are whose, every field
// of the report, which log lines join it. This screen reads its answers, words the memory line, shows
// the report with log lines in full before it is copied, and copies exactly what it showed.
import { useEffect, useId, useMemo, useState } from 'react'

import type { JoyAgent } from '../agents'
import { call } from '../brain/api'
import { t } from '../i18n'
import { cn } from '../ui/cn'
import { Button } from '../ui/components/Button'
import { Glass } from '../ui/components/Glass'

const text = t.settings.help


/** Bytes; null is "not read". */
export interface Memory {
  app: null | number
  engine: null | number
  /** The Agents at work, by id. */
  agents: { id: string; bytes: null | number }[]
  inUse: null | number
  total: null | number
}

export interface Report {
  /** Exactly what is shown and copied. */
  text: string
  logLines: number
  /** Why log lines were left out, in the add-on's words. */
  leftOut: string[]
}

const isFigure = (value: unknown): value is null | number =>
  value === null || (typeof value === 'number' && Number.isFinite(value) && value >= 0)

export function toMemory(wire: unknown): Memory | null {
  if (typeof wire !== 'object' || wire === null) {
    return null
  }

  const { app, engine, agents, in_use: inUse, total } = wire as Record<string, unknown>

  if (![app, engine, inUse, total].every(isFigure) || !Array.isArray(agents)) {
    return null
  }

  const read = agents.map(agent =>
    typeof agent === 'object' && agent !== null && typeof agent.id === 'string' && isFigure(agent.bytes)
      ? { id: agent.id as string, bytes: agent.bytes as null | number }
      : null
  )

  if (read.some(agent => agent === null)) {
    return null
  }

  return {
    app: app as null | number,
    engine: engine as null | number,
    agents: read as Memory['agents'],
    inUse: inUse as null | number,
    total: total as null | number
  }
}

export function toReport(wire: unknown): Report | null {
  if (typeof wire !== 'object' || wire === null) {
    return null
  }

  const { text: body, log_lines: logLines, left_out: leftOut } = wire as Record<string, unknown>

  if (
    typeof body !== 'string' ||
    !body ||
    typeof logLines !== 'number' ||
    !Array.isArray(leftOut) ||
    !leftOut.every(line => typeof line === 'string')
  ) {
    return null
  }

  return { text: body, logLines, leftOut: leftOut as string[] }
}

/** Memory in use, or null when it cannot be had. Never throws. */
export async function askMemory(): Promise<Memory | null> {
  try {
    return toMemory(await call<unknown>('/health/memory'))
  } catch {
    return null
  }
}

/** The report, with log lines only when the Owner pressed for them; null when it cannot be made. */
export async function askReport(logs: boolean): Promise<Report | null> {
  try {
    return toReport(await call<unknown>(logs ? '/health/report?logs=true' : '/health/report'))
  } catch {
    return null
  }
}

/** "820 MB", "1.8 GB", or "not read". Counted in units of 1024, as the add-on's report does. */
export function size(bytes: null | number): string {
  if (bytes === null) {
    return text.notRead
  }

  if (bytes >= 1024 ** 3) {
    return `${(bytes / 1024 ** 3).toFixed(1).replace(/\.0$/, '')} GB`
  }

  return `${Math.round(bytes / 1024 ** 2)} MB`
}

/** The design's memory line. An Agent the screens do not know is named by its id. */
export function memoryLine(memory: Memory, names: ReadonlyMap<string, string>): string {
  return text.memory(
    size(memory.app),
    size(memory.engine),
    memory.agents.map(agent => ({ name: names.get(agent.id) ?? agent.id, size: size(agent.bytes) })),
    size(memory.inUse),
    memory.total === null ? null : size(memory.total)
  )
}

type Note = { failed: boolean; words: string } | null

/** Copies exactly `words`; the sentence for the Owner either way. */
async function copied(words: string, done: string): Promise<Note> {
  try {
    await navigator.clipboard.writeText(words)

    return { failed: false, words: done }
  } catch {
    return { failed: true, words: text.notCopied }
  }
}

/** The Help card. `agents` names the Agents at work; an unknown one is shown by its id. */
export function Help({ agents }: { agents: readonly Pick<JoyAgent, 'id' | 'name'>[] }) {
  const titleId = useId()
  const shownId = useId()
  const names = useMemo(() => new Map(agents.map(agent => [agent.id, agent.name])), [agents])
  const [memory, setMemory] = useState<'reading' | Memory | null>('reading')
  const [busy, setBusy] = useState(false)
  const [note, setNote] = useState<Note>(null)
  const [withLogs, setWithLogs] = useState<null | Report>(null)

  useEffect(() => {
    let live = true

    void askMemory().then(next => live && setMemory(next))

    return () => {
      live = false
    }
  }, [])

  async function copyPlain() {
    setBusy(true)
    setNote(null)
    setWithLogs(null)
    const report = await askReport(false)
    setNote(report ? await copied(report.text, text.copied) : { failed: true, words: text.failed })
    setBusy(false)
  }

  async function addLogs() {
    setBusy(true)
    setNote(null)
    const report = await askReport(true)
    setWithLogs(report)
    setNote(report ? null : { failed: true, words: text.failed })
    setBusy(false)
  }

  async function copyWithLogs(report: Report) {
    setBusy(true)
    setNote(await copied(report.text, text.copiedWithLogs))
    setBusy(false)
  }

  return (
    <Glass aria-labelledby={titleId} className="flex shrink-0 flex-col gap-3 px-[22px] pt-5 pb-[18px]" level="panel" role="region">
      <h2 className="font-display text-title-lg font-semibold tracking-title" id={titleId}>
        {text.title}
      </h2>
      <p className="text-body-lg font-semibold" role="status">
        {memory === 'reading' ? text.reading : memory ? memoryLine(memory, names) : text.memoryUnknown}
      </p>
      <p className="text-body text-ink-soft">{text.note}</p>
      <div className="flex flex-wrap items-center gap-2">
        <Button disabled={busy} onClick={() => void copyPlain()} variant="outline">
          {text.copy}
        </Button>
        {!withLogs && (
          <Button disabled={busy} onClick={() => void addLogs()} variant="outline">
            {text.addLogs}
          </Button>
        )}
      </div>
      {withLogs && (
        <div className="flex flex-col gap-2 border-t border-ink/12 pt-3">
          <h3 className="text-body font-bold" id={shownId}>
            {text.logsTitle}
          </h3>
          <p className="text-small text-ink-soft">{text.logsNote}</p>
          <pre
            aria-labelledby={shownId}
            className="max-h-72 overflow-auto rounded-field bg-ink/6 p-3 font-mono text-small whitespace-pre-wrap break-all"
            tabIndex={0}
          >
            {withLogs.text}
          </pre>
          {withLogs.leftOut.length > 0 && (
            <div className="flex flex-col gap-1">
              <span className="text-small font-bold">{text.leftOut}</span>
              <ul className="flex flex-col gap-0.5">
                {withLogs.leftOut.map(sentence => (
                  <li className="text-small text-ink-soft" key={sentence}>
                    {sentence}
                  </li>
                ))}
              </ul>
            </div>
          )}
          <div className="flex flex-wrap items-center gap-2">
            <Button disabled={busy} onClick={() => void copyWithLogs(withLogs)}>
              {text.copyThis}
            </Button>
            <Button
              disabled={busy}
              onClick={() => {
                setWithLogs(null)
                setNote(null)
              }}
              variant="outline"
            >
              {text.leaveOut}
            </Button>
          </div>
        </div>
      )}
      {note && (
        <p className={cn('text-small font-semibold', note.failed ? 'text-stop-ink' : 'text-ink-soft')} role={note.failed ? 'alert' : 'status'}>
          {note.words}
        </p>
      )}
    </Glass>
  )
}
