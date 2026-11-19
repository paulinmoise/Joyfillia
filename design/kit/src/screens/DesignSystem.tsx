// A living reference for people building Joyfillia screens: every token and
// shared component on one page, at /#/design-system. It is not part of the
// product, so its wording is written here and not in src/i18n.
import { type ReactNode, useEffect, useState } from 'react'

import { AGENT_BG } from '@/components/agentColor'
import { AlertBadge, CountBadge, SectionLabel, StatusDot, Tag } from '@/components/Badge'
import { Button } from '@/components/Button'
import { PillTabs, Segmented, Toggle } from '@/components/Controls'
import { Glass, type GlassLevel } from '@/components/Glass'
import * as icons from '@/components/icons'
import { Monitor } from '@/components/Monitor'
import { Meter, SegmentBar } from '@/components/Progress'
import { SampleScreen } from '@/components/SampleScreen'
import { company, missionControl } from '@/data'
import { Mascot } from '@/mascots/Mascot'
import { MASCOT_NAMES } from '@/mascots/names'
import { Page, PageTitle } from '@/shell/Page'

const COLOURS: { group: string; note: string; tokens: string[] }[] = [
  { group: 'Canvas', note: 'The warm dotted paper and the three glows behind the glass.', tokens: ['canvas', 'canvas-dot', 'glow-peach', 'glow-lilac', 'glow-sun'] },
  { group: 'Ink', note: 'Text, and anything solid.', tokens: ['ink', 'ink-soft', 'ink-mid', 'muted', 'placeholder', 'on-ink-muted'] },
  { group: 'Signal and status', note: 'Yellow means "this needs the Owner". Nothing else is yellow.', tokens: ['signal', 'signal-deep', 'ok', 'ok-ink', 'info', 'info-deep', 'info-ink', 'stop-ink'] },
  { group: 'Quiet surfaces', note: 'Rules, empty tracks and the live-view display.', tokens: ['line', 'line-strong', 'track', 'track-soft', 'screen', 'screen-bar', 'metal-light', 'metal', 'metal-shade'] },
  { group: 'Agents', note: "One colour per Agent: its dot, its Task segment, its cursor.", tokens: ['agent-stella', 'agent-frank', 'agent-shema', 'agent-teta', 'agent-ganza', 'agent-mutoni', 'agent-kagabo', 'agent-helper'] }
]

// Class names are written out so Tailwind can see them.
const TYPE: { className: string; name: string; use: string }[] = [
  { className: 'font-display text-display font-semibold tracking-display', name: 'display · 46/54', use: 'The greeting on Mission Control' },
  { className: 'font-display text-hero font-semibold tracking-display', name: 'hero · 42/46', use: "An Agent's name on its own page" },
  { className: 'font-display text-page font-semibold tracking-display', name: 'page · 38/44', use: 'Page titles' },
  { className: 'font-display text-heading font-semibold tracking-title', name: 'heading · 26/32', use: 'A title inside a hero panel' },
  { className: 'font-display text-title-lg font-semibold', name: 'title-lg · 22/28', use: 'A large card title' },
  { className: 'font-display text-title font-semibold', name: 'title · 20/26', use: 'Card titles' },
  { className: 'text-lead', name: 'lead · 17/24', use: 'The line under the greeting' },
  { className: 'text-strong font-bold', name: 'strong · 16/22', use: 'The main figure in a card' },
  { className: 'text-body-lg font-semibold', name: 'body-lg · 15/20', use: 'Navigation, list titles' },
  { className: 'text-body', name: 'body · 14/20', use: 'Running text' },
  { className: 'text-small text-muted', name: 'small · 13/18', use: 'Supporting detail' },
  { className: 'text-caption text-muted', name: 'caption · 12/16', use: 'Times, counts' },
  { className: 'text-label font-bold tracking-label text-muted uppercase', name: 'label · 11/16', use: 'Group headings' },
  { className: 'font-mono text-micro', name: 'micro · 10/14', use: 'The smallest labels' }
]

const RADII: { className: string; name: string }[] = [
  { className: 'rounded-bar', name: 'bar · 3' },
  { className: 'rounded-tag', name: 'tag · 6' },
  { className: 'rounded-key', name: 'key · 8' },
  { className: 'rounded-tile', name: 'tile · 9' },
  { className: 'rounded-chip', name: 'chip · 10' },
  { className: 'rounded-field', name: 'field · 14' },
  { className: 'rounded-row', name: 'row · 16' },
  { className: 'rounded-group', name: 'group · 18' },
  { className: 'rounded-card', name: 'card · 20' },
  { className: 'rounded-sheet', name: 'sheet · 24' },
  { className: 'rounded-dock', name: 'dock · 26' },
  { className: 'rounded-full', name: 'full' }
]

const GLASS: { level: GlassLevel; use: string }[] = [
  { level: 'panel', use: 'The everyday card' },
  { level: 'hero', use: 'The one thing to look at first' },
  { level: 'group', use: 'A group inside another glass' },
  { level: 'field', use: 'Where the Owner types' },
  { level: 'chip', use: 'A shortcut button' }
]

export function DesignSystem() {
  return (
    <Page header={<PageTitle title="Design system" subtitle="Every colour, type size, surface and shared part the screens are built from." />}>
      <div className="flex min-h-0 flex-1 flex-col gap-3.5 overflow-y-auto pb-3 [scrollbar-width:thin]">
        <Section title="Colour">
          {COLOURS.map(set => (
            <div key={set.group} className="flex flex-col gap-2">
              <div className="flex items-baseline gap-3">
                <SectionLabel>{set.group}</SectionLabel>
                <span className="text-small text-muted">{set.note}</span>
              </div>
              <div className="flex flex-wrap gap-2.5">
                {set.tokens.map(token => (
                  <Swatch key={token} token={token} />
                ))}
              </div>
            </div>
          ))}
        </Section>

        <Section title="Type" note="Outfit for headings, Figtree for everything else, JetBrains Mono for addresses.">
          <div className="flex flex-col">
            {TYPE.map(row => (
              <div key={row.name} className="flex items-baseline gap-4 border-t border-ink/12 py-2 first:border-t-0">
                <span className="w-36 shrink-0 text-small text-muted">{row.name}</span>
                <span className={row.className}>Two things need you</span>
                <span className="ml-auto text-small text-muted">{row.use}</span>
              </div>
            ))}
          </div>
        </Section>

        <Section title="Glass" note="Five levels. At most one hero per screen.">
          <div className="grid grid-cols-5 gap-3.5">
            {GLASS.map(({ level, use }) => (
              <Glass key={level} level={level} className="flex h-28 flex-col justify-end p-3.5">
                <div className="text-body-lg font-bold">{level}</div>
                <div className="text-small text-ink-soft">{use}</div>
              </Glass>
            ))}
          </div>
        </Section>

        <Section title="Radius" note="Named by what it rounds.">
          <div className="flex flex-wrap gap-3">
            {RADII.map(radius => (
              <div key={radius.name} className="flex flex-col items-center gap-1.5">
                <div className={`size-14 border-[1.5px] border-ink bg-white/60 ${radius.className}`} />
                <span className="text-caption text-muted">{radius.name}</span>
              </div>
            ))}
          </div>
        </Section>

        <Section title="Mascots" note="The detailed drawing from 60px up, the simple one below.">
          <div className="flex flex-wrap items-end gap-5">
            {MASCOT_NAMES.map(name => (
              <div key={name} className="flex flex-col items-center gap-1.5">
                <Mascot name={name} size={92} label={name} />
                <div className="flex items-end gap-2">
                  <Mascot name={name} size={38} />
                  <Mascot name={name} size={24} />
                  <StatusDot className={AGENT_BG[name]} />
                </div>
                <span className="text-small font-semibold">{name}</span>
              </div>
            ))}
          </div>
        </Section>

        <Components />

        <Section title="Icons" note="Drawn on a 24 x 24 grid. They take the colour of the text around them.">
          <div className="flex flex-wrap gap-2.5">
            {Object.entries(icons).map(([name, Icon]) => (
              <div key={name} className="flex w-[104px] flex-col items-center gap-1.5 rounded-field bg-ink/6 px-2 py-3">
                <Icon size={20} />
                <span className="text-caption text-muted">{name.replace('Icon', '')}</span>
              </div>
            ))}
          </div>
        </Section>
      </div>
    </Page>
  )
}

function Components() {
  const [on, setOn] = useState(true)
  const [view, setView] = useState<'today' | 'plan'>('today')
  const [tab, setTab] = useState<'work' | 'about' | 'skills'>('work')

  return (
    <Section title="Parts">
      <Row label="Button">
        <Button size="sm">Approve</Button>
        <Button size="sm" variant="outline">
          Read it
        </Button>
        <Button size="md">Turn into a Mission</Button>
        <Button size="md" variant="outline">
          Open Plan
        </Button>
        <Button size="lg">Approve</Button>
        <Button size="lg" variant="outline">
          Decline
        </Button>
        <Button size="sm" disabled>
          Disabled
        </Button>
      </Row>
      <Row label="Badges and tags">
        <CountBadge>2</CountBadge>
        <CountBadge size={20}>2</CountBadge>
        <CountBadge tone="ink" size={18}>
          2
        </CountBadge>
        <AlertBadge label="Needs you" />
        <StatusDot className="bg-ok" />
        <Tag>Send outside</Tag>
        <Tag tone="signal">Conflict for Moses to settle</Tag>
        <Tag tone="quiet">GLM · Economy</Tag>
        <Tag tone="ok">Passed</Tag>
        <Tag tone="info">Reading</Tag>
        <SectionLabel>Waiting for you</SectionLabel>
      </Row>
      <Row label="Controls">
        <Toggle checked={on} onChange={setOn} label="Example switch" />
        <Toggle checked={false} onChange={() => {}} label="Locked switch" disabled />
        <Segmented
          label="Example views"
          value={view}
          onChange={setView}
          items={[
            { id: 'today', label: 'Today', icon: <icons.IconSun size={14} /> },
            { id: 'plan', label: 'Plan', icon: <icons.IconCalendar size={14} /> }
          ]}
        />
        <PillTabs
          label="Example sections"
          value={tab}
          onChange={setTab}
          items={[
            { id: 'work', label: 'Work' },
            { id: 'about', label: 'About' },
            { id: 'skills', label: 'Skills' }
          ]}
        />
      </Row>
      <Row label="Progress">
        <div className="flex w-56 flex-col gap-3">
          <Meter value={1.84} max={5} label="Example Budget" />
          <SegmentBar label="Example Mission" segments={['done', 'done', 'done', { active: 'bg-agent-frank' }, 'todo', 'todo', 'todo']} />
        </div>
      </Row>
      <Row label="Live view">
        <Monitor className="w-80">
          <SampleScreen shot={missionControl.live.shot} agent={company.agents[missionControl.live.agentId]} />
        </Monitor>
      </Row>
    </Section>
  )
}

function Section({ title, note, children }: { title: string; note?: string; children: ReactNode }) {
  return (
    <Glass className="flex shrink-0 flex-col gap-4 px-5 pt-[18px] pb-5">
      <div className="flex items-baseline gap-3">
        <h2 className="font-display text-title font-semibold">{title}</h2>
        {note && <span className="text-small text-ink-soft">{note}</span>}
      </div>
      {children}
    </Glass>
  )
}

function Row({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex items-center gap-4 border-t border-ink/12 pt-4">
      <span className="w-36 shrink-0 text-small text-muted">{label}</span>
      <div className="flex flex-wrap items-center gap-3">{children}</div>
    </div>
  )
}

function Swatch({ token }: { token: string }) {
  const variable = `--color-${token}`
  const [value, setValue] = useState('')

  // Read the value from the stylesheet so this page can never drift from tokens.css.
  useEffect(() => {
    setValue(getComputedStyle(document.documentElement).getPropertyValue(variable).trim().toUpperCase())
  }, [variable])

  return (
    <div className="flex w-[124px] flex-col gap-1.5">
      <div className="h-12 rounded-field border border-ink/12" style={{ backgroundColor: `var(${variable})` }} />
      <div className="flex flex-col">
        <span className="text-small font-semibold">{token}</span>
        <span className="font-mono text-micro text-muted">{value}</span>
      </div>
    </div>
  )
}
