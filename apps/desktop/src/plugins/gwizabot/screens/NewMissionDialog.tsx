import { type FormEvent, useState } from 'react'

import { CHIEF_OF_STAFF_ID } from '../agents'
import { useWorkspaces } from '../brain/useBrain'
import { goTo, missionPath, startMission, useAgents } from '../hermes'
import { t } from '../i18n'
import { Button } from '../ui/components/Button'
import { Dialog } from '../ui/components/Dialog'

import { AGENT_FIELD } from './CharacterPicker'

const text = t.missions.create
const BRAIN = '/brain'
/** The engine's own page for the keys of model providers. (`?tab=keys` is its page for tool keys.) */
const ENGINE_KEYS = '/settings?tab=providers&pview=keys'
/** The engine takes a sentence of up to 2,000 characters (`SENTENCE_MAX` in mission_books.py). */
const SENTENCE_MAX = 2000

type Phase =
  | { kind: 'form' }
  | { kind: 'no-model'; leadName: string }
  | { kind: 'not-delivered'; missionId: number; leadName: string }
  | { kind: 'starting' }

/** Start a Mission: what should be done in one sentence, the Workspace it belongs to, and the
 *  Agent that leads it. Starting is said plainly to cost more than a message, and happens once. */
export function NewMissionDialog({ onClose }: { onClose: () => void }) {
  const { agents } = useAgents()
  const workspaces = useWorkspaces()
  // An Agent whose hiring broke off is not ready to lead anything.
  const leads = agents.filter(agent => !agent.hiring)
  const [sentence, setSentence] = useState('')
  const [workspace, setWorkspace] = useState('')
  const [lead, setLead] = useState(CHIEF_OF_STAFF_ID)
  const [error, setError] = useState<null | string>(null)
  const [phase, setPhase] = useState<Phase>({ kind: 'form' })
  // The Workspace picked, else the first: the list may arrive after the dialog opened.
  const workspaceId = Number(workspace || workspaces[0]?.id)
  const ready = sentence.trim().length > 0 && phase.kind === 'form' && Number.isFinite(workspaceId)
  const leadName = leads.find(agent => agent.id === lead)?.name ?? lead
  const chosen = workspaces.find(option => option.id === workspaceId)
  // A Lead from outside the Workspace could not look its work up in the Brain, so the engine makes
  // it a Reader when the Mission is opened. Said before the button, not found out afterwards.
  const becomesReader = chosen !== undefined && !chosen.memberIds.includes(lead) && !chosen.readerIds.includes(lead)

  const submit = (event: FormEvent) => {
    event.preventDefault()

    if (!ready) {
      return
    }

    setError(null)
    setPhase({ kind: 'starting' })
    void startMission({ sentence: sentence.trim(), workspaceId, lead, leadName }).then(done => {
      if (!done.ok && done.noModel) {
        setPhase({ kind: 'no-model', leadName })
      } else if (!done.ok) {
        setError(done.refused ?? text.failed)
        setPhase({ kind: 'form' })
      } else if (done.delivered) {
        // The Lead's conversation is on screen by now, with the brief in it.
        onClose()
      } else {
        setPhase({ kind: 'not-delivered', missionId: done.mission.id, leadName })
      }
    })
  }

  if (workspaces.length === 0) {
    return (
      <Dialog onClose={onClose} title={text.title}>
        <p className="text-body-lg leading-[22px] text-ink-soft">{text.noWorkspace}</p>
        <div className="flex justify-end gap-2">
          <Button onClick={onClose} size="md" variant="outline">
            {text.cancel}
          </Button>
          <Button
            onClick={() => {
              goTo(BRAIN)
              onClose()
            }}
            size="md"
          >
            {text.toBrain}
          </Button>
        </div>
      </Dialog>
    )
  }

  const locked = phase.kind !== 'form'

  return (
    <Dialog className="w-[560px]" onClose={onClose} title={text.title}>
      <form className="flex flex-col gap-3.5" onSubmit={submit}>
        <label className="flex flex-col gap-1.5">
          <span className="text-small font-bold">{text.sentence}</span>
          <textarea
            autoFocus
            className="glass-field min-h-[88px] resize-y rounded-field px-3.5 py-2.5 text-body-lg leading-[22px] outline-none placeholder:text-placeholder focus-visible:border-ink"
            disabled={locked}
            maxLength={SENTENCE_MAX}
            onChange={event => setSentence(event.target.value)}
            placeholder={text.sentencePlaceholder}
            value={sentence}
          />
        </label>

        <div className="flex flex-col gap-3.5 sm:flex-row">
          <label className="flex min-w-0 flex-1 flex-col gap-1.5">
            <span className="text-small font-bold">{text.workspace}</span>
            <select
              className={AGENT_FIELD}
              disabled={locked}
              onChange={event => setWorkspace(event.target.value)}
              value={workspace || String(workspaces[0].id)}
            >
              {workspaces.map(option => (
                <option key={option.id} value={String(option.id)}>
                  {option.name}
                </option>
              ))}
            </select>
          </label>

          <label className="flex min-w-0 flex-1 flex-col gap-1.5">
            <span className="text-small font-bold">{text.lead}</span>
            <select className={AGENT_FIELD} disabled={locked} onChange={event => setLead(event.target.value)} value={lead}>
              {leads.map(option => (
                <option key={option.id} value={option.id}>
                  {option.name}
                </option>
              ))}
            </select>
          </label>
        </div>

        {/* Said before the button, not after: starting is the first thing that costs anything. */}
        <p className="text-small leading-[19px] text-ink-soft">{text.note}</p>
        {becomesReader && <p className="text-small leading-[19px] text-ink-soft">{text.leadReads(leadName, chosen.name)}</p>}

        {error && (
          <p className="text-small font-semibold text-stop-ink" role="alert">
            {error}
          </p>
        )}
        {phase.kind === 'not-delivered' && (
          <p className="text-small font-semibold text-stop-ink" role="alert">
            {text.notDelivered(phase.missionId, phase.leadName)}
          </p>
        )}
        {phase.kind === 'no-model' && (
          <p className="text-small font-semibold text-stop-ink" role="alert">
            {text.noModel(phase.leadName)}
          </p>
        )}

        <div className="flex justify-end gap-2">
          <Button onClick={onClose} size="md" variant="outline">
            {phase.kind === 'not-delivered' || phase.kind === 'no-model' ? text.close : text.cancel}
          </Button>
          {phase.kind === 'no-model' ? (
            <Button
              onClick={() => {
                goTo(ENGINE_KEYS)
                onClose()
              }}
              size="md"
            >
              {text.connectModel}
            </Button>
          ) : phase.kind === 'not-delivered' ? (
            <Button
              onClick={() => {
                goTo(missionPath(phase.missionId))
                onClose()
              }}
              size="md"
            >
              {text.openMission}
            </Button>
          ) : (
            <Button disabled={!ready} size="md" type="submit">
              {phase.kind === 'starting' ? text.starting : text.start}
            </Button>
          )}
        </div>
      </form>
    </Dialog>
  )
}
