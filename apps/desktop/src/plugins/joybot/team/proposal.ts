// The split an Agent proposes when the Owner asks for workers, read from its reply (brief 016).
// The add-on teaches every Agent the layout (`SPLIT_BRIEFING` in joybot-engine/addon/joybot/teams.py):
//   WORKERS: <the whole job in one line>
//   WORKER: <Agent id> | <its job in a few words> | quickly, it through or hard
// A proposal only fills the dialog: nothing starts until the Owner presses Start there. Pure functions only.

/** How hard a worker thinks, in the dialog's words: "Thinks quickly", "Thinks it through", "Thinks hard". */
export type Effort = 'hard' | 'quickly' | 'through'

export interface ProposedWorker {
  agent: string
  job: string
  effort: Effort
}

export interface Proposal {
  job: string
  workers: ProposedWorker[]
  /** The Workspace it is proposed in, as the Chief of Staff wrote it on a line `IN: <Workspace name>`
   *  (`HOME_MISSION_BRIEFING` in teams.py, brief 040). Absent in a Session's own split. */
  workspace?: string
}

/** As the add-on takes them (`MOST_WORKERS` in teams.py). */
export const MOST_WORKERS = 6

const fields = (value: unknown): Record<string, unknown> => (value && typeof value === 'object' ? (value as Record<string, unknown>) : {})
const words = (value: unknown): string => (typeof value === 'string' ? value : '')

/** A line without the dressing a model puts on it: quotes, bullets, headings, bold and code marks. */
const plain = (line: string): string => line.replace(/[*_`]/g, '').replace(/^[\s>#\-•]+/, '').trim()

function effortOf(said: string): Effort {
  const word = said.toLowerCase()

  if (/\bquick/.test(word)) {
    return 'quickly'
  }

  return /\bhard\b/.test(word) ? 'hard' : 'through'
}

/** The split in a reply, or null when it has none. */
export function proposalIn(text: string): null | Proposal {
  let job: null | string = null
  let workspace = ''
  const workers: ProposedWorker[] = []

  for (const line of text.split(/\r?\n/).map(plain)) {
    const where = /^in\s*:\s*(.*)$/i.exec(line)

    if (where) {
      workspace = where[1].trim()

      continue
    }

    const whole = /^workers\s*:\s*(.*)$/i.exec(line)

    if (whole) {
      job = whole[1].trim()

      continue
    }

    const one = /^worker\s*:\s*(.*)$/i.exec(line)

    if (!one || job === null) {
      continue
    }

    const [agent = '', part = '', effort = ''] = one[1].split('|').map(piece => piece.trim())
    const id = agent.toLowerCase()

    if (id && part && workers.length < MOST_WORKERS && !workers.some(worker => worker.agent === id)) {
      workers.push({ agent: id, job: part, effort: effortOf(effort) })
    }
  }

  if (job === null || workers.length === 0) {
    return null
  }

  return workspace ? { job, workers, workspace } : { job, workers }
}

/** The split in the conversation's last message, when that is a finished reply of the Agent. */
export function lastProposal(messages: readonly unknown[]): null | { id: string; proposal: Proposal } {
  const last = fields(messages.at(-1))

  if (last.role !== 'assistant' || last.pending === true) {
    return null
  }

  const parts = Array.isArray(last.parts) ? last.parts : []

  const text = parts
    .map(fields)
    .filter(part => part.type === 'text')
    .map(part => words(part.text))
    .join('\n')

  const proposal = proposalIn(text)

  return proposal ? { id: words(last.id), proposal } : null
}
