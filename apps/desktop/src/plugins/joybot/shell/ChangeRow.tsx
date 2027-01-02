import { visible } from '../brain/notes'
import { type ChangeKind, type FolderChange, plainPath } from '../history'
import { t } from '../i18n'
import { cn } from '../ui/cn'
import { Tag, type TagTone } from '../ui/components/Badge'
import { IconFile } from '../ui/components/icons'

const text = t.shell.panel.files.saves

const KIND_TONE: Record<ChangeKind, TagTone> = { changed: 'info', new: 'ok', removed: 'quiet', renamed: 'quiet' }

/**
 * One change since the last save, in Save and share (JF-11). The file and the kind are git's and always shown. An
 * Agent's sentence and its name stand beside them only when the add-on gave them; without, the file's name is shown and
 * nobody's. The sentence is never cut: what an Agent says is read whole or not at all.
 */
export function ChangeRow({ change }: { change: FolderChange }) {
  return (
    <li className="flex items-center gap-3 border-b border-ink/8 py-2.5 pr-5 pl-5">
      <span className="flex size-9 shrink-0 items-center justify-center rounded-tile bg-ink/6">
        <IconFile size={15} />
      </span>
      <div className="flex min-w-0 flex-1 flex-col">
        {change.said ? (
          <span className="text-body font-bold wrap-anywhere" dir="auto">
            {change.said.sentence}
          </span>
        ) : (
          <span className="truncate text-body font-bold">{visible(plainPath(change.path).name)}</span>
        )}
        {/* Whole when a sentence stands where the file's name was: the path is then all that says which file. */}
        <span className={cn('font-mono text-small text-ink-soft', change.said ? 'wrap-anywhere' : 'truncate')}>{visible(change.path)}</span>
        {change.kind === 'renamed' && change.was && <span className="truncate text-caption text-ink-quiet">{text.was(visible(change.was))}</span>}
      </div>
      {change.said && <span className="w-24 shrink-0 truncate text-small text-ink-soft">{change.said.by}</span>}
      {/* As wide as the longest kind, so the names stand under one another. */}
      <div className="flex w-20 shrink-0 justify-end">
        <Tag tone={KIND_TONE[change.kind]}>{text.kind[change.kind]}</Tag>
      </div>
    </li>
  )
}
