import { type FormEvent, useState } from 'react'

import { checkedRole, NAME_MAX, ROLE_MAX, wornBy } from '../agents'
import { useWorkspaces } from '../brain/useBrain'
import { goTo, hireAgent, useAgents } from '../hermes'
import { t } from '../i18n'
import { openGetPro } from '../licence/proDialog'
import { AGENT_FIELD, CharacterPicker } from '../screens/CharacterPicker'
import { Button } from '../ui/components/Button'
import { Dialog } from '../ui/components/Dialog'
import { Mascot } from '../ui/mascots/Mascot'
import { MASCOT_NAMES, type MascotName } from '../ui/mascots/names'

import type { HireRequest, Step } from './hire'
import { newAgent } from './names'

const text = t.hiring

/** The engine's own page for the keys of model providers. (`?tab=keys` is its page for tool keys.) */
const ENGINE_KEYS = '/settings?tab=providers&pview=keys'
const NO_WORKSPACE = ''

type Phase =
  | { kind: 'failed'; reached: Step; request: HireRequest }
  | { kind: 'form' }
  | { kind: 'hiring'; step: null | Step }
  | { kind: 'no-model'; name: string }

/** Hire an Agent: its name, its role in one sentence, its character and its Workspace. The
 *  new Agent is told who it is before its first message, joins the Brain, and says hello once.
 *  If a step fails the Owner is told which, and can try again from where it stopped. */
export function HireDialog({ onClose }: { onClose: () => void }) {
  const { agents } = useAgents()
  const workspaces = useWorkspaces()
  const [name, setName] = useState('')
  const [role, setRole] = useState('')

  // A character nobody wears yet, so the new Agent is told apart at a glance.
  const [mascot, setMascot] = useState<MascotName>(
    () => MASCOT_NAMES.find(option => agents.every(agent => agent.mascot !== option)) ?? MASCOT_NAMES[0]
  )

  const [workspace, setWorkspace] = useState(NO_WORKSPACE)
  const [error, setError] = useState<null | string>(null)
  // Free's own sentence when there is no room for another Agent.
  const [limit, setLimit] = useState<null | string>(null)
  const [phase, setPhase] = useState<Phase>({ kind: 'form' })

  const run = (request: HireRequest, from: 'record' | 'text') => {
    setError(null)
    setLimit(null)
    setPhase({ kind: 'hiring', step: null })
    hireAgent(request, { from, onStep: step => setPhase({ kind: 'hiring', step }) })
      .then(hired => {
        if (!hired.ok && hired.limit) {
          // Free has no room: nothing was made, so the form stays as the Owner filled it.
          setLimit(hired.limit)
          setPhase({ kind: 'form' })
        } else if (!hired.ok) {
          setPhase({ kind: 'failed', reached: hired.reached, request })
        } else if (hired.reason === 'no-model') {
          setPhase({ kind: 'no-model', name: request.name })
        } else {
          onClose()
        }
      })
      .catch(() => setPhase({ kind: 'failed', reached: 'text', request }))
  }

  const submit = (event: FormEvent) => {
    event.preventDefault()

    if (phase.kind === 'hiring' || phase.kind === 'no-model') {
      return
    }

    if (phase.kind === 'failed') {
      // Nothing exists before `record`; from there on every step can be run again.
      run(phase.request, phase.reached === 'text' || phase.reached === 'create' ? 'text' : 'record')

      return
    }

    const made = newAgent(name, agents)
    const checked = checkedRole(role)

    if ('refused' in made) {
      setError(made.refused)
    } else if (typeof checked !== 'string') {
      setError(checked.refused)
    } else if (!checked) {
      setError(text.refused.noRole)
    } else {
      run({ ...made, role: checked, mascot, workspaceId: workspace === NO_WORKSPACE ? null : Number(workspace) }, 'text')
    }
  }

  const locked = phase.kind !== 'form'
  const alert = limit ?? (phase.kind === 'failed' ? text.failedAt[phase.reached](phase.request.name) : error)

  return (
    <Dialog className="w-[760px]" onClose={onClose} title={text.title}>
      <form className="flex flex-col gap-6 sm:flex-row" onSubmit={submit}>
        <CharacterPicker onChange={locked ? () => {} : setMascot} value={mascot} worn={wornBy(agents)} />

        <div className="flex w-full shrink-0 flex-col gap-3.5 sm:w-[264px]">
          <label className="flex flex-col gap-1.5">
            <span className="text-small font-bold">{text.name}</span>
            <input
              autoFocus
              className={AGENT_FIELD}
              disabled={locked}
              maxLength={NAME_MAX * 2}
              onChange={event => setName(event.target.value)}
              placeholder={text.namePlaceholder}
              value={name}
            />
          </label>

          <label className="flex flex-col gap-1.5">
            <span className="text-small font-bold">{text.role}</span>
            <input
              className={AGENT_FIELD}
              disabled={locked}
              maxLength={ROLE_MAX * 2}
              onChange={event => setRole(event.target.value)}
              placeholder={text.rolePlaceholder}
              value={role}
            />
          </label>

          <label className="flex flex-col gap-1.5">
            <span className="text-small font-bold">{text.workspace}</span>
            <select
              className={AGENT_FIELD}
              disabled={locked}
              onChange={event => setWorkspace(event.target.value)}
              value={workspace}
            >
              <option value={NO_WORKSPACE}>{text.noWorkspace}</option>
              {workspaces.map(option => (
                <option key={option.id} value={String(option.id)}>
                  {option.name}
                </option>
              ))}
            </select>
          </label>
          {/* Outside the label, so the field is called "Workspace" and nothing more. */}
          <span className="-mt-2 text-caption text-ink-quiet">{text.workspaceNote}</span>

          <div className="flex items-center gap-3 rounded-card bg-ink/6 px-3.5 py-3" data-testid="hire-preview">
            <Mascot detail="full" mood="idle" name={mascot} size={56} />
            <span className="flex min-w-0 flex-col">
              <span className="truncate font-display text-title font-semibold">{name.trim() || text.name}</span>
              <span className="line-clamp-2 text-small text-ink-soft">{role.trim()}</span>
            </span>
          </div>

          {alert && (
            <p className="text-small font-semibold text-stop-ink" role="alert">
              {alert}
            </p>
          )}
          {limit && (
            <button className="self-start text-small font-bold underline decoration-1" onClick={() => openGetPro(limit)} type="button">
              {t.licence.getPro}
            </button>
          )}
          {phase.kind === 'hiring' && phase.step && (
            <p className="text-small font-semibold text-ink-soft" role="status">
              {text.steps[phase.step]}
            </p>
          )}
          {phase.kind === 'no-model' && (
            <p className="text-small font-semibold text-ink" role="status">
              {text.noModel(phase.name)}
            </p>
          )}

          <div className="flex justify-end gap-2">
            <Button onClick={onClose} size="md" variant="outline">
              {phase.kind === 'form' ? text.cancel : text.close}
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
            ) : (
              <Button disabled={phase.kind === 'hiring'} size="md" type="submit">
                {phase.kind === 'hiring' ? text.hiring : phase.kind === 'failed' ? text.tryAgain : text.hire}
              </Button>
            )}
          </div>
        </div>
      </form>
    </Dialog>
  )
}
