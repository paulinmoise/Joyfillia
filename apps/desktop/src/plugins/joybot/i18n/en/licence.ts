// What the Owner reads about Free's limits. The sentences for a limit that is met are the add-on's own
// (`licence.py`), shown as they come; these are the words around them.
export const licence = {
  /** Under Home's Workspaces, as drawn on JF-04. */
  freeLine: (used: number, limit: number) => `${used} of ${limit} Workspaces on Free`,
  /** In New Workspace, as drawn on JF-05. */
  willBe: (next: number, limit: number) => `This will be ${next} of ${limit} Workspaces on Free`,
  getPro: 'Get Pro',
  seePro: 'See Pro',
  /** Get Pro, as drawn on JF-27. When it opens because a limit was met, its title is the add-on's. */
  dialog: {
    title: 'Joyfillia Pro',
    free: 'Free',
    pro: 'Pro',
    /** The rows of docs/product/free-and-pro.md, as the drawing words them (a test holds them to it). */
    rows: [
      { label: 'Workspaces', free: '3', pro: 'No limit' },
      { label: 'Open Sessions in each Workspace', free: '5', pro: 'No limit' },
      { label: 'A team at work', free: '1 Boss with 3 workers', pro: 'No limit' },
      { label: 'JoyBot Agents', free: '4', pro: 'Up to 100' },
      { label: 'Published links', free: '3', pro: 'No limit' },
      { label: 'Live links at once', free: '1', pro: '25' },
      { label: 'Computers', free: 'No account needed', pro: '2' }
    ],
    prices: [
      { price: '$9.99', what: 'a month' },
      { price: '$99', what: 'a year, two months free' },
      { price: '$199', what: 'once, every later version included' }
    ],
    refunded: 'Refunded within 30 days.',
    haveCode: 'I have a Pro code',
    buy: 'Buy on the website',
    buyOff: 'Buying is not open on this copy of Joyfillia.',
    foot: 'Nothing you made is locked or deleted on Free.',
    codeLabel: 'Pro code',
    codePlaceholder: 'JF-ABCD-EFGH-2345-6789',
    unlock: 'Unlock Pro',
    unlocking: 'Unlocking…',
    moveHere: 'Move Pro here',
    cancel: 'Cancel',
    lastSeen: (name: string, date: string) => `${name}, last seen ${date}`,
    movesFrom: 'The computer seen least lately loses Pro, and is told why.',
    onPro: (plan: string, until: null | string) =>
      plan === 'lifetime'
        ? 'This computer has Pro, bought once, for life.'
        : `This computer has Pro, ${plan}${until ? `, until ${until}` : ''}.`,
    /** How long Pro holds without a connection: the token's own end (30 days after it was last renewed). */
    offline: (date: string) =>
      `Without an internet connection, Pro holds until ${date}. It renews by itself whenever this computer is online.`,
    remove: 'Remove this computer',
    removing: 'Removing…',
    done: 'Done',
    failed: 'Joyfillia could not reach its add-on. Try again.',
    testService: 'Test service on this computer'
  }
} as const
