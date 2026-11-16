export const missionControl = {
  greeting: { morning: 'Good morning', afternoon: 'Good afternoon', evening: 'Good evening' },
  summary: {
    noAgents: 'Hire your first Agent to get started.',
    needsYou: (n: number) =>
      `${n === 1 ? 'One thing needs' : n === 2 ? 'Two things need' : `${n} things need`} you. Everything else is moving.`,
    working: (n: number) => `Nothing needs you. ${n} ${n === 1 ? 'Agent is' : 'Agents are'} working.`,
    idle: 'Nothing needs you. Your Agents are idle.'
  },
  status: {
    working: (n: number) => `${n} working`,
    needsYou: 'Needs you',
    spent: (spent: string, budget: string) => `${spent} of ${budget} today`,
    spentOnly: (spent: string) => `${spent} today`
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
  missions: {
    title: 'Missions',
    later: 'Missions arrive in a later version.'
  },
  live: {
    title: 'Live',
    none: 'Nothing is happening right now.',
    working: 'Working'
  },
  composer: {
    placeholder: (name: string) => `Tell ${name} what you need…`,
    label: (name: string) => `Message to ${name}`,
    send: 'Send',
    failed: "That didn't send. Try again."
  },
  hireFirst: 'Hire your first Agent'
} as const
