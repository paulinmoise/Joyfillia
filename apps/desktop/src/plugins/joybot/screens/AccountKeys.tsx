import { host, useQuery, useValue } from '@hermes/plugin-sdk'
import { type FormEvent, useRef, useState } from 'react'

import { dollars } from '../books/model'
import { startOfToday } from '../brain/model'
import { goTo } from '../hermes'
import { t } from '../i18n'
import { type KeyProvider, type KnownProvider, type ModelKeys, plansApi } from '../plans/api'
import { keysApi } from '../settings/keys'
import { Button } from '../ui/components/Button'
import { ChoiceChips } from '../ui/components/Controls'
import { Dialog } from '../ui/components/Dialog'

import { Card } from './AccountCard'

const text = t.accounts.key

/** The engine's own settings, opened on the keys of model providers: for a provider this page does not offer. */
const ENGINE_KEYS = '/settings?tab=providers&pview=keys'
const REFRESH_MS = 15_000

/** The line under a provider's name: whether its key answers, and how many Agents think on it. */
export function keyLine(provider: Pick<KeyProvider, 'agents' | 'state'>): string {
  if (provider.state === 'refused') {
    return text.refused
  }

  return provider.state === 'ok' ? text.working(provider.agents.length) : text.unchecked(provider.agents.length)
}

/** The model providers the Company has a key for: whether each still answers, who thinks on it,
 *  what it cost today. A key is added, checked again, replaced or removed here. */
export function KeysCard() {
  const socket = useValue(host.state.gateway)
  const connectionId = useValue(host.state.connectionId)
  const wantFresh = useRef(false)
  const lastGood = useRef<ModelKeys | null>(null)
  const [adding, setAdding] = useState<null | string>(null)
  const [removing, setRemoving] = useState<null | string>(null)
  const [busy, setBusy] = useState(false)
  const [failed, setFailed] = useState(false)

  const query = useQuery({
    queryKey: ['joybot', 'model-keys', connectionId],
    queryFn: () => {
      const fresh = wantFresh.current

      wantFresh.current = false

      return plansApi.keys(startOfToday(new Date()), fresh)
    },
    enabled: socket === 'open',
    refetchInterval: REFRESH_MS
  })

  if (query.data !== undefined) {
    lastGood.current = query.data
  }

  const keys = lastGood.current

  const readAgain = async (fresh: boolean) => {
    wantFresh.current = fresh
    await query.refetch()
  }

  const run = (work: () => Promise<void>) => {
    if (busy) {
      return
    }

    setBusy(true)
    setFailed(false)
    work()
      .catch(() => setFailed(true))
      .finally(() => setBusy(false))
  }

  const remove = (provider: KeyProvider, known: KnownProvider | undefined) =>
    run(async () => {
      if (!known) {
        throw new Error('the provider is not known')
      }

      await keysApi.removeModelKey(known.keyName)
      // Brief 275, slice 2: the engine is not asked to read its keys again (`reload.env`, refused by main's relay).
      setRemoving(null)
      await readAgain(true)
    })

  return (
    <Card
      action={
        <button className="text-small font-bold underline underline-offset-2" onClick={() => setAdding(keys?.known[0]?.id ?? '')} type="button">
          {text.add}
        </button>
      }
      note={text.note}
      title={text.title}
    >
      {keys === null ? (
        <p className="text-body text-ink-soft" role="status">
          {query.isError || socket !== 'open' ? text.unknown : t.accounts.loading}
        </p>
      ) : keys.providers.length === 0 ? (
        <p className="text-body text-ink-soft">{text.none}</p>
      ) : (
        <ul className="flex flex-col">
          {keys.providers.map(provider => (
            <li className="flex flex-col gap-1.5 border-t border-line py-3 last:pb-0" key={provider.id}>
              <div className="flex items-start gap-3">
                <div className="flex min-w-0 flex-1 flex-col gap-0.5">
                  <span className="text-body-lg font-bold">{provider.name}</span>
                  <span className="text-small text-ink-soft">{keyLine(provider)}</span>
                </div>
                {provider.state === 'ok' ? (
                  <span className="shrink-0 text-body font-bold">{text.today(dollars(provider.spentToday))}</span>
                ) : (
                  <Button disabled={busy} onClick={() => run(() => readAgain(true))} variant="outline">
                    {text.check}
                  </Button>
                )}
              </div>
              {removing === provider.id ? (
                <div className="flex flex-col gap-2 rounded-group bg-white/70 px-3.5 py-3">
                  <p className="text-body font-semibold">{text.removeAsk(provider.name, provider.agents.length)}</p>
                  <div className="flex gap-2">
                    <Button disabled={busy} onClick={() => remove(provider, keys.known.find(known => known.id === provider.id))}>
                      {text.removeYes}
                    </Button>
                    <Button disabled={busy} onClick={() => setRemoving(null)} variant="outline">
                      {text.keep}
                    </Button>
                  </div>
                </div>
              ) : (
                <div className="flex gap-3 text-small font-bold">
                  <button className="underline underline-offset-2" onClick={() => setAdding(provider.id)} type="button">
                    {text.replace}
                  </button>
                  <button className="underline underline-offset-2" onClick={() => setRemoving(provider.id)} type="button">
                    {text.remove}
                  </button>
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
      {failed && (
        <p className="text-body font-semibold" role="alert">
          {text.failed}
        </p>
      )}
      {adding !== null && keys && (
        <AddKeyDialog
          known={keys.known}
          onClose={() => setAdding(null)}
          onSaved={() => {
            setAdding(null)
            void readAgain(true)
          }}
          start={adding}
        />
      )}
    </Card>
  )
}

type Step = { kind: 'checking' } | { kind: 'idle' } | { kind: 'said'; words: string }

/** Add a key, or replace one: the provider is asked whether it knows the key, and only a key it
 *  knows is handed to the engine. The key is in this field and nowhere else in the screens. */
function AddKeyDialog({
  known,
  onClose,
  onSaved,
  start
}: {
  known: KnownProvider[]
  onClose: () => void
  onSaved: () => void
  start: string
}) {
  const say = text.dialog
  const [providerId, setProviderId] = useState(known.some(one => one.id === start) ? start : (known[0]?.id ?? ''))
  const [key, setKey] = useState('')
  const [step, setStep] = useState<Step>({ kind: 'idle' })
  const provider = known.find(one => one.id === providerId)

  const save = (event: FormEvent) => {
    event.preventDefault()

    if (step.kind === 'checking' || !provider) {
      return
    }

    if (!key.trim()) {
      setStep({ kind: 'said', words: say.empty })

      return
    }

    setStep({ kind: 'checking' })
    plansApi
      .checkKey(provider.id, key.trim())
      .catch(() => 'unchecked' as const)
      .then(async checked => {
        if (checked !== 'ok') {
          setStep({ kind: 'said', words: checked === 'refused' ? say.refused(provider.name) : say.unchecked(provider.name) })

          return
        }

        await keysApi.saveModelKey(provider.keyName, key)
        // Brief 275, slice 2: no `reload.env` (refused by main's relay); the first Agent's next turn reads the key.
        setKey('')
        onSaved()
      })
      .catch(() => setStep({ kind: 'said', words: say.notSaved }))
  }

  return (
    <Dialog onClose={onClose} title={say.title}>
      <form className="flex flex-col gap-4" onSubmit={save}>
        <p className="-mt-2 text-body-lg text-ink-soft">{say.lead}</p>
        <ChoiceChips
          disabled={step.kind === 'checking'}
          items={known.map(one => ({ id: one.id, label: one.name }))}
          label={say.provider}
          name="joybot-key-provider"
          onChange={setProviderId}
          value={providerId}
        />
        <label className="flex flex-col gap-1.5">
          <span className="text-small font-bold">{say.key}</span>
          <input
            autoComplete="off"
            autoFocus
            className="glass-field h-10 min-w-0 rounded-field px-3.5 text-body-lg font-semibold outline-none placeholder:font-normal placeholder:text-placeholder focus-visible:border-ink"
            disabled={step.kind === 'checking'}
            onChange={event => setKey(event.target.value)}
            placeholder={say.placeholder}
            spellCheck={false}
            type="password"
            value={key}
          />
        </label>
        {step.kind !== 'idle' && (
          <p className="text-body font-semibold" role="status">
            {step.kind === 'checking' ? say.checking : step.words}
          </p>
        )}
        <div className="flex flex-wrap items-center gap-2">
          <Button disabled={step.kind === 'checking'} size="md" type="submit">
            {say.save}
          </Button>
          <Button disabled={step.kind === 'checking'} onClick={onClose} size="md" variant="outline">
            {say.cancel}
          </Button>
        </div>
        <p className="text-small text-ink-soft">
          {say.otherNote}{' '}
          <button
            className="font-bold underline underline-offset-2"
            onClick={() => {
              onClose()
              goTo(ENGINE_KEYS)
            }}
            type="button"
          >
            {say.other}
          </button>
        </p>
      </form>
    </Dialog>
  )
}
