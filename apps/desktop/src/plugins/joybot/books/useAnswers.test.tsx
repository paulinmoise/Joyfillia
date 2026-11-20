import { act, cleanup, renderHook } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import type * as Api from './api'
import type { ApprovalRequest } from './api'

const calls = vi.hoisted(() => ({ engine: vi.fn(), hold: vi.fn() }))

vi.mock('../hermes', () => ({ answerApproval: calls.engine }))
vi.mock('./api', async importOriginal => {
  const real = await importOriginal<typeof Api>()

  return { ...real, booksApi: { ...real.booksApi, answerHold: calls.hold } }
})

import { useAnswers } from './useAnswers'

const REQUEST: ApprovalRequest = {
  id: '12',
  callId: 'c2',
  hold: true,
  agentId: 'frank',
  sessionId: 's1',
  kind: 'folder',
  summary: 'Change a hook of Cakes',
  to: 'Cakes/.git/hooks/pre-commit',
  subject: '',
  body: 'An Agent’s work added something to this folder’s hidden history',
  command: '',
  askedAt: '2026-11-21T10:00:00Z',
  outcome: null,
  decidedAt: null
}

afterEach(() => {
  cleanup()
  calls.engine.mockReset()
  calls.hold.mockReset()
})

describe('useAnswers', () => {
  it('answers a card for the hidden history through the add-on: Approve keeps, Decline removes', async () => {
    calls.hold.mockResolvedValue(true)
    const onAnswered = vi.fn()
    const { result } = renderHook(() => useAnswers(onAnswered))

    await act(async () => result.current.answer(REQUEST, 'once'))
    await act(async () => result.current.answer({ ...REQUEST, id: '13' }, 'deny'))

    expect(calls.hold).toHaveBeenNthCalledWith(1, '12', 'keep')
    expect(calls.hold).toHaveBeenNthCalledWith(2, '13', 'remove')
    expect(calls.engine).not.toHaveBeenCalled()
    expect(result.current.isAnswered('12')).toBe(true)
    expect(onAnswered).toHaveBeenCalledTimes(2)
  })

  it('answers every other card in the engine, as before', async () => {
    calls.engine.mockResolvedValue(true)
    const { result } = renderHook(() => useAnswers(vi.fn()))

    await act(async () => result.current.answer({ ...REQUEST, callId: 't1:history', hold: false, kind: 'email' }, 'once'))

    expect(calls.engine).toHaveBeenCalledTimes(1)
    expect(calls.hold).not.toHaveBeenCalled()
  })

  it('shows a refused answer as failed', async () => {
    calls.hold.mockResolvedValue(false)
    const { result } = renderHook(() => useAnswers(vi.fn()))

    await act(async () => result.current.answer(REQUEST, 'once'))

    expect(result.current.hasFailed('12')).toBe(true)
  })
})
