const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
const DAY_MS = 24 * 60 * 60 * 1000

const count = (n: number) => n.toLocaleString('en-US')

export const brain = {
  title: 'Brain',
  subtitle: 'Everything the Company knows. Every Memory shows where it came from.',
  search: {
    placeholder: 'Ask the Brain, or search Memories',
    label: 'Search Memories'
  },
  stats: {
    total: (n: number) => `${count(n)} Memories`,
    newToday: (n: number) => `${count(n)} new today`,
    conflicts: (n: number) => `${count(n)} conflicts`
  },
  conflict: {
    title: 'Two Memories disagree',
    position: (n: number, total: number) => `${n} of ${total} · your word outranks the Agents'`,
    keepBoth: 'Keep both and label them',
    keepFirst: 'Keep the first',
    keepSecond: 'Keep the second',
    write: 'Write the right answer'
  },
  newToday: {
    title: 'New today',
    summary: (n: number) => `${count(n)} Memories · newest first`,
    noMatch: 'No Memory from today matches.'
  },
  layers: {
    title: 'Three layers',
    filterHint: 'Show only this layer in New today',
    company: { name: 'Company memory', detail: 'Every Agent can read it', tag: 'Company' },
    workspace: { name: 'Workspace memory' },
    private: { name: 'Private notes', detail: 'How each Agent works, nothing else', tag: 'Private' },
    workspaceCount: (name: string, n: number) => `${name} ${count(n)}`,
    count
  },
  autoWiki: {
    title: 'AutoWiki',
    hint: 'Edit a page to correct the Brain',
    /** "today", "yesterday" or "12 Nov", measured from the sample's own today. */
    updated: (date: string, today: string) => {
      const days = Math.round((Date.parse(today) - Date.parse(date)) / DAY_MS)

      if (days === 0) {
        return 'today'
      }

      if (days === 1) {
        return 'yesterday'
      }

      const [, month, day] = date.split('-').map(Number)

      return `${day} ${MONTHS[month - 1]}`
    }
  },
  vault: {
    title: 'Kept out of the Brain',
    body: 'Passwords, keys and tokens live in the Vault and are never written here.',
    delete: 'Delete a Memory for good'
  },
  meta: (who: string, source: string, time: string) => `${who} · ${source} · ${time}`,
  todayAt: (time: string) => `today ${time}`,
  actions: {
    total: 'show every Memory in the Brain',
    newToday: "show all of today's Memories",
    conflicts: 'step through the open conflicts',
    keepBoth: 'keep both Memories and label them',
    keepFirst: 'keep the first Memory and retire the second',
    keepSecond: 'keep the second Memory and retire the first',
    write: 'let you write the right answer in place of both',
    openPage: (title: string) => `open the AutoWiki page “${title}”`,
    delete: 'delete a Memory for good'
  }
} as const
