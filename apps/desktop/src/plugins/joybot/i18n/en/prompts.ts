export const prompts = {
  quick: {
    /** The group in quick actions, between "Do" and "Go to". */
    title: 'Prompts'
  },
  /** The card that renames and deletes a Workspace's saved prompts, and the ways into it. */
  manage: {
    open: 'Rename or delete prompts',
    title: (workspace: string) => `Saved prompts in ${workspace}`,
    close: 'Close',
    loading: 'Opening your prompts…',
    unreadable: "Your prompts can't be read. Close this and try again.",
    none: 'No saved prompts here.',
    rename: 'Rename',
    renameOf: (name: string) => `Rename ${name}`,
    delete: 'Delete',
    deleteOf: (name: string) => `Delete ${name}`,
    saveName: 'Save the name',
    needsName: 'A prompt needs a name.',
    ask: (name: string) => `Delete the prompt “${name}”? It is removed for good.`,
    yes: 'Delete for good',
    keep: 'Keep it'
  },
  save: {
    button: 'Save as a prompt',
    nameLabel: 'Name of the prompt',
    save: 'Save',
    cancel: 'Cancel',
    saved: 'Saved as a prompt',
    showSaved: 'Show saved prompts',
    noWorkspace: 'This Session is not in a Workspace, so there is nowhere to keep a prompt.',
    failed: "That didn't work. Try again."
  }
} as const
