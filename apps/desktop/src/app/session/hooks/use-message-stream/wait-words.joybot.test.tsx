// JOYBOT: the status row gets Joyfillia's words for a wait on the model, not the engine's (brief 405).
import { cleanup } from '@testing-library/react'
import { act } from 'react'
import { afterEach, describe, expect, it } from 'vitest'

import { $providerWaitSessions } from '@/store/provider-wait'

import { renderMessageStream } from './test-harness'

afterEach(() => {
  cleanup()
  $providerWaitSessions.set({})
})

describe('a wait on the model', () => {
  it('is kept for the status row in plain words', () => {
    const stream = renderMessageStream('session-a')

    act(() =>
      stream.handleEvent({
        type: 'thinking.delta',
        session_id: 'session-a',
        payload: { text: '⏳ Provider temporarily unavailable — retrying automatically in 5s (cycle 1/5); press Esc to stop' }
      })
    )

    expect($providerWaitSessions.get()['session-a']).toBe('The model is busy. Trying again in 5 seconds.')
  })
})
