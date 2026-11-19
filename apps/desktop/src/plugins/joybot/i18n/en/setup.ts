export const setup = {
  step: (n: number, of: number) => `Step ${n} of ${of}`,
  loading: 'Getting things ready…',
  unreachable: "Joyfillia can't reach its engine right now.",
  tryAgain: 'Try again',
  you: {
    title: 'Welcome to Joyfillia',
    lead: 'You are about to run your own Company of AI Agents. First, who are you?',
    owner: 'Your name',
    ownerPlaceholder: 'What your Agents call you',
    company: "Your Company's name",
    companyPlaceholder: 'For example: Kigali Bakes',
    email: 'Where your Agents email you (optional)',
    emailPlaceholder: 'you@example.com',
    note: 'Your Agents are told these names. You can change them later in Settings.',
    continue: 'Continue',
    saving: 'Saving…',
    missing: "Type your name and your Company's name to go on.",
    failed: "That didn't save. Try again."
  },
  model: {
    title: 'Connect a model',
    lead: 'Your Agents think with an AI model. You connect one with a key from a model provider, and you pay that provider for what your Agents use.',
    how: 'The simplest way is one key from OpenRouter. It works with many models, and Joyfillia starts your Agents on a low-cost one. You can change the model later.',
    getKey: 'Get an OpenRouter key',
    key: 'Your OpenRouter key',
    keyPlaceholder: 'Paste your key here',
    connect: 'Connect',
    connecting: 'Connecting…',
    notSaved: "That key couldn't be saved. Try again.",
    refused: 'OpenRouter does not know this key. Check that you copied all of it, and paste it again.',
    unchecked: 'The key could not be checked with OpenRouter. Is this computer online? Try again in a moment.',
    noAnswer: 'The key is saved, but the model does not answer with it. Check the key and try again.',
    other: 'Have a key from another provider? Add it there, pick a model, then come back and check again.',
    openOther: 'Use another provider',
    check: 'Check again',
    checking: 'Checking…',
    notYet: 'No model is connected yet.',
    note: 'Your key stays on this computer, in the engine’s own key file.'
  },
  meet: {
    title: (name: string) => `Meet ${name}`,
    lead: (name: string, owner: string) =>
      `${name} is your Chief of Staff: the first Agent of your Company, and the one you tell what you need${owner ? `, ${owner}` : ''}.`,
    note: 'You can hire more Agents, and rename any of them, whenever you like.',
    hello: (name: string) => `Say hello to ${name}`,
    working: 'One moment…',
    failed: (name: string) => `${name} couldn't be set up just now. Try again.`
  },
  /** Sent once to the Chief of Staff's own conversation, as if the Owner had typed it. */
  hello:
    'We are just getting started. Say hello to me in two or three sentences: who you are, and what you can do for me and my Company.'
} as const
