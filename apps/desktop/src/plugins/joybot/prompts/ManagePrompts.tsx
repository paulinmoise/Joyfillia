// The ways into the card of saved prompts from the two places that show them: a line under the
// ways to start of a new Session, and a row in quick actions.
import { useRef, useState } from 'react'

import { t } from '../i18n'
import { usePlace } from '../shell/place'
import type { QuickAction } from '../shell/QuickActions'
import { IconSparkle } from '../ui/components/icons'

import { SavedPrompts } from './SavedPrompts'
import { useWorkspaceOfFolder, useWorkspaceOfPlace, useWorkspacePrompts } from './usePrompts'

const text = t.prompts.manage

/** Quiet, and only when the Workspace of this folder has a saved prompt. */
export function ManagePromptsLine({ folder }: { folder: string }) {
  const workspace = useWorkspaceOfFolder(folder)
  const prompts = useWorkspacePrompts(workspace?.id)
  const [open, setOpen] = useState(false)
  const opener = useRef<HTMLButtonElement>(null)

  if (!workspace) {
    return null
  }

  return (
    <>
      {prompts.length > 0 && (
        <button className="text-small font-bold text-ink-quiet underline hover:text-ink" onClick={() => setOpen(true)} ref={opener} type="button">
          {text.open}
        </button>
      )}
      {open && (
        <SavedPrompts
          onClose={() => {
            setOpen(false)
            opener.current?.focus()
          }}
          workspace={workspace}
        />
      )}
    </>
  )
}

/** The row under "Prompts" in quick actions, offered when there are prompts to act on. */
export function useManagePromptsActions(prompts: readonly QuickAction[]): QuickAction[] {
  const workspace = useWorkspaceOfPlace(usePlace())

  return workspace && prompts.length > 0
    ? [
        {
          id: 'manage-prompts',
          kind: 'prompt',
          icon: <IconSparkle size={17} />,
          label: text.open,
          // Not called: an action with a panel opens it in the box's place.
          run: () => {},
          panel: back => <SavedPrompts onClose={back} workspace={workspace} />
        }
      ]
    : []
}
