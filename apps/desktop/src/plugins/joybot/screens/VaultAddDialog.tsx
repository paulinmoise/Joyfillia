import { type FormEvent, useRef, useState } from 'react'

import { vault } from '../i18n/en/vault'
import { shown, VAULT_KINDS, vaultApi, type VaultEntry, VaultError, type VaultKind } from '../settings/vault'
import { Button } from '../ui/components/Button'
import { ChoiceChips } from '../ui/components/Controls'
import { Dialog } from '../ui/components/Dialog'

const text = vault.dialog

const FIELD =
  'glass-field h-10 min-w-0 rounded-field px-3.5 text-body-lg font-semibold outline-none placeholder:font-normal placeholder:text-placeholder focus-visible:border-ink'

type Step = { kind: 'confirmRemove' } | { kind: 'confirmWiden' } | { kind: 'idle' } | { kind: 'said'; words: string } | { kind: 'sending' }

/** "Add to the Vault", or "Change" for an entry already there.
 *
 *  The value is typed into one password field that React does not hold: it is read from the field once,
 *  on "Add" or "Save", and the field is emptied in the same moment, before the door answers. It is never
 *  filled back: "Change" opens with it empty, and a refusal leaves it empty to be typed again. */
export function VaultAddDialog({
  agentNames,
  entry,
  onClose,
  onSaved
}: {
  /** Agents' names by id, for the first-use yeses. */
  agentNames: Record<string, string>
  /** Leave out to add a new one. */
  entry?: VaultEntry
  onClose: () => void
  /** The Vault changed: read it again. */
  onSaved: () => void
}) {
  const [kind, setKind] = useState<VaultKind>(entry?.kind ?? 'key')
  const [name, setName] = useState('')
  const [host, setHost] = useState(entry?.host ?? '')
  const [username, setUsername] = useState('')
  const [step, setStep] = useState<Step>({ kind: 'idle' })
  const valueField = useRef<HTMLInputElement>(null)
  const form = useRef<HTMLFormElement>(null)
  // The Owner's yes to a key going to any site: asked once, before anything is sent.
  const widenAllowed = useRef(false)
  const sending = step.kind === 'sending'

  /** Takes the value out of the field: whatever happens next, the field is empty. */
  const takeValue = (): string => {
    const field = valueField.current
    const value = field?.value ?? ''

    if (field) {
      field.value = ''
    }

    return value
  }

  const close = () => {
    takeValue()
    onClose()
  }

  const save = (event: FormEvent) => {
    event.preventDefault()

    if (sending) {
      return
    }

    if (!entry && !name.trim()) {
      takeValue()
      setStep({ kind: 'said', words: text.noName })

      return
    }

    // A key that loses its one host could go to any site: ask once. The value stays in its field meanwhile.
    if (entry?.kind === 'key' && entry.host && !host.trim() && !widenAllowed.current) {
      setStep({ kind: 'confirmWiden' })

      return
    }

    if (kind === 'login' && !host.trim()) {
      takeValue()
      setStep({ kind: 'said', words: text.noSite })

      return
    }

    const value = takeValue()

    if (!value) {
      setStep({ kind: 'said', words: text.empty })

      return
    }

    // A key's site untouched on "Change" is not sent: the Vault keeps the one in its protected file (review 217).
    const keptSite = entry?.kind === 'key' && host.trim() === (entry.host ?? '')

    const typed = {
      value,
      ...(keptSite ? {} : { host: kind === 'password' ? '' : host.trim() }),
      username: kind === 'login' ? username.trim() : ''
    }

    const work = entry ? vaultApi.change(entry.name, entry.kind, typed) : vaultApi.add({ name: name.trim(), kind, ...typed })

    setStep({ kind: 'sending' })
    work
      .then(() => {
        setStep({ kind: 'idle' })
        onSaved()
      })
      .catch((failure: unknown) => setStep({ kind: 'said', words: (failure instanceof VaultError && failure.refusal) || text.notSaved }))
  }

  /** Remove, or take back a yes: no value is involved. */
  const act = (work: () => Promise<void>) => {
    if (sending) {
      return
    }

    setStep({ kind: 'sending' })
    work()
      .then(() => {
        setStep({ kind: 'idle' })
        onSaved()
      })
      .catch((failure: unknown) => setStep({ kind: 'said', words: (failure instanceof VaultError && failure.refusal) || vault.failed }))
  }

  return (
    <Dialog onClose={close} title={entry ? text.changeTitle(shown(entry.name)) : text.addTitle}>
      <form autoComplete="off" className="flex flex-col gap-4" onSubmit={save} ref={form}>
        <p className="-mt-2 text-body-lg text-ink-soft">{text.lead}</p>
        {!entry && (
          <>
            <ChoiceChips
              disabled={sending}
              items={VAULT_KINDS.map(id => ({ id, label: text.kinds[id] }))}
              label={text.kind}
              name="joybot-vault-kind"
              onChange={setKind}
              value={kind}
            />
            <label className="flex flex-col gap-1.5">
              <span className="text-small font-bold">{text.name}</span>
              <input
                autoFocus
                className={FIELD}
                disabled={sending}
                maxLength={60}
                onChange={event => setName(event.target.value)}
                placeholder={text.namePlaceholder}
                value={name}
              />
            </label>
          </>
        )}
        {kind !== 'password' && (
          <div className="flex flex-col gap-1.5">
            <label className="flex flex-col gap-1.5">
            <span className="text-small font-bold">{kind === 'login' ? text.site : text.host}</span>
            <input
              className={FIELD}
              disabled={sending}
              maxLength={253}
              onChange={event => setHost(event.target.value)}
              placeholder={kind === 'login' ? text.sitePlaceholder : text.hostPlaceholder}
              spellCheck={false}
              value={host}
            />
            </label>
            {kind === 'key' && <span className="text-small text-ink-soft">{text.hostOptional}</span>}
          </div>
        )}
        {kind === 'login' && (
          <label className="flex flex-col gap-1.5">
            <span className="text-small font-bold">{text.username}</span>
            <input
              autoComplete="off"
              className={FIELD}
              disabled={sending}
              maxLength={320}
              onChange={event => setUsername(event.target.value)}
              spellCheck={false}
              value={username}
            />
          </label>
        )}
        <div className="flex flex-col gap-1.5">
          <label className="flex flex-col gap-1.5">
          <span className="text-small font-bold">{text.value[kind]}</span>
          {/* Not a controlled field: the value is never in React's state. */}
          <input
            autoComplete="new-password"
            autoFocus={Boolean(entry)}
            className={FIELD}
            data-1p-ignore
            data-lpignore="true"
            disabled={sending}
            ref={valueField}
            spellCheck={false}
            type="password"
          />
          </label>
          {entry && <span className="text-small text-ink-soft">{text.valueNew}</span>}
        </div>
        {step.kind === 'said' && (
          <p className="text-body font-semibold" role="alert">
            {step.words}
          </p>
        )}
        {sending && (
          <p className="text-body font-semibold" role="status">
            {text.sending}
          </p>
        )}
        {entry && entry.yesAgents.length > 0 && (
          <ul className="flex flex-col">
            {entry.yesAgents.map(agentId => (
              <li className="flex items-center gap-3 border-t border-line py-2 text-body" key={agentId}>
                <span className="min-w-0 flex-1">{text.yes(shown(agentNames[agentId] ?? agentId))}</span>
                <button
                  className="text-small font-bold underline underline-offset-2"
                  disabled={sending}
                  onClick={() => act(() => vaultApi.takeBack(entry.name, agentId))}
                  type="button"
                >
                  {text.takeBack}
                </button>
              </li>
            ))}
          </ul>
        )}
        {entry && step.kind === 'confirmWiden' && (
          <div className="flex flex-col gap-2 rounded-group bg-white/70 px-3.5 py-3">
            <p className="text-body font-semibold">{text.widenAsk}</p>
            <div className="flex gap-2">
              <Button
                onClick={() => {
                  widenAllowed.current = true
                  form.current?.requestSubmit()
                }}
              >
                {text.widenYes}
              </Button>
              <Button
                onClick={() => {
                  setHost(entry.host ?? '')
                  setStep({ kind: 'idle' })
                }}
                variant="outline"
              >
                {text.widenKeep}
              </Button>
            </div>
          </div>
        )}
        {entry && step.kind === 'confirmRemove' && (
          <div className="flex flex-col gap-2 rounded-group bg-white/70 px-3.5 py-3">
            <p className="text-body font-semibold">{text.removeAsk(shown(entry.name))}</p>
            <div className="flex gap-2">
              <Button onClick={() => act(() => vaultApi.remove(entry.name))}>
                {text.removeYes}
              </Button>
              <Button onClick={() => setStep({ kind: 'idle' })} variant="outline">
                {text.keep}
              </Button>
            </div>
          </div>
        )}
        <div className="flex flex-wrap items-center gap-2">
          {entry && step.kind !== 'confirmRemove' && (
            <button
              className="mr-auto text-body font-bold text-stop-ink underline underline-offset-2"
              disabled={sending}
              onClick={() => setStep({ kind: 'confirmRemove' })}
              type="button"
            >
              {text.remove}
            </button>
          )}
          <div className="ml-auto flex gap-2">
            <Button disabled={sending} onClick={close} size="md" variant="outline">
              {text.cancel}
            </Button>
            <Button disabled={sending} size="md" type="submit">
              {entry ? text.save : text.add}
            </Button>
          </div>
        </div>
      </form>
    </Dialog>
  )
}
