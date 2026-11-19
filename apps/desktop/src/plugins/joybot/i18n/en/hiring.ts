export const hiring = {
  title: 'Hire an Agent',
  name: 'Name',
  namePlaceholder: 'What you call this Agent',
  role: 'Role',
  rolePlaceholder: 'What this Agent does, in one sentence',
  workspace: 'Workspace',
  noWorkspace: 'None for now',
  workspaceNote: 'Members of a Workspace share what they learn.',
  hire: 'Hire',
  hiring: 'Hiring…',
  cancel: 'Cancel',
  close: 'Close',
  tryAgain: 'Try again',
  connectModel: 'Connect a model',
  /** What is going on while the Owner waits, by step. */
  steps: {
    text: 'Getting ready…',
    create: 'Creating the Agent…',
    record: 'Saving its name and role…',
    key: 'Setting up its keys…',
    attach: 'Connecting it to the Brain…',
    workspace: 'Adding it to the Workspace…',
    finish: 'Finishing…'
  },
  /** What to tell the Owner when a step failed. */
  failedAt: {
    text: (name: string) => `${name} could not be created. Nothing was changed.`,
    create: (name: string) => `${name} could not be created. Nothing was changed.`,
    record: (name: string) => `${name} was created, but is not finished.`,
    key: (name: string) => `${name} was created, but is not finished.`,
    attach: (name: string) => `${name} was created, but could not be connected to the Brain.`,
    workspace: (name: string) => `${name} was created, but could not be added to the Workspace.`,
    finish: (name: string) => `${name} was created, but is not finished.`
  },
  noModel: (name: string) => `${name} is hired, but cannot answer yet: no model is connected.`,
  /** Sent once to a new Agent's own conversation, as if the Owner had typed it. */
  hello: 'You have just been hired. Say hello to me in one or two sentences: who you are and what you will do.',
  notFinished: 'Not finished',
  finish: 'Finish',
  finishLabel: (name: string) => `Finish hiring ${name}`,
  finishing: 'Finishing…',
  finishFailed: "That didn't finish. Try again.",
  refused: {
    taken: (name: string) => `You already have an Agent called ${name}.`,
    appName: 'That name belongs to the app. Pick another.',
    noRole: 'An Agent needs a role: what it does, in one sentence.'
  }
} as const
