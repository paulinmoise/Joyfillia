// Why no Agent uses an added item's skill, as the item's page says it. The add-on decides why
// (`library_state.py`); this only draws its answer, for the Library's page and nothing else.
import { library as text } from '../i18n/en/library'
import { Tag } from '../ui/components/Badge'
import { Glass } from '../ui/components/Glass'

import type { ItemState } from './api'

export function NotUsed({ state, workspace }: { state: ItemState; workspace: string }) {
  if (state.why === null) {
    return null
  }

  return (
    <Glass className="flex flex-col items-start gap-2 px-4 py-3.5" data-testid="not-used" level="group">
      <Tag tone="quiet">{text.notUsed}</Tag>
      <p className="text-body">
        <WithPaths paths={state.names.filter(name => name.includes('/'))} sentence={text.why[state.why](workspace, state.names, state.more)} />
      </p>
    </Glass>
  )
}

/** A sentence with the paths it names set as paths. */
export function WithPaths({ sentence, paths }: { sentence: string; paths: readonly string[] }) {
  const first = paths.find(path => sentence.includes(path))

  if (first === undefined) {
    return sentence
  }

  const [before, ...after] = sentence.split(first)

  return (
    <>
      {before}
      <code className="font-mono break-words">{first}</code>
      <WithPaths paths={paths.filter(path => path !== first)} sentence={after.join(first)} />
    </>
  )
}
