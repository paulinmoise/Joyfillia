export const shell = {
  product: 'Joyfillia',
  nav: {
    label: 'Main',
    home: 'Home',
    approvals: 'Inbox',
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
    approvals: 'Inbox',
    inboxNote: 'What waits on you, and what your Agents did',
    brain: 'Brain',
    settings: 'Settings',
    mission: 'Mission',
    /** A conversation that is nobody's standing one. */
    session: 'Session',
    /** The tools beside the conversation. */
    tools: {
      label: 'Tools',
      preview: 'Preview',
      files: 'Files',
      terminal: 'Terminal',
      close: 'Close the tools',
      sizes: 'Size of the preview',
      size: { desktop: 'Desktop', tablet: 'Tablet', phone: 'Phone' }
    },
    /** The button that brings the folded list back over the work. */
    list: 'Show the list',
    waiting: (n: number) => `Inbox: ${n} waiting for you`
  },
  /** The tool panel beside a conversation: the preview, the files, the terminal. */
  panel: {
    label: (tool: string) => `${tool}, beside the conversation`,
    fill: 'Fill the window',
    unfill: 'Back beside the conversation',
    close: 'Close the panel',
    working: (agent: string) => `${agent} is working.`,
    ready: (agent: string) => `${agent} is ready.`,
    changed: (count: number) => (count === 1 ? '1 file changed' : `${count} files changed`),
    loading: 'Opening…',
    preview: {
      title: 'Preview',
      note: (agent: string) => `What ${agent} is building, live`,
      none: 'Nothing to preview yet. A page shows here when an Agent makes one.',
      pages: 'Pages to preview',
      // Stage 6, phase 10: the preview board.
      views: 'How to show the pages',
      view: { one: 'One page', board: 'Board' },
      board: 'Every open page, side by side',
      alone: (page: string) => `Show ${page} as one page`,
      picture: 'Send a picture',
      sent: 'The picture is in the message box.',
      failed: 'The picture could not be taken.',
      // Stage 6, phase 11: comments on a page.
      comment: 'Comment',
      commentStrip: 'Comments on this page',
      comments: (count: number) => (count === 1 ? '1 comment' : `${count} comments`),
      sendTo: (agent: string) => `Send to ${agent}`,
      clear: 'Clear',
      commentsPut: 'The comments are in the message box. Read them, then press Send.',
      commentsRefused: 'The comments could not be read, so nothing was put in the message box.',
      share: 'Share',
      shareWhat: (workspace: string) => `${workspace} · the whole folder`
    },
    files: {
      title: 'Files',
      note: 'Everything in this Workspace’s folder',
      noWorkspace: 'Files are shown for a Session in a Workspace.',
      find: 'Find a file',
      show: 'Which files to show',
      all: 'All',
      today: 'Changed today',
      starred: 'Starred',
      noneStarred: 'No starred files yet. Star a file to keep it close.',
      star: (name: string) => `Star ${name}`,
      unstar: (name: string) => `Take the star off ${name}`,
      isStarred: (name: string) => `${name}, starred`,
      versions: (count: number) => (count === 1 ? '1 earlier version' : `${count} earlier versions`),
      versionsOf: (name: string) => `Earlier versions of ${name}`,
      asItWas: (when: string) => `As it was ${when}`,
      now: 'As it is now',
      bringBack: 'Bring this version back',
      broughtBack: 'That version is back. What it replaced is kept as an earlier version.',
      newFile: 'New file',
      newName: 'Name of the new file',
      newHint: 'For example, notes/plan.md',
      create: 'Create',
      cancel: 'Cancel',
      badName: 'That is not a name a file can have here.',
      empty: 'This folder is empty.',
      noneFound: 'No file by that name.',
      noneToday: 'Nothing changed today.',
      more: 'Only the first 2,000 files are listed.',
      unreachable: 'The files could not be read. Trying again…',
      pick: 'Choose a file to read it here.',
      folder: (name: string, count: number) => `${name}, ${count} ${count === 1 ? 'file' : 'files'}`,
      changedNow: (name: string) => `${name}, changed in this conversation`,
      changedAt: (when: string, size: string) => `Changed ${when} · ${size}`,
      changedMark: 'Changed today',
      edit: 'Edit',
      save: 'Save',
      saving: 'Saving…',
      text: (name: string) => `What is in ${name}`,
      saveFailed: "That didn't save. Try again.",
      readFailed: 'This file could not be read.',
      picture: 'This is a picture. Open it as a page to see it.',
      large: 'This file is too large to show here.',
      other: 'This file is not text, so it is not shown here.',
      add: 'Add to the conversation',
      suggest: 'Suggest a change',
      suggestWords: (path: string) => `In ${path}, change `,
      asPage: 'Open as a page',
      changedCount: (count: number) => (count === 1 ? '1 file changed' : `${count} files changed`),
      seeWhatChanged: 'See what changed',
      /** The second view of the Files tool: what changed, Save, Undo all, the saves (JF-11). */
      saves: {
        title: 'Save and share',
        note: 'What changed, in plain words',
        back: 'Back to the files',
        notSaved: 'Not saved yet',
        since: (count: number) => (count === 1 ? '1 change since your last save' : `${count} changes since your last save`),
        nothing: 'Nothing has changed since your last save.',
        changesLabel: 'What changed since the last save',
        kind: { changed: 'Changed', new: 'New', removed: 'Removed', renamed: 'Renamed' },
        was: (path: string) => `was ${path}`,
        undoAll: 'Undo all',
        undoAsk: 'Undo every change since the last save? You can bring them back.',
        undoTitle: 'Undo all',
        undoYes: 'Undo all',
        undoNo: 'Keep them',
        /** The part "Taken away by Undo all" (brief 385): one row for each Undo all. */
        undone: {
          title: 'Taken away by Undo all',
          newest: 'Newest first',
          note: 'Kept until you bring them back or let them go.',
          files: (count: number) => (count === 1 ? '1 file' : `${count} files`),
          when: (when: string) => `Undone ${when}`,
          today: (time: string) => `at ${time}`,
          earlier: (day: string) => `on ${day}`,
          all: (count: number) => `Show all ${count}`,
          bringBack: 'Bring them back',
          letGo: 'Let them go',
          notThere: 'These are not kept any more.',
          notRead: 'What Undo all took away could not be read. Joyfillia tries again.',
          again: {
            title: (count: number) => (count === 1 ? 'Bring this file back?' : `Bring these ${count} files back?`),
            what: (again: number, files: number) =>
              files === 1
                ? 'It was saved again since; its older words come back as a change not saved yet.'
                : `${again} of them ${again === 1 ? 'was' : 'were'} saved again since; the older words come back as changes not saved yet.`,
            stay: 'Every newer save stays in the list.',
            no: (count: number) => (count === 1 ? 'Leave it' : 'Leave them'),
            yes: (count: number) => (count === 1 ? 'Yes, bring it back' : 'Yes, bring them back')
          },
          ask: {
            title: (count: number) => (count === 1 ? 'Let this file go?' : `Let these ${count} files go?`),
            what: (count: number, when: string) =>
              count === 1
                ? `Undo all took it away ${when}. Joyfillia stops keeping it, and it cannot be brought back. The folder stays as it is.`
                : `Undo all took them away ${when}. Joyfillia stops keeping them, and they cannot be brought back. The folder stays as it is.`,
            no: (count: number) => (count === 1 ? 'Keep it' : 'Keep them'),
            yes: (count: number) => (count === 1 ? 'Yes, let it go' : 'Yes, let them go')
          }
        },
        /** "Bring it back" on an older save, and its question. */
        bringSave: {
          button: 'Bring it back',
          of: (line: string) => `Bring it back: ${line}`,
          title: (line: string) => `Bring back “${line}”?`,
          what: (count: number) =>
            count === 1
              ? '1 file in the folder changes to what it was at this save. Every newer save stays in the list.'
              : `${count} files in the folder change to what they were at this save. Every newer save stays in the list.`,
          then: (count: number) =>
            count === 1
              ? 'It comes back as a change not saved yet: save it to keep it, or undo it.'
              : 'They come back as changes not saved yet: save them to keep them, or undo them.',
          /** Files the folder leaves out today, and did not by the rules of that save: at most five names, and how many. */
          letIn: (names: readonly string[], count: number) =>
            count === 1
              ? `At this save the folder did not leave out ${names[0]}. It will show under Not saved yet, and your next Save would take it in.`
              : `At this save the folder did not leave out ${count.toLocaleString('en')} files it leaves out today: ${names.join(', ')}${count > names.length ? ` and ${(count - names.length).toLocaleString('en')} more` : ''}. They will show under Not saved yet, and your next Save would take them in.`,
          own: (names: readonly string[]) =>
            names.length === 1
              ? `${names[0]} has a history of its own, so it stays as it is.`
              : `These have a history of their own, so they stay as they are: ${names.join(', ')}.`,
          no: 'Leave it',
          yes: 'Yes, bring it back'
        },
        older: 'Older saves are kept, but not listed here.',
        notKnown: 'No answer came, so Joyfillia cannot say whether it was done. The lists show what is there now.',
        about: 'What this save is about',
        aboutHint: 'Say in a few words what changed',
        save: 'Save',
        saving: 'Saving…',
        aboutBy: (agent: string) => `${agent} wrote this from the conversation. Change it if you like.`,
        aboutNote: 'A save can always be brought back.',
        ownHistory: (folders: string, one: boolean) =>
          `Not in your saves: ${folders}. ${one ? 'It has a history of its own.' : 'They have a history of their own.'}`,
        inItsPlace: (files: string, one: boolean) =>
          `Not in your saves: ${files}. They have ${one ? 'a folder with a history of its own' : 'folders with a history of their own'} there.`,
        notLookedAt: (files: string, one: boolean) =>
          `Not in your saves: what changed in ${files}. The folder’s history was told not to look at ${one ? 'it' : 'them'}.`,
        saved: 'Saved',
        newest: 'Newest first',
        noSaves: 'No saves yet.',
        byWhen: (by: string, when: string) => `${by} · ${when}`,
        onlyHereTag: 'Only here',
        sharedTag: 'Shared',
        onlyHereFoot: (count: number, more: boolean) =>
          more ? `${count} or more saves are only on this computer.` : count === 1 ? '1 save is only on this computer.' : `${count} saves are only on this computer.`,
        noHistory: 'This folder has no history yet.',
        startNote: 'Joyfillia keeps a history of this folder in a hidden folder inside it.',
        start: 'Start keeping its history',
        unreachable: "The folder's history could not be read. Trying again…",
        failed: 'That did not work. Try again.',
        getLatest: 'Get the latest',
        gettingLatest: 'Getting the latest…',
        share: 'Share them',
        sharing: 'Sharing…',
        /** The question before something that may hold a key goes online (brief 388). Each finding's own sentence is the
         *  add-on's (`share_look.py`, `secretscan.py`), shown as it comes; these are the words around it. */
        shareAsk: {
          title: 'Look at these before they go online',
          titleUnseen: 'Joyfillia could not look at everything',
          lead: 'Nothing was sent. Anyone who can open the online copy can read what is in it, also in older saves.',
          leadRest: 'Nothing was sent. No key was found in the rest.',
          leadNothingSent: 'Nothing was sent.',
          notAll: 'There was not enough time to look at all of these saves. What was not looked at may hold keys too.',
          mayHoldFiles: (count: number) => (count === 1 ? '1 file may hold keys or passwords' : `${count.toLocaleString('en')} files may hold keys or passwords`),
          mayHoldThings: (count: number) => (count === 1 ? '1 thing may hold keys or passwords' : `${count.toLocaleString('en')} things may hold keys or passwords`),
          notLookedAt: (count: number) => (count === 1 ? '1 file was not looked at' : `${count.toLocaleString('en')} files were not looked at`),
          inside: (file: string, inside: string) => `${file} (${inside})`,
          line: (line: number, more: number) => `, line ${line}${more > 0 ? ` and ${more} more ${more === 1 ? 'place' : 'places'}` : ''}`,
          unnamed: (folder: string) => `A file whose name is not shown${folder ? `, in ${folder}` : ''}`,
          names: (count: number, folder: string) => `${count === 1 ? 'A file’s name' : `${count.toLocaleString('en')} files’ names`}${folder ? `, in ${folder}` : ''}`,
          files: (count: number, more: boolean) => `${count.toLocaleString('en')}${more ? ' more' : ''} ${count === 1 ? 'file' : 'files'}`,
          saveLine: 'What a save says it is about',
          branch: 'The name of this line of work',
          /** In which save it is: by its line, or by its time when the line is not shown. */
          where: (save: { line: string; at: string }, later: number, now: Date) => {
            const at = new Date(save.at)
            const day = at.toLocaleDateString([], { day: 'numeric', month: 'short', ...(at.getFullYear() === now.getFullYear() ? {} : { year: 'numeric' }) })
            const time = at.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })

            return `In the save ${save.line ? `“${save.line}”` : `of ${day}, ${time}`}${later > 0 ? ` and ${later} later ${later === 1 ? 'save' : 'saves'}` : ''}.`
          },
          gone: 'It is no longer in the folder, but the save still holds it.',
          /** The file is still there; what was found in it is not. */
          takenOut: 'It has been taken out since, but the save still holds it.',
          more: (count: number) => `and ${count.toLocaleString('en')} more`,
          advice: 'Taking a key out of a file now does not take it out of these saves. If you share a real key, make a new one where you got it and stop the old one.',
          yes: 'Share anyway',
          no: 'Do not share'
        },
        askForReview: 'Ask for a review',
        noAnswer: 'The online copy did not answer. Your saves are still on this computer. Try again in a moment.',
        clash: (paths: readonly string[]) => `This computer and the online copy changed the same lines, so nothing was brought in: ${paths.join(', ')}.`
      }
    },
    terminal: {
      title: 'Terminal',
      note: 'Every command, as it runs',
      theirs: (agent: string) => `${agent}’s commands`,
      none: (agent: string) => `${agent} has run no command in this conversation.`,
      running: 'Running',
      failed: 'Did not work',
      /** A command that was refused (by the person, a rule, or time running out): its tag, and what is said for it. */
      refused: 'Not run',
      notAllowed: 'Not allowed, so it was not run.',
      handoff: (program: string) => `Hand-off to ${program}, on your plan`,
      yours: 'Your terminal',
      yoursNote: 'in this folder'
    }
  },
  /** A Workspace's Sessions, in the list. */
  sessions: {
    title: 'Sessions',
    add: 'New Session',
    withWhom: 'Which Agent should it be with?',
    /** A Session that has not had its first message. */
    fresh: 'New Session',
    untitled: 'Untitled Session',
    more: (title: string) => `More for ${title}`,
    rename: 'Rename',
    close: 'Close',
    up: 'Up',
    down: 'Down',
    moveUp: (title: string) => `Move ${title} up`,
    moveDown: (title: string) => `Move ${title} down`,
    /** The Sessions the Owner closed, kept to read. */
    closed: (count: number) => `Closed · ${count}`,
    closedList: 'Closed Sessions',
    reopen: (title: string) => `Open ${title} again`,
    again: 'Open again',
    newName: 'Name of the Session',
    saveName: 'Save the name',
    failed: "That didn't work. Try again.",
    notClosed: 'This Session could not be closed. Try again.',
    /** The new Session's page, before its first message. */
    question: 'What should we make?',
    lead: (agent: string) => `Say it in your own words. ${agent} works inside this Workspace’s folder and shows you every step.`,
    starts: 'Ways to start',
    starters: [
      { label: 'Build a page', words: 'Build a page for ' },
      { label: 'Write a document', words: 'Write a document about ' },
      { label: 'Turn a spreadsheet into a dashboard', words: 'Turn this spreadsheet into a dashboard: ' },
      { label: 'Tidy this folder', words: 'Look through this folder and tell me how you would tidy it. Change nothing yet.' }
    ],
    none: 'No Sessions yet. Start one with the plus.',
    needsFolder: 'Sessions start once this Workspace has its folder.',
    state: { fresh: 'New', working: 'Working', needsOwner: 'Needs you', ready: 'Ready', idle: '' },
    /** For the screen reader: the Session, who it is with, and what it is doing. */
    open: (title: string, agent: string, state: string) => `${title}, with ${agent}${state ? `, ${state}` : ''}`,
    readyIn: (agent: string, workspace: string) => `${agent} is ready in the ${workspace} folder`,
    with: (agent: string) => `With ${agent}`
  },
  /** A conversation started in the home folder: it can only be read (drawing JF-32; brief 275, part B). */
  readOnly: {
    /** Beside the conversation's name in the bar. */
    note: 'Started in your home folder · read only',
    title: 'You can read this here.',
    body: 'It was started in your home folder. Start a new Session to go on.',
    newSession: 'New Session',
    /** Proposed to the Owner (the orchestrator, 5 December 2026): a "New Session" that could not start. */
    failed: 'Joyfillia could not start a new Session. Try again in a moment.',
    /** An Agent's old chat, kept under this title once its new one starts (the Owner's ruling of 30 November 2026). */
    earlier: (agent: string) => `Earlier conversation with ${agent}`
  },
  /** How much an Agent asks before it runs a command: the chip under the message box. */
  asks: {
    title: 'How much this Agent asks',
    close: 'Close this list',
    mode: {
      // Brief 304, slice 3: the ledger, 7 December 2026, item 4 (was "It asks you only before a command that looks risky.").
      smart: { label: 'Changes freely', hint: 'It asks you before it sends something or works outside its folder. Other commands that look risky are judged by its model, without you.' },
      manual: { label: 'Asks first', hint: 'It asks you before a command that looks risky or that leaves your folder.' },
      reads: { label: 'Reads only', hint: 'It reads, searches and answers. It changes no file, runs no command and sends nothing.' }
    },
    note: 'This is the Agent’s setting in all its conversations. Sending anything outside your Company always waits for your Approval.',
    /** For an Agent that thinks on the Owner's plan: its program's own lock holds it, and there are two. */
    planMode: {
      smart: { label: 'Works in its folder', hint: 'It reads, changes files and runs commands in its Workspace’s folder. It cannot send anything.' },
      manual: { label: 'Works in its folder', hint: 'It reads, changes files and runs commands in its Workspace’s folder. It cannot send anything.' },
      reads: { label: 'Reads only', hint: 'It reads and answers. It changes no file and sends nothing.' }
    },
    planNote: 'On your plan the Agent is held by the plan’s own program: nothing is sent, and you are not asked before a change inside the folder. A change here takes effect with its next Session.',
    failed: "That didn't save. Try again.",
    /** Brief 304: a freer level waits for an answer in Joyfillia's own window (the Owner's words with drawing JF-33,
     *  7 December 2026). */
    waiting: "Answer in Joyfillia's window to change this.",
    /** Brief 304, send-back 1: a yes in Joyfillia's own window, but the level was changed somewhere else meanwhile, so
     *  nothing was written. The orchestrator's words, the Owner's to change. */
    moved: 'Nothing was changed: the level was changed somewhere else while you were answering. Choose again.'
  },
  /** How hard the Agent thinks before it answers. */
  thinks: {
    title: 'How hard this Agent thinks',
    level: {
      low: { label: 'Thinks quickly', hint: 'Fast and cheap. Good for small, clear jobs.' },
      medium: { label: 'Thinks it through', hint: 'The usual. Good for most work.' },
      high: { label: 'Thinks hard', hint: 'Slower and costs more. Good for work that is hard to get right.' }
    },
    note: 'This is for this conversation.'
  },
  /** Whether the Agent thinks on the Owner's plan or on a key. */
  thinksOn: {
    title: 'How this Agent thinks',
    plan: {
      label: 'On your plan',
      hint: 'Your ChatGPT plan. Costs nothing extra. It works in its folder and sends nothing.',
      hintOff: 'Sign in on the AI accounts page first. Choosing this takes you there.'
    },
    key: {
      label: 'On a key',
      hint: (model: string) => (model ? `${model}. Your Budgets count it.` : 'Your Budgets count it.')
    },
    note: 'This is the Agent’s setting in all its conversations. A change takes effect with its next Session.'
  },
  /** A Session on its own copy of the folder (brief 040): the chip under a new Session's box, and the strip above the box. */
  onACopy: {
    title: 'Where this Session works',
    folder: { label: 'In the folder', hint: 'It works on the Workspace’s own files.' },
    copy: { label: 'On a copy', hint: 'It tries things on a copy. The folder is not touched until you merge.' },
    note: 'Changes not yet saved in the folder are saved first, so the copy starts from them.',
    making: 'Making a copy…',
    historyStarted: 'This folder had no history, so Joyfillia started one to make the copy.',
    failed: 'The copy could not be made. Try again.',
    strip: (workspace: string) => `On a copy of ${workspace}’s folder`,
    changed: 'Changed, not merged yet',
    unchanged: 'Nothing changed yet',
    merge: 'Merge into the folder',
    merging: 'Merging…',
    throwAway: 'Throw it away',
    sure: 'Throw away everything this Session did on its copy? The folder stays as it is.',
    yes: 'Yes, throw it away',
    no: 'Keep it',
    kept: 'Kept. Press Merge into the folder again to bring the rest in.',
    line: (agent: string, title: string) => (title ? `Work of ${agent}: ${title}` : `Work of ${agent} on a copy`),
    notDone: 'That did not work. Try again.',
    cannotTell:
      'Joyfillia cannot tell whether the merge was finished. Look in Save and share: if the copy is still under Copies, press Merge into the folder again. Nothing is merged twice.',
    /** Said on the new Session the person lands on. */
    merged: (workspace: string) => `Your work is now in ${workspace}’s folder.`,
    thrownAway: (workspace: string) => `The copy was thrown away. ${workspace}’s folder stays as it is.`
  },
  /** The page of a start that failed (components/boot-failure-overlay.tsx). */
  startPage: {
    specialRights:
      'Joyfillia was started by a program with special Windows rights and cannot run safely that way. Close it and start it from the Start menu.'
  },
  /** A Session that Joyfillia closes for the person (landing.ts). `line` says what had just happened. */
  landing: {
    notClosed: (line: string) => `${line} This Session could not be closed. Close it from the list.`,
    closed: 'Closed. You find it under Closed in the list.'
  },
  /** What the empty message box says. */
  box: {
    tell: (agent: string) => `Tell ${agent} what you need…`,
    message: (agent: string) => `Message ${agent}. It waits its turn…`
  },
  /** While the model is waited on (chat/waitWords.ts). */
  wait: {
    busy: (seconds: number) => `The model is busy. Trying again in ${seconds === 1 ? '1 second' : `${seconds} seconds`}.`,
    waiting: 'Waiting for the model.',
    still: 'Still waiting for the model.',
    connectingIn: (seconds: number) => `Still waiting for the model. Connecting again in ${seconds === 1 ? '1 second' : `${seconds} seconds`}.`,
    quiet: 'The model has gone quiet. Connecting again.',
    noAnswer: 'The model stopped before answering. Asking it to go on.'
  },
  /** Quick actions: the box over any screen, opened with Ctrl K. */
  quick: {
    title: 'Quick actions',
    field: 'What do you want to do?',
    do: 'Do',
    goTo: 'Go to',
    none: 'Nothing by that name.',
    /** Under it at Home, where no saved prompt is offered. */
    promptsInWorkspace: 'Saved prompts are in their Workspace.',
    keys: 'Arrow keys to move · Enter to open',
    anywhere: 'Open this from anywhere with Ctrl K',
    open: 'Search',
    newSession: 'New Session',
    newSessionHint: (agent: string, workspace: string) => `with ${agent}, in ${workspace}`,
    newWorkspace: 'New Workspace',
    newWorkspaceHint: 'a folder on this computer',
    terminal: 'Open the terminal',
    terminalHint: 'beside this conversation',
    hire: 'Hire an Agent',
    hireHint: 'for the JoyBot staff',
    session: (agent: string, state: string) => `Session · ${agent}${state ? ` · ${state}` : ''}`,
    conversation: (role: string) => (role ? `Agent · ${role}` : 'Agent'),
    file: (workspace: string) => `File · ${workspace}`,
    home: 'Home',
    homeHint: (n: number) => (n === 0 ? 'nothing needs you' : n === 1 ? '1 thing needs you' : `${n} things need you`),
    approvals: 'Inbox',
    brain: 'Brain',
    settings: 'Settings',
    accounts: 'AI accounts',
    accountsHint: 'Your plans and keys'
  },
  list: {
    /** The list's own name for the screen reader, after the place it shows. */
    label: (place: string) => `In ${place}`,
    spentToday: 'Spent today',
    of: (budget: string) => `of ${budget}`,
    staff: 'JoyBot staff',
    noFolder: 'This Workspace has no folder yet. Its Agents need one to work in.',
    giveFolder: 'Choose its folder',
    /** The row for the Workspace's folder: pressing it shows the folder in the computer's own file window. */
    folder: (name: string) => `Folder: ${name}`,
    showFolder: 'Open',
    changeFolder: 'Choose another folder',
    folderGone: 'That folder could not be opened. It may have been moved or renamed.',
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
    /** A character that cannot be chosen, because another Agent wears it. */
    wornBy: (character: string, agent: string) => `${character}, worn by ${agent}`,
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
  },
  /** What waits its turn above the message box. */
  queue: {
    next: 'NEXT',
    waiting: (count: number) => (count === 1 ? '1 message waits its turn' : `${count} messages wait their turn`),
    held: (count: number) => (count === 1 ? '1 message is held' : `${count} messages are held`)
  },
  /** How full the conversation is. */
  full: {
    label: (percent: number) => `${percent}% full`,
    says: (percent: number) => `This conversation is ${percent}% full`,
    note: 'An Agent can hold only so much of a conversation at once.',
    soon: 'It is nearly full. The Agent will sum up the older part by itself and carry on.',
    room: 'There is plenty of room.'
  },
  /** Under an Agent's reply: what it wrote and ran. */
  reply: {
    wrote: (count: number) => (count === 1 ? 'Wrote 1 file' : `Wrote ${count} files`),
    ran: (count: number) => (count === 1 ? 'Ran 1 command' : `Ran ${count} commands`),
    used: (count: number) => (count === 1 ? 'Used 1 other tool' : `Used ${count} other tools`),
    failed: (count: number) => (count === 1 ? '1 step did not work' : `${count} steps did not work`),
    show: 'Show',
    hide: 'Hide',
    terminal: 'Open the terminal',
    /** Beside the time of a reply that was thought on the Owner's plan. */
    onPlan: 'on your plan',
    /** In place of an answer that is only the lines Joyfillia reads (chat/ownLines.ts). */
    onlyChanges: 'Done. The changes are ready for you to save or merge.'
  },
  /** Lines the app words itself in a Session (chat/words.ts). */
  event: {
    /** The engine's "Self-improvement review" line: an Agent saved a note for itself. */
    learned: 'Noted something it learned',
    /** Stands where the engine's own name would show in such a line. */
    engineName: 'Joyfillia'
  }
} as const
