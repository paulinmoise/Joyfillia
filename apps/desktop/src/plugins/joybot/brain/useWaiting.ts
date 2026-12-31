// What waits for the person in the Brain: the night's questions, and the notes changed in a folder outside
// Joyfillia. This is the one place that asks for them; the cards, the Brain and Home all ask here.
import { host, useQuery, useQueryClient, useValue } from '@hermes/plugin-sdk'

import { brainApi, type NoteChange, type Tidy, type TidyNight, type TidyProposal } from './api'

const REFRESH_MS = 10_000
/** The night asks once a day: a page that only counts its questions may ask this seldom. */
const NIGHT_SELDOM_MS = 5 * 60_000

type Notes = Record<number, NoteChange[]>

export interface BrainWaiting {
  night: null | TidyNight
  proposals: TidyProposal[]
  /** The changed notes of each Workspace asked for, as last read. */
  notes: Notes
  /** How many questions wait. 0 while the Brain cannot be read (the night's questions say whether it can): no
   *  screen says it has one then. */
  count: number
  /** The night's questions as an answer left them. */
  tidyAnswered: (now: Tidy) => void
  /** A Workspace's changed notes as an answer left them. */
  noteAnswered: (workspaceId: number, now: NoteChange[]) => void
  readTidyAgain: () => void
  readNotesAgain: () => void
}

/**
 * `workspaceIds`: the Workspaces with a folder whose changed notes are wanted. It asks only while a screen
 * that uses it is drawn and the window is seen.
 */
export function useBrainWaiting(workspaceIds: number[], { nightSeldom = false } = {}): BrainWaiting {
  const socket = useValue(host.state.gateway)
  const connectionId = useValue(host.state.connectionId)
  const client = useQueryClient()
  const open = socket === 'open'
  const tidyKey = ['joybot', 'brain', 'tidy', connectionId]
  const allNotes = ['joybot', 'brain', 'note-changes', connectionId]
  const notesKey = [...allNotes, ...workspaceIds]

  const tidy = useQuery({
    queryKey: tidyKey,
    queryFn: () => brainApi.tidy(),
    enabled: open,
    refetchInterval: nightSeldom ? NIGHT_SELDOM_MS : REFRESH_MS,
    refetchIntervalInBackground: false
  })

  const notes = useQuery({
    queryKey: notesKey,
    // One Workspace that cannot be read keeps what was last read of it and hides no other's.
    queryFn: async (): Promise<Notes> => {
      const before = client.getQueryData<Notes>(notesKey) ?? {}
      const read = await Promise.allSettled(workspaceIds.map(id => brainApi.noteChanges(id)))

      if (read.every(one => one.status === 'rejected')) {
        throw new Error('no note could be read')
      }

      return Object.fromEntries(
        workspaceIds.map((id, at) => {
          const one = read[at]

          return [id, one.status === 'fulfilled' ? one.value : (before[id] ?? [])]
        })
      )
    },
    enabled: open && workspaceIds.length > 0,
    refetchInterval: REFRESH_MS,
    refetchIntervalInBackground: false
  })

  const proposals = tidy.data?.proposals ?? []
  // The notes are waited for, so the number does not jump as they arrive.
  const readable = open && !tidy.isError && tidy.data !== undefined && !(workspaceIds.length > 0 && notes.isPending)

  return {
    night: tidy.data?.night ?? null,
    proposals,
    notes: notes.data ?? {},
    count: readable ? workspaceIds.reduce((sum, id) => sum + (notes.data?.[id]?.length ?? 0), proposals.length) : 0,
    tidyAnswered: now => client.setQueryData(tidyKey, now),
    noteAnswered: (workspaceId, now) => {
      client.setQueryData<Notes>(notesKey, was => ({ ...was, [workspaceId]: now }))
      // Another screen's older reading is dropped, so it never shows an answered question again.
      client.removeQueries({ queryKey: allNotes, type: 'inactive' })
    },
    readTidyAgain: () => void tidy.refetch(),
    readNotesAgain: () => void notes.refetch()
  }
}
