// What the Owner reads on Your account (D1, JF-26) and in Sign in. The sentences for a refusal are the
// add-on's own (`online.py`), shown as they come; these are the words around them.
export const account = {
  title: 'Your account',
  /** Only when the app was handed the test service on this computer (stage 7 design, "The stand-in"). */
  testService: 'Test service on this computer',
  loading: 'Reading your account…',
  unreachable: "Your account cannot be shown, because Joyfillia's add-on did not answer.",
  failed: 'That did not work. Try again.',
  card: {
    title: 'Account',
    signedInAs: 'Signed in as',
    signedIn: 'Signed in',
    none: "You don't need an account. Sign in to use Pro on two computers, buy credits and publish links.",
    signIn: 'Sign in',
    signOut: 'Sign out',
    signOutEverywhere: 'Sign out everywhere',
    notTold: 'Signed out on this computer. The online service could not be told.',
    everywhere: 'Signed out on every computer.'
  },
  signIn: {
    title: 'Sign in',
    email: 'Your email',
    send: 'Send me a code',
    sent: (email: string) => `We sent a code to ${email}. It works for 10 minutes.`,
    code: 'The 8-digit code',
    submit: 'Sign in',
    again: 'Send it again',
    againIn: (seconds: number) => `Send it again in ${seconds} s`,
    noNeed: "You don't need an account to use Joyfillia.",
    cancel: 'Cancel',
    off: 'The online service is off, so nothing is sent.'
  },
  delete: {
    open: 'Delete my account',
    title: 'Delete my account',
    what:
      'This deletes your account and everything Joyfillia\'s online service keeps for it: your email, Pro bought with it and its computers, your credits, your published and live links, your synced and shared plugins, and what you put in the store. Nothing on this computer is deleted.',
    send: 'Send me a code',
    sent: (email: string) => `We sent a code to ${email}. Type it to delete your account.`,
    code: 'The 8-digit code',
    confirm: 'Delete my account',
    keep: 'Keep my account',
    done: 'Your account is deleted.'
  }
} as const
