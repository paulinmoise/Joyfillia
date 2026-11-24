const agents = (n: number) => `${n} ${n === 1 ? 'Agent' : 'Agents'}`
const whole = (n: number) => n.toLocaleString('en-GB')

export const accounts = {
  title: 'AI accounts',
  subtitle: 'How your Agents think, and what it costs you',
  loading: 'Reading…',
  unknown: 'Your AI accounts cannot be read right now.',
  failed: "That didn't work. Try again.",
  plan: {
    title: 'On your plan',
    note: 'A plan you already pay for does the thinking, through its own program. It costs you nothing extra.',
    switchLabel: (name: string) => `Use the ${name}`,
    state: {
      working: 'Working',
      off: 'Switched off',
      notInstalled: 'Not on this computer',
      notSignedIn: 'Not signed in',
      waiting: 'Finish in your browser',
      unknown: "Can't tell right now"
    },
    checkAgain: 'Check again'
  },
  chat: {
    name: 'ChatGPT plan',
    how: 'Through Codex, which is on this computer. You sign in there; Joyfillia never sees your sign-in.',
    notInstalled: 'Codex is not on this computer. Install it from its maker, then come back here.',
    notSignedIn: 'Joyfillia keeps its own sign-in for Codex, apart from your own use of it. Sign in once to start.',
    signIn: 'Sign in to ChatGPT',
    waiting: 'A page opened in your browser. Finish there, and this row turns to Working.',
    cancel: 'Cancel',
    signInFailed: 'The sign-in did not finish. Try again.',
    use: (count: number, runs: number) => `${agents(count)} ${count === 1 ? 'thinks' : 'think'} on it · ${runs} ${runs === 1 ? 'run' : 'runs'} today`,
    takeOut: 'Take Joyfillia out again',
    takeOutNote: 'Signs out here and removes Joyfillia’s own sign-in. Your own use of Codex is not touched.',
    takenOut: 'Joyfillia is signed out.'
  },
  claude: {
    name: 'Claude plan',
    tag: 'For hand-offs',
    how: 'Through Claude Code, which is on this computer. An Agent hands it one Task at a time; two run at once at most.',
    notInstalled: 'Claude Code is not on this computer. Install it from its maker, then come back here.',
    notSignedIn: 'Claude Code is not signed in. Open it once and sign in there.',
    use: (n: number) => `${n} ${n === 1 ? 'hand-off' : 'hand-offs'} today`
  },
  may: {
    title: 'What an Agent on a plan may do',
    note: 'It reads and changes files in its Workspace’s folder. It cannot send anything outside your Company: the plan’s own program stops it. For work that sends, give that Agent a key.'
  },
  key: {
    title: 'On a key',
    note: 'You pay the provider for what your Agents use. Budgets count it.',
    add: 'Add a key',
    working: (count: number) => `Working · ${agents(count)}`,
    refused: 'The key does not answer. Check it.',
    unchecked: (count: number) => `Could not be asked right now · ${agents(count)}`,
    today: (amount: string) => `${amount} today`,
    check: 'Check',
    replace: 'Replace',
    remove: 'Remove',
    removeAsk: (name: string, count: number) =>
      count === 0
        ? `Remove the ${name} key from this computer?`
        : `Remove the ${name} key? ${agents(count)} ${count === 1 ? 'thinks' : 'think'} on it and will stop answering.`,
    removeYes: 'Remove the key',
    keep: 'Keep it',
    none: 'No key yet. Add one for work that sends.',
    unknown: 'Your keys cannot be read right now.',
    failed: "That didn't work. Try again.",
    dialog: {
      title: 'Add a key',
      lead: 'The key goes straight to the engine on this computer and is never shown again.',
      provider: 'Provider',
      key: 'Key',
      placeholder: 'Paste the key',
      save: 'Check and save',
      checking: 'Asking the provider…',
      cancel: 'Cancel',
      empty: 'Paste a key first.',
      refused: (name: string) => `${name} does not know this key. Check it and paste it again.`,
      unchecked: (name: string) => `${name} could not be asked right now, so the key was not kept. Try again in a moment.`,
      notSaved: 'The key was not kept. Try again.',
      other: 'Another provider',
      otherNote: 'Any other provider is added in the engine settings.'
    }
  },
  agents: {
    title: 'How each Agent thinks',
    note: 'A change takes effect with the Agent’s next Session.',
    plan: 'On your plan',
    key: 'On a key',
    choose: (name: string) => `How ${name} thinks`,
    onPlan: 'ChatGPT plan · works in its folder, sends nothing',
    model: (model: string) => `${model} · change`,
    noModel: 'No model yet · choose one',
    runs: (n: number) => `${n} ${n === 1 ? 'run' : 'runs'} today`,
    next: (name: string) => `Done. ${name} thinks that way from its next Session.`,
    planFirst: 'To put an Agent on your plan, sign in to it above first.',
    picker: {
      title: (name: string) => `A model for ${name}`,
      lead: 'The models your keys offer. Prices are for a million tokens, at the provider’s list price.',
      search: 'Search the models',
      list: 'Models',
      costs: (provider: string, price: string) => `${provider} · ${price}`,
      pin: (model: string) => `Pin ${model}`,
      unpin: (model: string) => `Unpin ${model}`,
      none: 'No model by that name.',
      noKey: 'There is no key yet. Add one first.',
      unknown: 'The models cannot be read right now.',
      note: 'Pinned models stay at the top.'
    }
  },
  // Stage 7, phase 12 (brief 123): Joyfillia credits, a row of this page, and the picker's credits line.
  credits: {
    title: 'Joyfillia credits',
    note: 'Hosted models, paid with credits. No key and no plan needed.',
    notYet: 'Not available yet',
    loading: 'Reading…',
    balance: (count: number) => `${whole(count)} ${count === 1 ? 'credit' : 'credits'}`,
    monthly: (count: number, renews: string) => `Monthly: ${whole(count)}, renews on ${renews}`,
    packs: (count: number) => `Packs: ${whole(count)} left, they never run out`,
    usual: (count: number) => `A usual turn on the quick model costs about ${whole(count)} ${count === 1 ? 'credit' : 'credits'}.`,
    signIn: 'Sign in under Your account to buy and use credits.',
    buy: 'Buy credits',
    testService: 'This is the test service on this computer.',
    perTurn: (count: number) => `about ${whole(count)} ${count === 1 ? 'credit' : 'credits'} a turn`
  },
  starts: {
    title: 'A new Agent starts',
    label: 'How a new Agent thinks',
    plan: 'On your plan · ChatGPT',
    key: 'On a key',
    note: 'You can change it for any Agent.',
    planFirst: 'Sign in to your plan first.'
  }
} as const
