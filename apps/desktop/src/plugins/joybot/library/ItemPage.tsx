// One Library item in full, the right panel of JF-15: what it does, everything it adds, what is so once it is added
// (`ItemState`), and its buttons. The Library's page (`screens/Library.tsx`) draws it for the item that is chosen.
import type { ReactNode } from 'react'

import type { Workspace } from '../brain/api'
import { library as text } from '../i18n/en/library'
import { cn } from '../ui/cn'
import { AGENT_BG } from '../ui/components/agentColor'
import { Button } from '../ui/components/Button'
import { IconDoc, IconFolder, IconPencil, IconPicture, IconSparkle } from '../ui/components/icons'
import { MASCOT_NAMES } from '../ui/mascots/names'

import type { ItemState, Kind, LibraryItem } from './api'
import { NotUsed } from './ItemState'
import { alsoAdds, canBeAdded, isUsed, pathsAdded, usesSkills } from './model'
import { RemoveItem } from './RemoveItem'

export const ICONS: Record<Kind, typeof IconPencil> = {
  skill: IconPencil,
  'starter-kit': IconFolder,
  'design-pack': IconPicture,
  guided: IconSparkle,
  prompt: IconDoc
}

/** A card's tile takes one character's colour, by where the item is on the shelf. */
export const tint = (id: string, shelf: LibraryItem[]) => AGENT_BG[MASCOT_NAMES[Math.max(0, shelf.findIndex(item => item.id === id)) % MASCOT_NAMES.length]]

export function ItemPage({
  item,
  shelf,
  added,
  busy,
  state,
  insideHistory,
  workspace,
  onAdd,
  onRemoved,
  onStart,
  refresh
}: {
  item: LibraryItem
  shelf: LibraryItem[]
  added: boolean
  busy: boolean
  state: ItemState | undefined
  /** The Workspace's folder is inside a larger one that keeps the history, so no skill would be used there. */
  insideHistory: boolean
  workspace: null | Workspace
  onAdd: () => void
  onRemoved: (lines: string[]) => void
  onStart: () => void
  refresh: () => void
}) {
  const Icon = ICONS[item.kind]
  const paths = pathsAdded(item)
  const skills = alsoAdds(item, shelf)

  const buttons = (
    <div className="flex flex-wrap gap-2">
      {canBeAdded(item) && (
        <Button disabled={added || busy || workspace === null} onClick={onAdd} size="lg">
          {added ? text.added : workspace ? text.addTo(workspace.name) : text.add}
        </Button>
      )}
      {(added || !canBeAdded(item)) && (
        <Button disabled={!workspace?.folder} onClick={onStart} size="lg" variant={added ? 'outline' : 'primary'}>
          {text.startSession}
        </Button>
      )}
    </div>
  )

  return (
    <div className="flex min-h-0 flex-1 flex-col gap-4">
      <span className={cn('flex size-[52px] shrink-0 items-center justify-center rounded-[14px] text-white', tint(item.id, shelf))}>
        <Icon size={24} />
      </span>
      <div>
        <h2 className="font-display text-[26px] leading-8 font-semibold tracking-title">{item.name}</h2>
        <p className="text-body-lg text-ink-soft">
          {text.kindOf[item.kind]} · {text.by}
        </p>
      </div>
      <p className="text-body-lg">{item.line}</p>

      {paths.length > 0 && (
        <Part title={text.detail.folder}>
          <ul className="flex flex-col gap-1.5 font-mono text-body">
            {paths.map(path => (
              <li key={path}>{path}</li>
            ))}
          </ul>
          <p className="text-body text-ink-soft">{text.detail.never}</p>
        </Part>
      )}
      {item.prompts.length > 0 && (
        <Part title={text.detail.prompts}>
          <ul className="flex flex-col gap-3 text-body">
            {item.prompts.map(prompt => (
              <li className="flex flex-col gap-1.5" key={prompt.name}>
                <span className="font-semibold">{prompt.name}</span>
                {/* Text, never markup, every space and line break kept: these words will fill the message box. */}
                <span
                  className="max-h-[220px] overflow-y-auto rounded-group border border-ink/15 bg-white px-4 py-3 whitespace-pre-wrap break-words"
                  tabIndex={0}
                >
                  {prompt.words}
                </span>
              </li>
            ))}
          </ul>
        </Part>
      )}
      {item.steps.length > 0 && (
        <Part title={text.detail.steps}>
          <ol className="flex list-decimal flex-col gap-1.5 pl-5 text-body">
            {item.steps.map(step => (
              <li key={step}>{step}</li>
            ))}
          </ol>
        </Part>
      )}
      {skills.length > 0 && (
        <Part title={text.detail.alsoAdds}>
          <ul className="flex flex-col gap-1.5 text-body">
            {skills.map(skill => (
              <li key={skill.id}>
                {text.detail.theSkill} <strong>{skill.name}</strong>
              </li>
            ))}
          </ul>
        </Part>
      )}
      {added && state?.why && workspace ? (
        <NotUsed state={state} workspace={workspace.name} />
      ) : state?.why === 'prompt-gone' && workspace ? (
        <p className="text-body font-semibold">{text.why['prompt-gone'](workspace.name)}</p>
      ) : insideHistory && usesSkills(item) ? (
        <p className="text-body font-semibold">{text.why['inside-history']()}</p>
      ) : (
        usesSkills(item) && <p className="text-body text-ink-soft">{text.detail.skillLine(workspace?.name ?? null)}</p>
      )}

      <div className="mt-auto flex flex-col gap-4 pt-2">
        {added && workspace ? (
          <RemoveItem item={item} key={`${workspace.id}:${item.id}`} onRemoved={onRemoved} refresh={refresh} shelf={shelf} state={state} workspace={workspace}>
            {isUsed(state) && buttons}
          </RemoveItem>
        ) : (
          buttons
        )}
      </div>
    </div>
  )
}

function Part({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="flex flex-col gap-2 border-t border-ink/10 pt-3">
      <h3 className="text-strong font-bold">{title}</h3>
      {children}
    </section>
  )
}

