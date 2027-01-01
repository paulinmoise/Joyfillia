const listed = (names: string[]) =>
  names.length <= 1 ? (names[0] ?? '') : `${names.slice(0, -1).join(', ')} and ${names[names.length - 1]}`

export const brain = {
  /** Beside the title in the bar (JF-13): the Workspace on screen, else the Company. */
  knows: (name: string | undefined) => (name ? `What ${name} knows` : 'What your Company knows'),
  search: {
    label: 'Search the Brain',
    placeholder: 'Search what your Company knows'
  },
  stats: {
    total: (n: number) => `${n} ${n === 1 ? 'Memory' : 'Memories'}`,
    newToday: (n: number) => `${n} new today`
  },
  list: {
    newest: 'Newest',
    found: (n: number) => `${n} found`
  },
  layers: {
    title: 'Layers',
    everything: 'Everything',
    company: 'Company memory',
    companyDetail: 'Every Agent reads it',
    /** Shown for a Memory whose Workspace is not in the list yet. */
    workspaceFallback: 'A Workspace',
    members: (names: string[]) => listed(names),
    noMembers: 'No Members yet',
    readers: (names: string[]) => `${listed(names)} can read it`,
    newWorkspace: 'New Workspace',
    edit: (name: string) => `Edit ${name}`,
    showOnly: (name: string) => `Show only ${name}`
  },
  when: {
    today: (time: string) => `Today ${time}`,
    yesterday: 'Yesterday'
  },
  who: {
    owner: 'You'
  },
  memory: {
    /** "Frank · Today 14:02". */
    meta: (who: string, when: string) => `${who} · ${when}`,
    source: {
      conversation: 'from a conversation',
      notes: "from the Agent's notes",
      owner: 'added here',
      folder: 'from a note changed outside Joyfillia'
    },
    youSaid: 'You said this',
    /** An Agent's word that the Owner said it. Not the same as the Owner's own hand. */
    reported: (agent: string) => `${agent} says you said this`,
    corrected: 'corrected',
    edit: 'Edit',
    editLabel: 'The corrected Memory',
    save: 'Save',
    cancel: 'Cancel',
    move: 'Move',
    moveTo: (place: string) => `Move to ${place}`,
    delete: 'Delete'
  },
  add: {
    open: 'Add a Memory',
    title: 'Add a Memory',
    label: 'What should your Company know?',
    placeholder: 'One thing, as a full sentence',
    where: 'Where it lives',
    save: 'Add',
    cancel: 'Cancel'
  },
  deleteDialog: {
    title: 'Delete this Memory?',
    body: 'It is removed for good and cannot be brought back. Your Agents will no longer know it.',
    confirm: 'Delete for good',
    cancel: 'Keep it'
  },
  states: {
    loading: 'Opening the Brain…',
    unreachable: "The Brain can't be reached. Trying again…",
    emptyTitle: 'Nothing in the Brain yet',
    emptyBody: 'A Memory appears here when an Agent records something worth keeping, or when you add one yourself.',
    emptyLayer: 'Nothing here yet.',
    noMatch: (query: string) => `Nothing found for "${query}".`,
    problem: (time: string) => `The Brain could not save something at ${time}.`,
    failed: "That didn't work. Try again."
  },
  /** Home's line in "Needs you" (brief 372). */
  home: {
    asks: (n: number) => (n === 1 ? 'The Brain has a question for you.' : `The Brain has ${n} questions for you.`),
    open: 'Open the Brain'
  },
  /** Stage 4, phase 4: the switch of three, the notes, the map and the cards (JF-13, JF-14). */
  views: {
    label: 'How to see the Brain',
    notes: 'Notes',
    map: 'Map',
    list: 'List'
  },
  notes: {
    listOnly: {
      home: 'Choose a Workspace in the list to read its notes and its map.',
      noFolder: 'Notes are written once this Workspace has its folder.'
    },
    pages: 'Pages',
    written: (workspace: string, updated: string) =>
      `Written by Joyfillia from ${workspace}’s Brain${updated ? ` · updated ${updated}` : ''}`,
    frontLead: (workspace: string) => `What ${workspace} knows, in pages. Each line is one Memory, with who recorded it and when.`,
    pagesHeading: 'Pages',
    newest: 'Newest',
    empty: 'Nothing on this page yet.',
    moveNew: 'Move to a new page',
    pageName: 'Name of the page',
    moveIt: 'Move it',
    open: 'Open in the folder',
    otherApps: 'Other note apps can open this folder too.',
    notShown: "The folder couldn't be opened. It may have moved.",
    loading: 'Reading the notes…',
    failed: "The notes can't be read right now. Trying again…"
  },
  map: {
    label: (workspace: string) => `Map of what ${workspace} knows`,
    legend: 'Bigger dots hold more. Lines are links between pages.',
    smaller: 'Smaller',
    bigger: 'Bigger',
    fit: 'Fit',
    count: (n: number) => `${n} ${n === 1 ? 'Memory' : 'Memories'}`,
    newest: (words: string) => `Newest: ${words}`,
    empty: 'The map grows as your Agents learn. Nothing is drawn until there are two pages to join.',
    openCompany: 'Show Company memory in the List',
    openPage: (name: string, n: number) => `${name}, ${n} ${n === 1 ? 'Memory' : 'Memories'}. Open the page`
  },
  cards: {
    tidy: {
      title: 'Last night’s tidy-up',
      merged: (n: number) => `Merged ${n} ${n === 1 ? 'copy' : 'copies'}`,
      waiting: (n: number) => `${n} ${n === 1 ? 'thing' : 'things'} to look at`,
      same: 'Maybe the same',
      seenIn: (n: number) => `Seen in ${n} Workspaces`,
      merge: 'Merge',
      keepBoth: 'Keep both',
      move: 'Move to Company memory',
      leave: 'Leave it',
      again: 'A Memory in this question changed since it was shown. Nothing was done. Look at it again.',
      gone: 'A Memory in that question is gone, so it is not asked any more. Nothing was done.'
    },
    change: {
      title: 'A note was changed in the folder',
      when: (file: string, time: string) => `${file} · changed at ${time}, not in Joyfillia`,
      whenIn: (file: string, workspace: string, time: string) => `${file} in ${workspace} · changed at ${time}, not in Joyfillia`,
      became: (before: string, after: string) => `“${before}” became “${after}”`,
      added: (after: string) => `New: “${after}”`,
      removed: (before: string) => `Taken away: “${before}”`,
      more: (n: number) => `and ${n} more ${n === 1 ? 'line' : 'lines'}`,
      unreadable: 'Part of this change cannot be read, so it cannot be kept. Put it back, or change the note in Files.',
      keep: 'Keep the change',
      putBack: 'Put it back',
      again: 'The note changed again. Look at it once more.'
    }
  },
  connection: {
    missing: (names: string[]) =>
      `${listed(names)} ${names.length === 1 ? 'is' : 'are'} not connected to the Brain yet.`
  },
  workspaceDialog: {
    newTitle: 'New Workspace',
    editTitle: (name: string) => `Edit ${name}`,
    name: 'Name',
    namePlaceholder: 'For example, Bakery',
    agents: 'Agents',
    agentsHint: 'A Member reads and writes this Workspace’s memory. A Reader only reads it.',
    role: { none: 'Not in it', member: 'Member', reader: 'Reader' },
    roleFor: (agent: string) => `${agent}'s place in this Workspace`,
    noAgents: 'Hire an Agent first, then add it here.',
    create: 'Create',
    save: 'Save',
    cancel: 'Cancel'
  },
  /** Making a Workspace from a folder, and giving a folder to one that has none. */
  newWorkspace: {
    title: 'New Workspace',
    lead: 'A Workspace is one folder on your computer. Your Agents do their work inside it.',
    folderTitle: (name: string) => `A folder for ${name}`,
    folderLead: (name: string) => `${name} was made before Workspaces had folders. Choose the folder its Agents work in.`,
    folder: 'The folder',
    noFolder: 'No folder chosen yet',
    choose: 'Choose a folder',
    choosing: 'Choose the folder for this Workspace',
    empty: 'Start with an empty folder',
    files: (n: number, more: boolean) =>
      n === 0
        ? 'This folder is empty.'
        : `${more ? `More than ${n}` : n} ${n === 1 ? 'file is' : 'files are'} in it already. Nothing is moved or copied.`,
    nameAndTile: 'Its name and tile',
    name: 'Name of the Workspace',
    namePlaceholder: 'For example, Kigali Cakes',
    colours: 'Colour of its tile',
    colour: (n: number) => `Colour ${n}`,
    /** The hold on the folder. It says only what the app holds: its file tools, not every command. */
    hold: 'Agents change files in this folder only',
    holdNote:
      'Before an Agent changes anything outside it, you are asked. That holds for its file tools, and for a command that names a place outside the folder. A program an Agent starts is not watched.',
    create: 'Create Workspace',
    save: 'Use this folder',
    cancel: 'Cancel',
    needsName: 'Give the Workspace a name first.',
    failed: "That didn't work. Try again."
  }
} as const
