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
 * The Session starts with `speaking`, the Agent of the Session on screen, when it is a member of the
 * Workspace; else with the Workspace's first member.
 */
export function usePromptActions(speaking: null | string = null): QuickAction[] {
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
              const member = speaking !== null && workspace.memberIds.includes(speaking)
              startSession(member ? speaking : (workspace.memberIds[0] ?? 'default'), folder, prompt.words)
            }
          }))
        : [],
    [folder, workspace, prompts, speaking]
  )
}
