import type { MascotName } from '../mascots/names'

// Written out in full so Tailwind can see every class name.
/** Background in an Agent's colour: its dot, its Task segment, its Workspace badge. */
export const AGENT_BG: Record<MascotName, string> = {
  stella: 'bg-agent-stella',
  frank: 'bg-agent-frank',
  shema: 'bg-agent-shema',
  teta: 'bg-agent-teta',
  ganza: 'bg-agent-ganza',
  mutoni: 'bg-agent-mutoni',
  kagabo: 'bg-agent-kagabo',
  helper: 'bg-agent-helper'
}

/** The same colour for filled shapes in a drawing. */
export const AGENT_FILL: Record<MascotName, string> = {
  stella: 'fill-agent-stella',
  frank: 'fill-agent-frank',
  shema: 'fill-agent-shema',
  teta: 'fill-agent-teta',
  ganza: 'fill-agent-ganza',
  mutoni: 'fill-agent-mutoni',
  kagabo: 'fill-agent-kagabo',
  helper: 'fill-agent-helper'
}

/** The same colour for outlines in a drawing. */
export const AGENT_STROKE: Record<MascotName, string> = {
  stella: 'stroke-agent-stella',
  frank: 'stroke-agent-frank',
  shema: 'stroke-agent-shema',
  teta: 'stroke-agent-teta',
  ganza: 'stroke-agent-ganza',
  mutoni: 'stroke-agent-mutoni',
  kagabo: 'stroke-agent-kagabo',
  helper: 'stroke-agent-helper'
}

/** Text that stays readable on `AGENT_BG`. */
export const AGENT_ON: Record<MascotName, string> = {
  stella: 'text-on-ink',
  frank: 'text-on-ink',
  shema: 'text-ink',
  teta: 'text-on-ink',
  ganza: 'text-ink',
  mutoni: 'text-ink',
  kagabo: 'text-ink',
  helper: 'text-ink'
}
