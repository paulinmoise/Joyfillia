import { act, renderHook } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import type { ProposedLine } from '../history'

import { useSaveLine } from './saveLine'

const PINK: ProposedLine = { line: 'A bigger pink order button', by: 'Frank' }
const JUNE: ProposedLine = { line: 'June prices', by: 'Shema' }

const box = (first?: ProposedLine) =>
  renderHook(({ proposed }: { proposed?: ProposedLine }) => useSaveLine(proposed), { initialProps: { proposed: first } })

describe('the line of the next save', () => {
  it('fills an empty box with what the Agent proposes, and says who wrote it', () => {
    const { result, rerender } = box()

    expect([result.current.line, result.current.by]).toEqual(['', null])
    rerender({ proposed: PINK })
    expect([result.current.line, result.current.by]).toEqual(['A bigger pink order button', 'Frank'])
  })

  it('never takes the place of what the Owner typed', () => {
    const { result, rerender } = box()

    act(() => result.current.type('My own words'))
    rerender({ proposed: PINK })
    expect([result.current.line, result.current.by]).toEqual(['My own words', null])
  })

  it('does not fill a box the Owner cleared', () => {
    const { result, rerender } = box(PINK)

    act(() => result.current.type(''))
    rerender({ proposed: JUNE })
    expect([result.current.line, result.current.by]).toEqual(['', null])
  })

  it('names nobody once the Owner changed the line', () => {
    const { result } = box(PINK)

    act(() => result.current.type('A bigger pink order button, and more'))
    expect(result.current.by).toBeNull()
  })

  it('empties itself when the proposal no longer stands', () => {
    const { result, rerender } = box(PINK)

    rerender({ proposed: undefined })
    expect([result.current.line, result.current.by]).toEqual(['', null])
  })

  it('is open to a proposal again after a save', () => {
    const { result, rerender } = box()

    act(() => result.current.type('My own words'))
    act(() => result.current.saved())
    rerender({ proposed: JUNE })
    expect([result.current.line, result.current.by]).toEqual(['June prices', 'Shema'])
  })
})
