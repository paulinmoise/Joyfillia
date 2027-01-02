// What adding an item did, as the Library's page tells it: each sentence only when the add-on's answer makes it true.
import { library as text } from '../i18n/en/library'

import type { Added, ItemState, LibraryItem, Trust } from './api'
import { usesSkills } from './model'

/** What adding did, in the words the Owner reads: what was left alone, what was kept, a trust list that failed. */
export function wordsOfAdding(
  item: LibraryItem,
  workspace: string,
  { added, trust, state }: { added: Added; trust: Trust; state?: ItemState | null },
  shelf: LibraryItem[],
  members: { id: string; name: string }[]
): string[] {
  if (added.already) {
    return [text.said.already(item.name)]
  }

  const lines: string[] = [text.said.added(item.name, workspace), ...(added.history ? [text.said.history] : [])]

  if (added.replaced) {
    lines.push(text.said.replaced(shelf.find(candidate => candidate.id === added.replaced)?.name ?? added.replaced))
  }

  // A file of the pack before this one is told once, with why it is still there.
  const skipped = added.skipped.filter(path => !added.kept.includes(path))
  const changed = added.kept.filter(path => !added.yours.includes(path) && !added.stuck.includes(path))

  for (const [paths, say] of [
    [skipped, text.said.skipped],
    [changed, text.said.kept],
    [added.yours, text.said.yours],
    [added.stuck, text.said.stuck]
  ] as const) {
    if (paths.length > 0) {
      lines.push(say(paths))
    }
  }

  if (added.left) {
    lines.push(text.remove.left(added.left))
  }

  if (state?.why) {
    lines.push(text.unused[state.why](workspace))
  } else if (usesSkills(item)) {
    const failed = trust.failed.map(failure => failure.agent)
    const named = members.filter(member => failed.includes(member.id)).map(member => member.name)

    // No name: the lists could not be written at all.
    if (named.length > 0 || failed.includes('')) {
      lines.push(text.said.trustFailed(named))
    }
  }

  return lines
}
