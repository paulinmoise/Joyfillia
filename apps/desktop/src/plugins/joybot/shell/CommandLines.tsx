import { useEffect, useRef } from 'react'

import { t } from '../i18n'
import { type AgentCommand, handedTo } from '../work'

import type { PanelAgent } from './ToolPanel'

const text = t.shell.panel

/** The commands themselves, following the newest as a terminal does. */
export function CommandLines({ agent, commands }: { agent: PanelAgent; commands: AgentCommand[] }) {
  const foot = useRef<HTMLDivElement>(null)
  const last = commands.at(-1)
  const lastKey = last ? `${last.id}:${last.running}:${last.output.length}` : ''

  useEffect(() => {
    foot.current?.scrollIntoView?.({ block: 'end' })
  }, [lastKey])

  return (
    <>
      {commands.length === 0 && <p className="font-sans text-on-ink-muted">{text.terminal.none(agent.name)}</p>}
      {commands.map(command => (
        <CommandLine command={command} key={command.id} />
      ))}
      <div ref={foot} />
    </>
  )
}

/** One command and what it printed, as text: the Boss's in its own pane, and a worker's in its (brief 363). */
export function CommandLine({ command }: { command: AgentCommand }) {
  const program = handedTo(command.command)

  return (
    <div className="pb-1.5">
      {program && <p className="pt-1 font-sans text-caption font-bold text-on-ink-muted">{text.terminal.handoff(program)}</p>}
      <p className="break-all whitespace-pre-wrap">
        <span className="text-on-ink-muted">$ </span>
        {command.command}
        {command.running && <span className="ml-2 font-sans text-caption font-bold text-on-ink-muted">{text.terminal.running}</span>}
        {command.failed && (
          <span className="ml-2 rounded-tag bg-white/16 px-1.5 font-sans text-caption font-bold">{command.refused ? text.terminal.refused : text.terminal.failed}</span>
        )}
      </p>
      {command.output && <pre className="max-h-[168px] overflow-y-auto break-all whitespace-pre-wrap text-on-ink-muted">{command.output}</pre>}
    </div>
  )
}
