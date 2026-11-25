import { useState } from 'react'

import { appsApi, type CatalogApp, httpsHost } from '../apps/client'
import { apps as text } from '../i18n/en/apps'
import { shown } from '../settings/vault'
import { Button } from '../ui/components/Button'
import { Dialog } from '../ui/components/Dialog'

const said = text.adding

const FIELD =
  'glass-field h-10 min-w-0 rounded-field px-3.5 text-body-lg font-semibold outline-none placeholder:font-normal placeholder:text-placeholder focus-visible:border-ink'

/** Adds one app: a ready one from the catalogue (its address fixed, its host shown), or any other by the address
 *  the Owner types. The address is checked by the add-on's door (`apps.py`), never fetched here; a refusal is shown
 *  in the door's own words. A name of his own lets one app be added twice, as two accounts. */
export function AddAppDialog({
  ready,
  agents,
  onClose,
  onDone
}: {
  /** The catalogue's entry, or null to add by address. */
  ready: CatalogApp | null
  agents: { id: string; name: string }[]
  onClose: () => void
  onDone: () => void
}) {
  const [name, setName] = useState(ready ? ready.name : '')
  const [address, setAddress] = useState('')
  const [chosen, setChosen] = useState<string[]>([])
  const [busy, setBusy] = useState(false)
  const [failed, setFailed] = useState<null | string>(null)

  const host = ready ? httpsHost(ready.address) : null

  const add = () => {
    setBusy(true)
    setFailed(null)
    appsApi
      .add({ name, address: ready ? ready.address : address, agents: chosen, signsIn: ready ? ready.signsIn : true })
      .then(onDone)
      .catch((error: unknown) => {
        setBusy(false)
        setFailed((error as { refusal?: null | string }).refusal ?? text.failed)
      })
  }

  return (
    <Dialog onClose={onClose} title={ready ? said.title(shown(ready.name)) : said.titleByAddress}>
      <div className="flex flex-col gap-4">
        {ready && (
          <>
            {ready.description && <p className="-mt-2 text-body text-ink-soft">{shown(ready.description)}</p>}
            {host && <p className="text-body font-semibold">{said.at(shown(host))}</p>}
          </>
        )}
        <label className="flex flex-col gap-1.5">
          <span className="text-small font-bold">{said.name}</span>
          <input autoFocus className={FIELD} disabled={busy} maxLength={80} onChange={event => setName(event.target.value)} value={name} />
          <span className="text-small text-ink-soft">{said.nameHint}</span>
        </label>
        {!ready && (
          <label className="flex flex-col gap-1.5">
            <span className="text-small font-bold">{said.address}</span>
            <input
              className={FIELD}
              disabled={busy}
              inputMode="url"
              maxLength={2048}
              onChange={event => setAddress(event.target.value)}
              placeholder="https://"
              spellCheck={false}
              value={address}
            />
            <span className="text-small text-ink-soft">{said.addressHint}</span>
          </label>
        )}
        <fieldset className="flex flex-col gap-1.5">
          <legend className="mb-1.5 text-small font-bold">{said.who}</legend>
          <div className="flex flex-wrap gap-x-4 gap-y-2">
            {agents.map(agent => (
              <label className="flex items-center gap-2 text-body" key={agent.id}>
                <input
                  checked={chosen.includes(agent.id)}
                  disabled={busy}
                  onChange={event => setChosen(all => (event.target.checked ? [...all, agent.id] : all.filter(id => id !== agent.id)))}
                  type="checkbox"
                />
                {shown(agent.name)}
              </label>
            ))}
          </div>
        </fieldset>
        {failed && (
          <p className="text-body font-semibold" role="alert">
            {failed}
          </p>
        )}
        <div className="flex justify-end gap-2">
          <Button onClick={onClose} size="md" variant="outline">
            {said.cancel}
          </Button>
          <Button disabled={busy || !name.trim() || (!ready && !address.trim())} onClick={add} size="md">
            {busy ? said.working : said.add}
          </Button>
        </div>
      </div>
    </Dialog>
  )
}
