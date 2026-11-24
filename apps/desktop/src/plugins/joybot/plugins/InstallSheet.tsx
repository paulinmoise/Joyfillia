import type { ReactNode } from 'react'

import { t } from '../i18n'
import { cn } from '../ui/cn'
import { SectionLabel } from '../ui/components/Badge'
import { Button } from '../ui/components/Button'
import { Dialog } from '../ui/components/Dialog'

import { type Choice, hostShown, type Look, type ReachList } from './sheetApi'

const words = t.installSheet
const CHOICES: readonly Choice[] = ['allowed', 'asks_first', 'not_allowed']

/** What the Owner presses to say yes: the staged copy he was shown, and the fingerprint he was shown. */
export interface ShownToInstall {
  staged: string
  seen: string
}

/** The pieces of one reach row. */
interface Row {
  key: string
  kind: keyof ReachList
  item: string
  icon: ReactNode
  title: string
  note?: string
  odd?: boolean
  fresh?: boolean
  gone?: boolean
}

function Icon({ children }: { children: ReactNode }) {
  return (
    <svg
      aria-hidden
      className="mt-0.5 shrink-0"
      fill="none"
      height={20}
      stroke="currentColor"
      strokeLinecap="round"
      strokeLinejoin="round"
      strokeWidth={1.8}
      viewBox="0 0 24 24"
      width={20}
    >
      {children}
    </svg>
  )
}

const BOX = (
  <Icon>
    <rect height="16" rx="3" width="16" x="4" y="4" />
  </Icon>
)

const GLOBE = (
  <Icon>
    <circle cx="12" cy="12" r="8.5" />
    <path d="M3.5 12h17M12 3.5c2.6 2.4 2.6 14.6 0 17M12 3.5c-2.6 2.4-2.6 14.6 0 17" />
  </Icon>
)

const PERSON = (
  <Icon>
    <circle cx="12" cy="8.5" r="3.5" />
    <path d="M5 20c0-3.6 3-6 7-6s7 2.4 7 6" />
  </Icon>
)

const OPEN = (
  <Icon>
    <path d="M12 16V4M7 9l5-5 5 5M5 20h14" />
  </Icon>
)

const SAVE = (
  <Icon>
    <path d="M12 4v12M7 11l5 5 5-5M5 20h14" />
  </Icon>
)

const CARD = (
  <Icon>
    <rect height="12" rx="2.5" width="18" x="3" y="6" />
    <path d="M3 10.5h18" />
  </Icon>
)

const PUZZLE = (
  <svg aria-hidden fill="none" height={26} stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} viewBox="0 0 24 24" width={26}>
    <path d="M9 4h3a2 2 0 1 1 4 0h3v4a2 2 0 1 0 0 4v4h-4a2 2 0 1 0-4 0H7v-4a2 2 0 1 1 0-4V4z" transform="translate(-1 1) scale(.96)" />
  </svg>
)

/** One host as a row: odd letters are marked and shown beside their plain form. */
function hostRow(kind: 'account' | 'checkout' | 'network', host: string, say: (shown: string) => string, note?: string): Row {
  const shown = hostShown(host)

  return { key: `${kind}:${host}`, kind, item: host, icon: kind === 'account' ? PERSON : kind === 'checkout' ? CARD : GLOBE, title: say(shown.text), note, odd: shown.odd }
}

function rowsOf(list: ReachList, maker: string): Row[] {
  const rows: Row[] = []

  for (const host of list.network) {
    rows.push(hostRow('network', host, words.reach.talksTo, words.reach.onlyThis))
  }

  for (const host of list.account) {
    rows.push(hostRow('account', host, words.reach.account))
  }

  for (const kind of list.files) {
    rows.push({ key: `files:${kind}`, kind: 'files', item: kind, icon: kind === 'pick' ? OPEN : SAVE, title: kind === 'pick' ? words.reach.pick : words.reach.save })
  }

  for (const host of list.checkout) {
    rows.push(hostRow('checkout', host, shown => words.reach.checkout(maker, shown)))
  }

  return rows
}

const reachesNothing = (list: ReachList) => !list.network.length && !list.account.length && !list.checkout.length

/** Every reach of the manifest, in the order of the drawing, and what an update took away after them. */
function reachRows(look: Look): Row[] {
  const rows: Row[] = [{ key: 'box', kind: 'files', item: '', icon: BOX, title: words.reach.box }]
  const isNew = (row: Row) => (look.added[row.kind] as string[]).includes(row.item)

  for (const row of rowsOf(look.reach, look.maker)) {
    rows.push({ ...row, fresh: look.updateOf !== null && isNew(row) })
  }

  if (reachesNothing(look.reach)) {
    rows.push({ key: 'nothing', kind: 'files', item: '', icon: BOX, title: words.reach.nothing })
  }

  for (const row of rowsOf(look.removed, look.maker)) {
    rows.push({ ...row, key: `gone:${row.key}`, gone: true, note: undefined })
  }

  return rows
}

function ReachRow({ row }: { row: Row }) {
  return (
    <li className={cn('flex flex-col gap-1 border-b border-line py-3 last:border-b-0', row.gone && 'line-through opacity-70')}>
      {row.fresh && <span className="text-small font-bold text-ink">{words.reach.isNew}</span>}
      <div className="flex gap-3">
        {row.icon}
        <div className="min-w-0">
          {row.title === words.reach.box ? (
            <p className="text-body">
              <strong className="font-bold">{words.reach.box}</strong>
              {words.reach.boxRest}
            </p>
          ) : (
            <p className="text-body font-bold break-words">{row.title}</p>
          )}
          {row.note && <p className="text-small text-ink-quiet">{row.note}</p>}
          {row.odd && <p className="text-small text-ink-quiet">{words.reach.oddHost}</p>}
          {row.gone && <p className="text-small text-ink-quiet no-underline">{words.reach.removed}</p>}
        </div>
      </div>
    </li>
  )
}

/** The three-way choice as the shelf set it. It is shown, not pressed: the install takes no choice, and the Plugins page changes one later. */
function ChoiceShown({ chosen, says }: { chosen: Choice; says: string }) {
  return (
    <div aria-label={words.actions.group(says)} aria-readonly="true" className="flex shrink-0 rounded-full bg-track-soft p-1" role="radiogroup">
      {CHOICES.map(choice => (
        <span
          aria-checked={choice === chosen}
          className={cn('rounded-full px-3 py-1 text-small', choice === chosen ? 'bg-white font-bold text-ink shadow-sm' : 'text-ink-quiet')}
          key={choice}
          role="radio"
        >
          {words.actions.choices[choice]}
        </span>
      ))}
    </div>
  )
}

/** The words of the button that says yes: "Install", or "Install and allow <host>" for a plugin that talks to the internet. */
function installWords(look: Look): string {
  const hosts = [...new Set([...look.reach.network, ...look.reach.account])]

  if (hosts.length === 0) {
    return words.install
  }

  return words.installAllowing(hosts.length === 1 ? hostShown(hosts[0]).text : words.addresses(hosts.length))
}

/**
 * What this plugin may reach (JF-22). It lists exactly the reach of the manifest, marks what an
 * update added and what it changed, and its Install sends the copy it was shown. `look` is null when
 * the shelf's answer could not be fully read: nothing can then be installed.
 */
export function InstallSheet({
  look,
  onInstall,
  onCancel,
  busy = false,
  error
}: {
  look: Look | null
  onInstall: (shown: ShownToInstall) => void
  onCancel: () => void
  busy?: boolean
  error?: string
}) {
  if (!look) {
    return (
      <Dialog className="w-[560px]" onClose={onCancel} title={words.unreadable}>
        <div className="flex justify-end">
          <Button onClick={onCancel} variant="outline">
            {words.dont}
          </Button>
        </div>
      </Dialog>
    )
  }

  const reach = reachRows(look)
  // For a link the maker is a host and a path: its host is shown by the same rule as any other.
  const slash = look.maker.indexOf('/')
  const address = look.cameFrom === 'link' ? `${hostShown(slash < 0 ? look.maker : look.maker.slice(0, slash)).text}${slash < 0 ? '' : look.maker.slice(slash)}` : look.maker

  const byLine =
    look.cameFrom === 'link'
      ? words.from(address)
      : look.cameFrom === 'workspace'
        ? look.maker
        : look.cameFrom === 'store'
          ? words.fromStore(look.maker)
          : look.cameFrom === 'sync'
            ? words.fromOtherComputer
            : look.cameFrom === 'shared'
              ? (
                  // The sender's email is someone else's words: drawn apart from the sentence, framed.
                  <>
                    {words.sharedBy} <q className="font-mono break-all">{look.maker}</q>
                  </>
                )
              : words.by(look.maker)

  return (
    <Dialog className="w-[560px] gap-5" onClose={onCancel} title={look.name}>
      <div className="-mt-3 flex items-center gap-4">
        <div className="flex size-12 shrink-0 items-center justify-center rounded-tile bg-info text-on-ink">{PUZZLE}</div>
        <div className="min-w-0">
          <p className="text-body-lg break-words">{byLine}</p>
          <p className="text-small text-ink-quiet">
            {words.version(look.version)}
            {/* A store, synced or shared plugin's commit is its package's fingerprint, not a commit: not shown as one. */}
            {look.commit && !['store', 'sync', 'shared'].includes(look.cameFrom) && <span className="font-mono"> · {words.commit(look.commit)}</span>}
          </p>
        </div>
      </div>

      <section className="flex flex-col gap-2">
        <SectionLabel id="sheet-reach">{words.reach.heading}</SectionLabel>
        <ul aria-labelledby="sheet-reach" className="rounded-card bg-white/70 px-4">
          {reach.map(row => (
            <ReachRow key={row.key} row={row} />
          ))}
        </ul>
      </section>

      <section className="flex flex-col gap-2">
        <SectionLabel id="sheet-actions">{words.actions.heading}</SectionLabel>
        <ul aria-labelledby="sheet-actions" className="rounded-card bg-white/70 px-4">
          {look.actions.map(action => (
            <li className="flex flex-col gap-1 border-b border-line py-3 last:border-b-0" key={action.name}>
              {action.changed && <span className="text-small font-bold text-ink">{words.actions.changed}</span>}
              <div className="flex items-center justify-between gap-3">
                <span className="min-w-0 text-body font-bold break-words">{action.says}</span>
                <ChoiceShown chosen={action.choice} says={action.says} />
              </div>
            </li>
          ))}
        </ul>
        <p className="text-small text-ink-quiet">{words.actions.later}</p>
      </section>

      <p className="text-small text-ink-quiet">{words.noKey}</p>

      {error && (
        <p className="text-small font-bold text-stop-ink" role="alert">
          {error}
        </p>
      )}

      <div className="flex justify-end gap-3">
        <Button onClick={onCancel} size="lg" variant="outline">
          {words.dont}
        </Button>
        <Button disabled={busy} onClick={() => onInstall({ staged: look.staged, seen: look.fingerprint })} size="lg">
          {installWords(look)}
        </Button>
      </div>
    </Dialog>
  )
}
