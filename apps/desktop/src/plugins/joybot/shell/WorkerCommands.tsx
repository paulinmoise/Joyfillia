import { useEffect, useRef, useState } from 'react'

import { t } from '../i18n'
import { type WorkerCommands as Answer, teamApi, type TeamWorker } from '../team/api'

import { CommandLine } from './CommandLines'

const text = t.team.panes

/** How many more answers of the team's own poll (`useTeams`) a worker that no longer works is asked at: a minute.
 *  Its Task is done a little before its last commands are written down. */
const ASKS_AFTER = 12

/**
 * The commands one worker ran, in its pane (brief 363): a list to read, never a terminal. It takes no typing, and what
 * a command printed is drawn as text. It asks when the team's own poll answers (`poll` is a new object each time),
 * never more often and never while its last ask is still out. It is made anew for another worker (its `key`).
 */
export function WorkerCommands({ missionId, name, poll, worker }: { missionId: number; name: string; poll: object; worker: TeamWorker }) {
  const [shown, setShown] = useState<Answer | null>(null)
  const [unreadable, setUnreadable] = useState(false)
  /** Its asking: whether one is out, whether the pane is still on screen, and how many are left in this state. */
  const asking = useRef({ out: false, gone: false, state: '', left: 0 })
  const over = worker.copyEnded !== null || worker.status === 'done' || worker.status === 'failed' || worker.status === 'stopped'
  const state = `${worker.status}:${worker.copyEnded}`
  const awaited = shown?.onPlan === true && shown.commands.length === 0

  useEffect(() => {
    const now = asking.current
    now.gone = false

    return () => {
      now.gone = true
    }
  }, [])

  useEffect(() => {
    const now = asking.current

    if (now.state !== state) {
      now.state = state
      now.left = ASKS_AFTER
    }

    if (now.out || (worker.status !== 'running' && now.left === 0 && !awaited)) {
      return
    }

    const ask = async () => {
      now.out = true

      // An answer that does not come is one that cannot be read now: said in the pane, and asked again.
      const answer = await teamApi.commands(missionId, worker.position).catch(() => null)

      now.out = false

      if (now.gone) {
        return
      }

      setUnreadable(answer === null)

      if (answer) {
        now.left = Math.max(0, now.left - 1)
        setShown(answer)
      }
    }

    void ask()
    // eslint-disable-next-line react-hooks/exhaustive-deps -- once for each answer of the poll, and for nothing else
  }, [poll])

  const none = over ? text.ranNoCommand : shown?.onPlan ? text.noCommandYetOnPlan : text.noCommandYet

  return (
    <>
      {shown && <Lines commands={shown.commands} label={t.shell.panel.terminal.theirs(name)} none={none} />}
      {unreadable && <p className="font-sans text-caption text-on-ink-muted">{text.commandsUnreadable}</p>}
    </>
  )
}

/** The list, following its newest by its own scroll while it is at its foot: never the panes around it. */
function Lines({ commands, label, none }: { commands: Answer['commands']; label: string; none: string }) {
  const box = useRef<HTMLDivElement>(null)
  const atFoot = useRef(true)

  useEffect(() => {
    if (box.current && atFoot.current) {
      box.current.scrollTop = box.current.scrollHeight
    }
  }, [commands])

  return (
    <div
      aria-label={label}
      className="max-h-[320px] overflow-y-auto"
      onScroll={({ currentTarget: at }) => {
        atFoot.current = at.scrollHeight - at.scrollTop - at.clientHeight < 24
      }}
      ref={box}
      role="log"
    >
      {commands.length === 0 && <p className="font-sans text-caption text-on-ink-muted">{none}</p>}
      {commands.map(command => (
        <CommandLine command={command} key={command.id} />
      ))}
    </div>
  )
}
