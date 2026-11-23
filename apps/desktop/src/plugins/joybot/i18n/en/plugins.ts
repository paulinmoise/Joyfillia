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
    reachNothing: 'Reaches nothing outside its box',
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
  }
} as const
