const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
const DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']

export const loops = {
  title: 'Loops',
  subtitle: 'Work that repeats',
  /** The row in the list, and how many Loops run today. */
  nav: 'Loops',
  today: (n: number) => `${n} today`,
  /** "23 – 29 November", or "30 November – 6 December". */
  week: (from: Date, to: Date) =>
    from.getMonth() === to.getMonth()
      ? `${from.getDate()} – ${to.getDate()} ${MONTHS[to.getMonth()]}`
      : `${from.getDate()} ${MONTHS[from.getMonth()]} – ${to.getDate()} ${MONTHS[to.getMonth()]}`,
  weekBefore: 'The week before',
  weekAfter: 'The week after',
  /** A column's heading: "Tue 24", today's "Mon 23 · today". */
  day: (index: number, date: number) => `${DAYS[index]} ${date}`,
  todayMark: '· today',
  newLoop: 'New Loop',
  /** The soft state of a run on the calendar. */
  run: {
    done: 'done',
    next: 'next',
    failed: 'failed',
    stopped: 'stopped'
  },
  /** A Loop's row: "Every weekday at 09:00 · Mutoni · Thinks quickly on a key · up to $0.50 a run". */
  thinks: (effort: 'carefully' | 'quickly' | null, on: 'key' | 'plan' | null) =>
    ['Thinks', effort, on === 'plan' ? 'on your plan' : on === 'key' ? 'on a key' : ''].filter(Boolean).join(' '),
  upTo: (dollars: string) => `up to ${dollars} a run`,
  paused: 'Paused',
  pause: 'Pause',
  goOn: 'Go on',
  more: (name: string) => `More for ${name}`,
  runNow: 'Run now',
  remove: 'Remove',
  removeAsk: 'Remove this Loop? It stops running.',
  cancel: 'Cancel',
  none: 'No Loops yet.',
  states: {
    loading: 'Reading the Loops…',
    unreachable: 'The engine is not answering. Loops cannot be read right now.',
    stale: 'The engine is not answering. What you see is how things last were.'
  },
  failed: "That didn't work. Try again.",
  /** New Loop, as New Mission: a sentence, an Agent, then When, Thinks on, Budget per run and Tell me. */
  create: {
    title: 'New Loop',
    sentence: 'What should be done each time',
    agent: 'Agent',
    when: 'When',
    whenHelp: 'As the engine takes it: every 30m, or 0 9 * * 1-5 for every weekday at 09:00.',
    thinksOn: 'Thinks on',
    budget: 'Budget per run',
    tellMe: 'Tell me',
    quietly: 'Quietly, in For your info',
    cancel: 'Cancel',
    make: 'New Loop',
    making: 'Making…'
  }
}
