// What the Owner reads on the Plugins page. A plugin's own name, maker and words are never here: they
// come from its manifest and are drawn as text, cut to a length (`plugins/api.ts`).
export const plugins = {
  title: 'Plugins',
  subtitle: 'Small tools you can add to your work',
  shelf: {
    paused: 'Plugins are paused: Joyfillia is running without its safety sandbox on this computer.',
    loading: 'Reading your plugins…',
    unreachable: 'Your plugins cannot be read right now.',
    stale: 'The engine is not answering. What you see is how things last were.',
    unreadable: (n: number) => (n === 1 ? 'One plugin could not be read, so it is not shown.' : `${n} plugins could not be read, so they are not shown.`),
    empty: 'No plugins are installed.',
    failed: 'That did not work. Try again.',
    by: (maker: string, version: string) => `${maker} · version ${version}`,
    fromStore: (maker: string, version: string) => `From the store, by ${maker} · version ${version}`,
    fromOtherComputer: (version: string) => `From your other computer · version ${version}`,
    sharedBy: 'Shared with you by',
    version: (version: string) => `version ${version}`,
    reachNothing: 'Reaches nothing outside its box',
    opens: 'Opens a file you pick',
    saves: 'Saves a file where you choose',
    opensAndSaves: 'Opens and saves files you choose',
    talksTo: (hosts: string) => `Talks to ${hosts}`,
    andMore: (n: number) => `and ${n} more`,
    open: 'Open',
    copy: 'Copy to change it',
    copyTo: 'Copy into which Workspace?',
    copyNoFolder: 'This Workspace has no folder yet. Give it one, and a plugin can be copied into it.',
    copyNoWorkspace: 'Make a Workspace first, and a plugin can be copied into it.',
    copied: (name: string, workspace: string, path: string) => `Copied ${name} into ${workspace}, at ${path}. Change it there; it is not installed until you say so.`,
    more: (name: string) => `More for ${name}`,
    remove: 'Remove',
    removeQuestion: (name: string) => `Remove ${name}?`,
    removeKeep: 'Remove, keep its data',
    removeAll: 'Remove and delete its data',
    removeCancel: 'Keep it',
    removed: (name: string) => `Removed ${name}.`,
    mayDo: 'What Agents may do',
    mayDoFor: (name: string) => `What Agents may do with ${name}`,
    noActions: 'It has nothing for an Agent to do.',
    changes: 'Changes things',
    choose: (action: string) => `What Agents may do: ${action}`,
    choices: { allowed: 'Allowed', asks_first: 'Asks first', not_allowed: 'Not allowed' }
  },
  // Stage 6, phase 5a (brief 125): a plugin in a tab of the tool panel, and the Plugins button in the bar.
  tab: {
    title: 'Plugins',
    by: (maker: string) => `Plugin by ${maker}`,
    fromStore: (maker: string) => `Plugin from the store, by ${maker}`,
    fromOtherComputer: 'Plugin from your other computer',
    sharedBy: (email: string) => `Plugin shared with you by “${email}”`,
    tabs: 'Open plugins',
    stop: (name: string) => `Stop ${name}`,
    box: (name: string) => `${name}, a plugin`,
    none: 'No plugin is open. Pick one from Plugins in the bar.',
    noWorkspace: 'A plugin opens in a Session of a Workspace, which keeps its data.'
  },
  menu: {
    button: 'Plugins',
    running: (n: number) => (n === 1 ? 'Plugins: one is answering an Agent' : `Plugins: ${n} are answering Agents`),
    loading: 'Reading your plugins…',
    unreachable: 'Your plugins cannot be read right now.',
    empty: 'No plugins are installed.',
    answering: (name: string) => `${name} is answering an Agent`,
    stop: (name: string) => `Stop ${name}`,
    all: 'All plugins…',
    close: 'Close the menu'
  },
  // Stage 6, phase 7 (brief 137): install from a link, and look for an update of one installed from a link.
  link: {
    open: 'Install from a link',
    address: 'The https address of its git repository',
    addressHint: 'https://git.example.org/ana/timer.git',
    folder: 'Folder inside it, if any',
    folderHint: 'plugins/timer',
    look: 'Look at it',
    looking: 'Fetching…',
    cancel: 'Cancel',
    update: 'Look for an update',
    upToDate: (name: string, commit: string) => `${name} is up to date (commit ${commit}).`,
    installed: (name: string) => `Installed ${name}.`
  }
} as const

// Stage 6, phase 6 (brief 136): an Agent builds a plugin. "New plugin…" (JF-23), the drawing card, the draft box.
export const pluginBuilds = {
  menuItem: 'New plugin…',
  title: 'New plugin',
  lead: 'An Agent builds it in this Workspace and shows you a drawing first.',
  what: 'What should it do?',
  whatPlaceholder: 'Keep a list of cake orders for the week, with the day each one is picked up.',
  kinds: {
    simple: { name: 'Simple', line: 'Works on its own. Reaches nothing.' },
    service: { name: 'Talks to one service', line: 'Fetches from one address you name.' },
    account: { name: 'Your own account', line: 'Uses your account at one service, through the Vault.' },
    paid: { name: 'Paid', line: 'You sell it through your own checkout.' }
  },
  vaultLater: 'Comes with the Vault',
  who: 'Who builds it',
  start: 'Start',
  cancel: 'Cancel',
  noSession: 'Open a Session of a Workspace first: the plugin is built in its folder.',
  notPut: 'The request could not be put in the message box. Try again.',
  /** The Owner's message to the Agent. `what` is his own words. */
  request: (what: string, kind: string) =>
    `Build me a plugin for this Workspace: ${what}\n\n` +
    `Start it with plugin_start, kind ${kind}. Ask me your questions once, in one message. ` +
    'Then show me a drawing first: its first page with no data and no reach, opened with plugin_check. ' +
    'When I say "Build it", build it, run plugin_check with an example for every action until it passes, ' +
    'then ask to install it with plugin_install. I say yes on the install sheet.',
  drawing: {
    label: 'Here is how it will look',
    picture: (name: string) => `A drawing of ${name}`,
    build: 'Build it',
    change: 'Change something',
    buildSays: 'Build it.',
    changeSays: 'Change something: '
  },
  draftRunning: (id: string) => `A draft of ${id} is being checked`,
  draftStop: (id: string) => `Stop the draft of ${id}`
} as const

// Stage 6, phase 8a (brief 162): "Pay the maker", when a paid plugin in sight asks to be paid. The title is Joyfillia's
// words alone; the plugin's name and its maker (the one the shelf kept, never the plugin's claim) stand on lines of
// their own after Joyfillia's labels, each whole or said as "This plugin" / "its maker". The host is its checkout's.
export const payTheMaker = {
  title: 'Pay the maker?',
  plugin: (name: null | string) => `Plugin: ${name ?? 'This plugin'}`,
  maker: (maker: null | string) => `Made by: ${maker ?? 'its maker'}`,
  line: (host: string) => `This opens ${host} in your browser. Joyfillia does not see or take the payment.`,
  open: 'Open the checkout',
  notNow: 'Not now',
  failed: 'The checkout could not be opened. Nothing was paid.'
} as const
