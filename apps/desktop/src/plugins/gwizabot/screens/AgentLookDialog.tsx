import { type FormEvent, useState } from 'react'

import { checkedLook, checkedRole, type GwizaAgent, NAME_MAX, ROLE_MAX } from '../agents'
import { saveAgentLook } from '../hermes'
import { t } from '../i18n'
import { cn } from '../ui/cn'
import { Button } from '../ui/components/Button'
import { Dialog } from '../ui/components/Dialog'
import { Mascot } from '../ui/mascots/Mascot'
import { MASCOT_NAMES, type MascotName } from '../ui/mascots/names'

const text = t.shell.look

const FIELD =
  'glass-field h-11 rounded-field px-3.5 text-body-lg font-semibold outline-none placeholder:font-normal placeholder:text-placeholder focus-visible:border-ink'

/** Give an Agent the name, the role and the character the Owner wants. Nothing about an Agent
 *  is fixed: the Chief of Staff can be renamed and re-dressed like any other. The pick is
 *  shown on the right before it is saved. */
export function AgentLookDialog({ agent, onClose }: { agent: GwizaAgent; onClose: () => void }) {
  const [name, setName] = useState(agent.name)
  const [role, setRole] = useState(agent.role)
  const [mascot, setMascot] = useState<MascotName>(agent.mascot)
  const [error, setError] = useState<null | string>(null)
  const [saving, setSaving] = useState(false)

  const save = (event: FormEvent) => {
    event.preventDefault()

    if (saving) {
      return
    }

    const look = checkedLook({ name, mascot })
    const checked = checkedRole(role)
    const refused = 'refused' in look ? look.refused : typeof checked === 'string' ? null : checked.refused

    if ('refused' in look || typeof checked !== 'string' || refused) {
      setError(refused)

      return
    }

    setError(null)
    setSaving(true)
    saveAgentLook(agent.id, { ...look, role: checked })
      .then(onClose)
      .catch(() => {
        setError(text.failed)
        setSaving(false)
      })
  }

  return (
    <Dialog className="w-[760px]" onClose={onClose} title={text.title(agent.name)}>
      <form className="flex flex-col gap-6 sm:flex-row" onSubmit={save}>
        <fieldset className="flex min-w-0 flex-1 flex-col gap-2.5">
          <legend className="mb-2.5 text-small font-bold text-ink-soft">{text.characters}</legend>
          <div className="grid grid-cols-4 gap-2.5">
            {MASCOT_NAMES.map(option => (
              <label
                className={cn(
                  'flex aspect-square cursor-pointer items-center justify-center rounded-card border-[1.5px] transition-colors',
                  'has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-ink',
                  option === mascot ? 'border-ink bg-white/70' : 'border-transparent hover:bg-ink/6'
                )}
                key={option}
              >
                <input
                  aria-label={text.mascots[option]}
                  checked={option === mascot}
                  className="sr-only"
                  name="character"
                  onChange={() => setMascot(option)}
                  type="radio"
                  value={option}
                />
                <Mascot detail="full" name={option} size={64} />
              </label>
            ))}
          </div>
        </fieldset>

        <div className="flex w-full shrink-0 flex-col gap-4 sm:w-[264px]">
          <label className="flex flex-col gap-1.5">
            <span className="text-small font-bold">{text.name}</span>
            <input
              autoFocus
              className={FIELD}
              maxLength={NAME_MAX * 2}
              onChange={event => setName(event.target.value)}
              placeholder={text.namePlaceholder}
              value={name}
            />
          </label>

          <label className="flex flex-col gap-1.5">
            <span className="text-small font-bold">{text.role}</span>
            <input
              className={FIELD}
              maxLength={ROLE_MAX * 2}
              onChange={event => setRole(event.target.value)}
              placeholder={text.rolePlaceholder}
              value={role}
            />
          </label>

          <div
            className="flex flex-1 flex-col items-center justify-center gap-3 rounded-card bg-ink/6 px-4 py-6"
            data-testid="look-preview"
          >
            <Mascot detail="full" name={mascot} size={132} />
            <span className="max-w-full truncate font-display text-title font-semibold">{name.trim()}</span>
            {role.trim() && <span className="line-clamp-2 max-w-full text-center text-small text-ink-soft">{role.trim()}</span>}
          </div>

          {error && (
            <p className="text-small font-semibold text-stop-ink" role="alert">
              {error}
            </p>
          )}

          <div className="flex justify-end gap-2">
            <Button onClick={onClose} size="md" variant="outline">
              {text.cancel}
            </Button>
            <Button disabled={saving} size="md" type="submit">
              {text.save}
            </Button>
          </div>
        </div>
      </form>
    </Dialog>
  )
}
