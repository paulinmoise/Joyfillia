// The clash card of JF-02 (brief 016), for a team's merge and for a Session on its own copy (brief 040).
import { useState } from 'react'

import { visible } from '../brain/notes'
import { t } from '../i18n'
import { AlertBadge } from '../ui/components/Badge'
import { Button } from '../ui/components/Button'

import type { ClashFile, ClashVersion } from './api'

const words = t.team.clash

/**
 * The clash card of JF-02: the worker whose copy "Merge what is done" stopped at, the files changed both
 * in the folder and in its copy, "Keep the folder's ..." and "Show me both". Keeping writes only into
 * the worker's copy; the Owner then merges again. A Session on its own copy shows the same card (brief 040):
 * `onKeep` keeps the folder's version in whichever copy it is.
 */
export function ClashCard({ files, name, onKeep }: { files: ClashFile[]; name: string; onKeep: (paths: string[]) => Promise<void> }) {
  const [both, setBoth] = useState(false)
  const [keeping, setKeeping] = useState(false)
  const [failed, setFailed] = useState(false)
  const paths = files.map(file => file.path)

  const keep = async () => {
    setKeeping(true)
    setFailed(false)

    try {
      await onKeep(paths)
    } catch {
      setFailed(true)
      setKeeping(false)
    }
  }

  return (
    <section aria-label={words.title(name)} className="mx-auto mb-2 flex w-full max-w-[720px] flex-col gap-2 rounded-group bg-signal/26 px-5 py-4">
      <div className="flex items-start gap-3">
        <AlertBadge />
        <div className="flex min-w-0 flex-1 flex-col gap-0.5">
          <p className="text-body-lg font-bold">{words.title(name)}</p>
          <p className="text-body text-ink-soft">{words.files(paths.length, name)}</p>
          <ul className="flex flex-wrap gap-x-3 font-mono text-small">
            {paths.map(path => (
              <li key={path}>{visible(path)}</li>
            ))}
          </ul>
        </div>
      </div>

      {both && (
        <div className="flex flex-col gap-2">
          {files.map(file => (
            <div className="grid grid-cols-2 gap-2" key={file.path}>
              <Version label={words.folder} path={file.path} version={file.folder} />
              <Version label={words.copy(name)} path={file.path} version={file.copy} />
            </div>
          ))}
        </div>
      )}

      {failed && (
        <p className="text-small font-semibold text-stop-ink" role="alert">
          {words.failed}
        </p>
      )}

      <div className="flex gap-2 pl-9">
        <Button disabled={keeping} onClick={() => void keep()} size="md">
          {keeping ? words.keeping : paths.length === 1 ? words.keep(visible(paths[0])) : words.keepMany}
        </Button>
        <Button onClick={() => setBoth(now => !now)} size="md" variant="outline">
          {both ? words.hideBoth : words.showBoth}
        </Button>
      </div>
    </section>
  )
}

function Version({ label, path, version }: { label: string; path: string; version: ClashVersion }) {
  return (
    <section aria-label={label} className="flex min-w-0 flex-col overflow-hidden rounded-row bg-ink text-on-ink">
      <p className="truncate px-3 pt-2 text-caption font-bold text-on-ink-muted">
        {label} · {visible(path)}
      </p>
      <pre className="max-h-[220px] overflow-auto px-3 pt-1 pb-2.5 font-mono text-small leading-[19px] break-all whitespace-pre-wrap">
        {version.is === 'text' ? version.text : version.is === 'removed' ? words.removed : words.notShown}
      </pre>
    </section>
  )
}
