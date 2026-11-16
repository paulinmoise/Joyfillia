export const shell = {
  product: 'GwizaBot',
  nav: {
    label: 'Main',
    missionControl: 'Mission Control',
    approvals: 'Approvals',
    waiting: (n: number) => `${n} waiting for you`,
    brain: 'Brain',
    settings: 'Settings'
  },
  roster: {
    label: 'Agents by Workspace',
    /** The group for Agents that belong to the whole Company, not one Workspace. */
    company: 'Company',
    working: (n: number) => `${n} working`,
    needsYou: 'Needs you',
    /** Under the name of an Agent that wants to send something outside the Company. */
    asking: 'Waiting for your Approval',
    chiefOfStaff: { name: 'Gwiza', role: 'Chief of Staff' },
    starting: 'Starting your Agents…',
    lost: "Can't reach your Agents. Trying again…",
    none: 'No Agents yet',
    hireFirst: 'Hire your first Agent',
    hire: 'Hire an Agent',
    openFailed: "Couldn't open this conversation"
  },
  foot: {
    owner: 'You'
  }
} as const
