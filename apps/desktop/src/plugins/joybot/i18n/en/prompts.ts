export const prompts = {
  quick: {
    /** The group in quick actions, between "Do" and "Go to". */
    title: 'Prompts'
  },
  save: {
    button: 'Save as a prompt',
    nameLabel: 'Name of the prompt',
    save: 'Save',
    cancel: 'Cancel',
    saved: 'Saved as a prompt',
    noWorkspace: 'This Session is not in a Workspace, so there is nowhere to keep a prompt.',
    failed: "That didn't work. Try again."
  }
} as const
