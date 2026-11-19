// The name the Owner types for a new Agent, and the id the engine knows it by. The name can
// be in any script; the id is made from its Latin letters, or numbered when it has none.
import { NAME_MAX } from '../agents'
import { t } from '../i18n'

/** Ids the engine keeps for itself. */
const KEPT_BY_THE_ENGINE = ['hermes', 'default', 'test', 'tmp', 'root', 'sudo']
/** Names that would read as the app or the engine itself. `joybot` is also the first Agent's tag. */
const KEPT_BY_THE_APP = ['joybot', 'joyfillia', 'hermes']
const ID_MAX = 32
const NO_LATIN_LETTERS = 'agent'

/** Lower case, accents dropped, everything else that is not a letter or digit as one dash. */
function slug(name: string): string {
  return name
    .normalize('NFKD')
    .replace(/[̀-ͯ]/g, '')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, ID_MAX)
    .replace(/-+$/, '')
}

/** `base`, or `base-2`, `base-3`… when it is taken, kept by the engine, or empty. */
function freeId(base: string, taken: ReadonlySet<string>): string {
  if (base && !taken.has(base) && !KEPT_BY_THE_ENGINE.includes(base)) {
    return base
  }

  const stem = base || NO_LATIN_LETTERS

  for (let n = 2; ; n += 1) {
    const suffix = `-${n}`
    const id = stem.slice(0, ID_MAX - suffix.length).replace(/-+$/, '') + suffix

    if (!taken.has(id)) {
      return id
    }
  }
}

/** The new Agent's name and id, or why that name cannot be used. */
export function newAgent(typed: string, staff: { id: string; name: string }[]): { id: string; name: string } | { refused: string } {
  const refusals = t.shell.look.refused

  if (/[\r\n]/.test(typed.trim())) {
    return { refused: refusals.oneLine }
  }

  const name = typed.trim().replace(/\s+/g, ' ')
  const lower = name.toLowerCase()

  if (!name) {
    return { refused: refusals.noName }
  }

  if ([...name].length > NAME_MAX) {
    return { refused: refusals.tooLong(NAME_MAX) }
  }

  if (KEPT_BY_THE_APP.includes(lower)) {
    return { refused: t.hiring.refused.appName }
  }

  const namesake = staff.find(agent => agent.name.trim().toLowerCase() === lower)

  if (namesake) {
    return { refused: t.hiring.refused.taken(namesake.name) }
  }

  return { id: freeId(slug(name), new Set(staff.map(agent => agent.id))), name }
}
