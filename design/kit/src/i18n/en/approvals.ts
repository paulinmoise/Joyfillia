export const approvals = {
  title: 'Approvals',
  subtitle: 'Agents stop and ask before they send anything outside, spend, delete, first use a credential, or install software.',
  waiting: { title: 'Waiting for you', listLabel: 'Approvals waiting for you' },
  earlier: { title: 'Earlier today' },
  kinds: {
    sendOutside: 'Send outside',
    overBudget: 'Over Budget',
    deleteFiles: 'Delete files',
    firstCredential: 'First credential use',
    installSoftware: 'Install software'
  },
  /** The Workspace and how long ago the Agent asked: "MenyaAI · 4 min ago". */
  meta: (workspace: string, ago: string) => `${workspace} · ${ago}`,
  decided: {
    approved: (time: string) => `Approved · ${time}`,
    declined: (time: string) => `Declined · ${time}`
  },
  detail: {
    where: (mission: string, workspace: string) => `Mission: ${mission} · Workspace: ${workspace}`,
    happens: 'What will happen if you approve',
    action: 'Action',
    page: (page: number, total: number) => `Page ${page} of ${total}`,
    review: {
      passed: (reviewer: string) => `Review by ${reviewer}: passed`,
      failed: (reviewer: string) => `Review by ${reviewer}: not passed`
    },
    approve: 'Approve',
    readFirst: 'Read it first',
    decline: 'Decline',
    ask: (name: string) => `Ask ${name} a question`
  },
  actions: {
    approve: (title: string) => `approve “${title}”`,
    readFirst: (title: string) => `open “${title}” for you to read`,
    decline: (title: string) => `decline “${title}”`,
    ask: (name: string) => `send your question to ${name}`
  }
} as const
