export const settings = {
  title: 'Settings',
  subtitle: 'This Company lives on this PC. Nothing here leaves it unless you publish it.',
  sections: {
    label: 'Settings sections',
    models: 'Models and keys',
    budgets: 'Budgets',
    approvals: 'Approval rules',
    brain: 'Brain',
    email: 'Email and browsing',
    pc: 'This PC',
    about: 'About'
  },
  models: {
    title: 'Models and keys',
    aside: 'You bring your own accounts',
    apiKey: 'API key',
    usedByDefault: 'used by default for every Agent',
    endsIn: (ending: string) => `ends in ${ending}`,
    notAdded: 'not added',
    connected: 'Connected',
    addKey: 'Add key',
    vault: 'Keys are kept in the Vault. They are never shown to a model or written to the Brain.'
  },
  claudeCode: {
    title: 'Claude Code hand-off',
    detail: (n: number) =>
      `Agents can pass coding work to Claude Code on this PC, using your own sign-in. Up to ${n} at once. This spending is not counted in Budgets.`
  },
  thisPc: {
    title: 'This PC',
    detail: (memoryGb: number, agents: number, lightGb: number) =>
      `${memoryGb} GB of memory. Up to ${agents} Agents work at once; the rest wait their turn. Light mode is for ${lightGb} GB PCs.`,
    lightMode: 'Light mode'
  },
  budgets: {
    title: 'Budgets',
    companyPerDay: 'Whole Company, per day',
    agentPerDay: 'Each Agent, per day',
    planApprovalAbove: 'A Plan needs Approval above',
    change: (label: string) => `Change: ${label}`,
    footer: 'An Agent that reaches a Budget pauses and asks you.'
  },
  approvals: {
    title: 'Approval rules',
    aside: 'Ask me before…',
    rules: {
      sendOutside: 'Sending anything outside the Company',
      spendMoney: 'Spending money',
      deleteFiles: 'Deleting files',
      firstCredentialUse: 'First use of a stored credential',
      installSoftware: 'Installing software',
      hireOrShareSkill: 'Hiring an Agent or sharing a skill',
      skillLearned: 'Tell me when a skill is learned'
    }
  },
  actions: {
    addKey: (name: string) => `add an API key for ${name} to the Vault`,
    section: (name: string) => `show the ${name} settings`,
    changeBudget: (label: string) => `change “${label}”`
  }
} as const
