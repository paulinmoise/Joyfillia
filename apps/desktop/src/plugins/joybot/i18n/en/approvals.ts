export const approvals = {
  title: 'Approvals',
  subtitle: 'Nothing leaves your Company, or a Workspace’s folder, until you say yes.',
  waiting: {
    title: 'Waiting for you',
    listLabel: 'Requests waiting for you',
    count: (n: number) => `${n} waiting`,
    none: 'Nothing is waiting for you.'
  },
  earlier: {
    title: 'Earlier today',
    none: 'Nothing was decided today.'
  },
  kinds: {
    email: 'Email',
    message: 'Message',
    web: 'Web request',
    tool: 'Connected app',
    handoff: 'Hand-off',
    folder: 'Outside the folder',
    /** The tag on a card about a folder's hidden history, whoever it came from. */
    history: 'Hidden history',
    /** The tag on a card of the wall around a team's worker: something changed outside its own copy. */
    outsideCopy: 'Outside its copy',
    /** The four kinds of card of stage 5 (`KINDS` in joybot-engine/addon/joybot/actions.py). */
    spend: 'Spending',
    delete: 'Deleting files',
    install: 'Installing',
    login: 'Saved login'
  },
  ago: {
    now: 'just now',
    minutes: (n: number) => `${n} min ago`,
    hours: (n: number) => `${n} h ago`
  },
  meta: (agent: string, ago: string) => `${agent} · ${ago}`,
  outcome: {
    waiting: 'Waiting for you',
    approved: (ago: string) => `You approved it ${ago}`,
    declined: (ago: string) => `You declined it ${ago}`,
    timed_out: 'Nobody answered within a day',
    cancelled: 'Cancelled before you answered',
    lost: 'Lost when the engine restarted. Press Discard in the conversation, then ask again',
    unattended: 'Refused: asked from a schedule, where nobody could answer',
    in_task: 'Refused: asked from inside a Task. Nothing leaves your Company from a Task',
    unasked: 'Ran without asking you: approvals were switched off at that moment',
    approvals_off: 'Refused: approvals were switched off, so you would not have been asked'
  },
  detail: {
    asks: (agent: string) => `${agent} wants to send this`,
    asksChange: (agent: string) => `${agent} wants to change this`,
    asksHistory: (agent: string) => `${agent} wants to change this folder's hidden history`,
    appeared: "Something appeared in this folder's hidden history",
    changedOutside: (agent: string) => `Something changed outside ${agent}'s copy while it worked`,
    /** The heads of the four kinds of card of stage 5. Paying always asks: the second line says so. */
    asksSpend: (agent: string) => `${agent} wants to pay for something`,
    spendLine: 'Spending · cannot be switched off',
    asksDelete: (agent: string) => `${agent} wants to delete files that cannot be brought back`,
    asksInstall: (agent: string) => `${agent} wants to install something`,
    asksLogin: (agent: string) => `${agent} wants to use a saved login for the first time`,
    to: 'To',
    place: 'What it would change',
    why: 'Why you are asked',
    subject: 'Subject',
    text: 'Text',
    notKnown: 'Not shown by the request',
    command: 'What exactly will run',
    approve: 'Approve',
    decline: 'Decline',
    open: 'Open conversation',
    answering: 'Sending your answer…',
    failed: "That didn't work. Open the conversation to answer there.",
    openFailed: "Couldn't open this conversation"
  },
  /** Brief 282, slice 5: a card is answered in Joyfillia's own window, never on a screen of the app's window. The
   *  first two are the Owner's (ledger, 30 November 2026, answer 2). */
  ownWindow: {
    asks: 'Joyfillia asks you in its own window.',
    show: 'Show the question',
    /** Brief 282, correction 3a: main holds no card for the one shown here. The Owner's words of 6 December 2026 (the ledger, item 9). */
    notThere: "Joyfillia's own window does not have this question. It may have been answered already; if not, try again in a moment."
  },
  states: {
    loading: 'Looking for requests…',
    unreachable: "Can't reach your Agents' requests. Trying again…",
    stale: 'This list may be out of date. Trying again…'
  },
  reminder: {
    title: (agent: string) => `${agent} is still waiting for your answer`,
    open: 'Open the Inbox'
  }
} as const
