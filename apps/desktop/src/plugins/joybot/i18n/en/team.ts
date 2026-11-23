// A Session becomes a Boss (brief 016): the dialog of JF-12, the BOSS mark and its workers in the
// list, the team's terminal panes, Merge what is done and the clash card of JF-02.
export const team = {
  dialog: {
    title: 'Split this into workers',
    lead: (boss: string) =>
      `${boss} is the Boss. Each worker gets its own copy of the folder, so nobody overwrites anybody. You bring each one back with Merge what is done.`,
    sentence: 'The whole job',
    workers: 'The workers',
    job: (name: string) => `${name}’s job`,
    remove: (name: string) => `Take ${name} off`,
    add: 'Add a worker',
    addTitle: 'Who else works on it',
    on: { plan: 'On your plan', key: 'On a key' },
    onLabel: (name: string) => `How ${name} thinks`,
    effortLabel: (name: string) => `How hard ${name} thinks`,
    effort: { quickly: 'Thinks quickly', through: 'Thinks it through', hard: 'Thinks hard' },
    onNote: 'On your plan or on a key is each Agent’s own setting, in all its conversations.',
    planOff: 'Your plan is not signed in. Sign in on the AI accounts page, or choose On a key.',
    leftOut: (names: string, workspace: string) => `Left out, not Members of ${workspace}: ${names}.`,
    nobodyCalled: (name: string, workspace: string) => `Left out, no Member of ${workspace} is called ${name}.`,
    bossLeftOut: (boss: string) => `Left out, ${boss} is the Boss.`,
    unsaved: 'Your folder has changes that are not saved. Starting saves them first, so every worker starts from them.',
    unsavedLine: 'Saved before the workers started',
    noHistory: 'This folder has no history yet.',
    noHistoryNote: 'Start keeping its history in Save and share, in the Files tool. Then the workers can start.',
    noWorkers: 'Add a worker to start.',
    budget: 'Budget for this Mission',
    costs: 'Work on your plan counts as $0.05 a run against this Budget.',
    cancel: 'Cancel',
    start: (count: number) => (count === 1 ? 'Start 1 worker' : `Start ${count} workers`),
    starting: 'Starting…',
    failed: 'The workers did not start. Try again.'
  },
  list: {
    boss: 'BOSS',
    workersOf: (boss: string) => `Workers of ${boss}`,
    worker: (name: string, job: string, state: string) => `${name}: ${job}, ${state}`,
    status: {
      working: 'Working',
      waiting: 'Waiting to start',
      done: 'Done, not merged yet',
      merged: 'Merged',
      thrownAway: 'Thrown away',
      needsYou: 'Needs you',
      stopped: 'Stopped'
    }
  },
  panes: {
    note: 'Every command, as it runs',
    mainFolder: 'main folder',
    ownCopy: 'its own copy',
    merged: 'Merged',
    thrownAway: 'Thrown away',
    needsYou: 'Needs you',
    done: 'Done',
    working: 'Working',
    waiting: 'Waiting to start',
    stopped: 'Stopped',
    failed: 'Did not finish',
    boss: (name: string) => `${name} · Boss`,
    worker: (name: string, job: string) => `${name} · ${job}`,
    summary: 'What it said',
    noSummary: 'It has not said anything yet.',
    commandsLater: 'Its commands show here in a later version. It works only in its own copy.',
    count: (count: number) => (count === 1 ? '1 worker in this team.' : `${count} workers in this team.`),
    counts: (merged: number, needsYou: number) =>
      [merged > 0 ? `${merged} merged` : '', needsYou > 0 ? `${needsYou} needs you` : ''].filter(Boolean).join(' · '),
    merge: 'Merge what is done',
    merging: 'Merging…',
    nothingDone: 'No worker has finished yet.',
    mergedSome: (count: number) => (count === 1 ? '1 worker’s work was merged.' : `${count} workers’ work was merged.`),
    mergeFailed: 'The merge did not work. Try again.',
    throwAway: 'Throw this away',
    throwAsk: (name: string) => `Throw away ${name}’s work? It cannot be brought back.`,
    throwYes: 'Yes, throw it away',
    throwNo: 'Keep it',
    throwFailed: 'That did not work. Try again.',
    keptFor: (files: readonly string[]) => `Its copy was kept for files its history leaves out: ${files.join(', ')}`
  },
  missionPage: (boss: string) => `This is a team. Its work is brought back with Merge what is done, in ${boss}’s Session.`,
  clash: {
    title: (name: string) => `${name} needs you before its work is merged`,
    files: (count: number, name: string) =>
      count === 1 ? `One file was changed both in the folder and in ${name}’s copy:` : `${count} files were changed both in the folder and in ${name}’s copy:`,
    keep: (file: string) => `Keep the folder’s ${file}`,
    keepMany: 'Keep the folder’s versions',
    showBoth: 'Show me both',
    hideBoth: 'Hide them',
    folder: 'In the folder',
    copy: (name: string) => `In ${name}’s copy`,
    removed: 'Removed here.',
    notShown: 'This file cannot be shown as text.',
    keeping: 'Keeping…',
    kept: 'Kept. Press Merge what is done to bring the rest in.',
    failed: 'That did not work. Try again.'
  },
  /** The Chief of Staff's card for a request on Home that is a job for a team (brief 040). */
  fromHome: {
    title: (workspace: string) => `This is a job for a team. Start a Mission in ${workspace}?`,
    lead: 'Nothing starts, and nothing is paid for, until you start it in the next step.',
    worker: (name: string, job: string) => `${name}: ${job}`,
    setUp: 'Set it up',
    notNow: 'Not now'
  }
} as const
