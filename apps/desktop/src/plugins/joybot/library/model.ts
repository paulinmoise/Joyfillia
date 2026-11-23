// What the Library page shows, as plain functions of the shelf: the chips and the search that narrow it,
// the sections, and what an item adds. The screen holds no rule of its own.
import { type Kind, KINDS, type LibraryItem } from './api'

export type KindFilter = 'all' | Kind

/** The items the chip and the search leave. The search is for words in the name and the line, any case. */
export function narrow(items: LibraryItem[], kind: KindFilter, query: string): LibraryItem[] {
  const words = query.toLowerCase().split(/\s+/).filter(Boolean)

  return items.filter(item => {
    if (kind !== 'all' && item.kind !== kind) {
      return false
    }

    const where = `${item.name} ${item.line}`.toLowerCase()

    return words.every(word => where.includes(word))
  })
}

/** The shown items in sections, in the order of the drawing; a kind with nothing shown has no section. */
export function sectionsOf(items: LibraryItem[]): { kind: Kind; items: LibraryItem[] }[] {
  return KINDS.map(kind => ({ kind, items: items.filter(item => item.kind === kind) })).filter(section => section.items.length > 0)
}

/** The paths a Workspace's folder gets from an item, for "What it adds to the folder". A skill's files
 *  are written under its own folder in `.agents/skills`; the other kinds name their paths as they are. */
export function pathsAdded(item: LibraryItem): string[] {
  return item.kind === 'skill' ? item.adds.map(path => `.agents/skills/${item.id}/${path}`) : item.adds
}

/** The skills an item also adds, as items of the shelf. A skill the shelf does not hold is left out. */
export function alsoAdds(item: LibraryItem, shelf: LibraryItem[]): LibraryItem[] {
  return item.skills.map(id => shelf.find(candidate => candidate.id === id && candidate.kind === 'skill')).filter(found => found !== undefined)
}

/** Whether the line about the plan is said: on every skill, and on what brings one. */
export function usesSkills(item: LibraryItem): boolean {
  return item.kind === 'skill' || item.skills.length > 0
}

export function isAdded(added: string[], item: LibraryItem): boolean {
  return added.includes(item.id)
}
