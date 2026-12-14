// The one door to the Files tool from a screen that has no tool panel (the Brain). The sidebar owns the panel and
// answers: true when it is showing the file, false when it cannot (the Workspace has no Session to show it beside),
// and the caller then does what it did before. Never a Session started for it.
type Listener = (workspaceId: number, path: string) => boolean

const listeners = new Set<Listener>()

/** Show `path` (from the Workspace's folder, with `/`) in the Files tool of that Workspace. */
export function askForFile(workspaceId: number, path: string): boolean {
  return [...listeners].some(listener => listener(workspaceId, path))
}

export function onFileAsked(listener: Listener): () => void {
  listeners.add(listener)

  return () => listeners.delete(listener)
}
