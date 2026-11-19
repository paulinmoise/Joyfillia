const listed = (names: string[]) =>
  names.length <= 1 ? (names[0] ?? '') : `${names.slice(0, -1).join(', ')} and ${names[names.length - 1]}`

export const brain = {
  title: 'Brain',
  subtitle: 'What your Company knows.',
  search: {
    label: 'Search the Brain',
    placeholder: 'Search what your Company knows'
  },
  stats: {
    total: (n: number) => `${n} ${n === 1 ? 'Memory' : 'Memories'}`,
    newToday: (n: number) => `${n} new today`
  },
  list: {
    newest: 'Newest',
    found: (n: number) => `${n} found`
  },
  layers: {
    title: 'Layers',
    everything: 'Everything',
    company: 'Company memory',
    companyDetail: 'Every Agent reads it',
    /** Shown for a Memory whose Workspace is not in the list yet. */
    workspaceFallback: 'A Workspace',
    members: (names: string[]) => listed(names),
    noMembers: 'No Members yet',
    readers: (names: string[]) => `${listed(names)} can read it`,
    newWorkspace: 'New Workspace',
    edit: (name: string) => `Edit ${name}`,
    showOnly: (name: string) => `Show only ${name}`
  },
  when: {
    today: (time: string) => `Today ${time}`,
    yesterday: 'Yesterday'
  },
  who: {
    owner: 'You'
  },
  memory: {
    /** "Frank · Today 14:02". */
    meta: (who: string, when: string) => `${who} · ${when}`,
    source: {
      conversation: 'from a conversation',
      notes: "from the Agent's notes",
      owner: 'added here'
    },
    youSaid: 'You said this',
    /** An Agent's word that the Owner said it. Not the same as the Owner's own hand. */
    reported: (agent: string) => `${agent} says you said this`,
    corrected: 'corrected',
    edit: 'Edit',
    editLabel: 'The corrected Memory',
    save: 'Save',
    cancel: 'Cancel',
    move: 'Move',
    moveTo: (place: string) => `Move to ${place}`,
    delete: 'Delete'
  },
  add: {
    open: 'Add a Memory',
    title: 'Add a Memory',
    label: 'What should your Company know?',
    placeholder: 'One thing, as a full sentence',
    where: 'Where it lives',
    save: 'Add',
    cancel: 'Cancel'
  },
  deleteDialog: {
    title: 'Delete this Memory?',
    body: 'It is removed for good and cannot be brought back. Your Agents will no longer know it.',
    confirm: 'Delete for good',
    cancel: 'Keep it'
  },
  states: {
    loading: 'Opening the Brain…',
    unreachable: "The Brain can't be reached. Trying again…",
    emptyTitle: 'Nothing in the Brain yet',
    emptyBody: 'A Memory appears here when an Agent records something worth keeping, or when you add one yourself.',
    emptyLayer: 'Nothing here yet.',
    noMatch: (query: string) => `Nothing found for "${query}".`,
    problem: (time: string) => `The Brain could not save something at ${time}.`,
    failed: "That didn't work. Try again."
  },
  connection: {
    missing: (names: string[]) =>
      `${listed(names)} ${names.length === 1 ? 'is' : 'are'} not connected to the Brain yet.`
  },
  workspaceDialog: {
    newTitle: 'New Workspace',
    editTitle: (name: string) => `Edit ${name}`,
    name: 'Name',
    namePlaceholder: 'For example, Bakery',
    agents: 'Agents',
    agentsHint: 'A Member reads and writes this Workspace’s memory. A Reader only reads it.',
    role: { none: 'Not in it', member: 'Member', reader: 'Reader' },
    roleFor: (agent: string) => `${agent}'s place in this Workspace`,
    noAgents: 'Hire an Agent first, then add it here.',
    create: 'Create',
    save: 'Save',
    cancel: 'Cancel'
  }
} as const
