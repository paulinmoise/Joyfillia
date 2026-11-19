export const agentWorkspace = {
  header: {
    role: (role: string, workspace: string) => `${role} · ${workspace}`,
    state: { working: 'Working', waiting: 'Waiting for you', idle: 'Idle' },
    pause: 'Pause',
    edit: 'Edit Agent'
  },
  tabs: {
    label: 'Agent sections',
    work: 'Work',
    notes: 'Private notes',
    skills: 'Skills',
    permissions: 'Permissions',
    history: 'History',
    notBuilt: (tab: string) => `The ${tab} view is not built yet.`
  },
  noWork: (name: string) => `There is no work to show for ${name} in the sample data yet.`,
  task: {
    workingOn: (n: number, total: number) => `Working on now · Task ${n} of ${total}`,
    spent: (amount: string) => `${amount} spent on this Task`,
    mission: (name: string, lead: string) => `Mission: ${name} · led by ${lead}`,
    progressLabel: (name: string) => `Tasks finished in ${name}`,
    page: (n: number, total: number) => `Page ${n} of ${total}`,
    watch: 'Watch live',
    justDid: (name: string) => `What ${name} just did`
  },
  talk: {
    placeholder: (name: string) => `Tell ${name} what you need…`,
    label: (name: string) => `Message to ${name}`,
    send: 'Send',
    suggestions: 'Suggested messages'
  },
  about: {
    title: (name: string) => `About ${name}`,
    model: 'Model',
    budget: 'Budget today',
    budgetLabel: 'Budget spent today',
    of: (cap: string) => `of ${cap}`,
    memberOf: 'Member of',
    readerOf: 'Reader of',
    tools: 'Tools'
  },
  skills: {
    title: 'Skills',
    count: (own: number, shared: number) => `${own} of its own · ${shared} shared`,
    newSkill: 'Can use from today:',
    sharedBy: (skill: string, name: string) => `${skill}, shared by ${name}.`
  },
  finished: { title: 'Finished work' },
  actions: {
    pause: (name: string) => `pause ${name}`,
    edit: (name: string) => `open ${name}'s settings`,
    watch: 'open the live view',
    send: (name: string) => `send your message to ${name}`,
    suggestion: (message: string, name: string) => `send “${message}” to ${name}`
  }
} as const
