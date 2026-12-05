// Answering what waits for the Owner, from any screen that lists it: only a card the add-on holds for a folder's hidden
// history. Brief 282, slice 5: an Agent's request (the engine's card) is answered only in Joyfillia's own window, which
// the app's main process draws; nothing here sends it an answer.
import { useState } from 'react'

import { type ApprovalRequest, booksApi, isHistoryHold } from './api'

const without = (set: Set<string>, id: string) => new Set([...set].filter(other => other !== id))

export interface Answers {
  /** Sends the Owner's yes or no to a held card (the add-on's). A request that takes the answer leaves the list at
   *  once. For any other request it does nothing (brief 282, slice 5). */
  answer: (request: ApprovalRequest, choice: 'deny' | 'once') => void
  isBusy: (id: string) => boolean
  /** The add-on did not take the answer: the Owner has to answer in the conversation. */
  hasFailed: (id: string) => boolean
  /** Answered here a moment ago. The engine's own list drops it at its next refresh. */
  isAnswered: (id: string) => boolean
}

export function useAnswers(onAnswered: () => void): Answers {
  const [busy, setBusy] = useState<Set<string>>(new Set())
  const [failed, setFailed] = useState<Set<string>>(new Set())
  const [answered, setAnswered] = useState<Set<string>>(new Set())

  const answer = (request: ApprovalRequest, choice: 'deny' | 'once') => {
    const id = request.id

    if (busy.has(id) || !isHistoryHold(request)) {
      return
    }

    setBusy(now => new Set(now).add(id))
    setFailed(now => without(now, id))

    // A card for the folder's hidden history waits on the add-on's list: Approve keeps what was
    // put out of action, Decline removes it.
    booksApi.answerHold(request.id, choice === 'once' ? 'keep' : 'remove')
      .catch(() => false)
      .then(took => {
        setBusy(now => without(now, id))

        if (took) {
          setAnswered(now => new Set(now).add(id))
          onAnswered()
        } else {
          setFailed(now => new Set(now).add(id))
        }
      })
  }

  return {
    answer,
    isBusy: id => busy.has(id),
    hasFailed: id => failed.has(id),
    isAnswered: id => answered.has(id)
  }
}
