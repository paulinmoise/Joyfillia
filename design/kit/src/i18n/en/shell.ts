export const shell = {
  product: 'Joyfillia',
  nav: {
    label: 'Main',
    missionControl: 'Mission Control',
    agents: 'Agents',
    rooms: 'Rooms',
    approvals: 'Approvals',
    brain: 'Brain',
    brainNew: (n: number) => `${n} new`
  },
  roster: {
    label: 'Agents by Workspace',
    working: (n: number) => `${n} working`,
    needsYou: 'Needs you'
  },
  foot: {
    spentToday: 'Spent today',
    of: (cap: string) => `of ${cap}`,
    budgetMeter: "Today's spending against the daily Company Budget",
    settings: 'Settings'
  },
  status: {
    summary: (working: number, queued: number) => `${working} working · ${queued} queued`,
    approvals: 'Approvals'
  },
  sample: {
    windowTitle: 'Joyfillia · sample data',
    notice: 'These screens run on sample data. Nothing here is connected to real Agents yet.',
    notConnected: (action: string) => `Not connected yet: this would ${action}.`,
    dismiss: 'Got it'
  }
} as const
