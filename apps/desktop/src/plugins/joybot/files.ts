// A Workspace's files as the Files panel and quick actions show them. Pure functions only.
import type { WorkspaceFile } from './brain/api'

/** A row of the list: a folder with what is in it, or a file. */
export type FileRow =
  | { kind: 'folder'; path: string; name: string; depth: number; count: number }
  | { kind: 'file'; path: string; name: string; depth: number; file: WorkspaceFile }

/** Whether a file changed on the day that `now` is in, by the computer's own clock. */
export function changedToday(file: WorkspaceFile, now: Date): boolean {
  const changed = new Date(file.changedAt)

  return changed.getFullYear() === now.getFullYear() && changed.getMonth() === now.getMonth() && changed.getDate() === now.getDate()
}

/** The files whose path holds every word typed, whatever the capitals. */
export function matchingFiles(files: readonly WorkspaceFile[], typed: string): WorkspaceFile[] {
  const words = typed.toLowerCase().split(/\s+/).filter(Boolean)

  return words.length === 0 ? [...files] : files.filter(file => words.every(word => file.path.toLowerCase().includes(word)))
}

/**
 * The files as rows to draw: folders first, then files, by name, each folder followed by what is
 * in it unless it is in `folded`. A folder's count is every file below it.
 */
export function fileRows(files: readonly WorkspaceFile[], folded: ReadonlySet<string> = new Set()): FileRow[] {
  const rows: FileRow[] = []

  const walk = (prefix: string, depth: number) => {
    const here = files.filter(file => file.path.startsWith(prefix))
    const folders = new Map<string, number>()
    const own: WorkspaceFile[] = []

    for (const file of here) {
      const rest = file.path.slice(prefix.length)
      const cut = rest.indexOf('/')

      if (cut < 0) {
        own.push(file)
      } else {
        const name = rest.slice(0, cut)

        folders.set(name, (folders.get(name) ?? 0) + 1)
      }
    }

    for (const [name, count] of [...folders].sort(([a], [b]) => a.localeCompare(b))) {
      const path = `${prefix}${name}/`

      rows.push({ kind: 'folder', path, name, depth, count })

      if (!folded.has(path)) {
        walk(path, depth + 1)
      }
    }

    for (const file of own.sort((a, b) => a.path.localeCompare(b.path))) {
      rows.push({ kind: 'file', path: file.path, name: file.path.slice(prefix.length), depth, file })
    }
  }

  walk('', 0)

  return rows
}

/** A size a person can read: "812 B", "14 KB", "2.3 MB". */
export function sizeLabel(bytes: number): string {
  if (bytes < 1024) {
    return `${bytes} B`
  }

  return bytes < 1024 * 1024 ? `${Math.round(bytes / 1024)} KB` : `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

/** A file's name as the Owner may type it for a new file: no way out of the folder, no empty parts. Null when it is not one. */
export function newFilePath(typed: string): null | string {
  const parts = typed
    .trim()
    .replace(/\\/g, '/')
    .split('/')
    .map(part => part.trim())
    .filter(Boolean)

  if (parts.length === 0 || parts.some(part => part === '.' || part === '..' || /[<>:"|?*]/.test(part))) {
    return null
  }

  return parts.join('/')
}
