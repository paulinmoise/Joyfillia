import { type ReactNode, useState } from 'react'

import { Tag } from '@/components/Badge'
import { Button } from '@/components/Button'
import { Glass } from '@/components/Glass'
import { IconSearch } from '@/components/icons'
import { brain as data, company, type Memory, type MemoryLayer, type Recorder } from '@/data'
import { t } from '@/i18n'
import { cn } from '@/lib/cn'
import { Mascot } from '@/mascots/Mascot'
import type { MascotName } from '@/mascots/names'
import { Page, PageTitle } from '@/shell/Page'
import { useSample } from '@/shell/sample'

const text = t.brain

const workspaceTotal = data.layers.workspaces.reduce((sum, workspace) => sum + workspace.count, 0)
const memoryTotal = data.layers.company + workspaceTotal + data.layers.private

// A Workspace's tag borrows the colour of its letter badge.
const WORKSPACE_TAG: Record<MascotName | 'ink', string> = {
  ink: 'bg-ink/10 text-ink',
  stella: 'bg-agent-stella/22 text-ink',
  frank: 'bg-info/22 text-info-ink',
  shema: 'bg-agent-shema/26 text-ok-ink',
  teta: 'bg-agent-teta/22 text-ink',
  ganza: 'bg-agent-ganza/22 text-ink',
  mutoni: 'bg-agent-mutoni/32 text-stop-ink',
  kagabo: 'bg-agent-kagabo/26 text-ink',
  helper: 'bg-agent-helper/40 text-ink'
}

function workspaceOf(id: string | undefined) {
  return company.workspaces.find(workspace => workspace.id === id)
}

function timeOf(iso: string) {
  return iso.slice(11, 16)
}

function recorderName(recorder: Recorder) {
  return recorder.kind === 'owner' ? company.owner.name : company.agents[recorder.agentId].name
}

export function Brain() {
  const { notConnected } = useSample()
  const [query, setQuery] = useState('')
  const [layer, setLayer] = useState<MemoryLayer | null>(null)

  const needle = query.trim().toLowerCase()
  const memories = data.newToday.filter(
    memory => (!layer || memory.layer === layer) && memory.text.toLowerCase().includes(needle)
  )

  return (
    <Page header={<PageTitle title={text.title} subtitle={text.subtitle} />} className="flex-col gap-3.5">
      <div className="flex shrink-0 items-center gap-2.5">
        <label className="glass-field flex h-12 min-w-0 flex-1 items-center gap-2.5 rounded-sheet pr-[18px] pl-4">
          <IconSearch strokeWidth={2} className="text-ink" />
          <input
            type="search"
            value={query}
            onChange={event => setQuery(event.target.value)}
            placeholder={text.search.placeholder}
            aria-label={text.search.label}
            className="min-w-0 flex-1 bg-transparent text-body-lg leading-[22px] outline-none"
          />
        </label>
        <StatButton onClick={() => notConnected(text.actions.total)}>{text.stats.total(memoryTotal)}</StatButton>
        <StatButton onClick={() => notConnected(text.actions.newToday)}>
          {text.stats.newToday(data.newTodayCount)}
        </StatButton>
        <button
          type="button"
          onClick={() => notConnected(text.actions.conflicts)}
          className="shrink-0 rounded-sheet border-[1.5px] border-signal bg-signal px-4 py-[13px] text-body font-extrabold whitespace-nowrap hover:brightness-95"
        >
          {text.stats.conflicts(data.conflicts.total)}
        </button>
      </div>

      <div className="flex min-h-0 flex-1 gap-3.5">
        <div className="flex min-h-0 min-w-0 flex-1 basis-0 flex-col gap-3.5">
          <ConflictCard />
          <NewToday memories={memories} />
        </div>

        <div className="flex min-h-0 w-[328px] shrink-0 flex-col gap-3.5">
          <Layers value={layer} onChange={setLayer} />
          <AutoWiki />
          <Vault />
        </div>
      </div>
    </Page>
  )
}

function CardTitle({ children }: { children: ReactNode }) {
  return <h2 className="font-display text-title font-semibold">{children}</h2>
}

function StatButton({ children, onClick }: { children: ReactNode; onClick: () => void }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className="glass shrink-0 rounded-sheet px-4 py-[13px] text-body font-bold whitespace-nowrap hover:bg-white/40"
    >
      {children}
    </button>
  )
}

function ConflictCard() {
  const { notConnected } = useSample()
  const { current, total } = data.conflicts

  return (
    <Glass level="hero" className="flex shrink-0 flex-col gap-3.5 px-[22px] py-5">
      <div className="flex items-baseline justify-between gap-3">
        <h2 className="font-display text-title-lg font-semibold">{text.conflict.title}</h2>
        <div className="text-small text-ink-soft">{text.conflict.position(1, total)}</div>
      </div>
      <div className="flex gap-3">
        <ConflictSide memory={current.first} />
        <ConflictSide memory={current.second} />
      </div>
      <div className="flex items-center gap-2">
        <Button size="md" onClick={() => notConnected(text.actions.keepBoth)}>
          {text.conflict.keepBoth}
        </Button>
        <Button size="md" variant="outline" onClick={() => notConnected(text.actions.keepFirst)}>
          {text.conflict.keepFirst}
        </Button>
        <Button size="md" variant="outline" onClick={() => notConnected(text.actions.keepSecond)}>
          {text.conflict.keepSecond}
        </Button>
        <div className="flex min-w-0 flex-1 justify-end">
          <button
            type="button"
            onClick={() => notConnected(text.actions.write)}
            className="text-body font-bold underline decoration-1"
          >
            {text.conflict.write}
          </button>
        </div>
      </div>
    </Glass>
  )
}

function ConflictSide({ memory }: { memory: Memory }) {
  const { recordedBy } = memory

  return (
    <div className="flex min-w-0 flex-1 basis-0 flex-col gap-2 rounded-row bg-white/65 px-4 py-3.5">
      <div className="text-strong leading-[23px] font-bold">{memory.text}</div>
      <div className="flex items-center gap-2">
        {recordedBy.kind === 'agent' && <Mascot name={company.agents[recordedBy.agentId].mascot} size={24} />}
        <div className="min-w-0 text-small text-ink-soft">
          {text.meta(recorderName(memory.recordedBy), memory.source, text.todayAt(timeOf(memory.recordedAt)))}
        </div>
      </div>
    </div>
  )
}

function NewToday({ memories }: { memories: Memory[] }) {
  return (
    <Glass className="flex min-h-0 flex-1 basis-0 flex-col px-[22px] pt-[18px] pb-2.5">
      <div className="flex shrink-0 items-baseline justify-between gap-3 pb-2">
        <CardTitle>{text.newToday.title}</CardTitle>
        <div className="text-small text-ink-soft">{text.newToday.summary(data.newTodayCount)}</div>
      </div>
      {memories.length === 0 ? (
        <p className="border-t border-ink/12 py-[11px] text-body text-ink-soft">{text.newToday.noMatch}</p>
      ) : (
        <ul className="min-h-0 overflow-y-auto">
          {memories.map(memory => (
            <MemoryRow key={memory.id} memory={memory} />
          ))}
        </ul>
      )}
    </Glass>
  )
}

function MemoryRow({ memory }: { memory: Memory }) {
  return (
    <li className="flex items-center gap-3.5 border-t border-ink/12 py-[11px]">
      <div className="flex min-w-0 flex-1 flex-col gap-0.5">
        <div className="text-body-lg leading-[21px] font-semibold">{memory.text}</div>
        <div className="text-small text-ink-soft">
          {text.meta(recorderName(memory.recordedBy), memory.source, timeOf(memory.recordedAt))}
        </div>
      </div>
      <LayerTag memory={memory} />
    </li>
  )
}

function LayerTag({ memory }: { memory: Memory }) {
  const workspace = memory.layer === 'workspace' ? workspaceOf(memory.workspaceId) : undefined
  const label = workspace?.name ?? text.layers[memory.layer === 'private' ? 'private' : 'company'].tag

  return (
    <Tag tone="quiet" className={cn('rounded-full px-[11px] py-[3px]', WORKSPACE_TAG[workspace?.badge ?? 'ink'])}>
      {label}
    </Tag>
  )
}

function Layers({ value, onChange }: { value: MemoryLayer | null; onChange: (layer: MemoryLayer | null) => void }) {
  const workspaceDetail = data.layers.workspaces
    .map(({ workspaceId, count }) => text.layers.workspaceCount(workspaceOf(workspaceId)?.name ?? workspaceId, count))
    .join(' · ')

  const rows: { id: MemoryLayer; name: string; detail: string; count: number }[] = [
    { id: 'company', name: text.layers.company.name, detail: text.layers.company.detail, count: data.layers.company },
    { id: 'workspace', name: text.layers.workspace.name, detail: workspaceDetail, count: workspaceTotal },
    { id: 'private', name: text.layers.private.name, detail: text.layers.private.detail, count: data.layers.private }
  ]

  return (
    <Glass className="flex shrink-0 flex-col px-5 pt-[18px] pb-2.5">
      <div className="pb-2">
        <CardTitle>{text.layers.title}</CardTitle>
      </div>
      <ul>
        {rows.map(row => {
          const pressed = value === row.id

          return (
            <li key={row.id} className="border-t border-ink/12">
              <button
                type="button"
                aria-pressed={pressed}
                title={text.layers.filterHint}
                onClick={() => onChange(pressed ? null : row.id)}
                className={cn(
                  '-mx-2 flex w-[calc(100%+16px)] items-center gap-3 rounded-tile px-2 py-2.5 text-left hover:bg-white/30',
                  pressed && 'bg-white/60 hover:bg-white/60'
                )}
              >
                <span className="flex min-w-0 flex-1 flex-col gap-px">
                  <span className="text-body-lg font-bold">{row.name}</span>
                  <span className="text-small text-ink-soft">{row.detail}</span>
                </span>
                <span className="font-display text-title-lg leading-[26px] font-semibold">
                  {text.layers.count(row.count)}
                </span>
              </button>
            </li>
          )
        })}
      </ul>
    </Glass>
  )
}

function AutoWiki() {
  const { notConnected } = useSample()

  return (
    <Glass className="flex shrink-0 flex-col px-5 pt-[18px] pb-3">
      <div className="flex items-baseline justify-between gap-3 pb-2">
        <CardTitle>{text.autoWiki.title}</CardTitle>
        <div className="text-small text-ink-soft">{text.autoWiki.hint}</div>
      </div>
      <ul>
        {data.autoWiki.map(page => (
          <li key={page.id} className="flex justify-between gap-3 border-t border-ink/12 py-[9px]">
            <button
              type="button"
              onClick={() => notConnected(text.actions.openPage(page.title))}
              className="min-w-0 truncate text-left text-body font-semibold hover:underline"
            >
              {page.title}
            </button>
            <span className="shrink-0 text-small leading-5 text-ink-soft">
              {text.autoWiki.updated(page.updatedOn, data.today)}
            </span>
          </li>
        ))}
      </ul>
    </Glass>
  )
}

function Vault() {
  const { notConnected } = useSample()

  return (
    <Glass className="flex min-h-0 flex-1 basis-0 flex-col gap-2 overflow-y-auto px-5 pt-[18px] pb-4">
      <CardTitle>{text.vault.title}</CardTitle>
      <p className="text-body">{text.vault.body}</p>
      <div className="pt-0.5">
        <button
          type="button"
          onClick={() => notConnected(text.actions.delete)}
          className="text-body font-bold underline decoration-1"
        >
          {text.vault.delete}
        </button>
      </div>
    </Glass>
  )
}
