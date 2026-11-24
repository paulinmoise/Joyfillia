import { useCallback, useEffect, useState } from 'react'

import { saidWhy } from '../account/api'
import { type OfferReach, syncApi, type SyncOffer, type SyncRefusedOffer } from '../account/syncApi'
import { sync as words } from '../i18n/en/sync'
import { InstallSheet } from '../plugins/InstallSheet'
import { installLook, type Look } from '../plugins/sheetApi'
import { SectionLabel } from '../ui/components/Badge'
import { Button } from '../ui/components/Button'
import { Glass } from '../ui/components/Glass'

const text = words.offer

/** What the plugin can do, in Joyfillia's words, from what stage 6's shelf read of its manifest. */
export function canDo(reach: OfferReach): string {
  const said: string[] = [
    ...reach.network.map(host => text.reach.talksTo(host)),
    ...(reach.account ? [text.reach.account(reach.account)] : []),
    ...reach.files.map(kind => text.reach[kind]),
    ...(reach.checkout ? [text.reach.checkout(reach.checkout)] : [])
  ]

  return said.length ? said.join('; ') : text.reach.box
}

/**
 * The cards on the Approvals screen for plugins from the Owner's other computer, or shared with him (stage
 * 7, phase 14b). Nothing installs from a card: "Install" opens stage 6's install sheet, whose yes installs;
 * "Not here" turns this version down. With sync switched on, opening the screen sends what changed and
 * reads what waits. A plugin's name and a sender's email are drawn as text, apart from Joyfillia's words.
 */
export function SyncOffers() {
  const [offers, setOffers] = useState<SyncOffer[]>([])
  const [refused, setRefused] = useState<SyncRefusedOffer[]>([])
  const [looking, setLooking] = useState<{ look: Look | null; name: string } | null>(null)
  const [busy, setBusy] = useState(false)
  const [said, setSaid] = useState<null | string>(null)

  const show = useCallback(async () => {
    const state = await syncApi.state()

    setOffers(state.offers)
    setRefused(state.refused)

    return state.on
  }, [])

  const read = useCallback(async () => {
    if (!(await show())) {
      return
    }

    try {
      await syncApi.run()
    } catch {
      // Signed out or the service is away: the cards already read still wait.
    }

    await show()
  }, [show])

  useEffect(() => {
    read().catch(() => {
      setOffers([])
      setRefused([])
    })
  }, [read])

  const act = async (work: () => Promise<void>) => {
    setBusy(true)
    setSaid(null)

    try {
      await work()
    } catch (failure) {
      setSaid(saidWhy(failure, text.failed))
    } finally {
      setBusy(false)
    }
  }

  const install = (offer: SyncOffer) =>
    act(async () => {
      const look = await syncApi.look(offer.offer)

      setLooking({ look, name: offer.name })
    })

  const notHere = (offer: string) =>
    act(async () => {
      await syncApi.notHere(offer)
      setOffers(current => current.filter(item => item.offer !== offer))
      setRefused(current => current.filter(item => item.offer !== offer))
    })

  const yes = (shown: { staged: string; seen: string }) =>
    act(async () => {
      setLooking(null)
      await installLook(shown)
      setSaid(text.installed)
      await show()
    })

  if (offers.length === 0 && refused.length === 0 && !said) {
    return null
  }

  return (
    <section aria-label={text.heading} className="flex flex-col gap-2.5">
      <SectionLabel className="px-1 pt-3 text-ink-soft">{text.heading}</SectionLabel>
      {said && (
        <p className="px-1 text-small font-semibold" role="status">
          {said}
        </p>
      )}
      <ul className="flex flex-col gap-2.5">
        {offers.map(offer => (
          <li key={offer.offer}>
            <Glass className="flex flex-col gap-2 px-4 py-3.5">
              <p className="text-body">
                {offer.kind === 'shared' ? (
                  <>
                    {text.sharedBy} <q className="font-mono break-all">{offer.from}</q>. {text.named}{' '}
                    <strong className="font-semibold">{offer.name}</strong>.
                  </>
                ) : (
                  <>
                    {text.fromOther} <strong className="font-semibold">{offer.name}</strong>.
                  </>
                )}
              </p>
              <p className="text-body text-ink-soft">
                {text.canDo} {canDo(offer.reach)}. {text.question}
              </p>
              <div className="flex gap-2">
                <Button disabled={busy} onClick={() => void install(offer)} size="md">
                  {text.install}
                </Button>
                <Button disabled={busy} onClick={() => void notHere(offer.offer)} size="md" variant="outline">
                  {text.notHere}
                </Button>
              </div>
            </Glass>
          </li>
        ))}
        {refused.map(item => (
          <li key={item.offer}>
            {/* Refused on arrival: only Joyfillia's words, and "Not here" so it does not come back. */}
            <Glass className="flex flex-col gap-2 px-4 py-3.5">
              <p className="text-body">{item.kind === 'shared' ? text.refusedShared : text.refusedFromOther}</p>
              <p className="text-body text-ink-soft">{item.sentence}</p>
              <div className="flex gap-2">
                <Button disabled={busy} onClick={() => void notHere(item.offer)} size="md" variant="outline">
                  {text.notHere}
                </Button>
              </div>
            </Glass>
          </li>
        ))}
      </ul>
      {looking && (
        <InstallSheet
          busy={busy}
          look={looking.look}
          onCancel={() => setLooking(null)}
          onInstall={shown => void yes(shown)}
        />
      )}
    </section>
  )
}
