import { host, useValue } from '@hermes/plugin-sdk'
import { useEffect, useEffectEvent, useState } from 'react'

import { useWorkspaces } from '../brain/useBrain'
import { useSpeaker } from '../conversations'
import { useConversationRows } from '../hermes'
import { t } from '../i18n'
import { closeAndLand } from '../landing'
import { saidWhy } from '../missions/api'
import type { ClashFile } from '../team/api'
import { ClashCard } from '../team/ClashCard'
import { Button } from '../ui/components/Button'

import { type BoundCopy, copiesApi, type CopyMerged } from './copies'

const text = t.shell.onACopy

/** The merges whose end closed their Session: two strips may wait for the same end, and only one closes it. */
const closed = new WeakSet<CopyMerged>()

/**
 * Above the message box of a Session on its own copy of the Workspace's folder (brief 040): what it is on,
 * whether anything changed, "Merge into the folder" and "Throw it away". A merge that clashes shows the
 * team's clash card and changes nothing in the folder; throwing away needs the Owner's yes. Either ends the
 * Session's copy, and the Session is closed: it stays readable under closed Sessions, and the Owner lands on
 * a new Session in the folder (landing.ts).
 */
export function OnACopy() {
  const conversationId = useValue(host.state.focusedStoredSessionId)
  const rows = useConversationRows()
  const workspaces = useWorkspaces()
  const speaker = useSpeaker(conversationId)
  const row = conversationId ? rows.find(one => one.id === conversationId) : undefined
  const ids = row ? [row.id, ...(row.session_key && row.session_key !== row.id ? [row.session_key] : [])] : []
  const asked = ids.join('\n')
  // The copy the add-on holds this Session to, asked once per Session: its folder moves with the Agent's
  // `cd`, and a Session that moved into another's copy is not on it (review 077, findings 3 and 4).
  const [bound, setBound] = useState<{ asked: string; copy: BoundCopy | null } | null>(null)

  useEffect(() => {
    if (!asked) {
      return
    }

    let current = true

    copiesApi
      .bound(asked.split('\n'))
      .then(copy => current && setBound({ asked, copy }))
      .catch(() => current && setBound({ asked, copy: null }))

    return () => {
      current = false
    }
  }, [asked])

  const copy = bound?.asked === asked ? bound.copy : null
  const workspace = copy ? workspaces.find(one => one.id === copy.workspaceId) : undefined
  const name = copy?.name

  if (!conversationId || !row || !workspace?.folder || !name) {
    return null
  }

  const agentId = speaker?.id || (row.profile ?? '').trim() || 'default'
  const agent = speaker?.name || speaker?.id || (row.profile ?? '').trim() || 'the Agent'

  return (
    <Strip
      agent={agent}
      agentId={agentId}
      conversationId={conversationId}
      key={`${conversationId}:${name}`}
      line={text.line(agent, (row.title ?? '').trim())}
      name={name}
      workspace={{ id: workspace.id, name: workspace.name, folder: workspace.folder }}
    />
  )
}

function Strip({
  agent,
  agentId,
  conversationId,
  line,
  name,
  workspace
}: {
  agent: string
  agentId: string
  conversationId: string
  line: string
  name: string
  workspace: { id: number; name: string; folder: string }
}) {
  const [changed, setChanged] = useState<boolean | null>(null)
  const [busy, setBusy] = useState(false)
  /** A merge of this copy went on when the strip was opened (brief 386). */
  const [going, setGoing] = useState(false)
  const [sure, setSure] = useState(false)
  const [clash, setClash] = useState<ClashFile[] | null>(null)
  const [said, setSaid] = useState<null | string>(null)

  useEffect(() => {
    let current = true

    copiesApi
      .state(workspace.id, name)
      .then(found => {
        if (current) {
          setChanged(found ? found.unmerged > 0 || found.unsaved !== false || found.more === true : null)
          setGoing(found?.merging === true)
        }
      })
      .catch(() => {
        // Not known: nothing is said about changes.
      })

    return () => {
      current = false
    }
  }, [workspace.id, name])

  const act = async (work: () => Promise<void>) => {
    setBusy(true)
    setSaid(null)

    try {
      await work()
    } catch (error) {
      setSaid(saidWhy(error) ?? text.notDone)
    } finally {
      setBusy(false)
    }
  }

  /** The copy is over: close the Session and land in the folder, told what happened. */
  const leave = (happened: string) => closeAndLand({ conversationId, agentId, folder: workspace.folder, line: happened })

  const merge = (end: () => Promise<CopyMerged>) =>
    act(async () => {
      const done = await end()

      if (!done.merged) {
        setClash(done.clash)

        return
      }

      setClash(null)

      if (!done.removed) {
        setSaid(done.note ?? text.notDone)
      } else if (!closed.has(done)) {
        closed.add(done)
        await leave(text.merged(workspace.name))
      }
    })

  const takeUp = useEffectEvent(() => void merge(() => copiesApi.follow(workspace.id, name)))

  useEffect(() => {
    if (going) {
      takeUp()
    }
  }, [going])

  const throwAway = () =>
    act(async () => {
      await copiesApi.throwAway(workspace.id, name)
      await leave(text.thrownAway(workspace.name))
    })

  return (
    <div className="mx-auto mb-2 flex w-full max-w-[720px] flex-col gap-2">
      {clash && clash.length > 0 && (
        <ClashCard
          files={clash}
          name={agent}
          onKeep={async paths => {
            await copiesApi.keepFolders(workspace.id, name, paths)
            setClash(null)
            setSaid(text.kept)
          }}
        />
      )}
      <section aria-label={text.strip(workspace.name)} className="flex flex-wrap items-center gap-3 rounded-row bg-white/70 px-4 py-2.5">
        <p className="flex min-w-0 flex-1 flex-col">
          <span className="text-body font-bold">{text.strip(workspace.name)}</span>
          {changed !== null && <span className="text-small text-ink-soft">{changed ? text.changed : text.unchanged}</span>}
        </p>
        {sure ? (
          <span className="flex flex-wrap items-center gap-2">
            <span className="text-small text-ink-soft">{text.sure}</span>
            <Button disabled={busy} onClick={() => void throwAway()} size="md" variant="outline">
              {text.yes}
            </Button>
            <Button disabled={busy} onClick={() => setSure(false)} size="md" variant="outline">
              {text.no}
            </Button>
          </span>
        ) : (
          <span className="flex gap-2">
            <Button disabled={busy} onClick={() => void merge(() => copiesApi.merge(workspace.id, name, line))} size="md">
              {busy ? text.merging : text.merge}
            </Button>
            <Button disabled={busy} onClick={() => setSure(true)} size="md" variant="outline">
              {text.throwAway}
            </Button>
          </span>
        )}
      </section>
      {said && (
        <p className="px-1 text-small font-semibold text-ink-soft" role="status">
          {said}
        </p>
      )}
    </div>
  )
}
