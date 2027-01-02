import { cleanup, renderHook } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

const h = vi.hoisted(() => ({
  start: vi.fn(),
  setPlace: vi.fn(),
  place: { value: 3 as 'home' | number },
  workspace: { value: undefined as undefined | { id: number; folder: null | string; memberIds: string[] } },
  prompts: { value: [] as { id: number; name: string; words: string }[] }
}))

vi.mock('../hermes', () => ({ startSession: h.start }))
vi.mock('../shell/place', () => ({ usePlace: () => h.place.value, setPlace: h.setPlace }))
vi.mock('./usePrompts', () => ({ useWorkspaceOfPlace: () => h.workspace.value, useWorkspacePrompts: () => h.prompts.value }))

import { usePromptActions } from './usePromptActions'

const FOLDER = 'D:\\cakes'
const bakery = { id: 3, folder: FOLDER, memberIds: ['frank', 'shema'] }

const prompts = [
  { id: 2, name: 'Weekly order', words: 'Write the weekly order\nfor the bakery.' },
  { id: 1, name: 'Price list', words: 'Update the price list.' }
]

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
  h.place.value = 3
  h.workspace.value = undefined
  h.prompts.value = []
})

describe("the saved prompts of the Workspace on the list, in quick actions", () => {
  it('are one row each in the group Prompts, named by the prompt, with its words on one line', () => {
    h.workspace.value = bakery
    h.prompts.value = prompts
    const { result } = renderHook(() => usePromptActions())

    expect(result.current.map(action => [action.kind, action.label, action.hint])).toEqual([
      ['prompt', 'Weekly order', 'Write the weekly order for the bakery.'],
      ['prompt', 'Price list', 'Update the price list.']
    ])
  })

  it("start a new Session in that Workspace with the prompt's words in its box, sending nothing itself", () => {
    h.workspace.value = bakery
    h.prompts.value = prompts
    const { result } = renderHook(() => usePromptActions())

    result.current[0].run()

    expect(h.setPlace).toHaveBeenCalledWith(3)
    expect(h.start).toHaveBeenCalledTimes(1)
    expect(h.start).toHaveBeenCalledWith('frank', FOLDER,'Write the weekly order\nfor the bakery.')
  })

  it.each([
    ['the Agent of the Session on screen, a member', 'shema', 'shema'],
    ['the first member when that Agent is not one', 'con', 'frank'],
    ['the first member when no Session is on screen', null, 'frank']
  ])('starts the Session with %s', (_, speaking, agent) => {
    h.workspace.value = bakery
    h.prompts.value = prompts
    const { result } = renderHook(() => usePromptActions(speaking))

    result.current[0].run()

    expect(h.start).toHaveBeenCalledWith(agent, FOLDER, prompts[0].words)
  })

  it('are none on Home, where there is no Workspace', () => {
    h.place.value = 'home'
    h.prompts.value = prompts
    const { result } = renderHook(() => usePromptActions())

    expect(result.current).toEqual([])
  })

  it('are none for a Workspace with no folder, which cannot start a Session', () => {
    h.workspace.value = { ...bakery, folder: null }
    h.prompts.value = prompts
    const { result } = renderHook(() => usePromptActions())

    expect(result.current).toEqual([])
  })
})
