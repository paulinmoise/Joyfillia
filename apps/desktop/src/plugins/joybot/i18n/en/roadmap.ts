export const roadmap = {
  title: 'Roadmap',
  subtitle: 'You and your Agents share this board.',
  nav: 'Roadmap',
  inProgress: (n: number) => `${n} in progress`,
  columns: { idea: 'Idea bank', backlog: 'Backlog', progress: 'In progress', testing: 'Testing', done: 'Done' },
  priorities: { must: 'Must-have', nice: 'Nice-to-have', considering: 'Considering', unlikely: 'Unlikely' },
  anyPriority: 'Any priority',
  priorityFilter: 'Show cards of priority',
  newCard: 'New card',
  tidy: 'Tidy',
  tidySent: 'Your Chief of Staff is tidying the board, and will say what it moved.',
  tidyFailed: 'The request to tidy did not go. It is waiting in your Chief of Staff’s message box.',
  /** Sent once to the Chief of Staff, as if the Owner had typed it. */
  tidyRequest: (workspace: string) =>
    `Please tidy the Roadmap of the Workspace "${workspace}". Use the roadmap tool to list its cards, compare them ` +
    'with what was really done (the Sessions, the files in its folder and the Missions), and move every card that ' +
    'is in the wrong column. Do not move a card to done unless the work is really finished. Then tell me, card by ' +
    'card, what you moved and why. If nothing was wrong, say so.',
  needYou: (n: number) => `${n} need you`,
  more: (n: number) => `${n} more`,
  tryIt: 'Try it',
  sendBack: 'Send back',
  isOn: (name: string) => `${name} is on it`,
  nobody: 'Nobody is on it',
  noWorkspace: 'Choose a Workspace to see its Roadmap.',
  loading: 'Reading the Roadmap…',
  unreachable: 'The Roadmap cannot be read right now.',
  stale: 'The engine is not answering. What you see is how things last were.',
  empty: 'No cards yet. A card is a piece of work: an idea, something to build, something to test.',
  emptyColumn: 'Nothing here',
  failed: 'That did not work. Try again.',
  dialog: {
    newTitle: 'New card',
    editTitle: 'Card',
    title: 'Title',
    text: 'What it is',
    textPlaceholder: 'A few sentences an Agent can start from.',
    column: 'Column',
    priority: 'Priority',
    area: 'Area',
    areaPlaceholder: 'One word, like site or sales',
    onIt: 'Who is on it',
    nobody: 'Nobody',
    save: 'Save',
    add: 'Add card',
    cancel: 'Cancel',
    remove: 'Delete card',
    hand: 'Hand to a Session',
    handTo: 'Hand it to',
    handing: 'Starting the Session…',
    noFolder: 'This Workspace has no folder yet, so no Session can start in it.',
    noMember: 'This Workspace has no Member to hand it to.',
    saveFirstFailed: 'The card could not be saved, so it was not handed to a Session. Try again.',
    handFailed: 'The Session started, but the card’s words did not go. They are waiting in its message box.'
  },
  /** The first message of a Session a card is handed to. */
  handMessage: (title: string, text: string) => (text.trim() ? `${title}\n\n${text.trim()}` : title)
} as const
