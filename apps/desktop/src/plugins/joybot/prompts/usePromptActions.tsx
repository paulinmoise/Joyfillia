import { useMemo } from 'react'

import { startSession } from '../hermes'
import { setPlace, usePlace } from '../shell/place'
import type { QuickAction } from '../shell/QuickActions'
import { IconSparkle } from '../ui/components/icons'

import { quickHint } from './model'
import { useWorkspaceOfPlace, useWorkspacePrompts } from './usePrompts'

/**
 * The saved prompts of the Workspace the list shows, as rows for quick actions. Choosing one starts
 * a new Session in that Workspace with the prompt's words in its message box, and sends nothing.
 * A Workspace with no folder has no Sessions, so it offers none.
 */
export function usePromptActions(): QuickAction[] {
  const place = usePlace()
  const workspace = useWorkspaceOfPlace(place)
  const folder = workspace?.folder
  const prompts = useWorkspacePrompts(workspace && folder ? workspace.id : null)

  return useMemo(
    () =>
      folder && workspace
        ? prompts.map(prompt => ({
            id: `prompt-${prompt.id}`,
            kind: 'prompt' as const,
            icon: <IconSparkle size={17} />,
            label: prompt.name,
            hint: quickHint(prompt.words),
            run: () => {
              setPlace(workspace.id)
              startSession(workspace.memberIds[0] ?? 'default', folder, prompt.words)
            }
          }))
        : [],
    [folder, workspace, prompts]
  )
}
