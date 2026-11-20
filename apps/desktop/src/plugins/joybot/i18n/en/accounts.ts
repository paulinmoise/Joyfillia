const agents = (n: number) => `${n} ${n === 1 ? 'Agent' : 'Agents'}`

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
    has: (count: number) => `Has a key · ${agents(count)}`,
    none: 'No key yet. Add one for work that sends.',
    unknown: 'Your keys cannot be read right now.'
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
