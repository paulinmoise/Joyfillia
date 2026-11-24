// What the Owner reads about his plugins on his other computers (stage 7, phase 14b, brief 150): the switch
// on Your account (D1, card 5) and the card on the Approvals screen. A plugin's name and a sender's email
// are someone else's words: they are never inside these sentences, only drawn beside them, framed.
export const sync = {
  card: {
    title: 'Your plugins on your other computers',
    line: 'Your plugins follow you to your other computer. Keys, sign-ins and the Brain never do.',
    switch: 'Your plugins follow you to your other computer',
    signInFirst: 'Sign in to switch this on.',
    working: 'Sending your plugins and looking for new ones…',
    sent: (n: number) =>
      n === 1 ? 'One plugin was sent to your other computers.' : `${n} plugins were sent to your other computers.`,
    waiting: (n: number) =>
      n === 1
        ? 'One plugin waits for you on the Approvals screen.'
        : `${n} plugins wait for you on the Approvals screen.`,
    notSent: 'Not sent:',
    arrivedRefused: (n: number) =>
      n === 1 ? 'One plugin that arrived could not be opened.' : `${n} plugins that arrived could not be opened.`,
    failed: 'That did not work. Try again.'
  },
  offer: {
    heading: 'Plugins for this computer',
    fromOther: 'A plugin came from your other computer:',
    sharedBy: 'A plugin was shared with you by',
    named: 'It is called',
    canDo: 'It can:',
    question: 'Install it here?',
    install: 'Install',
    notHere: 'Not here',
    installed: 'Installed.',
    unreadable: 'Joyfillia could not read this plugin, so it cannot be installed.',
    refusedFromOther: 'A plugin from your other computer could not be opened.',
    refusedShared: 'A plugin shared with you could not be opened.',
    failed: 'That did not work. Try again.',
    reach: {
      box: 'keep notes in its own box',
      talksTo: (host: string) => `talk to ${host}`,
      account: (host: string) => `use your account at ${host}, through the Vault`,
      pick: 'open a file you pick',
      save: 'save a file where you choose',
      checkout: (host: string) => `ask you to pay at ${host}`
    }
  }
} as const
