export const inbox = {
  title: 'Inbox',
  subtitle: 'What waits on you, and what your Agents did',
  tabs: {
    label: 'Sections of the Inbox',
    needsYou: 'Needs you',
    forYourInfo: 'For your info',
    done: 'Done',
    count: (n: number) => `${n} in this section`
  },
  lists: {
    needsYou: 'What needs you',
    forYourInfo: 'For your info',
    done: 'What was done'
  },
  none: {
    needsYou: 'Nothing is waiting for you.',
    forYourInfo: 'Nothing new to tell you.',
    done: 'Nothing was done in the last 30 days.'
  },
  /** The time at the right of a card. */
  ago: {
    now: 'now',
    minutes: (n: number) => `${n} min`,
    hours: (n: number) => `${n} h`,
    days: (n: number) => `${n} d`
  },
  /** The soft line of a card that is not a request. */
  kinds: {
    budget: 'Budget · used up today',
    agent_waiting: 'Waiting for your answer',
    mission: 'Mission',
    mission_budget: 'Mission · Budget used up',
    worker_stopped: 'Mission · a worker stopped'
  },
  notes: {
    loop_result: 'A Loop’s result',
    refused: 'Refused in a run nobody watched',
    key: 'A key',
    app: 'An app',
    skills: 'Skills'
  },
  /** What the chosen item offers, where it is not a request. */
  actions: {
    budget: 'Change Budgets',
    agent_waiting: 'Open conversation',
    mission: 'Open the Mission',
    open: {
      loop_result: 'Read it',
      refused: 'See it',
      key: 'Check it',
      app: 'Sign in',
      skills: 'Read it'
    },
    markRead: 'Mark as read',
    reading: 'Saving…',
    readFailed: "That didn't work. Try again.",
    openFailed: "Couldn't open this conversation"
  },
  done: {
    finished: 'Finished',
    stopped: 'Ended without finishing',
    read: (ago: string) => `Read ${ago}`,
    ended: (ago: string) => `Ended ${ago}`
  },
  /** A request the Inbox lists that is no longer among those waiting (answered elsewhere, or ended). */
  missing: {
    card: 'No longer waiting',
    detail: 'This request is no longer waiting for you.'
  },
  states: {
    loading: 'Looking through your Inbox…',
    unreachable: "Can't reach your Inbox. Trying again…",
    stale: 'This list may be out of date. Trying again…',
    partial: 'Some of this could not be read just now, so something may be missing. Trying again…'
  }
} as const
