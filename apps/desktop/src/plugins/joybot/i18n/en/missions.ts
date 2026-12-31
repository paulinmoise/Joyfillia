export const missions = {
  title: 'Missions',
  number: (n: number) => `Mission ${n}`,
  none: 'No Missions yet. A Mission is a goal with a finish line, which your Agents plan and carry out.',
  start: 'New Mission',
  open: (n: number) => `Open Mission ${n}`,
  back: 'Home',
  loading: 'Reading the Mission…',
  missing: 'There is no such Mission.',
  unknown: 'Missions cannot be read right now.',
  stale: 'The engine is not answering. What you see is how things last were.',
  boardAway: 'The task board cannot be reached. What you see is how things last were.',
  /** One Mission in one line, on Home. */
  line: {
    planning: 'Planning',
    planningStopped: 'Planning stopped',
    noPlanYet: 'No Plan yet',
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
    lead: (name: string) => `Boss: ${name}`,
    tasks: 'Tasks',
    noPlan: (name: string) => `${name} is writing the Plan.`,
    noPlanYet: (name: string) => `No Plan has come from ${name} yet. Open ${name}'s conversation to see why, or stop the Mission.`,
    openConversation: (name: string) => `Open ${name}'s conversation`,
    neverPlanned: 'It was stopped before it had a Plan.',
    accepted: (name: string) =>
      `You accepted this. ${name} was asked to email you the result, and that email waits for your Approval. If no address is set for you in Settings, the result is in ${name}'s conversation.`,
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
    costPlanning: 'Not counted yet',
    budget: 'A Budget is used up, so its Tasks are paused. They carry on when you raise it, or tomorrow.',
    changeBudgets: 'Change Budgets',
    /** A team's own Budget (brief 027), asked the way the Company's Budget asks. */
    missionBudget: (budget: string, spent: string) =>
      `This Mission’s Budget of ${budget} is used up (${spent} spent), so its workers wait. They carry on when you raise it.`,
    missionBudgetUnread: 'This Mission’s Budget cannot be read, so its workers wait. You can stop the Mission.',
    raiseTo: (budget: string) => `Raise it to ${budget}`,
    raiseFailed: 'That did not take. Try again.',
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
      `Done, but the message may not have reached ${name}. Look in ${name}'s conversation first: if it is not there, it is waiting in the message box for you to send.`
  },
  /** The dialog that starts a Mission. */
  create: {
    title: 'New Mission',
    sentence: 'The Mission',
    sentencePlaceholder: 'What should be done, in one sentence',
    workspace: 'Workspace',
    lead: 'Boss',
    note: 'The Boss writes a Plan, other Agents do its Tasks, and one more does the Review. That is several Agents at work, so it costs more than one message. Your Budgets still apply.',
    /** Shown when the Boss is neither a Member nor a Reader of the Workspace: the engine makes it a Reader. */
    leadReads: (lead: string, workspace: string) =>
      `${lead} is not in ${workspace}. To be its Boss, ${lead} becomes a Reader of ${workspace}: it can read what ${workspace} knows, and records nothing there. You can change that on the Brain screen.`,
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
      `Mission ${n} was created, but the request to plan it may not have reached ${name}. Look in ${name}'s conversation first: if it is not there, it is waiting in the message box for you to send. Or stop the Mission.`,
    openMission: 'Open the Mission'
  },
  needsYou: {
    forOwner: (n: number) => `Mission ${n} is yours to decide`,
    failed: (n: number) => `Mission ${n} cannot go on: a Task failed`,
    planningStopped: (n: number) => `Mission ${n} could not be planned`,
    noPlanYet: (n: number) => `Mission ${n} has no Plan yet`,
    budget: (n: number, budget: string) => `Mission ${n}’s Budget of ${budget} is used up: its workers wait`,
    budgetUnread: (n: number) => `Mission ${n}’s Budget cannot be read: its workers wait`,
    /** The Chief of Staff on a team's worker that has stopped and will not be tried again (brief 027): what the Owner can do. Nothing in the app sets such a worker going again, so each sentence offers only Stop and a new Mission; "when you are ready", because Stop ends the workers still running. True after one try or two: the engine may park a worker at its first failure. */
    stopped: {
      crashed: (chief: string, name: string, job: string) =>
        `${chief}: ${name} has stopped on “${job}” and will not try again on its own. Open the Mission and stop it when you are ready, then start a new one for this job.`,
      timed_out: (chief: string, name: string, job: string) =>
        `${chief}: ${name} got stuck on “${job}” and will not try again on its own. Open the Mission and stop it when you are ready, then start a new one with the job cut smaller.`,
      could_not_start: (chief: string, name: string, job: string) =>
        `${chief}: ${name} could not start on “${job}” and will not try again on its own. Only you can fix this: ${name}’s key or plan sign-in does not work. Look at it on the AI accounts page. Then stop the Mission and start a new one.`
    },
    open: 'Open the Mission'
  }
} as const
