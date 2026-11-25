// Connected apps on screen (stage 5, phase 10b; drawings JF-18 and JF-19).
// Words not on the drawings are marked "not drawn" and listed in brief 204's report for the Owner.

import type { Level } from '../../apps/client'

const list = (names: string[]) =>
  names.length <= 1 ? (names[0] ?? '') : `${names.slice(0, -1).join(', ')} and ${names[names.length - 1]}`

const LEVEL_NAMES: Record<Level, string> = { read: 'Read only', write: 'Read and write', everything: 'Everything' }

export const apps = {
  title: 'Connected apps',
  subtitle: 'The apps your Agents may use, and what they may do there',
  loading: 'Reading…', // not drawn
  unknown: 'Connected apps cannot be read right now.', // not drawn
  failed: "That didn't work. Try again.", // not drawn
  levels: LEVEL_NAMES,
  levelLabel: (app: string) => `How much ${app} allows`, // read out only
  yours: {
    title: 'Your apps',
    note: 'Each app does only what you allow. Your Agents never see a password.',
    none: 'No app is connected yet. Add one that is ready, or any other by its address.', // not drawn
    /** Mail by its kind and the Owner's name for it: "Mail (work)". */
    mail: (name: string) => `Mail (${name})`,
    chip: { read: 'Read only', signedOut: 'Signed out', working: 'Working' },
    mayUse: (agents: string[]) => `${list(agents)} may use it`,
    nobody: 'No Agent may use it yet', // not drawn
    readToday: (n: number) => `${n} ${n === 1 ? 'thing' : 'things'} read today`,
    asksFirst: 'asks before it changes anything',
    signInAgain: 'Sign in again to use it',
    signIn: 'Sign in',
    open: (app: string) => `Open ${app}`, // read out only
    readOnly: {
      title: 'What “Read only” means',
      note: 'An Agent may look and search. It cannot send, change or delete anything in that app. Ask for more in the app’s settings.'
    }
  },
  add: {
    title: 'Add an app',
    byAddress: 'Add by address',
    note: 'Pick one that is ready, or add any other by its address.',
    add: 'Add',
    addLabel: (app: string) => `Add ${app}`, // read out only
    seeAll: (n: number) => `See all ${n}`,
    none: 'No ready app can be listed right now.' // not drawn
  },
  machine: {
    title: 'The browser and this computer',
    browser: 'The browser',
    rules: 'Rules',
    computer: 'This computer',
    off: 'Off for everyone',
    turnOn: 'Turn on for one Agent',
    note: 'Each step asks you first. Never in a Loop.'
  },
  // The dialog that adds one app (not drawn: JF-18 shows only "Add" and "Add by address").
  adding: {
    titleByAddress: 'Add by address',
    title: (app: string) => `Add ${app}`,
    name: 'Its name here',
    nameHint: 'Two accounts of one app get two names, such as Work and Home.',
    address: 'Its address',
    addressHint: 'Starts with https://. Joyfillia checks it before anything is kept.',
    at: (host: string) => `At ${host}`,
    who: 'Who may use it',
    add: 'Add',
    cancel: 'Cancel',
    working: 'Adding…'
  },
  // Signing in, in the Owner's browser (not drawn: JF-18 shows only "Sign in").
  signingIn: {
    title: (app: string) => `Sign in to ${app}`,
    opens: (host: string) => `Your browser opens ${host}.`,
    forAgent: (agent: string) => `For ${agent}.`,
    open: 'Open',
    notNow: 'Not now',
    finish: 'Finish in your browser, then come back.',
    done: 'Done',
    notYet: 'The sign-in is not finished yet.',
    failed: 'The sign-in did not work. Try again.'
  },
  dialog: {
    added: (date: string) => `added ${date}`,
    levelNote: {
      read: 'Your Agents may look and search. They cannot send, change or delete anything.', // not drawn
      write: 'Your Agents may look, search and draft. Nothing leaves without you.',
      everything: 'Your Agents may also pay. Paying always asks.' // not drawn
    } satisfies Record<Level, string>,
    ask: {
      title: 'Ask before it changes anything',
      note: 'Sending and deleting are changes. Paying always asks.'
    },
    who: 'Who may use it',
    addAgent: 'Add',
    removeAgent: (agent: string) => `Take ${agent} off`, // read out only
    actions: 'Actions',
    reads: 'reads',
    changes: 'changes',
    asks: 'asks',
    doesNotAsk: 'does not ask', // not drawn
    asksLabel: (action: string) => `Whether ${action} asks first`, // read out only
    switchLabel: (action: string) => `${action} on or off`, // read out only
    noActions: 'The list of actions comes once an Agent is signed in.', // not drawn
    done: 'What was done',
    nothingDone: 'Nothing yet.', // not drawn
    call: (agent: string, action: string, time: string) => `${agent}: ${action} · ${time}`, // not drawn: the record keeps no argument
    outcome: { asked: 'asked you', refused: 'refused' } as Record<string, string>, // not drawn
    seeAll: 'See all',
    remove: 'Remove this app',
    removeAsk: {
      title: (app: string) => `Remove ${app}?`, // not drawn
      note: 'Your Agents lose it at once. Its sign-ins stay in your browser’s account until you end them there.', // not drawn
      yes: 'Remove', // not drawn
      keep: 'Keep it' // not drawn
    },
    cancel: 'Cancel',
    save: 'Save',
    saving: 'Saving…' // not drawn
  },
  quick: { label: 'Connected apps', hint: 'Apps your Agents may use' }, // not drawn
  settings: { title: 'Connected apps', note: 'The apps your Agents may use, and what they may do there.', open: 'Open Connected apps' } // not drawn
}
