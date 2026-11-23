export const library = {
  title: 'Library',
  subtitle: (workspace: null | string) => (workspace ? `Ready-made things to add to ${workspace}` : 'Ready-made things to add to a Workspace'),
  /** The book in the foot of the list. */
  tile: 'Library',
  search: 'Search the Library',
  all: 'All',
  chips: 'Show',
  kinds: {
    skill: 'Skills',
    'starter-kit': 'Starter kits',
    'design-pack': 'Design packs',
    guided: 'Guided Sessions',
    prompt: 'Prompts'
  },
  /** The kind under an item's name in the right panel. */
  kindOf: {
    skill: 'Skill',
    'starter-kit': 'Starter kit',
    'design-pack': 'Design pack',
    guided: 'Guided Session',
    prompt: 'Prompt'
  },
  by: 'Joyfillia',
  addedCount: (workspace: string, n: number) => `Added to ${workspace}: ${n}`,
  add: 'Add',
  added: 'Added',
  adding: 'Adding…',
  addTo: (workspace: string) => `Add to ${workspace}`,
  startSession: 'Start a Session with it',
  chooseWorkspace: 'Add to which Workspace?',
  noWorkspace: 'Make a Workspace first, and the Library can add things to it.',
  noFolder: 'This Workspace has no folder yet. Give it one, and the Library can add things to it.',
  loading: 'Reading the Library…',
  unreachable: 'The Library cannot be read right now.',
  stale: 'The engine is not answering. What you see is how things last were.',
  empty: 'The Library has nothing on its shelf yet.',
  nothingMatches: 'Nothing in the Library matches that.',
  detail: {
    choose: 'Choose something to see what it adds.',
    folder: 'What it adds to the folder',
    never: 'Files you already have are never replaced.',
    prompts: 'What it adds to your prompts',
    steps: 'What happens',
    alsoAdds: 'It also adds',
    theSkill: 'The skill',
    /** On every skill, by the ruling of 20 November 2026 about the plan. */
    skillLine: (workspace: null | string) =>
      `${workspace ? `Agents of ${workspace}` : 'Agents of the Workspace'} use it from their next conversation. Agents on your plan do not use skills yet.`
  },
  said: {
    added: (name: string, workspace: string) => `${name} is added to ${workspace}.`,
    already: (name: string) => `${name} is already added.`,
    /** Files the Owner already had, left as they are. */
    skipped: (paths: string[]) => `Left as they were, because you already have them: ${paths.join(', ')}.`,
    /** Files of the old design pack that were not taken away because they are the Owner's or changed. */
    kept: (paths: string[]) => `Kept, because you changed them: ${paths.join(', ')}.`,
    replaced: (name: string) => `It replaced the design pack ${name}.`,
    /** An Agent's list of trusted folders could not be updated: its Agent does not yet use the added skill. */
    trustFailed: (agents: string[]) =>
      `The skill is in the folder, but ${agents.join(', ')} will not use it until the next time the Library is opened or an Agent is added. Nothing is lost.`,
    failed: "That didn't work. Try again.",
    needsFolder: 'This Workspace has no folder to add to.'
  },
  /** A guided Session before it starts (JF-16, stage 4 phase 8). */
  guided: {
    lead: (agent: string, line: string) => `A guided Session with ${agent}. ${line}`,
    steps: 'The steps',
    show: 'Show the exact instruction',
    every: (agent: string) => `This is every word ${agent} is given. Nothing else is added.`,
    copy: 'Copy',
    copied: 'Copied',
    copyFailed: 'It could not be copied. Select the words and copy them yourself.',
    change: 'Change it first',
    start: 'Start',
    startLine: 'Starting sends the instruction above as your first message.',
    notSent: 'The instruction did not go. Press Start again.',
    unreadable: 'This guided Session cannot be read, so it was not started.',
    /** Beside a guided Session in Quick actions. */
    hint: 'Guided Session'
  },
  replace: {
    question: (sentence: string) => sentence,
    yes: 'Replace it',
    no: 'Keep the one I have'
  }
} as const
