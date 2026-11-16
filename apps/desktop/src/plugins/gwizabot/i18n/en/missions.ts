export const missions = {
  title: 'Missions',
  number: (n: number) => `Mission ${n}`,
  none: 'No Missions yet. A Mission is a goal with a finish line, which your Agents plan and carry out.',
  start: 'New Mission',
  open: (n: number) => `Open Mission ${n}`,
  back: 'Mission Control',
  loading: 'Reading the Mission…',
  missing: 'There is no such Mission.',
  unknown: 'Missions cannot be read right now.',
  stale: 'The engine is not answering. What you see is how things last were.',
  boardAway: 'The task board cannot be reached. What you see is how things last were.',
  /** One Mission in one line, on Mission Control. */
  line: {
    planning: 'Planning',
    planningStopped: 'Planning stopped',
    tasksDone: (done: number, total: number) => `${done} of ${total} Tasks done`,
    oneWorking: (name: string) => `${name} is working`,
    manyWorking: (n: number) => `${n} Agents are working`,
    inReview: (name: string) => `In Review with ${name}`,
    forOwner: 'Yours to decide',
    budget: 'Waiting for a Budget',
    approvalsOff: 'Waiting: approvals are switched off',
    accepted: 'Accepted',
    sentBack: (name: string) => `Sent back to ${name}`,
    stopped: 'Stopped',
    failed: 'A Task failed',
    lastSeen: (line: string) => `${line} (as last seen)`,
    numbered: (n: number, line: string) => `Mission ${n} · ${line}`
  },
  /** One Task's state, on the Mission's page. */
  task: {
    waiting: 'Waiting for earlier Tasks',
    ready: 'Ready to start',
    running: 'Working',
    done: 'Done',
    stopped: 'Stopped',
    paused: { budget: 'Paused: waiting for a Budget', approvals_off: 'Paused: approvals are switched off' },
    failed: {
      crashed: 'Failed: it broke off and was not finished',
      timed_out: 'Failed: it ran too long',
      could_not_start: 'Failed: it could not start',
      asked_for_help: 'Stopped: the Agent asked for help',
      parked: 'Failed',
      missing: 'Failed: it is no longer on the task board'
    },
    unread: 'Cannot be read right now'
  },
  page: {
    finishLine: 'Finish line',
    lead: (name: string) => `Lead: ${name}`,
    tasks: 'Tasks',
    noPlan: (name: string) => `${name} is writing the Plan.`,
    refused: (reason: string) => `The last Plan was refused: ${reason}`,
    planningStopped: (name: string) =>
      `${name} handed over five Plans and all were refused, so this Mission takes no more. Stop it, then state it again in other words.`,
    task: (n: number) => `Task ${n}`,
    what: 'What to do',
    after: (numbers: number[]) => `After Task ${numbers.join(' and ')}`,
    handedBack: 'Handed back',
    nothingHandedBack: 'Nothing was handed back.',
    files: 'Files',
    review: 'Review',
    reviewBy: (name: string) => `Review by ${name}`,
    reviewOf: (name: string) => `${name}'s Review`,
    verdict: { passes: 'Passes', changes: 'Needs changes', none: 'The reviewer gave no clear verdict' },
    noReasons: 'The reviewer gave no reasons.',
    cost: 'Cost so far',
    costNone: 'Nothing spent yet',
    budget: 'A Budget is used up, so its Tasks are paused. They carry on when you raise it, or tomorrow.',
    changeBudgets: 'Change Budgets',
    failed: 'A Task failed, so this Mission cannot go on. You can stop it.',
    sentBack: (name: string) => `You sent this back to ${name}. ${name} is writing a new Plan.`,
    earlier: (round: number) => `Earlier work, round ${round}`
  },
  actions: {
    accept: 'Accept',
    sendBack: 'Send back',
    stop: 'Stop',
    working: 'One moment…',
    confirmStop: 'Stop this Mission? Tasks that have not started are cancelled, and Tasks that are running are ended.',
    stopNow: 'Stop the Mission',
    keep: 'Keep it going',
    confirmSendBack: (name: string) =>
      `Send this back to ${name}? ${name} writes a new Plan and your Agents do its Tasks, which costs more.`,
    sendBackNow: 'Send it back',
    notNow: 'Not now',
    failed: "That didn't work. Try again.",
    notDelivered: (name: string) =>
      `Done, but the message did not reach ${name}. It is in ${name}'s message box: open the conversation and send it.`
  },
  /** The dialog that starts a Mission. */
  create: {
    title: 'New Mission',
    sentence: 'The Mission',
    sentencePlaceholder: 'What should be done, in one sentence',
    workspace: 'Workspace',
    lead: 'Lead',
    note: 'The Lead writes a Plan, other Agents do its Tasks, and one more does the Review. That is several Agents at work, so it costs more than one message. Your Budgets still apply.',
    /** Shown when the Lead is neither a Member nor a Reader of the Workspace: the engine makes it a Reader. */
    leadReads: (lead: string, workspace: string) =>
      `${lead} is not in ${workspace}. To lead this, ${lead} becomes a Reader of ${workspace}: it can read what ${workspace} knows, and records nothing there. You can change that on the Brain screen.`,
    noWorkspace: 'A Mission belongs to a Workspace with at least one Agent in it. Create one on the Brain screen first.',
    toBrain: 'Open the Brain',
    start: 'Start',
    starting: 'Starting…',
    cancel: 'Cancel',
    close: 'Close',
    failed: 'The Mission could not be started. Try again.',
    noModel: (name: string) => `${name} cannot answer yet: no model is connected. No Mission was started.`,
    connectModel: 'Connect a model',
    notDelivered: (n: number, name: string) =>
      `Mission ${n} was created, but its brief did not reach ${name}. It is in ${name}'s message box: open the conversation and send it, or stop the Mission.`,
    openMission: 'Open the Mission'
  },
  needsYou: {
    forOwner: (n: number) => `Mission ${n} is yours to decide`,
    failed: (n: number) => `Mission ${n} cannot go on: a Task failed`,
    planningStopped: (n: number) => `Mission ${n} could not be planned`,
    open: 'Open the Mission'
  }
} as const
