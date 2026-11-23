import { newest } from './model'
import { useWorkspaceOfFolder, useWorkspacePrompts } from './usePrompts'

/** A way to start, as a chip: the four built ones and the Owner's saved prompts look the same. */
export const CHIP = 'glass-field flex h-11 items-center rounded-field px-4 text-body font-bold hover:bg-white/80'

/**
 * The newest saved prompts of the Workspace this folder belongs to, as more "Ways to start" after
 * the built ones. A prompt puts its words in the message box and sends nothing.
 */
export function PromptStarts({ folder, onStart }: { folder: string; onStart: (words: string) => void }) {
  const workspace = useWorkspaceOfFolder(folder)

  return newest(useWorkspacePrompts(workspace?.id)).map(prompt => (
    <button className={CHIP} key={`prompt-${prompt.id}`} onClick={() => onStart(prompt.words)} type="button">
      {prompt.name}
    </button>
  ))
}
