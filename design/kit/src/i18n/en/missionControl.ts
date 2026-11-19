export const missionControl = {
  views: { label: 'View', today: 'Today', plan: 'Plan' },
  needsYou: { title: 'Needs you', approve: 'Approve' },
  missions: {
    title: 'Missions',
    working: (n: number) => `${n} working`,
    running: (n: number) => `${n} Missions running`,
    progress: (done: number, total: number) => `${done} of ${total}`,
    progressLabel: (name: string) => `Tasks finished in ${name}`,
    upNext: 'Up next',
    queued: (n: number) => `${n} queued`
  },
  live: {
    title: 'Live and Brain',
    watch: 'Watch',
    brainToday: 'Brain today',
    brainSummary: (memories: number, conflicts: number) => `${memories} new · ${conflicts} conflicts`,
    newSkill: 'New skill.'
  },
  composer: {
    placeholder: (name: string) => `Tell ${name} what you need…`,
    label: (name: string) => `Message to ${name}`,
    chooseAgent: 'Choose who to talk to',
    chooseModel: 'Choose a model',
    speak: 'Speak instead of typing',
    send: 'Send',
    shortcuts: {
      research: 'Research an idea',
      report: 'Write a report',
      inbox: 'Answer my inbox',
      hire: 'Hire an Agent'
    }
  },
  actions: {
    approve: (title: string) => `approve “${title}”`,
    look: (title: string) => `open “${title}”`,
    watch: 'open the live view',
    send: (name: string) => `send your message to ${name}`,
    shortcut: (label: string) => `start “${label}”`,
    plan: 'show the Plan view',
    pick: 'open this picker'
  }
} as const
