// "New plugin…" (JF-23, stage 6, phase 6): a dialog over a Session. The Owner says what the plugin should do, picks a
// starting point and the Agent that builds it; Start puts the request into the Session's message box as his message.
// The Agent then works with `plugin_start`, `plugin_check` and `plugin_install` (plugin_shelf.py), and nothing is
// installed without his Install on the sheet.
import { type ReactNode, useState } from 'react'

import { useWorkspaces } from '../brain/useBrain'
import { putInMessageBox, useAgents, useConversationRows, useOpenConversationId } from '../hermes'
import { pluginBuilds as words } from '../i18n/en/plugins'
import { workspaceOfFolder } from '../sessions'
import { cn } from '../ui/cn'
import { SectionLabel } from '../ui/components/Badge'
import { Button } from '../ui/components/Button'
import { Dialog } from '../ui/components/Dialog'

export const KINDS = ['simple', 'service', 'account', 'paid'] as const
export type Kind = (typeof KINDS)[number]

/**
 * Stage 5's Vault. Until it existed the own account tile was greyed, as `plugin_start` refused it (VAULT_BUILT); since
 * stage 6's phase 8b the box adds the Vault's key to an account plugin's requests (brief 215).
 */
export const VAULT_BUILT = true
/** The most the Owner's own words take: the request goes into one message. */
export const MOST_WHAT = 1000

/** The Owner's message for the Agent: his words, the starting point, and how the build goes. */
export function requestFor(what: string, kind: Kind): string {
  return words.request(what.trim().slice(0, MOST_WHAT), kind)
}

function KindIcon({ kind }: { kind: Kind }) {
  const paths: Record<Kind, ReactNode> = {
    simple: <rect height="14" rx="3" width="14" x="5" y="5" />,
    service: (
      <>
        <circle cx="12" cy="12" r="8" />
        <path d="M4 12h16M12 4c2.5 2.6 2.5 13.4 0 16M12 4c-2.5 2.6-2.5 13.4 0 16" />
      </>
    ),
    account: (
      <>
        <rect height="9" rx="2" width="12" x="6" y="11" />
        <path d="M9 11V8a3 3 0 0 1 6 0v3" />
      </>
    ),
    paid: (
      <>
        <rect height="12" rx="2" width="16" x="4" y="6" />
        <path d="M4 10h16" />
      </>
    )
  }

  return (
    <svg aria-hidden fill="none" height="20" stroke="currentColor" strokeLinecap="round" strokeWidth="1.6" viewBox="0 0 24 24" width="20">
      {paths[kind]}
    </svg>
  )
}

export function NewPlugin({
  agents,
  chosen,
  onClose,
  onStart,
  vaultBuilt = VAULT_BUILT
}: {
  /** The Workspace's Members who may build it. */
  agents: readonly { id: string; name: string }[]
  /** The Session's Agent, chosen at first. */
  chosen: string
  onClose: () => void
  /** Start: the request and the Agent. Resolves false when it could not be put. */
  onStart: (request: string, agentId: string) => Promise<boolean>
  vaultBuilt?: boolean
}) {
  const [what, setWhat] = useState('')
  const [kind, setKind] = useState<Kind>('simple')
  const [agent, setAgent] = useState(chosen)
  const [busy, setBusy] = useState(false)
  const [failed, setFailed] = useState(false)
  const may = (found: Kind) => found !== 'account' || vaultBuilt

  const start = async () => {
    setBusy(true)
    setFailed(false)
    const put = await onStart(requestFor(what, kind), agent).catch(() => false)
    setBusy(false)

    if (put) {
      onClose()
    } else {
      setFailed(true)
    }
  }

  return (
    <Dialog className="w-[680px] gap-5 p-8" onClose={onClose} title={words.title}>
      <p className="-mt-2 text-body-lg leading-[24px] text-ink-soft">{words.lead}</p>
      <label className="flex flex-col gap-1.5">
        <SectionLabel>{words.what}</SectionLabel>
        <textarea
          className="min-h-[72px] resize-none rounded-group border-[1.5px] border-ink bg-white/80 px-4 py-3 text-body-lg outline-none focus-visible:ring-2 focus-visible:ring-ink"
          maxLength={MOST_WHAT}
          onChange={event => setWhat(event.target.value)}
          placeholder={words.whatPlaceholder}
          rows={2}
          value={what}
        />
      </label>
      <div className="grid grid-cols-4 gap-2.5" role="radiogroup">
        {KINDS.map(found => (
          <button
            aria-checked={kind === found}
            aria-disabled={!may(found)}
            className={cn(
              'flex min-h-[176px] flex-col items-start gap-2 rounded-group border-[1.5px] p-4 text-left',
              kind === found ? 'border-ink bg-white' : 'border-white bg-white/60 hover:bg-white/80',
              !may(found) && 'cursor-not-allowed opacity-50 hover:bg-white/60'
            )}
            data-joy-kind={found}
            disabled={!may(found)}
            key={found}
            onClick={() => setKind(found)}
            role="radio"
            type="button"
          >
            <KindIcon kind={found} />
            <span className="text-body-lg font-bold leading-[22px]">{words.kinds[found].name}</span>
            <span className="text-body text-ink-soft">{words.kinds[found].line}</span>
            {!may(found) && <span className="mt-auto text-small font-bold text-ink-soft">{words.vaultLater}</span>}
          </button>
        ))}
      </div>
      <div className="flex flex-col gap-2">
        <SectionLabel>{words.who}</SectionLabel>
        <div className="flex flex-wrap gap-2" role="radiogroup">
          {agents.map(found => (
            <button
              aria-checked={agent === found.id}
              className={cn(
                'h-11 rounded-full border-[1.5px] px-4 text-body-lg font-bold',
                agent === found.id ? 'border-ink bg-white' : 'border-transparent bg-ink/6 hover:bg-ink/10'
              )}
              key={found.id}
              onClick={() => setAgent(found.id)}
              role="radio"
              type="button"
            >
              {found.name}
            </button>
          ))}
        </div>
      </div>
      {failed && (
        <p className="text-small text-ink-soft" role="alert">
          {words.notPut}
        </p>
      )}
      <div className="flex justify-end gap-2.5">
        <Button onClick={onClose} size="lg" variant="outline">
          {words.cancel}
        </Button>
        <Button disabled={busy || !what.trim() || !may(kind) || !agents.some(found => found.id === agent)} onClick={() => void start()} size="lg">
          {words.start}
        </Button>
      </div>
    </Dialog>
  )
}

/**
 * The dialog for the Session on screen. Start puts the request into its message box, for its Agent; the Owner sends it.
 * Only the Session's Agent is offered until the bridge can send to another Member's conversation (brief 136, "Not done").
 */
export function NewPluginHere({ onClose }: { onClose: () => void }) {
  const openId = useOpenConversationId()
  const row = useConversationRows().find(found => found.id === openId)
  const workspace = workspaceOfFolder(row?.cwd, useWorkspaces())
  const { agents } = useAgents()
  const profile = row?.profile ?? ''
  const own = agents.filter(found => found.id === profile && workspace?.memberIds.includes(found.id))

  if (!row || !workspace || own.length === 0) {
    return (
      <Dialog onClose={onClose} title={words.title}>
        <p className="text-body text-ink-soft">{words.noSession}</p>
        <div className="flex justify-end">
          <Button onClick={onClose} variant="outline">
            {words.cancel}
          </Button>
        </div>
      </Dialog>
    )
  }

  return <NewPlugin agents={own} chosen={profile} onClose={onClose} onStart={request => putInMessageBox(request)} />
}
