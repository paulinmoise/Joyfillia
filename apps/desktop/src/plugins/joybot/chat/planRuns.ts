// Which replies of a conversation were thought on the Owner's plan. A message says nothing of how
// it was thought, so the books are asked: they hold every run on the plan with its time.
import { atom, useValue } from '@hermes/plugin-sdk'
import { useEffect } from 'react'

import { call, withQuery } from '../brain/api'

type Fields = Record<string, unknown>

const fields = (value: unknown): Fields => (value && typeof value === 'object' ? (value as Fields) : {})

const NONE: readonly number[] = []
/** A run is counted when its turn starts, a moment after the Owner's message was stamped. */
const SLACK_S = 5

const $runs = atom<Record<string, readonly number[]>>({})
const asked: Record<string, number> = {}

/** When each run on the plan started in that conversation, in seconds since 1970. Asked again
 *  whenever the conversation has grown; empty when it is not known. */
export function usePlanRuns(conversationId: null | string, messages: number): readonly number[] {
  const all = useValue($runs)

  useEffect(() => {
    if (!conversationId || asked[conversationId] === messages) {
      return
    }

    asked[conversationId] = messages
    call<{ runs: string[] }>(withQuery('/plans/runs', { session_id: conversationId }))
      .then(answer => {
        const times = answer.runs.map(at => Date.parse(at) / 1000).filter(Number.isFinite)

        $runs.set({ ...$runs.get(), [conversationId]: times })
      })
      .catch(() => {
        // Not known: no reply is said to be on the plan.
      })
  }, [conversationId, messages])

  return conversationId ? (all[conversationId] ?? NONE) : NONE
}

/** Whether that reply was thought on the plan: a run started between the Owner's message before
 *  it and the reply itself. */
export function onPlan(list: readonly unknown[], id: string, runs: readonly number[]): boolean {
  const at = list.findIndex(message => fields(message).id === id)

  if (at < 0 || runs.length === 0) {
    return false
  }

  const said = fields(list[at]).timestamp

  const asked = list
    .slice(0, at)
    .reverse()
    .find(message => fields(message).role === 'user')

  const from = fields(asked).timestamp

  if (typeof said !== 'number' || typeof from !== 'number') {
    return false
  }

  return runs.some(run => run >= from - SLACK_S && run <= said + SLACK_S)
}
