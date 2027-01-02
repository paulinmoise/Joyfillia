import { type ReactNode, useState } from 'react'

import type { Workspace } from '../brain/api'
import { visible } from '../brain/notes'
import { plugins as text } from '../i18n/en/plugins'
import { usePlace } from '../shell/place'
import { useAllWorkspaces } from '../shell/workspaces'
import { cn } from '../ui/cn'
import { AGENT_BG } from '../ui/components/agentColor'
import { Tag } from '../ui/components/Badge'
import { Button } from '../ui/components/Button'
import { Glass } from '../ui/components/Glass'
import { IconChevronDown, IconMore } from '../ui/components/icons'
import { MASCOT_NAMES } from '../ui/mascots/names'

import { type Choice, CHOICES, openPlugin, type Plugin, pluginsApi, pluginsPaused, type Reach, why } from './api'
import { InstallSheet, type ShownToInstall } from './InstallSheet'
import type { Look } from './sheetApi'
import { usePlugins } from './usePlugins'

const words = text.shelf
const linkWords = text.link
const SHOWN_COMMIT = 12
const SHOWN_HOSTS = 2

/** Where a plugin may talk to: its hosts, its account's and its checkout's. Files the Owner picks are not a place. */
export function hostsOf(reach: Reach): string[] {
  return [...new Set([...reach.network, ...(reach.account ? [reach.account.host] : []), ...(reach.checkout ? [reach.checkout] : [])])]
}

/** What a plugin may do with files, each time at the Owner's own press, in the chip's short words; '' for nothing. */
function filesWords(files: string[]): string {
  const opens = files.includes('pick')
  const saves = files.includes('save')

  return opens && saves ? words.opensAndSaves : opens ? words.opens : saves ? words.saves : ''
}

/**
 * The chip's words: "Talks to a, b and 3 more", then what it may do with files (brief 195), the two after a " · ";
 * "Reaches nothing outside its box" only when it has neither.
 */
export function reachWords(reach: Reach): string {
  const hosts = hostsOf(reach)
  const shown = hosts.slice(0, SHOWN_HOSTS).join(', ')
  const talks = hosts.length > 0 ? words.talksTo(hosts.length > SHOWN_HOSTS ? `${shown} ${words.andMore(hosts.length - SHOWN_HOSTS)}` : shown) : ''

  return [talks, filesWords(reach.files)].filter(Boolean).join(' · ') || words.reachNothing
}

/** The Plugins page: every plugin installed, what each reaches, and what Agents may do with it. */
export function Shelf() {
  const { shelf, unreachable, refresh } = usePlugins()
  const place = usePlace()
  const workspaces = useAllWorkspaces()
  const inPlace = place === 'home' ? null : (workspaces.find(candidate => candidate.id === place) ?? null)
  const [picked, setPicked] = useState<null | number>(null)
  const target: null | Workspace = inPlace ?? workspaces.find(candidate => candidate.id === picked) ?? null
  const [said, setSaid] = useState<null | string>(null)
  const [busy, setBusy] = useState(false)
  const [removing, setRemoving] = useState<null | Plugin>(null)
  const paused = pluginsPaused()
  // Stage 6, phase 7 (brief 137): the field of "Install from a link", and the sheet of what a look staged.
  const [linking, setLinking] = useState(false)
  const [address, setAddress] = useState('')
  const [folder, setFolder] = useState('')
  const [sheet, setSheet] = useState<null | { look: Look | null }>(null)
  const [installing, setInstalling] = useState(false)
  const [sheetError, setSheetError] = useState<string | undefined>(undefined)

  /** Runs one change, then reads the page again. What the add-on said is shown as it is. */
  const change = async (work: () => Promise<null | string>) => {
    if (busy) {
      return
    }

    setBusy(true)
    setSaid(null)

    try {
      setSaid(await work())
    } catch (error) {
      setSaid(why(error) ?? words.failed)
    } finally {
      setBusy(false)
      refresh()
    }
  }

  const copy = (plugin: Plugin) => {
    if (!target) {
      return
    }

    if (!target.folder) {
      setSaid(words.copyNoFolder)

      return
    }

    void change(async () => {
      const copied = await pluginsApi.copy(plugin.id, target.id)

      return words.copied(plugin.name, target.name, visible(copied.path))
    })
  }

  const remove = (plugin: Plugin, keepData: boolean) => {
    setRemoving(null)
    void change(async () => {
      await pluginsApi.remove(plugin.id, keepData)

      return words.removed(plugin.name)
    })
  }

  /** Shows the sheet of a staged copy (null: what the add-on said could not be read whole, so no Install). */
  const showSheet = (look: Look | null) => {
    setSheetError(undefined)
    setSheet({ look })
  }

  const lookAtLink = () => {
    if (!address.trim()) {
      return
    }

    void change(async () => {
      showSheet(await pluginsApi.lookAtLink(address.trim(), folder.trim()))

      return null
    })
  }

  const lookForUpdate = (plugin: Plugin) =>
    void change(async () => {
      const found = await pluginsApi.lookForUpdate(plugin.id)

      if (found.upToDate) {
        return linkWords.upToDate(plugin.name, found.commit.slice(0, SHOWN_COMMIT))
      }

      showSheet(found.look)

      return null
    })

  /** The Owner's yes on the sheet: installs the copy it showed. A refusal stays on the sheet. */
  const install = async (shown: ShownToInstall) => {
    if (installing) {
      return
    }

    setInstalling(true)
    setSheetError(undefined)

    try {
      const done = await pluginsApi.install(shown.staged, shown.seen)
      setSheet(null)
      setLinking(false)
      setAddress('')
      setFolder('')
      setSaid(linkWords.installed(done.plugin.name))
    } catch (error) {
      setSheetError(why(error) ?? words.failed)
    } finally {
      setInstalling(false)
      refresh()
    }
  }

  const plugins = shelf?.plugins ?? []

  return (
    <div className="canvas-paper @container flex h-full min-h-0 flex-col gap-3.5 overflow-auto p-3 pl-1.5 text-ink">
      <div className="flex shrink-0 justify-end">
        <Button aria-expanded={linking} onClick={() => setLinking(now => !now)} size="md" variant="outline">
          {linkWords.open}
        </Button>
      </div>
      {linking && (
        <form
          className="shrink-0"
          onSubmit={event => {
            event.preventDefault()
            lookAtLink()
          }}
        >
          <Glass className="flex flex-wrap items-center gap-2 p-3" level="group">
            <input
              aria-label={linkWords.address}
              autoComplete="off"
              autoFocus
              className="glass-field h-10 min-w-[260px] flex-[3] rounded-field px-3.5 text-body font-semibold outline-none placeholder:font-normal placeholder:text-placeholder focus-visible:border-ink"
              disabled={busy}
              onChange={event => setAddress(event.target.value)}
              placeholder={linkWords.addressHint}
              spellCheck={false}
              type="text"
              value={address}
            />
            <input
              aria-label={linkWords.folder}
              autoComplete="off"
              className="glass-field h-10 min-w-[140px] flex-1 rounded-field px-3.5 text-body font-semibold outline-none placeholder:font-normal placeholder:text-placeholder focus-visible:border-ink"
              disabled={busy}
              onChange={event => setFolder(event.target.value)}
              placeholder={linkWords.folderHint}
              spellCheck={false}
              type="text"
              value={folder}
            />
            <Button disabled={busy || !address.trim()} size="md" type="submit">
              {busy ? linkWords.looking : linkWords.look}
            </Button>
            <Button disabled={busy} onClick={() => setLinking(false)} size="md" variant="outline">
              {linkWords.cancel}
            </Button>
          </Glass>
        </form>
      )}
      {sheet && <InstallSheet busy={installing} error={sheetError} look={sheet.look} onCancel={() => setSheet(null)} onInstall={shown => void install(shown)} />}
      {paused && <Notice>{words.paused}</Notice>}
      {unreachable && shelf !== null && <Notice>{words.stale}</Notice>}
      {shelf !== null && shelf.unreadable > 0 && <Notice>{words.unreadable(shelf.unreadable)}</Notice>}
      {said && <Notice>{said}</Notice>}

      {inPlace === null && workspaces.length > 0 && (
        <label className="flex shrink-0 items-center gap-2 self-start text-body text-ink-soft">
          <span className="font-semibold">{words.copyTo}</span>
          <select
            className="h-10 rounded-field bg-ink/6 px-3 text-body font-bold outline-none hover:bg-ink/10"
            onChange={event => setPicked(event.target.value ? Number(event.target.value) : null)}
            value={picked ?? ''}
          >
            <option value="" />
            {workspaces.map(workspace => (
              <option key={workspace.id} value={workspace.id}>
                {workspace.name}
              </option>
            ))}
          </select>
        </label>
      )}

      {shelf === null ? (
        <Notice>{unreachable ? words.unreachable : words.loading}</Notice>
      ) : plugins.length === 0 ? (
        <Notice>{words.empty}</Notice>
      ) : (
        <ul className="flex flex-col gap-3">
          {plugins.map((plugin, at) => (
            <Row
              busy={busy}
              canCopy={target !== null}
              index={at}
              key={plugin.id}
              onAsk={() => setRemoving(plugin)}
              onChoice={(action, choice) => void change(async () => (await pluginsApi.setChoice(plugin.id, action, choice), null))}
              onCopy={() => copy(plugin)}
              onUpdate={plugin.cameFrom === 'link' ? () => lookForUpdate(plugin) : undefined}
              paused={paused}
              plugin={plugin}
              question={
                removing?.id === plugin.id ? (
                  <Glass className="flex flex-wrap items-center gap-3 px-5 py-3" level="group">
                    <p className="text-body font-semibold">{words.removeQuestion(plugin.name)}</p>
                    <Button onClick={() => remove(plugin, true)} size="md">
                      {words.removeKeep}
                    </Button>
                    <Button onClick={() => remove(plugin, false)} size="md" variant="outline">
                      {words.removeAll}
                    </Button>
                    <Button onClick={() => setRemoving(null)} size="md" variant="outline">
                      {words.removeCancel}
                    </Button>
                  </Glass>
                ) : null
              }
            />
          ))}
        </ul>
      )}
    </div>
  )
}

function Notice({ children }: { children: ReactNode }) {
  return (
    <p className="shrink-0 self-start rounded-field border border-white/70 bg-white/50 px-4 py-2.5 text-body font-semibold text-ink-soft" role="status">
      {children}
    </p>
  )
}

function Row({
  plugin,
  index,
  busy,
  paused,
  canCopy,
  question,
  onAsk,
  onChoice,
  onCopy,
  onUpdate
}: {
  plugin: Plugin
  index: number
  busy: boolean
  paused: boolean
  canCopy: boolean
  /** The "Remove it?" line, when this plugin is the one being asked about. */
  question: ReactNode
  onAsk: () => void
  onChoice: (action: string, choice: Choice) => void
  onCopy: () => void
  /** "Look for an update": only for a plugin installed from a link. */
  onUpdate?: () => void
}) {
  const [unfolded, setUnfolded] = useState(false)
  const [menu, setMenu] = useState(false)
  const hosts = hostsOf(plugin.reach)
  const nothing = hosts.length === 0

  return (
    <li aria-label={plugin.name} className="flex flex-col gap-2">
      <Glass className="flex flex-col gap-3 p-4" level="group">
        <div className="flex flex-wrap items-center gap-3.5">
          <span aria-hidden className={cn('flex size-11 shrink-0 items-center justify-center rounded-[12px] text-strong font-bold text-white', AGENT_BG[MASCOT_NAMES[index % MASCOT_NAMES.length]])}>
            {Array.from(plugin.name)[0]?.toUpperCase() ?? ''}
          </span>
          <div className="flex min-w-[200px] flex-1 flex-col gap-0.5">
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="text-strong font-bold">{plugin.name}</h2>
              <span title={hosts.join(', ')}>
                <Tag tone={nothing ? 'ok' : 'quiet'}>{reachWords(plugin.reach)}</Tag>
              </span>
            </div>
            <p className="text-body text-ink-soft">{plugin.cameFrom === 'store' ? (
                words.fromStore(plugin.maker, plugin.version)
              ) : plugin.cameFrom === 'sync' ? (
                words.fromOtherComputer(plugin.version)
              ) : plugin.cameFrom === 'shared' ? (
                <>
                  {words.sharedBy} <q className="font-mono break-all">{plugin.maker}</q> · {words.version(plugin.version)}
                </>
              ) : (
                words.by(plugin.maker, plugin.version)
              )}</p>
            {plugin.description && <p className="text-body">{plugin.description}</p>}
          </div>
          <div className="relative flex items-center gap-2">
            <Button disabled={paused} onClick={() => openPlugin(plugin.id)} size="md">
              {words.open}
            </Button>
            <Button disabled={!canCopy || busy} onClick={onCopy} size="md" variant="outline">
              {words.copy}
            </Button>
            <button
              aria-expanded={menu}
              aria-haspopup="menu"
              aria-label={words.more(plugin.name)}
              className="flex size-10 items-center justify-center rounded-full hover:bg-ink/6"
              onClick={() => setMenu(now => !now)}
              onKeyDown={event => event.key === 'Escape' && setMenu(false)}
              type="button"
            >
              <IconMore size={18} />
            </button>
            {menu && (
              <div className="absolute top-11 right-0 z-10 flex min-w-[160px] flex-col rounded-group border border-white bg-white p-1 shadow-md" role="menu">
                {onUpdate && (
                  <button
                    className="rounded-field px-3 py-2 text-left text-body font-semibold hover:bg-ink/6 disabled:opacity-40"
                    disabled={busy}
                    onClick={() => {
                      setMenu(false)
                      onUpdate()
                    }}
                    role="menuitem"
                    type="button"
                  >
                    {linkWords.update}
                  </button>
                )}
                <button
                  className="rounded-field px-3 py-2 text-left text-body font-semibold hover:bg-ink/6 disabled:opacity-40"
                  disabled={busy}
                  onClick={() => {
                    setMenu(false)
                    onAsk()
                  }}
                  role="menuitem"
                  type="button"
                >
                  {words.remove}
                </button>
              </div>
            )}
          </div>
        </div>

        <button
          aria-expanded={unfolded}
          aria-label={words.mayDoFor(plugin.name)}
          className="flex items-center gap-1.5 self-start text-body font-bold"
          onClick={() => setUnfolded(now => !now)}
          type="button"
        >
          {words.mayDo}
          <IconChevronDown className={cn('transition-transform', unfolded && 'rotate-180')} size={14} />
        </button>

        {unfolded &&
          (plugin.actions.length === 0 ? (
            <p className="text-body text-ink-soft">{words.noActions}</p>
          ) : (
            <ul className="flex flex-col divide-y divide-ink/8 rounded-group bg-white/70 px-4">
              {plugin.actions.map(action => (
                <li className="flex flex-wrap items-center justify-between gap-3 py-3" key={action.name}>
                  <span className="flex flex-wrap items-center gap-2 text-body font-semibold">
                    {action.says}
                    {action.changes && <Tag tone="quiet">{words.changes}</Tag>}
                  </span>
                  <ChoiceGroup busy={busy} choice={action.choice} label={words.choose(action.says)} onChoose={choice => onChoice(action.name, choice)} />
                </li>
              ))}
            </ul>
          ))}
      </Glass>
      {question}
    </li>
  )
}

/** "Allowed", "Asks first", "Not allowed": the one that is chosen is filled. Choosing the same again does nothing. */
function ChoiceGroup({ choice, busy, label, onChoose }: { choice: Choice; busy: boolean; label: string; onChoose: (choice: Choice) => void }) {
  return (
    <div aria-label={label} className="flex items-center gap-0.5 rounded-chip bg-ink/6 p-[3px]" role="radiogroup">
      {CHOICES.map(option => (
        <button
          aria-checked={option === choice}
          className={cn(
            'rounded-key border px-3 py-1 text-small disabled:cursor-not-allowed',
            option === choice ? 'border-line-strong bg-white font-bold text-ink' : 'border-transparent font-semibold text-ink-quiet hover:text-ink'
          )}
          disabled={busy}
          key={option}
          onClick={() => option !== choice && onChoose(option)}
          role="radio"
          type="button"
        >
          {words.choices[option]}
        </button>
      ))}
    </div>
  )
}
