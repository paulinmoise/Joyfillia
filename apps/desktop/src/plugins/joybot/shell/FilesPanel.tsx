import { useQuery } from '@hermes/plugin-sdk'
import { type FormEvent, useEffect, useState } from 'react'

import { brainApi, type FileRead, type FileVersion, type Workspace } from '../brain/api'
import { visible } from '../brain/notes'
import { changedToday, fileRows, matchingFiles, newFilePath, sizeLabel } from '../files'
import { openAsPage, putInMessageBox } from '../hermes'
import { historyApi, whenLabel } from '../history'
import { t } from '../i18n'
import { cn } from '../ui/cn'
import { Button } from '../ui/components/Button'
import { IconChevronDown, IconFile, IconFolder, IconPicture, IconSearch, IconStar } from '../ui/components/icons'
import { fileName } from '../work'

import { SaveAndShare } from './SaveAndShare'

const text = t.shell.panel.files
const REFRESH_MS = 4_000

/** One spelling of a path, to compare a file of the list with one an Agent's tool named. */
const spelled = (path: string) => path.replace(/\\/g, '/').toLowerCase()

/**
 * The files of a Workspace's folder: the list on the left, one file to read on the right.
 * The Owner can find a file, see what changed today, read a file, change it or make a new one,
 * and hand a file to the conversation. A file an Agent changed in this conversation carries a dot.
 * Its foot counts what changed since the last save and opens Save and share in its place.
 */
export function FilesPanel({
  changed,
  onPage,
  onView,
  open,
  workspace
}: {
  /** The whole paths of the files the Agent changed in the conversation on screen. */
  changed: string[]
  /** A file to show at once, by its path from the folder: one the Owner went to from quick actions. */
  open?: null | string
  /** Called when a file was opened as a page: the preview is then the tool to show. */
  onPage: () => void
  /** Told when Save and share is opened in place of the files (true) and when the files come back. */
  onView?: (saves: boolean) => void
  workspace: Workspace
}) {
  const [typed, setTyped] = useState('')
  const [only, setOnly] = useState<'all' | 'starred' | 'today'>('all')
  // A star shows at once, before the list is read again.
  const [starredNow, setStarredNow] = useState<null | string[]>(null)
  const [folded, setFolded] = useState<ReadonlySet<string>>(new Set())
  const [chosen, setChosen] = useState<null | string>(null)
  const [naming, setNaming] = useState<null | string>(null)
  const [nameFailed, setNameFailed] = useState<null | string>(null)
  const [saving, setSaving] = useState(false)

  const show = (saves: boolean) => {
    setSaving(saves)
    onView?.(saves)
  }

  // Asked for before the files: nothing is shown of it when the folder's history cannot be read.
  const sinceSave = useQuery({
    queryKey: ['joybot', 'history', 'changes', workspace.id],
    queryFn: () => historyApi.changes(workspace.id),
    refetchInterval: REFRESH_MS
  })

  const changedCount = sinceSave.data?.history ? sinceSave.data.changes.length : 0

  const listed = useQuery({
    queryKey: ['joybot', 'files', workspace.id],
    queryFn: () => brainApi.files(workspace.id),
    refetchInterval: REFRESH_MS
  })

  const now = new Date()
  const folder = spelled(listed.data?.folder ?? workspace.folder ?? '')
  const mine = new Set(changed.map(spelled))
  const all = listed.data?.files ?? []
  const starred = new Set(starredNow ?? listed.data?.starred ?? [])

  const shownFiles = matchingFiles(
    only === 'today' ? all.filter(file => changedToday(file, now)) : only === 'starred' ? all.filter(file => starred.has(file.path)) : all,
    typed
  )

  const star = (path: string, on: boolean) => {
    setStarredNow(on ? [...starred, path] : [...starred].filter(other => other !== path))
    brainApi
      .starFile(workspace.id, path, on)
      .then(setStarredNow)
      .catch(() => setStarredNow(null))
  }

  // While a name is typed the folders are all open: a file found must not hide in a folded one.
  const rows = fileRows(shownFiles, typed.trim() ? new Set() : folded)

  // Another Workspace has other files: nothing of the last one stays chosen.
  useEffect(() => {
    setChosen(null)
    setNaming(null)
    setTyped('')
    setSaving(false)
  }, [workspace.id])

  useEffect(() => {
    // A file asked for from quick actions is shown, so the files come back from Save and share.
    if (open) {
      setChosen(open)
      setSaving(false)
      onView?.(false)
    }
  }, [open, workspace.id, onView])

  const create = (event: FormEvent) => {
    event.preventDefault()

    const path = newFilePath(naming ?? '')

    if (!path) {
      setNameFailed(text.badName)

      return
    }

    setNameFailed(null)
    brainApi
      .writeFile(workspace.id, path, '', true)
      .then(() => {
        setNaming(null)
        setChosen(path)
        void listed.refetch()
      })
      .catch((error: unknown) => setNameFailed(error instanceof Error && error.message ? error.message : text.saveFailed))
  }

  if (saving) {
    return <SaveAndShare onBack={() => show(false)} workspace={workspace} />
  }

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="flex shrink-0 items-center gap-2 border-b border-ink/8 p-2">
        <label className="flex h-9 min-w-0 flex-1 items-center gap-2 rounded-field bg-ink/6 px-3">
          <IconSearch className="text-ink-quiet" size={15} />
          <input
            aria-label={text.find}
            className="min-w-0 flex-1 bg-transparent text-body outline-none placeholder:text-placeholder"
            onChange={event => setTyped(event.target.value)}
            placeholder={text.find}
            value={typed}
          />
        </label>
        <div aria-label={text.show} className="flex h-9 shrink-0 items-center rounded-field bg-ink/6 p-0.5" role="radiogroup">
          {(['all', 'today', 'starred'] as const).map(option => (
            <button
              aria-checked={only === option}
              className={cn('h-8 rounded-[11px] px-2.5 text-small font-bold', only === option ? 'bg-white shadow-sm' : 'text-ink-soft')}
              key={option}
              onClick={() => setOnly(option)}
              role="radio"
              type="button"
            >
              {text[option]}
            </button>
          ))}
        </div>
        <Button onClick={() => setNaming('')} variant="outline">
          {text.newFile}
        </Button>
      </div>

      {naming !== null && (
        <form className="flex shrink-0 flex-wrap items-center gap-2 border-b border-ink/8 p-2" onSubmit={create}>
          <input
            aria-label={text.newName}
            autoFocus
            className="h-9 min-w-0 flex-1 rounded-field bg-white px-3 text-body outline-none placeholder:text-placeholder"
            onChange={event => setNaming(event.target.value)}
            onKeyDown={event => event.key === 'Escape' && setNaming(null)}
            placeholder={text.newHint}
            value={naming}
          />
          <Button type="submit">{text.create}</Button>
          <Button onClick={() => setNaming(null)} variant="outline">
            {text.cancel}
          </Button>
          {nameFailed && (
            <p className="w-full px-1 text-small font-semibold text-stop-ink" role="alert">
              {nameFailed}
            </p>
          )}
        </form>
      )}

      <div className="flex min-h-0 flex-1">
        <div className="flex w-[42%] max-w-[300px] min-w-[190px] shrink-0 flex-col overflow-y-auto border-r border-ink/8 p-1.5">
          {listed.isError && !listed.data && <p className="px-2 py-3 text-small text-ink-soft">{text.unreachable}</p>}
          {listed.data && rows.length === 0 && (
            <p className="px-2 py-3 text-small text-ink-soft">{typed.trim() ? text.noneFound : only === 'today' ? text.noneToday : only === 'starred' ? text.noneStarred : text.empty}</p>
          )}
          <ul className="flex flex-col gap-px">
            {rows.map(row =>
              row.kind === 'folder' ? (
                <li key={row.path}>
                  <button
                    aria-expanded={!folded.has(row.path)}
                    aria-label={text.folder(visible(row.name), row.count)}
                    className="flex h-9 w-full items-center gap-2 rounded-row pr-2 text-left text-body font-bold hover:bg-ink/6"
                    onClick={() => setFolded(now => new Set(now.has(row.path) ? [...now].filter(path => path !== row.path) : [...now, row.path]))}
                    style={{ paddingLeft: 8 + row.depth * 16 }}
                    type="button"
                  >
                    <IconChevronDown className={cn('shrink-0 text-ink-quiet', folded.has(row.path) && !typed.trim() && '-rotate-90')} size={12} />
                    <IconFolder className="shrink-0" size={15} />
                    <span className="min-w-0 flex-1 truncate">{visible(row.name)}</span>
                    <span className="shrink-0 text-small font-semibold text-ink-quiet">{row.count}</span>
                  </button>
                </li>
              ) : (
                <li key={row.path}>
                  <button
                    aria-current={chosen === row.path ? 'true' : undefined}
                    aria-label={
                      mine.has(`${folder}/${spelled(row.path)}`) ? text.changedNow(visible(row.name)) : starred.has(row.path) ? text.isStarred(visible(row.name)) : visible(row.name)
                    }
                    className={cn(
                      'flex h-9 w-full items-center gap-2 rounded-row pr-2.5 text-left text-body',
                      chosen === row.path ? 'bg-ink/8 font-bold' : 'font-semibold hover:bg-ink/6'
                    )}
                    onClick={() => setChosen(row.path)}
                    style={{ paddingLeft: 28 + row.depth * 16 }}
                    type="button"
                  >
                    {/\.(png|jpe?g|gif|webp|svg|bmp|ico)$/i.test(row.name) ? <IconPicture className="shrink-0" size={15} /> : <IconFile className="shrink-0" size={15} />}
                    <span className="min-w-0 flex-1 truncate">{visible(row.name)}</span>
                    {starred.has(row.path) && <IconStar className="shrink-0" filled size={13} />}
                    {mine.has(`${folder}/${spelled(row.path)}`) && <span aria-hidden className="size-2 shrink-0 rounded-full bg-info" />}
                  </button>
                </li>
              )
            )}
          </ul>
          {listed.data?.more && <p className="px-2 py-2 text-caption text-ink-quiet">{text.more}</p>}
        </div>

        {chosen ? (
          <FileView key={chosen} onPage={onPage} onStar={on => star(chosen, on)} path={chosen} starred={starred.has(chosen)} workspace={workspace} />
        ) : (
          <p className="m-auto max-w-[260px] px-5 text-center text-body text-ink-soft">{text.pick}</p>
        )}
      </div>

      <div className="flex shrink-0 items-center justify-end gap-3 border-t border-ink/8 py-2 pr-2.5 pl-5">
        {changedCount > 0 && <span className="text-small text-ink-soft">{text.changedCount(changedCount)}</span>}
        <button className="h-8 shrink-0 rounded-field bg-ink/6 px-3 text-small font-bold hover:bg-ink/10" onClick={() => show(true)} type="button">
          {text.seeWhatChanged}
        </button>
      </div>
    </div>
  )
}

/** One file, to read, change, star, go back to an earlier version of, hand to the conversation, or open as a page. */
function FileView({
  onPage,
  onStar,
  path,
  starred,
  workspace
}: {
  onPage: () => void
  onStar: (starred: boolean) => void
  path: string
  starred: boolean
  workspace: Workspace
}) {
  const [file, setFile] = useState<FileRead | null>(null)
  // The earlier versions of this file, whether their list is open, and the one being read.
  const [versions, setVersions] = useState<FileVersion[]>([])
  const [listing, setListing] = useState(false)
  const [earlier, setEarlier] = useState<null | { at: string; id: string; text: string }>(null)
  const [note, setNote] = useState<null | string>(null)
  const changedAt = file?.changedAt

  // Read again whenever the file changes: each change may have left an earlier version behind.
  useEffect(() => {
    let current = true

    brainApi
      .fileVersions(workspace.id, path)
      .then(found => current && setVersions(found))
      .catch(() => {
        // Not known: no earlier versions are offered.
      })

    return () => {
      current = false
    }
  }, [workspace.id, path, changedAt])

  const look = (version: FileVersion) => {
    setListing(false)
    setNote(null)
    brainApi
      .fileVersion(workspace.id, path, version.id)
      .then(setEarlier)
      .catch(() => setFailed(text.readFailed))
  }

  const bringBack = () => {
    if (!earlier) {
      return
    }

    setSaving(true)
    setFailed(null)
    brainApi
      .writeFile(workspace.id, path, earlier.text)
      .then(written => {
        setFile(written)
        setEarlier(null)
        setNote(text.broughtBack)
      })
      .catch(() => setFailed(text.saveFailed))
      .finally(() => setSaving(false))
  }

  const [failed, setFailed] = useState<null | string>(null)
  const [draft, setDraft] = useState<null | string>(null)
  const [saving, setSaving] = useState(false)
  const now = new Date()

  useEffect(() => {
    let current = true

    brainApi
      .readFile(workspace.id, path)
      .then(read => {
        if (current) {
          setFile(read)

          // A file with nothing in it yet, such as one just made, opens ready to be typed in.
          if (read.kind === 'text' && read.text === '') {
            setDraft('')
          }
        }
      })
      .catch(() => current && setFailed(text.readFailed))

    return () => {
      current = false
    }
  }, [workspace.id, path])

  const save = () => {
    if (draft === null) {
      return
    }

    setSaving(true)
    setFailed(null)
    brainApi
      .writeFile(workspace.id, path, draft)
      .then(written => {
        setFile(written)
        setDraft(null)
      })
      .catch(() => setFailed(text.saveFailed))
      .finally(() => setSaving(false))
  }

  // As it is drawn: what is opened, saved and sent keeps `path`.
  const name = visible(fileName(path))
  const whole = `${(workspace.folder ?? '').replace(/[\\/]+$/, '')}/${path}`
  const page = /\.(html?|svg|png|jpe?g|gif|webp|pdf)$/i.test(path)

  return (
    <div className="flex min-w-0 flex-1 flex-col">
      <div className="flex shrink-0 flex-wrap items-center gap-2 border-b border-ink/8 py-2 pr-2.5 pl-4">
        <div className="flex min-w-[170px] flex-1 flex-col">
          <h3 className="truncate font-display text-title font-semibold tracking-title">{name}</h3>
          {file && (
            <p className="flex items-center gap-2 text-small text-ink-soft">
              <span className="min-w-0 truncate">{text.changedAt(whenLabel(file.changedAt, now), sizeLabel(file.size))}</span>
              {changedToday(file, now) && (
                <span className="shrink-0 rounded-tag bg-ok/16 px-1.5 text-caption font-bold text-ok-ink">{text.changedMark}</span>
              )}
            </p>
          )}
        </div>
        <button
          aria-label={starred ? text.unstar(name) : text.star(name)}
          aria-pressed={starred}
          className="flex size-8 shrink-0 items-center justify-center rounded-field bg-ink/6 hover:bg-ink/10"
          onClick={() => onStar(!starred)}
          type="button"
        >
          <IconStar filled={starred} size={15} />
        </button>
        {versions.length > 0 && draft === null && (
          <button
            aria-expanded={listing}
            className="h-8 shrink-0 rounded-field bg-ink/6 px-2.5 text-small font-bold hover:bg-ink/10"
            onClick={() => setListing(open => !open)}
            type="button"
          >
            {text.versions(versions.length)}
          </button>
        )}
        {file?.kind === 'text' &&
          !earlier &&
          (draft === null ? (
            <Button onClick={() => setDraft(file.text ?? '')} variant="outline">
              {text.edit}
            </Button>
          ) : (
            <>
              <Button disabled={saving} onClick={save}>
                {saving ? text.saving : text.save}
              </Button>
              <Button disabled={saving} onClick={() => setDraft(null)} variant="outline">
                {text.cancel}
              </Button>
            </>
          ))}
      </div>

      <div className="flex min-h-0 flex-1 flex-col overflow-y-auto">
        {failed && (
          <p className="px-4 pt-3 text-small font-semibold text-stop-ink" role="alert">
            {failed}
          </p>
        )}
        {note && (
          <p className="px-4 pt-3 text-small font-semibold text-ok-ink" role="status">
            {note}
          </p>
        )}
        {listing && (
          <ul aria-label={text.versionsOf(name)} className="mx-3 mt-2 flex shrink-0 flex-col gap-px rounded-row bg-ink/6 p-1">
            {versions.map(version => (
              <li key={version.id}>
                <button
                  className="flex h-8 w-full items-center gap-2 rounded-row px-2.5 text-left text-small font-semibold hover:bg-white/70"
                  onClick={() => look(version)}
                  type="button"
                >
                  <span className="min-w-0 flex-1 truncate">{text.asItWas(whenLabel(version.at, now))}</span>
                  <span className="shrink-0 text-ink-quiet">{sizeLabel(version.size)}</span>
                </button>
              </li>
            ))}
          </ul>
        )}
        {earlier && (
          <>
            <div className="mx-3 mt-2 flex shrink-0 flex-wrap items-center gap-2 rounded-row bg-ink/6 py-1.5 pr-1.5 pl-3">
              <p className="min-w-0 flex-1 truncate text-small font-bold">{text.asItWas(whenLabel(earlier.at, now))}</p>
              <Button disabled={saving} onClick={bringBack}>
                {text.bringBack}
              </Button>
              <Button disabled={saving} onClick={() => setEarlier(null)} variant="outline">
                {text.now}
              </Button>
            </div>
            <pre className="px-4 py-3 font-mono text-small leading-[20px] break-words whitespace-pre-wrap text-ink-soft">{earlier.text}</pre>
          </>
        )}
        {file?.kind === 'text' &&
          !earlier &&
          (draft === null ? (
            <pre className="px-4 py-3 font-mono text-small leading-[20px] break-words whitespace-pre-wrap text-ink">{file.text}</pre>
          ) : (
            <textarea
              aria-label={text.text(name)}
              autoFocus
              className="min-h-0 flex-1 resize-none bg-white px-4 py-3 font-mono text-small leading-[20px] text-ink outline-none"
              onChange={event => setDraft(event.target.value)}
              spellCheck={false}
              value={draft}
            />
          ))}
        {file && file.kind !== 'text' && <p className="px-4 py-4 text-body text-ink-soft">{text[file.kind]}</p>}
      </div>

      <div className="flex shrink-0 flex-wrap items-center gap-2 border-t border-ink/8 p-2.5">
        <Button onClick={() => void putInMessageBox(path)}>{text.add}</Button>
        <Button onClick={() => void putInMessageBox(text.suggestWords(path))} variant="outline">
          {text.suggest}
        </Button>
        {page && (
          <Button
            onClick={() =>
              void openAsPage(whole, workspace.folder ?? undefined).then(opened => {
                if (opened) {
                  onPage()
                } else {
                  setFailed(text.readFailed)
                }
              })
            }
            variant="outline"
          >
            {text.asPage}
          </Button>
        )}
      </div>
    </div>
  )
}
