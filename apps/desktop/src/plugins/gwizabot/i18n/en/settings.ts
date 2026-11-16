export const settings = {
  title: 'Settings',
  subtitle: 'What your Company may spend, and the keys your Agents use.',
  budgets: {
    title: 'Budgets',
    company: 'Whole Company, per day',
    agent: 'Each Agent, per day',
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
    plusNotPriced: (spent: string, n: number) => `${spent} + ${n} not priced`,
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
    note: 'An Agent sends email through AgentMail with its own key. The key goes straight to the engine and is never shown again.',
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
    removeFailed: "That key couldn't be removed. Try again."
  },
  hermes: {
    title: 'Models and other keys',
    note: 'Model providers and the keys for built-in tools are in the engine settings.',
    open: 'Open engine settings'
  }
} as const
