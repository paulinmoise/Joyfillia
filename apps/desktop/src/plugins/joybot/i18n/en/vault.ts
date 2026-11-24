// The Vault on screen (stage 5, phase 9; drawing JF-20).

const list = (names: string[]) =>
  names.length <= 1 ? (names[0] ?? '') : `${names.slice(0, -1).join(', ')} and ${names[names.length - 1]}`

export const vault = {
  title: 'The Vault',
  subtitle: "Keys and passwords, kept by Windows. No Agent's program can read the Vault's files.",
  loading: 'Reading…',
  unknown: 'The Vault cannot be read right now.',
  failed: "That didn't work. Try again.",
  list: {
    title: 'In the Vault',
    note: 'Your Agents use these by name. A model never reads the value; a command you let use a key can send it.',
    none: 'Nothing is in the Vault yet. Add a key, a password or a login for a site.',
    change: 'Change',
    changeLabel: (name: string) => `Change ${name}`,
    // The soft line under a name: what it is, then where it may be used.
    key: 'A key for any site',
    keyFor: (host: string) => `Only for ${host}`,
    password: 'A password',
    login: (site: string) => `A saved login for ${site}`,
    usedIn: (workspaces: string[]) => `used by name in ${list(workspaces)}`,
    notChosen: 'not chosen for any Workspace yet',
    mayUse: (agents: string[]) => `${list(agents)} may use it`,
    asksFirst: 'asks first the first time',
    how: {
      title: 'How your Agents use them',
      note: 'An Agent names one, like “Delivery service key”. Joyfillia hands the value to that one command and hides it from what the Agent reads. A command that could send it anywhere but the key’s own site asks you first.'
    }
  },
  add: {
    title: 'Add to the Vault',
    note: 'A key, a password, or a login for a site.',
    open: 'Add'
  },
  before: {
    title: 'Keys from before',
    left: (n: number) =>
      `${n} ${n === 1 ? 'key is' : 'keys are'} still in an older file that any program on this computer can read.`,
    move: 'Move them into the Vault',
    moved: 'All keys are in the Vault',
    putBack: 'Put them back',
    unknown: 'Whether keys are still in the older file cannot be told right now.',
    none: 'No keys were found, in the older file or in the Vault.',
    notMoved: (key: string, agent: string, why: string) => `${key} of ${agent} did not move${why ? `: ${why}` : '.'}`,
    restart: 'Your Agents use them after Joyfillia starts again.',
    ask: {
      title: 'Put the keys back?',
      note: 'They go back into the older file, where any program on this computer can read them.',
      yes: 'Put them back',
      keep: 'Keep them in the Vault'
    },
    working: 'Working…'
  },
  dialog: {
    addTitle: 'Add to the Vault',
    changeTitle: (name: string) => `Change ${name}`,
    lead: 'Typed once, never shown again, to anyone. To change it, type it again.',
    kind: 'What it is',
    kinds: { key: 'A key', password: 'A password', login: 'A saved login' },
    name: 'Name',
    namePlaceholder: 'Delivery service key',
    host: 'The one site it is for',
    hostOptional: 'Leave empty if it may be used for any site.',
    hostPlaceholder: 'api.delivery.example',
    site: 'The site',
    sitePlaceholder: 'shop.example',
    username: 'The name you sign in with',
    value: { key: 'The key', password: 'The password', login: 'The password' },
    valueNew: 'Type the new value. The old one is not shown.',
    empty: 'Type the value first.',
    noName: 'Give it a name first.',
    noSite: 'Say which site it is for.',
    sending: 'Keeping it…',
    notSaved: 'It was not kept. Type it again.',
    add: 'Add',
    save: 'Save',
    cancel: 'Cancel',
    yes: (agent: string) => `${agent} may use it without asking`,
    takeBack: 'Take back',
    remove: 'Remove from the Vault',
    removeAsk: (name: string) => `Remove ${name}? Agents that use it by name can no longer.`,
    widenAsk: 'This key could then go to any site.',
    widenYes: 'Let it go to any site',
    widenKeep: 'Keep its site',
    removeYes: 'Remove',
    keep: 'Keep it'
  },
  workspace: {
    title: 'Names from the Vault',
    hint: 'An Agent working here may use only the names ticked.',
    none: 'Nothing is in the Vault yet.',
    unknown: 'The Vault cannot be read right now; its names are left as they are.',
    tick: (name: string) => `Agents here may use ${name}`,
    notSaved: (workspace: string, why: null | string) =>
      `${workspace} was made, but its names from the Vault could not be saved.${why ? ` ${why}` : ''}`,
    tryAgain: 'Try the names again',
    close: 'Close'
  },
  settings: {
    title: 'The Vault',
    note: 'Keys, passwords and saved logins your Agents use by name. A value is typed once and never shown again.',
    open: 'Open the Vault'
  },
  quick: {
    label: 'The Vault',
    hint: 'Keys, passwords and saved logins'
  }
}
