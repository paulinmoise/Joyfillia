// Answering what waits for the Owner, from any screen that lists it.
import { useState } from 'react'

import { answerApproval } from '../hermes'

import type { ApprovalRequest } from './api'

const without = (set: Set<string>, id: string) => new Set([...set].filter(other => other !== id))

export interface Answers {
  /** Sends the Owner's yes or no. A request that takes the answer leaves the list at once. */
  answer: (request: ApprovalRequest, choice: 'deny' | 'once') => void
  isBusy: (callId: string) => boolean
  /** The engine did not take the answer: the Owner has to answer in the conversation. */
  hasFailed: (callId: string) => boolean
  /** Answered here a moment ago. The engine's own list drops it at its next refresh. */
  isAnswered: (callId: string) => boolean
}

export function useAnswers(onAnswered: () => void): Answers {
  const [busy, setBusy] = useState<Set<string>>(new Set())
  const [failed, setFailed] = useState<Set<string>>(new Set())
  const [answered, setAnswered] = useState<Set<string>>(new Set())

  const answer = (request: ApprovalRequest, choice: 'deny' | 'once') => {
    const id = request.callId

    if (busy.has(id)) {
      return
    }

    setBusy(now => new Set(now).add(id))
    setFailed(now => without(now, id))
    answerApproval(request, choice)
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
