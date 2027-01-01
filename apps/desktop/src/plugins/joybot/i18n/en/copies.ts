const SHOWN = 5

/** The first five names, and how many more there are: "app, site and 2 more". */
function firstOf(names: readonly string[]): string {
  const shown = names.length > SHOWN ? [...names.slice(0, SHOWN), `${names.length - SHOWN} more`] : names

  return shown.length < 2 ? shown.join('') : `${shown.slice(0, -1).join(', ')} and ${shown[shown.length - 1]}`
}

// The part "Copies" of Save and share (brief 365). A refusal is the add-on's own sentence, shown as it comes.
export const copies = {
  firstOf,
  title: 'Copies',
  count: (count: number) => (count === 1 ? '1 copy of this folder' : `${count} copies of this folder`),
  note: 'A copy is kept until you merge it or throw it away.',
  /** A row's name when it is not the Session's or the worker's own title. */
  ofSession: 'A copy of a Session',
  ofWorker: 'A copy of a worker',
  noSession: 'A copy with no Session',
  /** The line under the name: "Session with Frank · made 29 Dec · 48 MB". */
  facts: (parts: string[]) => parts.join(' · '),
  sessionWith: (agent: string) => `Session with ${agent}`,
  worker: (agent: string) => `Worker ${agent}`,
  sessionGone: 'Its Session is gone',
  sessionNotRead: 'Its Session could not be read',
  nobody: 'Nobody works in it',
  made: (when: string) => `made ${when}`,
  putAway: (when: string) => `put away ${when}`,
  counting: 'counting its size…',
  moreThan: (size: string) => `more than ${size}`,
  notUsable: 'This copy no longer belongs to the folder’s history, so Joyfillia leaves it alone. Its files are still on this computer.',
  leftItsBranch: 'It left the line of saves it began on. Merging brings in what it holds now.',
  leftNotKnown: 'It left the line of saves it began on.',
  holds: { work: 'Not in the folder yet', nothing: 'Nothing new', 'left out': 'Nothing to merge', 'not known': 'Not known' },
  open: 'Open the Session',
  throwAway: 'Throw it away',
  bringBack: 'Bring it back',
  bringingBack: 'Bringing it back…',
  ask: {
    title: (name: string) => `Throw away the copy of “${name}”?`,
    titleUnnamed: 'Throw away this copy?',
    work: (parts: string) => `It holds work that is not in the folder: ${parts}.`,
    saves: (count: number) => (count === 1 ? '1 save' : `${count} saves`),
    changes: 'changes not saved yet',
    leftOut: 'files the history leaves out',
    ownHistory: (folders: readonly string[]) =>
      folders.length === 1 ? `the folder ${folders[0]}, with a history of its own` : `folders with a history of their own (${firstOf(folders)})`,
    and: (parts: string[]) => (parts.length < 2 ? parts.join('') : `${parts.slice(0, -1).join(', ')} and ${parts[parts.length - 1]}`),
    maybeMore: 'Joyfillia could not tell all that it holds, so there may be more.',
    lost: 'That work cannot be brought back.',
    onlyLeftOut: 'It holds files the history leaves out, and those cannot be brought back. It holds no saves or changes that are not in the folder.',
    notKnown: 'Joyfillia could not tell all that it holds, and what it holds cannot be brought back.',
    nothing: 'It holds nothing that is not in the folder.',
    folderStays: 'The folder stays as it is.',
    yes: 'Yes, throw it away',
    no: 'Keep it'
  },
  notRead: 'The copies of this folder could not be read. Joyfillia tries again.',
  notThere: 'This copy is not there any more.',
  notClosed: 'The copy is thrown away. Its Session could not be closed.',
  notOpened: 'The Session could not be opened. Try again.',
  noAnswer: 'No answer came, so Joyfillia cannot say whether it was done. The list shows what is there now.'
}
