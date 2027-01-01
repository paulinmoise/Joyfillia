import { describe, expect, it } from 'vitest'

import type { LibraryItem } from './api'
import { alsoAdds, isAdded, isUsed, narrow, pathsAdded, sectionsOf, usesSkills } from './model'

const item = (id: string, kind: LibraryItem['kind'], name: string, line = '', over: Partial<LibraryItem> = {}): LibraryItem => ({
  id,
  kind,
  name,
  line,
  adds: [],
  skills: [],
  prompts: [],
  steps: [],
  instruction: null,
  ...over
})

const SHELF = [
  item('plain', 'skill', 'Write in plain words', 'Short sentences, no jargon.', { adds: ['SKILL.md'] }),
  item('shop', 'starter-kit', 'A shop page', 'One page and an order button.', { adds: ['site/index.html'], skills: ['plain'] }),
  item('warm', 'design-pack', 'Warm and bright', 'Warm colours and round letters.'),
  item('launch', 'guided', 'Plan a launch week', 'A few questions, then a plan.')
]

describe("the Library's chips and search", () => {
  it('shows everything on All and only one kind on a chip', () => {
    expect(narrow(SHELF, 'all', '')).toHaveLength(4)
    expect(narrow(SHELF, 'skill', '').map(found => found.id)).toEqual(['plain'])
    expect(narrow(SHELF, 'design-pack', '').map(found => found.id)).toEqual(['warm'])
  })

  it('searches the name and the line in any case, every word', () => {
    expect(narrow(SHELF, 'all', 'ORDER button').map(found => found.id)).toEqual(['shop'])
    expect(narrow(SHELF, 'all', 'plain jargon').map(found => found.id)).toEqual(['plain'])
  })

  it('leaves nothing when nothing matches, and a chip and a search narrow together', () => {
    expect(narrow(SHELF, 'all', 'zebra')).toEqual([])
    expect(narrow(SHELF, 'skill', 'shop')).toEqual([])
  })
})

describe('the sections', () => {
  it('keep the order of the drawing and leave out a kind with nothing in it', () => {
    expect(sectionsOf([SHELF[3], SHELF[1], SHELF[0]]).map(section => section.kind)).toEqual(['skill', 'starter-kit', 'guided'])
  })
})

describe('what an item adds', () => {
  it("puts a skill's files under its own folder, and names the others' paths as they are", () => {
    expect(pathsAdded(SHELF[0])).toEqual(['.agents/skills/plain/SKILL.md'])
    expect(pathsAdded(SHELF[1])).toEqual(['site/index.html'])
    expect(pathsAdded(SHELF[3])).toEqual([])
  })

  it('names the skills it also adds, leaving out one the shelf does not hold', () => {
    expect(alsoAdds(SHELF[1], SHELF).map(found => found.name)).toEqual(['Write in plain words'])
    expect(alsoAdds({ ...SHELF[1], skills: ['gone'] }, SHELF)).toEqual([])
  })

  it('says the plan line on a skill and on what brings one, not on the rest', () => {
    expect(usesSkills(SHELF[0])).toBe(true)
    expect(usesSkills(SHELF[1])).toBe(true)
    expect(usesSkills(SHELF[2])).toBe(false)
  })

  it('knows what is added', () => {
    expect(isAdded(['shop'], SHELF[1])).toBe(true)
    expect(isAdded(['shop'], SHELF[0])).toBe(false)
  })

  it('says the plan line on a design pack that writes a skill', () => {
    const pack = item('calm', 'design-pack', 'Calm', '', { adds: ['.agents/skills/follow-the-design-pack/SKILL.md', 'design-pack/Design.md'] })

    expect(usesSkills(pack)).toBe(true)
  })

  it('takes an item for used unless its own skill is one no Agent uses', () => {
    const state = { usedBy: [], why: 'others', names: [], more: 0, skill: '.agents/skills/plain', seen: null } as const

    expect(isUsed(undefined)).toBe(true)
    expect(isUsed({ ...state, names: [], why: null })).toBe(true)
    expect(isUsed({ ...state, names: [] })).toBe(false)
    // A kit works by its files; what it says of the skill it brought is told on its page.
    expect(isUsed({ ...state, names: [], skill: null })).toBe(true)
  })
})
