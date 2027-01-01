import { host } from '@hermes/plugin-sdk'

import { faceOf } from '../agents'
import type { DraftSession } from '../draft'
import { t } from '../i18n'
import { useLook } from '../looks'
import { ManagePromptsLine } from '../prompts/ManagePrompts'
import { CHIP, PromptStarts } from '../prompts/PromptStarts'
import { Mascot } from '../ui/mascots/Mascot'

import { GuidedSession, useGuided } from './GuidedSession'

const text = t.shell.sessions

/** An Agent nobody named goes by its id, written as a name. */
function shownName(agentId: string, given: string | undefined): string {
  if (given?.trim()) {
    return given.trim()
  }

  return agentId === 'default' ? t.shell.roster.chiefOfStaff.name : agentId.charAt(0).toUpperCase() + agentId.slice(1)
}

/**
 * A Session before its first message, as on the drawing: the Agent's character, the question,
 * and a few ways to start. A start puts its first words in the message box, for the Owner to finish.
 * Drawn in the place of the engine app's own opening (components/chat/intro.tsx).
 * A guided Session started from the Library or Quick actions is drawn as JF-16 instead.
 */
export function NewSession({ draft }: { draft: DraftSession }) {
  const look = useLook(draft.agentId)
  const name = shownName(draft.agentId, look?.name)
  const guided = useGuided(draft)

  if (guided) {
    return <GuidedSession agent={{ name, face: faceOf(draft.agentId, look?.mascot) }} guided={guided} />
  }

  const start = (words: string) => {
    // The message box of the conversation on screen.
    void host.composer.setDraft(null, words)
  }

  return (
    <div className="pointer-events-auto flex w-full min-w-0 flex-col items-center gap-5 px-6 py-6 text-center text-ink" data-slot="joybot-new-session">
      <Mascot mood="idle" name={faceOf(draft.agentId, look?.mascot)} size={150} />
      <h2 className="font-display text-[46px] leading-[54px] font-semibold tracking-display">{text.question}</h2>
      <p className="max-w-[560px] text-[17px] leading-6 text-ink-soft">{text.lead(name)}</p>
      <div aria-label={text.starts} className="flex flex-wrap justify-center gap-2.5" role="group">
        {text.starters.map(starter => (
          <button
            className={CHIP}
            key={starter.label}
            onClick={() => start(starter.words)}
            type="button"
          >
            {starter.label}
          </button>
        ))}
        <PromptStarts folder={draft.folder} onStart={start} />
      </div>
      <ManagePromptsLine folder={draft.folder} />
    </div>
  )
}
