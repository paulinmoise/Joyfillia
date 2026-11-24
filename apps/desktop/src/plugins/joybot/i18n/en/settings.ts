export const settings = {
  title: 'Settings',
  subtitle: 'Who your Company is, what it may spend, and the keys your Agents use.',
  company: {
    title: 'Your Company',
    note: 'Your Agents are told these names. They email you at the address you give here.',
    name: "Your Company's name",
    owner: 'Your name',
    email: 'Where your Agents email you',
    emailPlaceholder: 'you@example.com',
    save: 'Save',
    saved: 'Saved',
    notTold: (names: string[]) => `Saved, but ${names.join(', ')} could not be told yet. Save again to retry.`,
    failed: "That didn't save. Try again.",
    unknown: "Your Company's names cannot be read right now.",
    loading: 'Reading…'
  },
  budgets: {
    title: 'Budgets',
    company: 'Whole Company, per day',
    agent: 'Each Agent, per day',
    planRuns: 'Runs on your plan, per day',
    planRunsNote: (used: number) =>
      `A run is one turn of an Agent that thinks on your plan. It costs you nothing extra, so no Budget counts it; this limit stops an Agent that will not stop. ${used} ${used === 1 ? 'run' : 'runs'} today.`,
    noLimit: 'No limit',
    noLimitSet: 'No limit is set.',
    placeholder: 'No limit',
    save: 'Save',
    saved: 'Saved',
    note: 'An Agent that reaches a Budget pauses and asks you.',
    estimate: "Amounts are estimates from each model's list price, not your provider's bill.",
    today: 'Today',
    companyRow: 'Whole Company',
    of: (spent: string, budget: string) => `${spent} of ${budget}`,
    spentOnly: (spent: string) => `${spent} today`,
    nothingYet: 'Nothing spent yet today.',
    unpriced: (n: number, models: string[]) =>
      `${n} ${n === 1 ? 'call' : 'calls'} today could not be priced (${models.join(', ')}). ${n === 1 ? 'It is' : 'They are'} not counted.`,
    notPriced: (n: number) => `${n} ${n === 1 ? 'call' : 'calls'} not priced`,
    notPricedShort: (n: number) => `${n} not priced`,
    onPlan: (n: number) => `${n} ${n === 1 ? 'call' : 'calls'} on your plan`,
    onPlanShort: (n: number) => `${n} on your plan`,
    onPlanNote: (n: number) =>
      `${n} ${n === 1 ? 'call today was' : 'calls today were'} made on your plan. ${n === 1 ? 'It is' : 'They are'} in no Budget: the plan has its own limits.`,
    reached: {
      company: "Today's Company Budget is used up.",
      agent: (name: string) => `${name} has used up today's Budget.`,
      unpriced: (n: number) =>
        `${n} ${n === 1 ? 'call today has' : 'calls today have'} no known price, so no Budget counts ${n === 1 ? 'it' : 'them'}.`
    },
    failed: "That didn't save. Try again.",
    unknown: 'Spending cannot be read right now.',
    loading: 'Reading spending…'
  },
  email: {
    title: 'Agent email',
    note: 'An Agent reads and sends email through AgentMail with its own key. The key goes straight to the engine and is never shown again. Every email an Agent wants to send waits for your Approval.',
    has: 'Has a key',
    none: 'No key yet',
    unknown: "Can't tell right now",
    label: (name: string) => `AgentMail key for ${name}`,
    placeholder: 'Paste the AgentMail key',
    save: 'Save',
    replace: 'Replace',
    remove: 'Remove',
    saved: 'Saved',
    removed: 'Removed',
    empty: 'Paste a key first.',
    failed: "The engine didn't take that key. Try again.",
    removeFailed: "That key couldn't be removed. Try again.",
    /** A conversation that is awake keeps the tools it started with; it has the new ones when it next wakes. */
    savedLater: (name: string) =>
      `Saved. ${name} can use email. If ${name} is at work right now, its email tools arrive once it has rested.`,
    notConnected: (name: string) => `The key is saved, but ${name} couldn't be given its email tools. Save the key again to retry.`,
    test: 'Send a test email',
    testFailed: "That request didn't go out. Try again.",
    /** Sent to the Agent's own conversation, as if the Owner had typed it. It names no address. */
    testRequest:
      'Please test your email. Look up your own inbox with your AgentMail tools, then send one short test email from your own inbox to that same address and to nobody else, with the subject "JoyBot test". I will be asked to approve it. Tell me in one line when it has gone.'
  },
  /** When an Agent finishes or needs the Owner. */
  notice: {
    title: 'When an Agent finishes',
    note: 'A banner from your computer tells you when an Agent finishes or needs you while you are looking elsewhere.',
    sound: 'Play a sound as well'
  },
  accounts: {
    title: 'AI accounts',
    note: 'The plans you already pay for, the keys, and how each Agent thinks.',
    open: 'Open AI accounts'
  },
  hermes: {
    title: 'Other keys',
    note: 'The keys for built-in tools are in the engine settings.',
    open: 'Open engine settings'
  },
  /** Memory in use, and the report to copy (stage 7, phase 5). The add-on writes the report itself. */
  help: {
    title: 'Help',
    notRead: 'not read',
    /** "Memory in use: Joyfillia 820 MB, the engine 410 MB, 2 Agents at work (Stella 310 MB, Frank 290 MB). In all 1.8 GB of 16 GB." */
    memory: (app: string, engine: string, agents: { name: string; size: string }[], inUse: string, total: null | string) =>
      `Memory in use: Joyfillia ${app}, the engine ${engine}, ${agents.length} ${agents.length === 1 ? 'Agent' : 'Agents'} at work${
        agents.length ? ` (${agents.map(agent => `${agent.name} ${agent.size}`).join(', ')})` : ''
      }. In all ${inUse}${total ? ` of ${total}` : ''}.`,
    memoryUnknown: 'Memory in use cannot be read right now.',
    reading: 'Reading…',
    copy: 'Copy a report',
    addLogs: 'Add the last log lines',
    note: 'The report holds the versions, the memory in use and settings that are not secret. It is made on this computer and never sent anywhere.',
    copied: 'Copied. Paste it in a message to whoever helps you. It holds no keys and no words of your conversations.',
    copiedWithLogs: 'Copied, with the log lines you read above. Keys were taken out of them.',
    logsTitle: 'The report, with the last log lines',
    logsNote:
      'Read it before you copy it: log lines can hold what your Agents worked on. What you and your Agents wrote may be in these lines. Keys were taken out of them.',
    leftOut: 'Left out',
    copyThis: 'Copy this report',
    leaveOut: 'Leave the log lines out',
    failed: "The report couldn't be made. Try again.",
    notCopied: "It couldn't be put on the clipboard. Try again."
  },
  /** Light mode (stage 7, phase 6b). The add-on decides; these are its words on screen. */
  light: {
    title: 'Light mode',
    switch: 'Light mode',
    note: "For a computer with 8 GB of memory: the Chief of Staff and one more Agent work at once. A third Agent's turn does not start; send it again when another has finished.",
    byMemoryOn: 'On by itself: this computer has 8 GB of memory or less.',
    byMemoryOff: 'Off by itself: this computer has more than 8 GB of memory.',
    giveBack: "Let this computer's memory decide",
    reading: 'Reading…',
    unknown: 'Light mode cannot be read right now.',
    failed: "Light mode didn't switch. Try again.",
    /** The one-time card on Home. */
    card: "This computer has 8 GB of memory. Light mode is on, so it stays quick: a third Agent's turn does not start; send it again when another has finished.",
    cardClose: 'OK'
  }
} as const
