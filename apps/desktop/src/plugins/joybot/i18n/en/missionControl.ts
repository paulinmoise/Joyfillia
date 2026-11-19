export const missionControl = {
  greeting: { morning: 'Good morning', afternoon: 'Good afternoon', evening: 'Good evening' },
  summary: {
    noAgents: 'Hire your first Agent to get started.',
    needsYou: (n: number) =>
      `${n === 1 ? 'One thing needs' : n === 2 ? 'Two things need' : `${n} things need`} you. Everything else is moving.`,
    working: (n: number) => `Nothing needs you. ${n} ${n === 1 ? 'Agent is' : 'Agents are'} working.`,
    idle: 'Nothing needs you. Your Agents are idle.'
  },
  needsYou: {
    title: 'Needs you',
    waiting: (name: string) => `${name} is waiting for you`,
    asks: (name: string) => `${name} wants to send this`,
    approve: 'Approve',
    decline: 'Decline',
    read: 'Read it first',
    changeBudgets: 'Change Budgets',
    open: 'Open conversation',
    none: 'Nothing is waiting for you.'
  },
  workspaces: {
    title: 'Workspaces',
    none: 'No Workspaces yet.',
    add: 'New',
    addLabel: 'New Workspace',
    agents: (n: number) => (n === 0 ? 'No Agents yet' : n === 1 ? '1 Agent' : `${n} Agents`),
    waits: (name: string) => `${name} waits for you`,
    atWork: (name: string) => `${name} is at work`,
    /** For the screen reader, on the row that shows a Workspace in the list. */
    show: (name: string) => `Show ${name} in the list`,
    spentToday: (amount: string) => `${amount} spent today`
  },
  composer: {
    placeholder: (name: string) => `Tell ${name} what you need…`,
    label: (name: string) => `Message to ${name}`,
    send: 'Send',
    failed: "That didn't send. Try again."
  },
  /** Under the box: a start that puts its first words in the box, for the Owner to finish. */
  starters: {
    label: 'Ways to start',
    research: { label: 'Research an idea', words: 'Research this idea for me: ' },
    page: { label: 'Build a page', words: 'Build a page for ' },
    hire: 'Hire an Agent'
  },
  hireFirst: 'Hire your first Agent'
} as const
