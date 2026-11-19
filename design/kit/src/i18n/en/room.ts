export const room = {
  subtitle: 'A Room is for talking. Turn anything here into a Mission when it is ready to be done.',
  seats: (taken: number, total: number) => `${taken} of ${total} seats`,
  turnIntoMission: 'Turn into a Mission',
  conversation: 'Conversation',
  agentMeta: (role: string, time: string) => `${role} · ${time}`,
  ownerMeta: (time: string) => `You · ${time}`,
  fileRows: (name: string, rows: number) => `${name} · ${rows} rows`,
  flags: {
    conflict: (owner: string) => `Conflict for ${owner} to settle`
  },
  composer: {
    placeholder: 'Message the Room… type @ to ask one Agent',
    label: 'Message to the Room',
    mentions: 'Mention',
    mention: (name: string) => `@${name}`,
    everyone: '@everyone',
    send: 'Send'
  },
  members: {
    title: 'In this Room',
    add: 'Add an Agent',
    seatsLeft: (n: number) => (n === 1 ? '1 seat left' : `${n} seats left`)
  },
  pinned: {
    title: 'Pinned',
    finishLine: 'Finish line.'
  },
  decided: {
    title: 'Decided here',
    savedTo: (workspace: string) => `Decisions are saved to the ${workspace} Workspace memory.`
  },
  actions: {
    mission: 'turn this Room into a Mission',
    send: 'send your message to the Room',
    add: 'add an Agent to this Room',
    open: (name: string) => `open ${name}`
  }
} as const
