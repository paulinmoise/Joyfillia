export const shell = {
  product: 'Joyfillia',
  nav: {
    label: 'Main',
    home: 'Home',
    missionControl: 'Mission Control',
    approvals: 'Approvals',
    waiting: (n: number) => `${n} waiting for you`,
    brain: 'Brain',
    settings: 'Settings'
  },
  /** The rail: Home, then one tile for each Workspace. */
  rail: {
    label: 'Workspaces',
    add: 'New Workspace',
    /** The first tile. Not just "Home": the list has a row of that name. */
    home: 'Home, your whole Company',
    needsYou: (name: string) => `${name}: something needs you`,
    working: (name: string) => `${name}: an Agent is at work`
  },
  /** The one bar over the work. */
  bar: {
    home: 'Home',
    approvals: 'Approvals',
    brain: 'Brain',
    settings: 'Settings',
    mission: 'Mission',
    /** A conversation that is nobody's standing one. */
    session: 'Session',
    /** The button that brings the folded list back over the work. */
    list: 'Show the list',
    waiting: (n: number) => `Approvals: ${n} waiting for you`
  },
  list: {
    /** The list's own name for the screen reader, after the place it shows. */
    label: (place: string) => `In ${place}`,
    spentToday: 'Spent today',
    of: (budget: string) => `of ${budget}`,
    staff: 'JoyBot staff',
    noFolder: 'This Workspace has no folder yet. Its Agents need one to work in.',
    giveFolder: 'Choose its folder',
    close: 'Close the list',
    fold: (section: string) => `Hide ${section}`,
    unfold: (section: string) => `Show ${section}`
  },
  roster: {
    label: 'Agents by Workspace',
    /** The group for Agents that belong to the whole Company, not one Workspace. */
    company: 'Company',
    working: (n: number) => `${n} working`,
    needsYou: 'Needs you',
    /** Under the name of an Agent that wants to send something outside the Company. */
    asking: 'Waiting for your Approval',
    chiefOfStaff: { name: 'Stella', role: 'Chief of Staff' },
    starting: 'Starting your Agents…',
    lost: "Can't reach your Agents. Trying again…",
    none: 'No Agents yet',
    hireFirst: 'Hire your first Agent',
    hire: 'Hire an Agent',
    openFailed: "Couldn't open this conversation"
  },
  look: {
    title: (name: string) => `Customise ${name}`,
    open: (name: string) => `Customise ${name}`,
    name: 'Name',
    namePlaceholder: 'What you call this Agent',
    role: 'Role',
    rolePlaceholder: 'What this Agent does, in one sentence',
    characters: 'Characters',
    /** What each drawing is called, for the picker. They are the mascots' own names. */
    mascots: {
      stella: 'Stella',
      frank: 'Frank',
      shema: 'Shema',
      teta: 'Teta',
      ganza: 'Ganza',
      mutoni: 'Mutoni',
      kagabo: 'Kagabo',
      helper: 'Helper'
    },
    save: 'Save',
    cancel: 'Cancel',
    failed: "That didn't save. Try again.",
    notTold: (name: string) => `Saved, but ${name} could not be told who it now is. Save again to retry.`,
    refused: {
      roleOneLine: 'A role is one line.',
      roleTooLong: (most: number) => `A role is at most ${most} characters.`,
      noName: 'An Agent needs a name.',
      oneLine: 'A name is one line.',
      tooLong: (most: number) => `A name is at most ${most} characters.`,
      noMascot: 'Pick one of the characters.'
    }
  },
  foot: {
    owner: 'You'
  }
} as const
