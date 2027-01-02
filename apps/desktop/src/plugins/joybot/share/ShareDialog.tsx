import { useCallback, useEffect, useRef, useState } from 'react'

import { refusal } from '../brain/api'
import { visible } from '../brain/notes'
import { sizeLabel } from '../files'
import { share } from '../i18n/en/share'
import { SectionLabel } from '../ui/components/Badge'
import { Button } from '../ui/components/Button'
import { ChoiceChips, Segmented } from '../ui/components/Controls'
import { Dialog } from '../ui/components/Dialog'

import { type Checked, type Finding, type Link, type Links, LIVE_HOURS, type LiveLink, type LiveTarget, shareApi } from './api'

const text = share

type Tab = 'live' | 'publish'

/** The kinds the heading counts as keys, as drawn on JF-28-b; anything else "stands in the way". */
const KEYISH = new Set(['env-file', 'jwt', 'key', 'named', 'password', 'random', 'sign-in', 'vault'])

const failed = (failure: unknown) => refusal(failure) ?? text.failed

/** "Looks like a key, in `config.js`, line 12": the add-on's sentence without its full stop, then where. */
function FindingRow({ finding, onWaive, onOpenFile, busy }: { finding: Finding; onWaive: () => void; onOpenFile?: (path: string) => void; busy: boolean }) {
  const where = visible(finding.inside ? `${finding.path} (${finding.inside})` : finding.path)

  return (
    <li className="flex items-center gap-3 border-t border-line py-3 first:border-t-0">
      <div className="min-w-0 flex-1">
        <p className="text-body">
          {finding.sentence.replace(/\.$/, '')}
          {where && (
            <>
              {text.inFile}
              <code className="font-mono text-small">{where}</code>
            </>
          )}
          {finding.line > 0 && text.line(finding.line)}
        </p>
        {finding.kind === 'vault' && <p className="text-small text-ink-soft">{text.sameAsVault}</p>}
      </div>
      {finding.waivable && (
        <button className="shrink-0 text-small font-bold text-info-ink hover:underline disabled:opacity-40" disabled={busy} onClick={onWaive} type="button">
          {text.notSecret}
        </button>
      )}
      {onOpenFile && finding.path && (
        <Button onClick={() => onOpenFile(finding.path)} variant="outline">
          {text.openFile}
        </Button>
      )}
    </li>
  )
}

/** "Ends in 1 h 58 min", from the end the add-on gave, counted on this computer's clock. */
function endsIn(endsAt: number, now: number): string {
  const left = Math.floor(endsAt - now / 1000)

  if (left <= 0) {
    return text.liveEnded
  }

  const minutes = Math.max(1, Math.ceil(left / 60))

  return text.liveEndsIn(Math.floor(minutes / 60), minutes % 60)
}

/**
 * Show it live (the design's D3; no drawing yet): the program on the Session preview's port, named as the
 * add-on read it from this computer, before Start. `live.py` decides every refusal (the engine's port,
 * another program, Free's one link) and the dialog shows its sentence as it comes. Without a preview there
 * is nothing to show live yet.
 */
function LiveTab({ previewPort, title }: { previewPort: null | number; title: string }) {
  const [target, setTarget] = useState<LiveTarget | null>(null)
  const [running, setRunning] = useState<LiveLink | null>(null)
  const [reading, setReading] = useState(previewPort !== null)
  const [hours, setHours] = useState('2')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<null | string>(null)
  const [notice, setNotice] = useState<null | string>(null)
  const [copied, setCopied] = useState(false)
  const [now, setNow] = useState(() => Date.now())

  useEffect(() => {
    if (previewPort === null) {
      return
    }

    let current = true
    setReading(true)
    // A link already running for this port shows even when the port cannot be shown again now.
    void Promise.allSettled([shareApi.liveRunning(), shareApi.liveTarget(previewPort)]).then(([links, found]) => {
      if (!current) {
        return
      }

      if (links.status === 'fulfilled') {
        setRunning(links.value.find(one => one.port === previewPort) ?? null)
      }

      if (found.status === 'fulfilled') {
        setTarget(found.value)
        setPassword(found.value.password)
      } else {
        setError(failed(found.reason))
      }

      setReading(false)
    })

    return () => {
      current = false
    }
  }, [previewPort])

  useEffect(() => {
    if (!running) {
      return
    }

    const timer = window.setInterval(() => setNow(Date.now()), 30_000)

    return () => window.clearInterval(timer)
  }, [running])

  if (previewPort === null) {
    return (
      <div className="flex flex-col gap-1">
        <p className="text-body text-ink-soft">{text.liveLater}</p>
        <p className="text-small text-ink-soft">{text.liveNoPreview}</p>
      </div>
    )
  }

  const start = () => {
    if (!target) {
      return
    }

    setError(null)
    setNotice(null)
    setBusy(true)
    shareApi
      .liveStart({ port: target.port, program: target.program, path: target.path, hours: Number(hours), password, title })
      .then(link => {
        setRunning(link)
        setNow(Date.now())
      })
      .catch((failure: unknown) => setError(failed(failure)))
      .finally(() => setBusy(false))
  }

  const stop = () => {
    if (!running) {
      return
    }

    setError(null)
    setBusy(true)
    shareApi
      .liveStop(running.id)
      .then(() => {
        setRunning(null)
        setNotice(text.liveStopped)
      })
      .catch((failure: unknown) => setError(failed(failure)))
      .finally(() => setBusy(false))
  }

  const copy = () => running && void navigator.clipboard?.writeText(running.url).then(() => setCopied(true))
  const shows = running ? text.liveShowsWhat(running.address, running.program) : target ? text.liveShowsWhat(target.address, target.program) : null
  const path = running ? running.path : target?.path

  return (
    <>
      <div className="rounded-group border border-white/70 bg-white/40 px-4 py-3">
        <p className="text-body">{text.liveLead}</p>
        <div className="mt-3 flex items-center justify-between gap-3 border-t border-line pt-3">
          <SectionLabel>{text.liveShows}</SectionLabel>
          <span className="font-mono text-small font-bold">{shows ?? (reading ? text.liveReading : null)}</span>
        </div>
        {path && (
          <p className="mt-1 truncate text-right font-mono text-small text-ink-soft" title={visible(path)}>
            {visible(path)}
          </p>
        )}
      </div>

      {running ? (
        <div className="flex flex-col gap-2 rounded-group border border-white/70 bg-white/40 py-2 pr-2 pl-4">
          <div className="flex items-center gap-3">
            <SectionLabel className="shrink-0">{text.link}</SectionLabel>
            <span className="min-w-0 flex-1 truncate font-mono text-small" title={running.url}>
              {running.url}
            </span>
            <Button onClick={copy} variant="outline">
              {copied ? text.copied : text.copy}
            </Button>
          </div>
          <div className="flex items-center gap-3">
            <SectionLabel className="shrink-0">{text.livePassword}</SectionLabel>
            {running.password ? (
              <span className="min-w-0 flex-1 font-mono text-small">{running.password}</span>
            ) : (
              <span className="min-w-0 flex-1 text-small text-ink-soft">{running.by ? text.liveOpenedBy(running.by) : ''}</span>
            )}
            <span className="text-small text-ink-soft">{endsIn(running.endsAt, now)}</span>
          </div>
        </div>
      ) : (
        target && (
          <div className="flex flex-col gap-3">
            <ChoiceChips
              disabled={busy}
              items={LIVE_HOURS.map(one => ({ id: String(one), label: text.liveHours(one) }))}
              label={text.liveFor}
              name="live-hours"
              onChange={setHours}
              value={hours}
            />
            <label className="flex flex-col gap-1.5">
              <span className="text-small font-bold">{text.livePassword}</span>
              <input
                className="glass-field h-10 rounded-group px-4 font-mono text-body outline-none focus-visible:border-ink"
                disabled={busy}
                maxLength={128}
                onChange={event => setPassword(event.target.value)}
                value={password}
              />
            </label>
          </div>
        )
      )}

      {notice && <p className="text-small text-ink-soft">{notice}</p>}
      {error && (
        <p className="text-small font-semibold text-stop-ink" role="alert">
          {error}
        </p>
      )}

      <div className="flex justify-end">
        {running ? (
          <Button disabled={busy} onClick={stop} size="md" variant="outline">
            {text.liveStop}
          </Button>
        ) : (
          <Button disabled={!target || busy || reading || password.trim().length < 8} onClick={start} size="md">
            {text.liveStart}
          </Button>
        )}
      </div>
    </>
  )
}

/**
 * Share to the web (JF-28): publish a copy of a Workspace's files at a link anyone can open. The add-on
 * packs and checks the files when the dialog opens and holds that pack; Publish and Update send exactly
 * it. When the key check finds something (JF-28-b) Publish is off, and each finding is listed by file and
 * line, never its value. Show it live (phase 11) is `LiveTab`.
 */
export function ShareDialog({
  workspaceId,
  chosen,
  title,
  subtitle,
  onClose,
  onOpenFile,
  previewPort = null
}: {
  workspaceId: number
  /** Files or folders inside the Workspace's folder; null for all of it. */
  chosen: null | string[]
  /** The copy's title. */
  title: string
  /** Under the dialog's title: what is shared ("Launch week · the pricing page"). */
  subtitle: string
  onClose: () => void
  /** Opens a file of the Workspace, by its path inside the folder. */
  onOpenFile?: (path: string) => void
  /** The loopback port of what the Session's preview shows; null when there is no preview. */
  previewPort?: null | number
}) {
  const [tab, setTab] = useState<Tab>('publish')
  const [checked, setChecked] = useState<Checked | null>(null)
  const [checking, setChecking] = useState(true)
  const [links, setLinks] = useState<Links | null>(null)
  const [link, setLink] = useState<Link | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<null | string>(null)
  const [notice, setNotice] = useState<null | string>(null)
  // The add-on's sentence when it refused the links as the dialog opened (signed out, the service off).
  const [shut, setShut] = useState<null | string>(null)
  const [copied, setCopied] = useState(false)
  const chosenRef = useRef(chosen)

  const run = useCallback((asked: Promise<Checked>) => {
    setChecking(true)
    setChecked(null)

    return asked
      .then(setChecked)
      .catch((failure: unknown) => setError(failed(failure)))
      .finally(() => setChecking(false))
  }, [])

  useEffect(() => {
    void run(shareApi.check(workspaceId, chosenRef.current))
    shareApi
      .links()
      .then(found => {
        setLinks(found)
        setLink(found.links.find(one => one.workspaceId === workspaceId) ?? null)
      })
      // Without the list the foot says nothing. A refusal (signed out, the service off) is said at once, and
      // Publish stays off: nothing could be sent (brief 140). No answer at all says nothing until a press.
      .catch((failure: unknown) => {
        setLinks(null)
        setShut(refusal(failure))
      })
  }, [run, workspaceId])

  // One finding per press: the add-on checks again with what this check let through, and this one.
  const waive = (id: string) => checked && void run(shareApi.checkAgain(checked.check, id))

  // A pack is sent once; what is sent next is checked again.
  const send = (sending: Promise<Link>, isNew: boolean, sentCheck: string) => {
    setError(null)
    setNotice(null)
    setBusy(true)
    sending
      .then(sent => {
        setLink(sent)

        if (isNew) {
          setLinks(now => (now ? { ...now, links: [...now.links, sent] } : now))
        }

        void run(shareApi.checkAgain(sentCheck))
      })
      .catch((failure: unknown) => setError(failed(failure)))
      .finally(() => setBusy(false))
  }

  const publish = () => checked?.ok && send(shareApi.publish(checked.check, title), true, checked.check)
  const update = () => checked?.ok && link && send(shareApi.update(link.id, checked.check), false, checked.check)

  const takeDown = () => {
    if (!link) {
      return
    }

    setError(null)
    setBusy(true)
    shareApi
      .takeDown(link.id)
      .then(() => {
        setLinks(now => (now ? { ...now, links: now.links.filter(one => one.id !== link.id) } : now))
        setLink(null)
        setNotice(text.takenDown)
      })
      .catch((failure: unknown) => setError(failed(failure)))
      .finally(() => setBusy(false))
  }

  const copy = () => {
    if (link) {
      void navigator.clipboard?.writeText(link.url).then(() => setCopied(true))
    }
  }

  const findings = checked?.findings ?? []
  const keyish = findings.every(finding => KEYISH.has(finding.kind))
  const ready = Boolean(checked?.ok) && !checking && !busy && !shut

  return (
    <Dialog className="w-[640px]" onClose={onClose} title={text.title}>
      <p className="-mt-3 text-body-lg text-ink-soft">{subtitle}</p>

      <Segmented
        className="w-full [&>button]:flex-1 [&>button]:justify-center [&>button]:py-2 [&>button]:text-body"
        items={[
          { id: 'publish', label: text.publishTab },
          { id: 'live', label: text.liveTab }
        ]}
        label={text.tabs}
        onChange={setTab}
        value={tab}
      />

      {tab === 'live' ? (
        <LiveTab previewPort={previewPort} title={title} />
      ) : (
        <>
          <div className="rounded-group border border-white/70 bg-white/40 px-4 py-3">
            <p className="text-body">{text.lead}</p>
            <div className="mt-3 flex items-center justify-between gap-3 border-t border-line pt-3">
              <SectionLabel>{text.whatIsPublished}</SectionLabel>
              <span className="text-body font-bold">{checked ? text.files(checked.files, sizeLabel(checked.size)) : checking ? text.checking : null}</span>
            </div>
            {checked && checked.leftOut.length > 0 && <p className="mt-1 text-small text-ink-soft">{text.leftOut(checked.leftOut.join(', '))}</p>}
          </div>

          {findings.length > 0 && (
            <div className="rounded-group border-[1.5px] border-stop-ink/50 bg-white/40 px-4 py-3">
              <p className="text-body font-bold text-stop-ink">{keyish ? text.offKeys(findings.length) : text.offOther(findings.length)}</p>
              <p className="text-small text-ink-soft">{text.offLead}</p>
              <ul className="mt-2 border-t border-line">
                {findings.map(finding => (
                  <FindingRow busy={busy || checking} finding={finding} key={finding.id} onOpenFile={onOpenFile} onWaive={() => waive(finding.id)} />
                ))}
              </ul>
            </div>
          )}

          {checked && findings.length === 0 && checked.names.length > 0 && (
            <div className="rounded-group border-[1.5px] border-stop-ink/50 bg-white/40 px-4 py-3">
              <p className="text-body font-bold text-stop-ink">{checked.sentence}</p>
              <SectionLabel className="mt-2">{text.names}</SectionLabel>
              <ul className="mt-1">
                {checked.names.map(name => (
                  <li className="font-mono text-small" key={name}>
                    {name}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {link && (
            <div className="flex items-center gap-3 rounded-group border border-white/70 bg-white/40 py-2 pr-2 pl-4">
              <SectionLabel className="shrink-0">{text.link}</SectionLabel>
              <span className="min-w-0 flex-1 truncate font-mono text-small" title={link.url}>
                {link.url}
              </span>
              <Button onClick={copy} variant="outline">
                {copied ? text.copied : text.copy}
              </Button>
            </div>
          )}

          {notice && <p className="text-small text-ink-soft">{notice}</p>}
          {(error ?? shut) && (
            <p className="text-small font-semibold text-stop-ink" role="alert">
              {error ?? shut}
            </p>
          )}
        </>
      )}

      <div className="flex items-center justify-end gap-2">
        <span className="mr-auto text-small text-ink-soft">
          {tab === 'publish' && links && links.publishedLimit !== null ? text.onFree(links.links.length, links.publishedLimit) : null}
        </span>
        {tab === 'publish' && link ? (
          <>
            <Button disabled={busy} onClick={takeDown} size="md" variant="outline">
              {text.takeDown}
            </Button>
            <Button disabled={!ready} onClick={update} size="md">
              {text.update}
            </Button>
          </>
        ) : (
          <>
            <Button onClick={onClose} size="md" variant="outline">
              {text.cancel}
            </Button>
            {tab === 'publish' && (
              <Button disabled={!ready} onClick={publish} size="md">
                {text.publish}
              </Button>
            )}
          </>
        )}
      </div>
    </Dialog>
  )
}
