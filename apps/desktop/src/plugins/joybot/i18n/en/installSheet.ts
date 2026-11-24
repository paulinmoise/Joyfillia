/** Every word of the install sheet (JF-22). What a plugin wrote of itself is never in here: it is drawn as text. */
export const installSheet = {
  by: (maker: string) => `by ${maker}`,
  from: (address: string) => `from ${address}`,
  /** A plugin from the store: where it comes from is said by Joyfillia, never by the package (review 133). */
  fromStore: (maker: string) => `From the store, by ${maker}`,
  /** Stage 7, phase 14b: from the Owner's other computer, or shared with him. The sender's email is drawn apart, framed. */
  fromOtherComputer: 'From your other computer',
  sharedBy: 'Shared with you by',
  version: (version: string) => `Version ${version}`,
  commit: (id: string) => `commit ${id}`,
  reach: {
    heading: 'What it may reach',
    box: 'Its own box.',
    boxRest: ' It cannot see your files, your keys, your other plugins or the rest of Joyfillia.',
    talksTo: (host: string) => `Talks to ${host}`,
    onlyThis: 'Only this address. Everything it sends there leaves your computer.',
    account: (host: string) => `Uses your account at ${host}, through the Vault. The plugin never sees the key.`,
    pick: 'Opens a file you pick, each time',
    save: 'Saves a file where you choose',
    checkout: (maker: string, host: string) => `Can ask you to pay ${maker} at ${host}. You decide each time.`,
    nothing: 'Reaches nothing outside its box.',
    isNew: 'New since the version you have',
    removed: 'No longer in this version',
    oddHost: 'This address has letters outside a to z. The plain form is beside it.'
  },
  actions: {
    heading: 'What Agents may do with it',
    later: 'You can change these later on the Plugins page.',
    changed: 'Changed since the version you have',
    choices: { allowed: 'Allowed', asks_first: 'Asks first', not_allowed: 'Not allowed' },
    group: (says: string) => `What Agents may do: ${says}`
  },
  noKey: 'Joyfillia never asks for a key inside a plugin.',
  install: 'Install',
  installAllowing: (hosts: string) => `Install and allow ${hosts}`,
  addresses: (n: number) => `${n} addresses`,
  dont: "Don't install",
  working: 'Installing…',
  unreadable: 'Joyfillia could not read what this plugin asks for, so it cannot be installed.',
  failed: 'The plugin was not installed.'
} as const
