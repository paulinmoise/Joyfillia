// Calls to the Brain's web API (joybot-engine/addon/joybot/dashboard/plugin_api.py),
// and the one place its snake_case shapes become the shapes the screens use.

export type Layer = 'company' | 'workspace'

/** Where a Memory came from. 'folder': a note changed outside Joyfillia, kept by the Owner (stage 4, phase 3). */
export const MEMORY_SOURCES = ['conversation', 'notes', 'owner', 'folder'] as const
export type MemorySource = (typeof MEMORY_SOURCES)[number]

export interface Memory {
  id: number
  text: string
  layer: Layer
  /** Set exactly when the layer is 'workspace'. */
  workspaceId: null | number
  /** 'owner', or the id of the Agent that recorded it. */
  recordedBy: string
  /** True only for what the Owner typed or corrected on the Brain screen. */
  statedByOwner: boolean
  /** The Agent that recorded it says the Owner said it. Its report, not the Owner's own hand. */
  ownerReported: boolean
  sourceKind: MemorySource
  /** UTC. */
  recordedAt: string
  editedAt: null | string
}

export interface Workspace {
  id: number
  name: string
  /** Agents that read and write this Workspace's memory. */
  memberIds: string[]
  /** Agents that only read it. */
  readerIds: string[]
  memoryCount: number
  /** The folder its Agents work in. Null for a Workspace made before it had one. */
  folder?: null | string
  /** The colour of its tile, as the name of one of the characters. Null: the screens choose. */
  tint?: null | string
  /** Its Sessions in the order the Owner gave them. Empty until he moves one. */
  sessionOrder?: string[]
}

/** A file in a Workspace's folder, by its path from the folder, with forward slashes. */
export interface WorkspaceFile {
  path: string
  size: number
  /** When it last changed, as a UTC time. */
  changedAt: string
}

/** One file to read. `text` is null for a picture, a file that is not text, and one too large to show. */
export interface FileRead extends WorkspaceFile {
  kind: 'large' | 'other' | 'picture' | 'text'
  text: null | string
  /** The version opened (a fingerprint of its words). Sent back with a save (stage 4, phase 3). */
  opened?: null | string
}

/** An earlier version of a file: when it was kept, as a UTC time, and its size. */
export interface FileVersion {
  id: string
  at: string
  size: number
}

interface WireFile {
  path: string
  size: number
  changed_at: string
}

const toFile = (wire: WireFile): WorkspaceFile => ({ path: wire.path, size: wire.size, changedAt: wire.changed_at })

const toFileRead = (wire: WireFile & Pick<FileRead, 'kind' | 'text'> & { opened?: null | string }): FileRead => ({
  ...toFile(wire),
  kind: wire.kind,
  text: wire.text,
  opened: wire.opened ?? null
})

/**
 * The version each file was last opened or saved at, by Workspace and path. A save sends it back, so a
 * note counts as the Owner's own hand only when what he opened is the note Joyfillia wrote (stage 4, phase 3).
 */
const openedAt = new Map<string, null | string>()
const openedKey = (workspaceId: number, path: string) => `${workspaceId}\n${path}`

const remembered = (workspaceId: number, path: string, read: FileRead): FileRead => {
  openedAt.set(openedKey(workspaceId, path), read.opened ?? null)

  return read
}

/** What the Owner should know about a folder before a Workspace is made of it. */
export interface FolderLook {
  path: string
  /** Files in it and below it, counted up to a thousand. */
  files: number
  /** True when there are more than were counted. */
  more: boolean
}

export interface BrainProblem {
  at: string
  agent: string
  operation: string
}

export type Summary =
  | {
      reachable: true
      /** The version of the Brain add-on the engine has installed. */
      version: number
      company: number
      workspace: number
      newToday: number
      workspaces: Workspace[]
      /** Agent id to the last time it loaded the Brain, for Agents running that version. */
      connected: Record<string, string>
      problem: BrainProblem | null
      /** The Owner's home folder, as the add-on knows it (brief 275, step 4, part B): a conversation started there can
       *  only be read (JF-32). Absent from an add-on older than version 161, or when it could not be told. */
      home?: string
    }
  | { reachable: false }

export interface AttachReport {
  attached: string[]
  unchanged: string[]
  failed: { agent: string; reason: string }[]
}

/** The plugin SDK's `ctx.rest`: paths are relative to `/api/plugins/joybot`. */
/** How a call is sent. `timeoutMs` replaces the bridge's own limit, for a door that may take longer. */
export interface CallOptions {
  method?: string
  body?: unknown
  timeoutMs?: number
}

/**
 * How long a press is waited for when the add-on works on the folder's history before it answers (a first save, an
 * online copy, unpacking a copy): the one place this is said. The add-on gives git 120 s, then up to 20 s to end it, so
 * its own sentence comes first; the bridge's own 30 s would give up while the work goes on. Work that may take longer
 * still is not waited for: it is started, and its end asked for (`long_acts.py`).
 */
export const LONG_WAIT_MS = 180_000

export type Rest = <T>(path: string, opts?: CallOptions) => Promise<T>

interface WireMemory {
  id: number
  text: string
  layer: Layer
  workspace_id: null | number
  recorded_by: string
  stated_by_owner: boolean
  source_kind: Memory['sourceKind']
  recorded_at: string
  edited_at: null | string
  owner_reported?: boolean
}

interface WireWorkspace {
  id: number
  name: string
  member_ids: string[]
  reader_ids: string[]
  memory_count: number
  folder?: null | string
  tint?: null | string
  session_order?: string[]
}

type WireSummary =
  | {
      reachable: true
      version: number
      company: number
      workspace: number
      new_today: number
      workspaces: WireWorkspace[]
      connected: Record<string, string>
      problem: BrainProblem | null
      home?: unknown
    }
  | { reachable: false }

let rest: null | Rest = null

/** Called once, from the plugin's `register`, with `ctx.rest`. */
export function bindBrainApi(next: null | Rest): void {
  rest = next
}

/** The engine's first profile. Its data folder holds the one Brain and the add-on's web API. */
const BRAIN_KEEPER = 'default'

/** One call to JoyBot's web API in the engine. The books use it too. */
export async function call<T>(path: string, opts?: CallOptions): Promise<T> {
  if (!rest) {
    throw new Error("the Brain's web API was used before the plugin had started")
  }

  // Hermes sends a plugin call to whichever Agent's conversation is open, and only the
  // first Agent's settings carry this web API. A `profile` written in the path wins.
  return rest<T>(`${path}${path.includes('?') ? '&' : '?'}profile=${BRAIN_KEEPER}`, opts)
}

function toMemory(wire: WireMemory): Memory {
  return {
    id: wire.id,
    text: wire.text,
    layer: wire.layer,
    workspaceId: wire.workspace_id,
    recordedBy: wire.recorded_by,
    statedByOwner: wire.stated_by_owner,
    sourceKind: wire.source_kind,
    recordedAt: wire.recorded_at,
    editedAt: wire.edited_at,
    ownerReported: wire.owner_reported === true
  }
}

function toWorkspace(wire: WireWorkspace): Workspace {
  return {
    id: wire.id,
    name: wire.name,
    memberIds: wire.member_ids,
    readerIds: wire.reader_ids,
    memoryCount: wire.memory_count,
    folder: wire.folder ?? null,
    tint: wire.tint ?? null,
    sessionOrder: wire.session_order ?? []
  }
}

export function withQuery(path: string, params: Record<string, number | string | undefined>): string {
  const query = new URLSearchParams()

  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== '') {
      query.set(key, String(value))
    }
  }

  const text = query.toString()

  return text ? `${path}?${text}` : path
}

// ── Stage 4, phase 4: the notes, the changes waiting and the tidy-up ──

/** A page of a Workspace's notes: its name, its file in the notes folder, its count and its first line. */
export interface NotePage {
  name: string
  file: string
  count: number
  first: string
}

/** The pages of a Workspace. `folder`: the notes folder's name in its folder; null when there is none. */
export interface Notes {
  folder: null | string
  pages: NotePage[]
}

/** One page: its words as written, and its Memories in order (the Front page: the newest). */
export interface NotePageRead extends NotePage {
  text: string
  memories: Memory[]
}

/** A note changed outside Joyfillia, waiting for "Keep the change" or "Put it back". */
export interface NoteChange {
  file: string
  /** The page ('' for Notes); null for the Front page or a file that is no page. */
  page: null | string
  /** The whole change as shown: "Keep the change" sends it, with how many lines were drawn, so only
   *  what was on the screen, all of it, is kept. */
  digest: string
  changedAt: string
  /** False when any part cannot be read whole: then it can only be put back. */
  readable: boolean
  lines: { before: string; after: string; note: string }[]
}

export interface TidyNight {
  night: string
  ranAt: string
  merged: number
  proposed: number
  line: string
}

/** 'same' (Maybe the same) or 'company' (Seen in 2 Workspaces). Any other kind is shown with no answer. */
export interface TidyProposal {
  id: number
  kind: string
  memories: Memory[]
  madeAt: string
  /** What the card shows, as the add-on fingerprints it: an answer sends it, and acts only while it holds. */
  shown: string
}

export interface Tidy {
  night: null | TidyNight
  proposals: TidyProposal[]
}

interface WireNoteChange {
  file: string
  page: null | string
  digest: string
  changed_at: string
  readable: unknown
  lines?: unknown
}

interface WireTidy {
  night: null | { night: string; ran_at: string; merged: number; proposed: number; line: string }
  proposals: { id: number; kind: string; memories: WireMemory[]; made_at: string; shown: string }[]
}

const isLine = (line: unknown): line is NoteChange['lines'][number] => {
  const { before, after, note } = (line ?? {}) as Record<string, unknown>

  return typeof before === 'string' && typeof after === 'string' && typeof note === 'string'
}

/** A change whose lines are not all whole reads as one that cannot be kept, never as one that can. */
function toChange(wire: WireNoteChange): NoteChange {
  const lines = Array.isArray(wire.lines) ? wire.lines : []
  const whole = Array.isArray(wire.lines) && lines.every(isLine)

  return {
    file: wire.file,
    page: wire.page,
    digest: wire.digest,
    changedAt: wire.changed_at,
    readable: wire.readable === true && whole,
    lines: lines.filter(isLine).map(line => ({ before: line.before, after: line.after, note: line.note }))
  }
}

function toTidy(wire: WireTidy): Tidy {
  return {
    night: wire.night && {
      night: wire.night.night,
      ranAt: wire.night.ran_at,
      merged: wire.night.merged,
      proposed: wire.night.proposed,
      line: wire.night.line
    },
    proposals: wire.proposals.map(p => ({ id: p.id, kind: p.kind, memories: p.memories.map(toMemory), madeAt: p.made_at, shown: p.shown }))
  }
}

export const brainApi = {
  /** `todayFrom` is local midnight as a UTC time, so "new today" follows the Owner's own day. */
  async summary(todayFrom: string): Promise<Summary> {
    const wire = await call<WireSummary>(withQuery('/summary', { today_from: todayFrom }))

    if (!wire.reachable) {
      return { reachable: false }
    }

    return {
      reachable: true,
      version: wire.version,
      company: wire.company,
      workspace: wire.workspace,
      newToday: wire.new_today,
      workspaces: wire.workspaces.map(toWorkspace),
      connected: wire.connected,
      problem: wire.problem,
      ...(typeof wire.home === 'string' && wire.home.length > 0 ? { home: wire.home } : {})
    }
  },

  /** An Agent's own folder, where its own chat works (brief 275, slice 3, step 3): the add-on makes it when it lists
   *  the Agent (agent_folders.py). Null when the Agent is listed without one, is not listed, or the add-on is older than
   *  version 158. Throws when the add-on cannot be read: that is never read as "no folder". `make_folder` names the
   *  Agent: this read is a person's click, so a folder that could not be made is tried again for it; the poll
   *  (`summary`) never does. */
  async agentFolder(agentId: string): Promise<null | string> {
    const wire = await call<{ reachable?: boolean; agents?: unknown }>(
      withQuery('/summary', { today_from: new Date().toISOString(), make_folder: agentId })
    )

    if (wire.reachable !== true) {
      throw new Error("the Brain's web API could not be read")
    }

    const row = Array.isArray(wire.agents)
      ? (wire.agents as { id?: unknown; folder?: unknown }[]).find(agent => agent?.id === agentId)
      : undefined

    return typeof row?.folder === 'string' && row.folder.length > 0 ? row.folder : null
  },

  /** With `query`, a search as the Owner types; without, the newest first. */
  async memories(filter: { query?: string; layer?: Layer; workspaceId?: number }): Promise<Memory[]> {
    const path = withQuery('/memories', {
      query: filter.query?.trim(),
      layer: filter.layer,
      workspace_id: filter.workspaceId
    })

    return (await call<{ memories: WireMemory[] }>(path)).memories.map(toMemory)
  },

  async add(input: { text: string; layer: Layer; workspaceId: null | number }): Promise<Memory> {
    const body = { text: input.text, layer: input.layer, workspace_id: input.workspaceId }

    return toMemory((await call<{ memory: WireMemory }>('/memories', { method: 'POST', body })).memory)
  },

  /** The Owner's correction: the new words replace the old and count as stated by the Owner. */
  async correct(id: number, text: string): Promise<Memory> {
    return toMemory((await call<{ memory: WireMemory }>(`/memories/${id}`, { method: 'PATCH', body: { text } })).memory)
  },

  async move(id: number, to: { layer: Layer; workspaceId: null | number }): Promise<Memory> {
    const body = { layer: to.layer, workspace_id: to.workspaceId }

    return toMemory((await call<{ memory: WireMemory }>(`/memories/${id}`, { method: 'PATCH', body })).memory)
  },

  /** Put a Memory on a page of its Workspace's notes. The add-on alone checks the name and may make it safe or
   *  choose Notes: `page` is the page it answered with ('' is Notes), never the name that was sent. */
  async movePage(id: number, page: string): Promise<{ memory: Memory; page: string }> {
    const { memory } = await call<{ memory: WireMemory & { page?: string } }>(`/memories/${id}`, { method: 'PATCH', body: { page } })

    return { memory: toMemory(memory), page: memory.page ?? '' }
  },

  /** For good: the engine wipes it from the store. */
  async remove(id: number): Promise<void> {
    await call(`/memories/${id}`, { method: 'DELETE' })
  },

  /** With a folder, the engine checks it first and refuses in words. */
  async createWorkspace(name: string, place?: { folder: string; tint?: string }): Promise<Workspace> {
    const body = place ? { name, folder: place.folder, ...(place.tint ? { tint: place.tint } : {}) } : { name }

    return toWorkspace((await call<{ workspace: WireWorkspace }>('/workspaces', { method: 'POST', body })).workspace)
  },

  /** Give a Workspace its folder, or move it to another. */
  async setWorkspaceFolder(id: number, folder: string): Promise<Workspace> {
    return toWorkspace((await call<{ workspace: WireWorkspace }>(`/workspaces/${id}`, { method: 'PATCH', body: { folder } })).workspace)
  },

  /** Keep the order the Owner gave a Workspace's Sessions. */
  async saveSessionOrder(id: number, order: string[]): Promise<Workspace> {
    return toWorkspace((await call<{ workspace: WireWorkspace }>(`/workspaces/${id}`, { method: 'PATCH', body: { session_order: order } })).workspace)
  },

  /** Every file in a Workspace's folder, and which the Owner starred. `more` when the list was cut. */
  async files(workspaceId: number): Promise<{ files: WorkspaceFile[]; folder: string; more: boolean; starred: string[] }> {
    const answer = await call<{ files: WireFile[]; folder: string; more: boolean; starred?: string[] }>('/folders/files', {
      method: 'POST',
      body: { workspace_id: workspaceId }
    })

    return { files: answer.files.map(toFile), folder: answer.folder, more: answer.more, starred: answer.starred ?? [] }
  },

  /** Star a file, or take its star away. Resolves with every starred file of the Workspace. */
  async starFile(workspaceId: number, path: string, starred: boolean): Promise<string[]> {
    return (await call<{ starred: string[] }>('/folders/file/star', { method: 'POST', body: { workspace_id: workspaceId, path, starred } })).starred
  },

  /** The earlier versions of a file, newest first: each is the file as it was at that moment. */
  async fileVersions(workspaceId: number, path: string): Promise<FileVersion[]> {
    const answer = await call<{ versions: FileVersion[] }>('/folders/file/versions', { method: 'POST', body: { workspace_id: workspaceId, path } })

    return answer.versions
  },

  async fileVersion(workspaceId: number, path: string, version: string): Promise<{ at: string; id: string; text: string }> {
    return call('/folders/file/version', { method: 'POST', body: { workspace_id: workspaceId, path, version } })
  },

  async readFile(workspaceId: number, path: string): Promise<FileRead> {
    return remembered(workspaceId, path, toFileRead(await call('/folders/file/read', { method: 'POST', body: { workspace_id: workspaceId, path } })))
  },

  /** Write a file the Owner typed. With `fresh`, a file that is already there is not replaced. */
  async writeFile(workspaceId: number, path: string, text: string, fresh = false): Promise<FileRead> {
    const opened = openedAt.get(openedKey(workspaceId, path)) ?? null

    return remembered(
      workspaceId,
      path,
      toFileRead(await call('/folders/file/write', { method: 'POST', body: { workspace_id: workspaceId, path, text, new: fresh, opened } }))
    )
  },

  /** Counts what is in a folder. Nothing is changed. Refused in words when no Workspace may live there. */
  async lookAtFolder(path: string): Promise<FolderLook> {
    return call<FolderLook>('/folders/look', { method: 'POST', body: { path } })
  },

  /** Makes an empty folder named after the Workspace, in the Owner's own folder. */
  async newFolder(name: string): Promise<FolderLook> {
    return call<FolderLook>('/folders/new', { method: 'POST', body: { name } })
  },

  async saveWorkspace(id: number, change: { name?: string; memberIds?: string[]; readerIds?: string[] }): Promise<Workspace> {
    const body: Record<string, unknown> = {}

    if (change.name !== undefined) {
      body.name = change.name
    }

    if (change.memberIds !== undefined) {
      body.member_ids = change.memberIds
    }

    if (change.readerIds !== undefined) {
      body.reader_ids = change.readerIds
    }

    return toWorkspace((await call<{ workspace: WireWorkspace }>(`/workspaces/${id}`, { method: 'PATCH', body })).workspace)
  },

  /** Gives every Agent the Brain add-on and the setting that selects it. Safe at any time. */
  attachAgents(): Promise<AttachReport> {
    return call<AttachReport>('/agents/attach', { method: 'POST' })
  },

  // ── Stage 4, phase 4: the notes, the changes waiting and the tidy-up ──

  async notes(workspaceId: number): Promise<Notes> {
    return call<Notes>(withQuery('/notes', { workspace_id: workspaceId }))
  },

  async notePage(workspaceId: number, page: string): Promise<NotePageRead> {
    const wire = await call<NotePage & { text: string; memories: WireMemory[] }>(withQuery('/notes/page', { workspace_id: workspaceId, page }))

    return { ...wire, memories: wire.memories.map(toMemory) }
  },

  async noteChanges(workspaceId: number): Promise<NoteChange[]> {
    return (await call<{ changes: WireNoteChange[] }>(withQuery('/notes/changes', { workspace_id: workspaceId }))).changes.map(toChange)
  },

  /** "Keep the change", of the change shown, `seen` being how many of its lines were drawn. Refused (409)
   *  when the note changed again since, or when not every line was on the screen. */
  async keepNoteChange(workspaceId: number, file: string, digest: string, seen: number): Promise<NoteChange[]> {
    const body = { workspace_id: workspaceId, file, digest, seen }

    return (await call<{ changes: WireNoteChange[] }>('/notes/changes/keep', { method: 'POST', body })).changes.map(toChange)
  },

  /** "Put it back": the note is written again from the Brain. */
  async putNoteBack(workspaceId: number, file: string): Promise<NoteChange[]> {
    const body = { workspace_id: workspaceId, file }

    return (await call<{ changes: WireNoteChange[] }>('/notes/changes/put-back', { method: 'POST', body })).changes.map(toChange)
  },

  async tidy(): Promise<Tidy> {
    return toTidy(await call<WireTidy>('/tidy'))
  },

  /** The Owner's answer to a proposal: 'merge' or 'keep-both'; 'move' or 'leave'. `shown` is the proposal's
   *  as the card got it: refused (409) when one of its Memories changed since. */
  async answerTidy(id: number, answer: 'keep-both' | 'leave' | 'merge' | 'move', shown: string): Promise<Tidy> {
    return toTidy(await call<WireTidy>(`/tidy/proposals/${id}`, { method: 'POST', body: { answer, shown } }))
  }
}

/** Whether no answer came in the time the call was given: what it asked for may still be going on. */
export const timedOut = (error: unknown): boolean => error instanceof Error && /\btimed out\b/i.test(error.message)

/** The engine's own sentence for a refused value (an empty Memory, a name already used), else null.
 *  The desktop bridge reports a failed call as an Error whose message ends `422: {"detail":"…"}`. */
export function refusal(error: unknown): null | string {
  const message = error instanceof Error ? error.message : ''
  const body = /(?:^|\s)422: (\{.*\})\s*$/s.exec(message)?.[1]

  if (!body) {
    return null
  }

  try {
    const detail: unknown = (JSON.parse(body) as { detail?: unknown }).detail

    return typeof detail === 'string' && detail ? detail : null
  } catch {
    return null
  }
}
