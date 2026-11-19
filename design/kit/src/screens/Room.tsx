import { type FormEvent, type ReactNode, useRef, useState } from 'react'

import { AGENT_BG } from '@/components/agentColor'
import { StatusDot } from '@/components/Badge'
import { Button } from '@/components/Button'
import { Glass } from '@/components/Glass'
import { IconArrowUp, IconDoc, IconPlus } from '@/components/icons'
import { type AgentId, company, room as data, type RoomFile, type RoomMessage } from '@/data'
import { t } from '@/i18n'
import { cn } from '@/lib/cn'
import { Mascot } from '@/mascots/Mascot'
import { Page } from '@/shell/Page'
import { useSample } from '@/shell/sample'

const text = t.room

export function Room() {
  const { notConnected } = useSample()

  return (
    <Page
      header={<RoomHeader />}
      actions={
        <Button size="md" onClick={() => notConnected(text.actions.mission)}>
          {text.turnIntoMission}
        </Button>
      }
      className="gap-3.5"
    >
      <Glass
        level="hero"
        className="flex min-w-0 flex-1 basis-0 flex-col justify-between gap-3.5 pt-5 pr-5 pb-3.5 pl-[22px]"
      >
        <Conversation />
        <Composer />
      </Glass>

      <div className="flex min-h-0 w-[316px] shrink-0 flex-col gap-3.5">
        <Members />
        <Pinned />
        <Decided />
      </div>
    </Page>
  )
}

function CardTitle({ children }: { children: ReactNode }) {
  return <h2 className="font-display text-title font-semibold">{children}</h2>
}

function RoomHeader() {
  return (
    <div className="flex min-w-0 flex-col gap-0.5">
      <div className="flex items-center gap-3.5">
        <h1 className="truncate font-display text-page font-semibold tracking-display">{data.name}</h1>
        <div className="flex shrink-0 items-center">
          {data.members.map(member => {
            const agent = company.agents[member.agentId]

            // The mascots overlap: each is 32px wide but takes 26px of the row.
            return (
              <Mascot key={agent.id} name={agent.mascot} size={32} label={agent.name} className="-mr-1.5 last:mr-0" />
            )
          })}
        </div>
        <div className="shrink-0 text-small whitespace-nowrap text-ink-soft">
          {text.seats(data.members.length, data.seats)}
        </div>
      </div>
      <p className="text-body-lg leading-[22px] text-ink-soft">{text.subtitle}</p>
    </div>
  )
}

function Conversation() {
  return (
    <ul aria-label={text.conversation} className="flex min-h-0 flex-1 flex-col gap-4 overflow-y-auto">
      {data.messages.map(message => (
        <li key={message.id}>
          {message.author.kind === 'owner' ? (
            <OwnerMessage message={message} />
          ) : (
            <AgentMessage message={message} agentId={message.author.agentId} />
          )}
        </li>
      ))}
    </ul>
  )
}

function AgentMessage({ message, agentId }: { message: RoomMessage; agentId: AgentId }) {
  const agent = company.agents[agentId]
  const hasExtra = Boolean(message.attachment || message.flag)

  return (
    <div className="flex items-start gap-3">
      <Mascot name={agent.mascot} size={40} />
      <div className={cn('flex min-w-0 flex-1 flex-col', hasExtra ? 'gap-1.5' : 'gap-[3px]')}>
        <div className="flex items-baseline gap-2">
          <span className="text-body font-bold">{agent.name}</span>
          <span className="text-small text-ink-soft">{text.agentMeta(agent.role, message.time)}</span>
        </div>
        <p className="text-body-lg leading-[22px]">{message.text}</p>
        {message.attachment && (
          <div className="flex">
            <FileChip file={message.attachment} className="bg-white/70" />
          </div>
        )}
        {message.flag === 'conflict' && (
          <div className="flex">
            <span className="rounded-[12px] bg-signal px-3 py-1 text-small font-bold">
              {text.flags.conflict(company.owner.name)}
            </span>
          </div>
        )}
      </div>
    </div>
  )
}

function OwnerMessage({ message }: { message: RoomMessage }) {
  return (
    <div className="flex justify-end">
      <div className="flex max-w-[520px] flex-col gap-[3px] rounded-group rounded-br-[4px] bg-ink px-4 py-3">
        <span className="text-small text-on-ink-muted">{text.ownerMeta(message.time)}</span>
        <p className="text-body-lg leading-[22px] text-on-ink">{message.text}</p>
      </div>
    </div>
  )
}

function FileChip({ file, className }: { file: RoomFile; className?: string }) {
  const { notConnected } = useSample()

  return (
    <button
      type="button"
      onClick={() => notConnected(text.actions.open(file.name))}
      className={cn(
        'flex min-w-0 items-center gap-2 rounded-[12px] py-1.5 pr-3 pl-2.5 text-small font-semibold hover:bg-white',
        className
      )}
    >
      <IconDoc size={16} strokeWidth={1.8} />
      <span className="truncate">{file.rows === undefined ? file.name : text.fileRows(file.name, file.rows)}</span>
    </button>
  )
}

function Composer() {
  const { notConnected } = useSample()
  const [message, setMessage] = useState('')
  const input = useRef<HTMLInputElement>(null)

  const mentions = [
    ...data.quickMentions.map(id => text.composer.mention(company.agents[id].name)),
    text.composer.everyone
  ]

  const insert = (mention: string) => {
    setMessage(current => `${current}${current && !current.endsWith(' ') ? ' ' : ''}${mention} `)
    input.current?.focus()
  }

  const send = (event: FormEvent) => {
    event.preventDefault()

    if (message.trim()) {
      notConnected(text.actions.send)
    }
  }

  return (
    <form
      onSubmit={send}
      className="glass-field flex h-[92px] shrink-0 flex-col justify-between rounded-group pt-4 pr-2.5 pb-2.5 pl-[18px]"
    >
      <input
        ref={input}
        value={message}
        onChange={event => setMessage(event.target.value)}
        placeholder={text.composer.placeholder}
        aria-label={text.composer.label}
        className="w-full bg-transparent pr-2 text-body-lg leading-[22px] outline-none"
      />
      <div className="flex items-center justify-between">
        <div role="group" aria-label={text.composer.mentions} className="flex gap-1.5">
          {mentions.map(mention => (
            <button
              key={mention}
              type="button"
              onClick={() => insert(mention)}
              className="rounded-full bg-ink/6 px-2.5 py-[3px] text-small font-bold hover:bg-ink/12"
            >
              {mention}
            </button>
          ))}
        </div>
        <button
          type="submit"
          aria-label={text.composer.send}
          disabled={!message.trim()}
          className="flex size-8 shrink-0 items-center justify-center rounded-full bg-ink text-on-ink hover:bg-ink-soft disabled:cursor-default"
        >
          <IconArrowUp size={16} strokeWidth={2.4} />
        </button>
      </div>
    </form>
  )
}

function Members() {
  const { notConnected } = useSample()
  const seatsLeft = data.seats - data.members.length

  return (
    <Glass className="flex shrink-0 flex-col px-5 pt-[18px] pb-3">
      <div className="pb-2">
        <CardTitle>{text.members.title}</CardTitle>
      </div>
      <ul>
        {data.members.map(member => {
          const agent = company.agents[member.agentId]

          return (
            <li key={agent.id} className="flex items-center gap-2.5 border-t border-ink/12 py-2">
              <StatusDot className={cn('size-[9px]', AGENT_BG[agent.mascot])} />
              <span className="w-[58px] shrink-0 text-body font-bold">{agent.name}</span>
              <span className="min-w-0 flex-1 text-small leading-5 text-ink-soft">{member.doing}</span>
            </li>
          )
        })}
      </ul>
      <button
        type="button"
        disabled={seatsLeft <= 0}
        onClick={() => notConnected(text.actions.add)}
        className="flex items-center gap-2 border-t border-ink/12 pt-2.5 pb-1 text-left disabled:cursor-not-allowed disabled:opacity-40"
      >
        <IconPlus size={16} strokeWidth={2.2} />
        <span className="text-body font-bold">{text.members.add}</span>
        <span className="text-small leading-5 text-ink-soft">{text.members.seatsLeft(seatsLeft)}</span>
      </button>
    </Glass>
  )
}

function Pinned() {
  return (
    <Glass className="flex shrink-0 flex-col gap-2 px-5 pt-[18px] pb-4">
      <CardTitle>{text.pinned.title}</CardTitle>
      <p className="text-body">
        <span className="font-bold">{text.pinned.finishLine}</span> {data.pinned.finishLine}
      </p>
      {data.pinned.files.map(file => (
        <div key={file.name} className="flex">
          <FileChip file={file} className="bg-white/60" />
        </div>
      ))}
    </Glass>
  )
}

function Decided() {
  const workspace = company.workspaces.find(item => item.id === data.workspaceId)

  return (
    <Glass className="flex min-h-0 flex-1 basis-0 flex-col gap-2 overflow-y-auto px-5 pt-[18px] pb-4">
      <CardTitle>{text.decided.title}</CardTitle>
      <ul className="flex flex-col gap-2">
        {data.decisions.map(decision => (
          <li key={decision.id} className="flex items-start gap-2">
            <span className="mt-[7px] size-1.5 shrink-0 rounded-full bg-ink" />
            <span className="flex-1 text-body">{decision.text}</span>
          </li>
        ))}
      </ul>
      {workspace && <p className="pt-1 text-small text-ink-soft">{text.decided.savedTo(workspace.name)}</p>}
    </Glass>
  )
}
