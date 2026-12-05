// JOYBOT: brief 275. The one place that says which methods the app's window may send on the engine's main socket
// (`/api/ws`). That socket starts a shell command for any folder (`shell.exec`), runs the engine's own command line
// (`cli.exec`), switches Approval cards off and answers them (docs/engineering/the-main-socket-methods.md, "What was
// run"), and a command at Low can drive the window. So the window may send only what the beta's screens send: one line
// per method, with its caller in the beta's code (`src/`) and its kind, and for some lines the arguments their caller
// sends (`SOCKET_DOOR_PARAMS`), and the answers its cards give the engine's requests (`ANSWERS_BY_KIND`). Slice 0 writes
// down what is not on the list (`recordSocketDoor`, called by the window's `openGatewaySocket`). Since slice 2 main's
// relay (socket-relay.ts) asks `socketDoorPass` of every frame and refuses what is not on the list; it forwards the frame
// as this module read it, written again, never the text it was given. Nothing here may import Node: the window imports
// it too.

/** What a method does, for the Owner: P starts a program or an Agent, W writes a file or a setting, A answers a card or
 *  a question, K reads or hands over a key or private data, O sends something out or spends money; '' none of these. */
export type SocketDoorKind = '' | 'A' | 'K' | 'O' | 'P' | 'W' | 'WK'

/** Method as the engine names it, the beta's caller (a file under `src/` › the function that sends it, then what it is),
 *  and its kind. By function, not line: a line moves with every edit of the file (brief 275, slice 2, point 5). */
export type SocketDoorLine = readonly [method: string, caller: string, kind: SocketDoorKind]

export const SOCKET_DOOR: readonly SocketDoorLine[] = [
  // Joyfillia's own screens (brief 275, Approach, answer 5).
  ['cli.exec', 'plugins/joybot/hermes.tsx › refresh an Agent\'s first instructions refreshed: only that command (SOCKET_DOOR_PARAMS)', 'P'],
  ['config.get', 'plugins/joybot/chat/AsksFirst.tsx › readAsks how an Agent asks first', ''],
  ['config.set', 'plugins/joybot/chat/AsksFirst.tsx › writeAsks Asks first, and hermes.tsx a running conversation queues: only those keys (SOCKET_DOOR_PARAMS)', 'W'],
  ['approval.pending', 'plugins/joybot/hermes.tsx › answerApproval the cards waiting', ''],
  ['approval.respond', 'plugins/joybot/hermes.tsx › answerApproval the Owner\'s answer to a card: once or deny only (SOCKET_DOOR_PARAMS)', 'A'],
  ['profiles.configure', 'plugins/joybot/hermes.tsx › write an Agent\'s instructions or its look: only those (SOCKET_DOOR_PARAMS)', 'W'],
  ['profiles.create', 'plugins/joybot/hermes.tsx › create an Agent hired', 'W'],
  ['profiles.list', 'plugins/hermes-bots/canonical-chat.ts › readServerProfileRow the Agents', ''],
  // `reload.env` is not on the list (the Owner's ruling of 30 November 2026): a saved key reaches the first Agent's
  // next turn without it, and Joyfillia's screens no longer send it.
  ['setup.runtime_check', 'plugins/joybot/hermes.tsx › agentCanAnswer whether an Agent can start', ''],
  ['session.active_list', 'plugins/joybot/hermes.tsx › queryFn the conversations that are running', ''],
  // The engine's conversation screen, which the beta shows (plugins/joybot/hermes.tsx): what its client sends. No screen
  // sends the plain `ping` (only `gateway.ping`): it is not on the list.
  ['gateway.ping', '../../shared/src/json-rpc-channel.ts › startHeartbeat the socket is alive (answered by the engine\'s reader itself)', ''],
  ['session.create', 'plugins/hermes-bots/canonical-chat.ts › createCanonicalChat a new conversation (its folder is judged by main: WORK_FOLDER_PARAMS)', 'P'],
  ['session.resume', 'api/canonical-protocol.ts › wire a conversation opened again', ''],
  ['session.events.since', 'components/assistant-ui/clarify/use-undelivered.ts › useUndeliveredClarify what happened while away', ''],
  ['session.interrupt', 'plugins/hermes-bots/group-rounds.ts › stopGroupThread a turn stopped', ''],
  ['session.list', 'plugins/hermes-bots/canonical-chat.ts › findExistingCanonicalChat the conversations', ''],
  ['session.mutate', 'api/canonical-protocol.ts › wire a conversation renamed, archived, branched or moved', 'W'],
  ['session.steer', 'app/chat/session-tile-actions.ts › useSessionTileActions a correction to a running turn', 'P'],
  ['prompt.submit', 'api/client.ts › canonicalRedirect a message to an Agent', 'P'],
  ['prompt.cancel', 'app/chat/composer/discard-lost-prompt.ts › cancelQueuedPrompt a queued message taken back', ''],
  // Back after re-review 291 (the orchestrator met "Turn lost during restart" on the real app; Discard was the way out):
  // the lost admission's id and its generation, nothing else (SOCKET_DOOR_PARAMS).
  ['prompt.resolve_unknown', 'app/chat/composer/discard-lost-prompt.ts › discardLostPrompt a message whose fate was unknown, discarded', 'A'],
  // The run of 30 November 2026: the conversation's own question card answers by this (not the bots pane only, as the
  // cut first grouped it), one question at a time, for a question the engine asked on this relay (QUESTIONS_ANSWERED).
  ['clarify.lock', 'store/clarify.ts › lockTypedAnswer the Owner\'s answer to one of an Agent\'s questions', 'A'],
  // Not the eight the run never saw (the Owner's ruling of 30 November 2026, "each stays only if seen"): a conversation's
  // state and messages read by id (`session.info`, `session.history`), a running turn redirected (`session.redirect`;
  // Joyfillia makes it queue), a queued message changed or sent as a correction (`prompt.replace_queued`,
  // `prompt.steer_queued`; the engine's queue rows offer only Delete), `clarify.respond` (the card answers by `clarify.lock`), a connection request answered
  // (`connection.respond`), and slash.exec's fallback (`command.dispatch`).
  ['slash.exec', 'app/session/hooks/use-prompt-actions/slash.ts › requestConfirmed a slash command typed in the composer', 'P'],
  ['commands.catalog', 'app/chat/composer/hooks/use-slash-completions.ts › useSlashCompletions the slash commands offered', ''],
  ['complete.slash', 'app/chat/composer/hooks/use-slash-completions.ts › useSlashCompletions a slash command completed', ''],
  ['complete.path', 'app/chat/composer/hooks/use-at-completions.ts › useAtCompletions a file name completed', ''],
  ['model.options', 'plugins/hermes-bots/model-picker.tsx › queryFn the models to choose from', ''],
  ['i18n.languages', 'i18n/backend-packs.ts › syncBackendLocalePacks the languages', ''],
  ['file.attach', 'app/session/hooks/use-prompt-actions/index.ts › stageForSession a file put in a message, by its path: main checks the path (ENGINE_READ_PATHS)', ''],
  // Found by the record on the second app (brief 275, slice 1; the orchestrator's walk, 30 November 2026): start-up and
  // the screens, sent by the app by itself.
  ['client.capabilities', '../../shared/src/json-rpc-channel.ts › attach the client says what it is: only those two shapes (SOCKET_DOOR_PARAMS)', ''],
  ['pet.info', 'components/pet/floating-pet.tsx › pull the floating pet', ''],
  ['onboarding.state', 'store/onboarding-run.ts › readAndStart whether the first-run chat ran', ''],
  ['wake.status', 'store/wake-word.ts › armWakeWord whether the wake word is on', ''],
  ['mcp.servers.status', 'store/mcp-health.ts › sweep the app servers\' health, read without connecting', ''],
  // Not `shared_metrics.status` or `shared_metrics.startup_latency` (the Owner's yes, 30 November 2026): the engine
  // maker's measurements, not the person's; the window no longer sends them.
  ['setup.status', 'lib/runtime-readiness.ts › fetchRuntimeReadinessSignals whether the engine is set up', ''],
  ['free_tier.status', 'store/free-tier.ts › refreshFreeTierStatus the free plan\'s state', ''],
  ['billing.state', 'app/settings/billing/api.ts › fetchBillingState the account\'s credits', ''],
  ['subscription.state', 'app/settings/billing/api.ts › fetchSubscriptionState the account\'s plan', ''],
  ['plugins.manage', 'store/agent-plugins.ts › loadAgentPlugins the engine\'s plugins listed by Settings (app/settings/plugin-settings.tsx): the list only (SOCKET_DOOR_PARAMS)', 'P'],
  // Found by running every path (brief 275, slice 2, sent back (1); the record is socket-door.window-sends.json): a
  // Session's own panels, and the sidebar's records the conversation screen keeps. Each takes only what its caller sends.
  ['session.control.read', 'store/session-control.ts › refreshSessionControl the Session\'s controls under the conversation', ''],
  ['subagent.list', 'app/chat/composer/status-stack/use-subagent-snapshot.ts › refresh the Session\'s sub-agents, in the status stack', ''],
  ['process.list', 'store/composer-status.ts › refreshBackgroundProcesses the Session\'s background programs, in the status stack', ''],
  ['process.kill', 'store/composer-status.ts › stopBackgroundProcess one of the Session\'s own background programs stopped', 'P'],
  ['subagent.roster', 'app/contrib/hooks/use-live-work-roster.ts › readSource which conversations still have work running', ''],
  ['projects.list', 'store/projects.ts › refreshProjects the conversations\' folders and their looks', ''],
  ['projects.tree', 'store/projects.ts › refreshProjectTreeOn the folders with a few conversations each', ''],
  ['rollback.list', 'app/session/hooks/use-prompt-actions/slash-session-commands.ts › undoRollbackHint /undo\'s note on the files the undone turns changed', '']
  // Not the panes Joyfillia keeps out of sight (the Owner's ruling of 30 November 2026, after review 289): the bots
  // pane's group chats, relay, routines, pictures, app servers, pets, records and skills, and its screen pane. Their
  // code sent nothing Joyfillia needs; what they sent by themselves is stopped where sent (plugins/hermes-bots).
]

const isRecord = (value: unknown): value is Record<string, unknown> => !!value && typeof value === 'object' && !Array.isArray(value)
const isText = (value: unknown) => typeof value === 'string'

/** An Agent's id as the engine names a profile: what Joyfillia gives an Agent it hires. */
const AGENT_ID = /^[a-z0-9][a-z0-9_-]{0,63}$/

/** Params that hold only these fields, each of its kind, and the ones named required. */
function fields(kinds: Record<string, (value: unknown) => boolean>, required: readonly string[] = []) {
  return (params: unknown) =>
    isRecord(params) &&
    required.every(name => Object.hasOwn(params, name)) &&
    Object.entries(params).every(([name, value]) => Object.hasOwn(kinds, name) && kinds[name](value))
}

const oneOf = (...values: readonly string[]) => (value: unknown) => typeof value === 'string' && values.includes(value)

const isTrue = (value: unknown) => value === true
const isBool = (value: unknown) => typeof value === 'boolean'
const isTextList = (value: unknown) => Array.isArray(value) && value.every(isText)
const isCount = (value: unknown) => Number.isSafeInteger(value) && (value as number) >= 0

const isAgentId = (value: unknown) => typeof value === 'string' && AGENT_ID.test(value)

/** Text on one line: no control sign, no line break of any alphabet. */
// eslint-disable-next-line no-control-regex
const ONE_LINE = /^[^\u0000-\u001f\u007f\u0085\u2028\u2029]*$/
const isOneLine = (value: unknown) => typeof value === 'string' && ONE_LINE.test(value)

/** The slash commands the composer may send, each with the arguments it may carry (store/goals.ts sends `goal status`
 *  by itself; the composer, app/session/hooks/use-prompt-actions/slash.ts, sends what the person types; a typed
 *  `/model` or `/compress <focus>` already travels as `session.mutate`, api/canonical-protocol.ts prepareMutation). An
 *  allow list: the engine's commands that answer a card, switch asking off or change who may answer (approve, deny,
 *  yolo, approvals, memory's gate, config, sethome, tools, plugins…, hermes_cli/commands.py) are not on it, and `goal`
 *  takes only what the goal chip sends, never `gate add <cmd>` (a command the engine runs), `wait`, `draft` or a new goal.
 *  Read as the engine reads it (tui_gateway/methods_tools.py, slash.exec: strip, drop one `/`, the first word, the rest
 *  as one argument): plain lower-case letters, then spaces, so the first word the engine sees is the one judged here. */
const SLASH_COMMANDS: Readonly<Record<string, (arg: string) => boolean>> = {
  goal: arg => ['', 'status', 'pause', 'resume', 'clear', 'show'].includes(arg),
  retry: arg => arg === '',
  undo: arg => /^(?:[1-9][0-9]?)?$/.test(arg),
  compress: arg => /^(?:here(?: [1-9][0-9]?)?|--preview|--dry-run)?$/.test(arg),
  compact: arg => /^(?:here(?: [1-9][0-9]?)?|--preview|--dry-run)?$/.test(arg)
}

const SLASH_LINE = /^ *\/?([a-z]+)(?: +(.*?))? *$/s

/** A command line as the engine splits it: its first word and its argument, or null when it is not on the list. */
const isSlashCommand = (value: unknown) => {
  const match = isOneLine(value) ? SLASH_LINE.exec(value as string) : null

  return !!match && Object.hasOwn(SLASH_COMMANDS, match[1]) && SLASH_COMMANDS[match[1]](match[2] ?? '')
}

/** The operations `session.mutate` carries, each with the payload the window builds (api/canonical-protocol.ts
 *  retainedMutation, prepareMutation, policyEdit, branchBoundary). */
export const MUTATION_PAYLOADS: Readonly<Record<string, (payload: unknown) => boolean>> = {
  rename: fields({ title: isText }, ['title']),
  archive: fields({ archived: value => typeof value === 'boolean' }, ['archived']),
  compress: fields({ focus: isText }),
  rewind: fields({ target_message_id: value => isText(value) || isCount(value) }, ['target_message_id']),
  branch: fields({ title: isText, through_message_id: isCount }),
  model: fields({ model: isText, provider: isText, reasoning: isText, confirm: isText }),
  reasoning: fields({ effort: isText }, ['effort']),
  // Move to project and the composer's folder picker. The folder itself is judged by main (WORK_FOLDER_PARAMS, brief
  // 275 slice 3): a Workspace's own folder or one of its copies.
  workspace: fields({ cwd: isText }, ['cwd'])
}

/** An Agent's own sections, as Joyfillia's screens write them (plugins/joybot/hermes.tsx: its instructions or its
 *  `ui_meta`; the bots pane's record rides `ui_meta` too). Never its model, skills, tools or app servers: those are the
 *  hidden bots pane's editor (re-review 291, finding 1). */
const agentConfigure = fields(
  {
    name: isAgentId,
    profile: isText,
    soul: isText,
    ui_meta: value => isRecord(value) && Object.keys(value).every(key => key === 'joybot' || key === 'hermes-bots'),
    ui_meta_expected_revisions: value =>
      isRecord(value) && Object.entries(value).every(([key, count]) => (key === 'joybot' || key === 'hermes-bots') && isCount(count))
  },
  ['name']
)

/** A time, as the window sends one: a number of seconds, never negative. */
const isStamp = (value: unknown) => typeof value === 'number' && Number.isFinite(value) && value >= 0

const isSessionRead = fields({ session_id: isText, profile: isText }, ['session_id'])

/** JOYBOT: brief 275, slice 2 (the Owner's decision 2, 30 November 2026). The lines whose params name a file the engine
 *  reads at the Owner's level, by the param that names it. The door cannot read the disk; main's relay asks its check of
 *  the path before the frame goes on (socket-relay.ts, fs-ipc.ts refuseEngineRead), and refuses it without one. */
export const ENGINE_READ_PATHS: Readonly<Record<string, string>> = { 'file.attach': 'path' }

/** JOYBOT: brief 275, slice 3, step 1 (the orchestrator's yes of 30 November 2026, on the Owner's four answers). The
 *  folder a frame names for a conversation to work in, or for the engine to run in: a new conversation's `cwd`, a
 *  conversation moved (`session.mutate` `workspace`), and a folder's project read (`config.get` `project`: the engine runs
 *  git there; review 292 point 8: judged like the others, since Joyfillia's composer sends it for every new Workspace
 *  Session, app/session/workspace-session-target.ts:75, hooks/use-cwd-actions.ts:42 and :83). Main's relay judges it
 *  before the frame goes on (socket-relay.ts, work-folders.ts) and hands the engine the real path it judged, never the
 *  typed one (`put`; review 292, finding 1). Not `complete.path`: the engine lists the Session's own folder whatever the
 *  window sends (gateway/session_complete_path.py; review 292, finding 3); its word is held by `isHeldWord`. */
export const WORK_FOLDER_PARAMS: Readonly<Record<string, {
  get: (params: Record<string, unknown>) => unknown
  put: (params: Record<string, unknown>, folder: string) => void
}>> = {
  'session.create': { get: params => params.cwd, put: (params, folder) => { params.cwd = folder } },
  'session.mutate': {
    get: params => (params.operation === 'workspace' && isRecord(params.payload) ? params.payload.cwd : undefined),
    put: (params, folder) => { (params.payload as Record<string, unknown>).cwd = folder }
  },
  'config.get': { get: params => (params.key === 'project' ? params.cwd : undefined), put: (params, folder) => { params.cwd = folder } }
}

/** JOYBOT: brief 275, slice 3 (review 292, finding 1). The frames that run a turn or a command in their conversation:
 *  main judges that conversation's folder again before each one, against what it recorded at create or resume. A move
 *  is judged as a folder; a rename or an archive runs nothing (gateway/session_mutations.py `_METADATA`), so it passes
 *  even when the folder is gone (re-review 293, N7). Any other operation is judged. */
const PASSES_UNJUDGED: ReadonlySet<unknown> = new Set(['workspace', 'rename', 'archive'])

// Brief 275, step 4, part A, point 2: a file put in a message is staged in the conversation's folder
// (gateway/session_ancillary.py attach_file), and an answer to an Agent's question lets its turn go on there. A file name
// completed lists that folder (gateway/session_complete_path.py; the orchestrator's ruling of 30 November 2026).
// Part B, slice 5 (the orchestrator's go of 5 December 2026): an Approval's yes lets its command run there; a no runs nothing.
const RUNS_IN_SESSION = (method: string, params: Record<string, unknown>) =>
  method === 'prompt.submit' || method === 'session.steer' || method === 'slash.exec' ||
  method === 'file.attach' || method === 'clarify.lock' || method === 'complete.path' ||
  (method === 'approval.respond' && params.choice === 'once') ||
  (method === 'session.mutate' && !PASSES_UNJUDGED.has(params.operation))

/** JOYBOT: brief 275, slice 3 (re-review 293, N6). The id the window gives a request: a short text or a whole number.
 *  Main keys what it waits for by it, so a longer one is no id the window's client sends, and the relay closes. A
 *  request with none, or `null`, closes it too (review 294, finding 1): the engine would run it, main could not record
 *  its reply, and a refusal could not be addressed to it. */
const MOST_ID_LENGTH = 128

const isShortId = (id: unknown) =>
  id === undefined || id === null || (typeof id === 'string' && id.length <= MOST_ID_LENGTH) || (typeof id === 'number' && Number.isSafeInteger(id))

/** JOYBOT: brief 275, slice 3 (review 292, point 4). Frames that never wait behind a held frame: a stop, and an answer
 *  the engine is waiting for (an Approval card's, or any answer to the engine's own request). */
const NEVER_WAITS: ReadonlySet<null | string> = new Set([null, 'session.interrupt', 'prompt.cancel', 'approval.respond', 'clarify.lock'])

/** What the engine's reply to a frame teaches main about a conversation's folder (socket-relay.ts records it). */
export type FolderLesson = 'branch' | 'create' | 'resume' | 'workspace'

/** The part of a completed name that is a path (tui_gateway/methods_complete.py: one `@`, then `file:` or `folder:`). It
 *  must stay inside the folder it is completed in: not absolute, not from home, never a way up. */
function isHeldWord(value: unknown): boolean {
  if (!isOneLine(value)) {return false}
  const query = (value as string).replace(/^@/, '')
  const part = /^(?:file|folder):/.test(query) ? query.slice(query.indexOf(':') + 1) : query

  return !/^(?:[\\/~]|[A-Za-z]:)/.test(part) && !part.split(/[\\/]/).includes('..')
}

/** JOYBOT: brief 275, slice 3 (review 292, finding 4). `cwd_explicit` rides only with a `cwd`, as Joyfillia's composer
 *  sends it (session-create-request.ts), and never `false` for a named Agent: the engine would then work in that Agent's
 *  configured folder instead of the one main judged (gateway/session_policy.py:450-451, `_profile_workspace_cwd`, for any
 *  profile but `default`). */
function heldExplicit(params: Record<string, unknown>): boolean {
  if (!Object.hasOwn(params, 'cwd_explicit')) {return true}

  if (!Object.hasOwn(params, 'cwd')) {return false}

  return params.cwd_explicit === true || !(typeof params.profile === 'string' && params.profile !== '' && params.profile !== 'default')
}

/** The lines whose arguments are narrowed: anything else in the params is not on the list. */
export const SOCKET_DOOR_PARAMS: Readonly<Record<string, (params: unknown) => boolean>> = {
  // plugins/joybot/hermes.tsx:153 sends this command and no other. The bots pane's (`profile delete`, `profile
  // describe`, `config unset model`) and every other command of the engine's are not on the list.
  'cli.exec': params =>
    fields({ argv: Array.isArray }, ['argv'])(params) &&
    (() => {
      const argv = (params as { argv: unknown[] }).argv

      return (
        argv.length === 5 &&
        argv[0] === '-p' &&
        typeof argv[1] === 'string' &&
        AGENT_ID.test(argv[1]) &&
        argv[2] === 'sessions' &&
        argv[3] === 'refresh-prompts' &&
        argv[4] === '--json'
      )
    })(),
  // plugins/joybot/chat/AsksFirst.tsx:63 and 70 ask first, carefully or smartly, never "off"; hermes.tsx:600 makes a
  // running conversation queue. Never `yolo` (approve everything) or another key.
  'config.set': params =>
    fields({ key: oneOf('approvals.mode'), value: oneOf('manual', 'smart'), profile: isText }, ['key', 'value'])(params) ||
    fields({ key: oneOf('busy'), value: oneOf('queue'), session_id: isText }, ['key', 'value', 'session_id'])(params),
  // store/agent-plugins.ts:167 lists the engine's plugins, for one Agent or the first; Settings sends it by itself. Never
  // install, toggle, update, inspect, a setting or anything else this method does (it git-clones and starts code).
  'plugins.manage': fields({ action: oneOf('list'), profile: isText }, ['action']),
  // apps/shared/src/json-rpc-channel.ts:276 and 568: the window's client says it is the local app, or that it answers
  // the engine's requests. One at a time, true only.
  'client.capabilities': params =>
    fields({ desktop_local: value => value === true }, ['desktop_local'])(params) ||
    fields({ server_requests: value => value === true }, ['server_requests'])(params),
  // store/goals.ts and the composer (app/session/hooks/use-prompt-actions/slash.ts): the commands on SLASH_COMMANDS.
  'slash.exec': fields({ session_id: isText, command: isSlashCommand, confirm_expensive_model: isTrue, profile: isText }, ['session_id', 'command']),
  // api/canonical-protocol.ts: a conversation renamed, archived, compressed, rewound, branched, its model or effort
  // changed, or moved to another folder, each with its own payload.
  'session.mutate': params =>
    fields(
      { session_id: isText, request_id: isText, expected_revision: isCount, expected_generation: isCount, operation: isText, payload: isRecord, profile: isText },
      ['session_id', 'request_id', 'expected_revision', 'operation', 'payload']
    )(params) &&
    Object.hasOwn(MUTATION_PAYLOADS, (params as { operation: string }).operation) &&
    MUTATION_PAYLOADS[(params as { operation: string }).operation]((params as { payload: unknown }).payload),
  // plugins/joybot/hermes.tsx: an Agent's instructions, its look, its record (agentConfigure). Not the hidden bots pane's
  // editor (re-review 291), nor the group chat's sync between windows (the Owner's ruling of 30 November 2026).
  'profiles.configure': agentConfigure,
  // app/chat/composer/hooks/use-at-completions.ts: the word typed after `@`, the conversation and its folder. The engine
  // lists the Session's own folder whatever `cwd` says (gateway/session_complete_path.py; review 292, finding 3); the
  // word stays inside it (brief 275, slice 3), or any folder's names list.
  'complete.path': fields({ word: isHeldWord, cwd: isText, session_id: isText, profile: isText }),
  // Review 289, point 2 (found on the last pass, 30 November 2026). api/canonical-protocol.ts prepareCreate writes every
  // create the window sends (the composer's, a Bot Chat's, a hire's): those fields, and `source` always `gui`. Never a
  // model address or key, `yolo`, rules or hooks ignored, a client's environment, skills, an editor, or another source:
  // a CLI Session the window made could ask for an unattended, self-approving turn (gateway/session_finite.py).
  'session.create': params => fields(
    {
      request_id: isText,
      source: oneOf('gui'),
      cwd: isText,
      cwd_explicit: isBool,
      model: isText,
      provider: isText,
      toolsets: isTextList,
      reasoning: isText,
      title: isText,
      hidden: isBool,
      follow_profile_config: isBool,
      service_tier: isText,
      profile: isText
    },
    ['request_id', 'source']
  )(params) && heldExplicit(params as Record<string, unknown>),
  // resume-owner.ts primaryResumeParams, api/client.ts attachForRequest, session.activate (canonical-protocol.ts): a
  // conversation opened again, as the desktop. Never a key, a workspace, an editor or another source.
  'session.resume': fields(
    { session_id: isText, cols: isCount, source: oneOf('desktop'), defer_history: isBool, omit_messages: isBool, profile: isText },
    ['session_id']
  ),
  // use-prompt-actions/submit.ts submitParams, with api/client.ts's clarify_batch and canonical-protocol.ts's
  // submission_id. Never an unattended turn, a one-turn model, another author or other words for the model. A picture
  // goes by `{path, mime}`, which the engine reads only from its own staging folder (gateway/session_ingress_media.py).
  'prompt.submit': fields(
    {
      session_id: isText,
      text: isText,
      submission_id: isText,
      attachments: value =>
        Array.isArray(value) && value.every(item => fields({ path: isText, mime: isText }, ['path', 'mime'])(item)),
      interrupted: isBool,
      display_kind: oneOf('hidden'),
      surface: isText,
      voice_context: isText,
      voice_turn: isTrue,
      queued: isBool,
      title_preview: isText,
      clarify_batch: isTrue,
      profile: isText
    },
    ['session_id', 'text', 'submission_id']
  ),
  // plugins/joybot/hermes.tsx: an Agent hired, by its name, role and instructions. Never a copy of another Agent, its
  // keys or its channels (clone_*, share_auth, mirror_credentials), nor a model chosen here.
  'profiles.create': fields({ name: isAgentId, description: isText, soul: isText, no_alias: isTrue }, ['name']),
  // The settings the window reads (AsksFirst.tsx, hermes.tsx, store/daybreak.ts, slash.ts /config and /reasoning,
  // use-busy-input-mode.ts), and a folder's project only with that folder (workspace-session-target.ts,
  // use-cwd-actions.ts). The engine itself serves presentation keys only, with secrets masked
  // (gateway/session_config.py _client_config).
  'config.get': params =>
    fields({ key: oneOf('approvals.mode', 'busy', 'daybreak', 'full', 'reasoning'), session_id: isText, profile: isText }, ['key'])(params) ||
    fields({ key: oneOf('project'), cwd: isText, profile: isText }, ['key', 'cwd'])(params),
  // The composer (app/session/hooks/use-prompt-actions/index.ts stageForSession) names the file by its path, and main's
  // relay checks that path before the engine reads it (ENGINE_READ_PATHS). Never the bytes (`data_url`, a remote
  // engine's road) or a staged upload (the web build's).
  'file.attach': fields({ name: isText, session_id: isText, path: isText, profile: isText }, ['session_id', 'path']),
  // store/clarify.ts lockTypedAnswer: one question's answer, by the request's and the question's ids. The request must
  // be one the engine opened on this relay and has not closed (QUESTIONS_ANSWERED, below).
  'clarify.lock': fields({ answer: isText, question_id: isText, request_id: isText, profile: isText }, ['question_id', 'request_id']),
  // discard-lost-prompt.ts, with canonical-protocol.ts's generation: exactly what the engine takes
  // (gateway/session_controls.py resolve_unknown), and the profile that routes it.
  'prompt.resolve_unknown': fields(
    { session_id: isText, admission_id: isText, execution_generation: isCount, profile: isText },
    ['session_id', 'admission_id', 'execution_generation']
  ),
  // A Session's own state, read by its id: the engine reads only these two fields (gateway/session_ancillary.py, read).
  'session.control.read': isSessionRead,
  'subagent.list': isSessionRead,
  'process.list': isSessionRead,
  // composer-status.ts stops one program by its id; the engine finds it among this Session's own and no other's
  // (gateway/session_ancillary.py, kill_process). Never every program at once (`process.stop`).
  'process.kill': fields({ process_id: isText, session_id: isText, profile: isText }, ['process_id', 'session_id']),
  // use-live-work-roster.ts asks for a profile's conversations with work running: counts only.
  'subagent.roster': fields({ profile: isText }),
  // store/projects.ts and gateway-project-looks.ts read a profile's folders; nothing that adds, moves or deletes one.
  'projects.list': fields({ profile: isText }, ['profile']),
  'projects.tree': fields({ preview_limit: isCount, profile: isText }, ['profile']),
  // /undo's note, after the rewind it asked for: never /rollback's own list, diff or restore.
  'rollback.list': fields({ session_id: isText, undo_since: isStamp, undo_message_id: isCount, profile: isText }, ['session_id', 'undo_since']),
  // plugins/joybot/hermes.tsx:382 and 397 answer once or deny, one card by its id; api/canonical-protocol.ts sends the
  // engine's own shape (`prompt_id`, `execution_generation`). Never `always` or `session`, which keep a kind of command
  // allowed from then on, and never `all`, which answers every card at once.
  'approval.respond': fields(
    {
      session_id: isText,
      request_id: isText,
      prompt_id: isText,
      execution_generation: value => Number.isSafeInteger(value),
      profile: isText,
      choice: oneOf('once', 'deny')
    },
    ['session_id', 'choice']
  )
}

/** A method as the engine names one: lower-case words with `.` and `_`, nothing else (no space, control sign, capital,
 *  or letter of another alphabet that looks like one of these). The engine looks a method up by its exact text. */
const PLAIN_METHOD = /^[a-z][a-z0-9_]*(?:\.[a-z][a-zA-Z0-9_]*)*$/
const LONGEST_METHOD = 128

/** On the list or not; the method (null when the frame names none), and why a frame is not on the list. */
export interface SocketDoorAnswer {
  listed: boolean
  method: string | null
  why?: 'answer' | 'batch' | 'id' | 'no-folder' | 'not-an-object' | 'not-json' | 'not-listed' | 'params' | 'spelling'
}

const LISTED = new Map(SOCKET_DOOR.map(line => [line[0], line]))

/** An id the engine gives its own requests to the window (tui_gateway/server_requests.py, ServerRequest). */
const ENGINE_REQUEST_ID = /^srq-[0-9a-f]{12}$/

/** The answers the window's cards give the engine's requests, by the kind of request (the handlers of
 *  app/session/hooks/use-message-stream/gateway-event/server-requests.ts and the stores they open): a card answered
 *  once or denied (store/prompts.ts answerApproval; never for good, for the conversation or every card at once, as
 *  approval.respond); a question answered (store/clarify.ts: the answers go by `clarify.lock`, the reply is empty); a
 *  password, a key or a login typed (components/prompt-overlays.tsx); a bridge's reading as text (`answerValue`); a
 *  first-run card's picks, a name typed or a message sent instead (store/setup-beat.ts; the engine takes only the card's
 *  own ids, agent/onboarding_flow.py valid_answer); a look picked, words typed or the picker closed (store/theme-pick.ts).
 *  A kind not here has no card in the window: nothing answers it. */
const VALUE = [fields({ value: isText }, ['value'])]

/** A first-run card's picks, one shape per card (the shared contract's Setup…Answer): a name, a look, a layout, the
 *  apps connected, the plugins installed, a tour, a first task. Picks only: installing or connecting is done by the
 *  card's own doors before it answers, and the engine takes ids from the card's options only (valid_answer). */
const isTextOrNone = (value: unknown) => value === null || isText(value)

const isSetupPicks = (answer: unknown) =>
  [
    fields({ name: isText }, ['name']),
    fields({ accent: isTextOrNone, mode: isTextOrNone }),
    fields({ layout: isText }, ['layout']),
    fields({ connected: isTextList, newly_connected: isTextList }, ['connected']),
    fields({ installed: isTextList, label: isTextOrNone }, ['installed']),
    fields({ tour: isText, label: isTextOrNone }, ['tour']),
    fields({ build: isText, label: isTextOrNone }, ['build'])
  ].some(rule => rule(answer))

const ANSWERS_BY_KIND: Readonly<Record<string, readonly ((result: unknown) => boolean)[]>> = {
  approval: [fields({ choice: oneOf('once', 'deny') }, ['choice'])],
  clarify: [fields({})],
  sudo: VALUE,
  secret: VALUE,
  // Not `display.install.sudo`: its card is the screen pane's, hidden in Joyfillia (re-review 291, finding 5).
  'vault.unlock_prompt': VALUE,
  'vault.save_login': VALUE,
  'vault.code': VALUE,
  'terminal.read': VALUE,
  'preview.read': VALUE,
  'window.read': VALUE,
  'preview.act': VALUE,
  tour: VALUE,
  'theme.apply': VALUE,
  setup_beat: [fields({}), fields({ answer: isSetupPicks }, ['answer']), fields({ said: isText }, ['said']), fields({ wrote_instead: isTrue }, ['wrote_instead'])],
  'theme.pick': [fields({ picked: isRecord }, ['picked']), fields({ said: isText }, ['said']), fields({ cancelled: isTrue }, ['cancelled'])]
}

/** Every shape any card answers with: the list's word on an answer when the open requests are not known (slice 0's
 *  record of what the window sends). */
const ANY_ANSWER = [...new Set(Object.values(ANSWERS_BY_KIND).flat())]

/** The kind of an open request of the engine's by its id, or undefined: main's relay knows them from the engine's own
 *  frames on that relay (socket-relay.ts). */
export type OpenRequest = (id: string) => string | undefined

/** An answer to one of the engine's requests, in one of the shapes above, or a refusal to answer it (json-rpc-channel.ts
 *  deliverRequest: `fail`, `decline`). With the open requests known, only to an open one, in its kind's shapes. */
function isListedAnswer(read: Record<string, unknown>, openRequest?: OpenRequest): boolean {
  const body = Object.hasOwn(read, 'result') ? 'result' : 'error'

  if (
    typeof read.id !== 'string' ||
    !ENGINE_REQUEST_ID.test(read.id) ||
    !Object.keys(read).every(key => key === 'jsonrpc' || key === 'id' || key === body) ||
    (Object.hasOwn(read, 'jsonrpc') && read.jsonrpc !== '2.0')
  ) {
    return false
  }

  const kind = openRequest ? openRequest(read.id) : null

  if (kind === undefined) {return false}
  const shapes = kind === null ? ANY_ANSWER : Object.hasOwn(ANSWERS_BY_KIND, kind) ? ANSWERS_BY_KIND[kind] : []

  if (body === 'error') {
    return shapes.length > 0 && fields({ code: value => Number.isSafeInteger(value), message: isText }, ['code'])(read.error)
  }

  return shapes.some(rule => rule(read.result))
}

/** The engine's requests a frame of the engine's opens and closes: a request to the window (`srq-` id and a method),
 *  the requests still open replayed in a result (`open_requests`, session.events.since), and a `request.cancel` event
 *  (tui_gateway/server_requests.py). Anything else opens and closes nothing. Never throws. */
export function engineRequestsIn(frame: string): { opened: [id: string, kind: string, session: string | undefined][]; closed: string[] } {
  const none = { opened: [], closed: [] }

  if (!frame.includes('srq-')) {return none}
  let read: unknown

  try {
    read = JSON.parse(frame)
  } catch {
    return none
  }

  if (!isRecord(read)) {return none}
  const isId = (value: unknown): value is string => typeof value === 'string' && ENGINE_REQUEST_ID.test(value)
  const isKind = (value: unknown): value is string => typeof value === 'string' && value !== 'event' && value.length <= LONGEST_METHOD && PLAIN_METHOD.test(value)

  // The conversation that asked (gateway/session_server_requests.py `_ask` puts `session_id` in every request's params):
  // an answer to it runs in that conversation (brief 275, step 4, part A).
  const askedIn = (params: unknown) => (isRecord(params) && typeof params.session_id === 'string' ? params.session_id : undefined)

  if (isId(read.id) && isKind(read.method)) {return { opened: [[read.id, read.method, askedIn(read.params)]], closed: [] }}

  if (read.method === 'event' && isRecord(read.params) && read.params.type === 'request.cancel') {
    const payload = read.params.payload

    return isRecord(payload) && isId(payload.id) ? { opened: [], closed: [payload.id] } : none
  }

  const replayed = isRecord(read.result) ? read.result.open_requests : undefined

  if (!Object.hasOwn(read, 'method') && Array.isArray(replayed)) {
    const opened: [string, string, string | undefined][] = []

    for (const entry of replayed) {
      if (isRecord(entry) && isId(entry.id) && isKind(entry.method)) {opened.push([entry.id, entry.method, askedIn(entry.params)])}
    }

    return { opened, closed: [] }
  }

  return none
}

/** What the list says of one frame the window sends: its text, or the object it holds. Never throws. */
export function socketDoorAnswer(frame: unknown): SocketDoorAnswer {
  return judged(frame).answer
}

/** What main does with one frame of the window's: the list's answer; when listed, the text to send the engine (the
 *  object the list read, written again, never the text it was given); and the id of the window's request, so a refusal
 *  can answer it. Never throws. */
export function socketDoorPass(
  frame: unknown,
  openRequest?: OpenRequest,
  askedIn?: (id: string) => string | undefined
): {
  answer: SocketDoorAnswer
  send?: string
  id: number | string | null
  reads?: string
  /** The folder the frame names for work (WORK_FOLDER_PARAMS), and the text to send with the folder main judged instead. */
  worksIn?: string
  sendWith?: (folder: string) => string
  /** The conversation the frame belongs to (`session_id`), when it names one. */
  session?: string
  /** True when it runs a turn or a command in that conversation (RUNS_IN_SESSION). */
  runs?: boolean
  /** True when it never waits behind a held frame (NEVER_WAITS). */
  urgent?: boolean
  /** An Approval's yes, by either road, with the profile `approval.respond` names (brief 275, part B, slice 5), and the
   *  cards it names (send-back 1 of part B, F1): every field the engine finds a card by, `request_id` and `prompt_id`.
   *  None for the answer to the engine's own request, which is its card. */
  yes?: { profile?: string; cards?: string[] }
  /** The profile the frame names (`profile`), which routes it to that profile's engine (send-back 1 of part B, F2). */
  profile?: string
  /** What its reply teaches main about a conversation's folder. */
  learns?: FolderLesson
} {
  const { answer, read } = judged(frame, openRequest)

  // A request carries an id the window's client gives (review 294, finding 1); an answer carries the engine's.
  if (isRecord(read) && (!isShortId(read.id) || (answer.method !== null && (read.id === undefined || read.id === null)))) {
    return { answer: { listed: false, method: answer.method, why: 'id' }, id: null }
  }

  const id = isRecord(read) && (typeof read.id === 'string' || typeof read.id === 'number') ? read.id : null

  if (!answer.listed) {
    return { answer, id }
  }

  // The file the engine will read, as it is in what is sent: main's relay checks it first (ENGINE_READ_PATHS).
  const param = answer.method === null ? undefined : ENGINE_READ_PATHS[answer.method]
  const named = param && isRecord(read) && isRecord(read.params) ? read.params[param] : undefined
  // The folder a conversation would work in, as it is in what is sent: main's relay judges it first (WORK_FOLDER_PARAMS).
  const method = answer.method
  const params = isRecord(read) && isRecord(read.params) ? read.params : {}
  const place = method === null ? undefined : WORK_FOLDER_PARAMS[method]
  const folder = place ? place.get(params) : undefined
  // An answer to one of the engine's questions names no conversation: it is the one that asked (`askedIn`).
  const answers = method === null ? undefined : QUESTIONS_ANSWERED[method]
  const asked = answers && typeof params[answers[0]] === 'string' ? askedIn?.(params[answers[0]] as string) : undefined

  // The window's yes to the engine's own `approval` request runs in the conversation that asked (part B, slice 5).
  const answersYes = method === null && isRecord(read) && typeof read.id === 'string' && openRequest?.(read.id) === 'approval' &&
    isRecord(read.result) && read.result.choice === 'once'

  const yesIn = answersYes ? askedIn?.((read as { id: string }).id) : undefined

  // Either road's yes, marked for main (the orchestrator's ruling of 5 December 2026), with the profile that routes it.
  // Send-back 1 of part B, F1: the engine finds the card a yes is for by `request_id` (tui_gateway/methods_prompt.py
  // approval.respond, in every live conversation when `session_id` is not one) or by `prompt_id` (gateway/session_controls.py
  // respond). Both are handed to main, which lets the yes go only when every card it names waits in its conversation.
  const profile = typeof params.profile === 'string' ? params.profile : undefined

  const yes = answersYes
    ? {}
    : method === 'approval.respond' && params.choice === 'once'
      ? { ...(profile === undefined ? {} : { profile }), cards: [params.request_id, params.prompt_id].filter((card): card is string => typeof card === 'string') }
      : undefined

  const session = typeof params.session_id === 'string' ? params.session_id : asked ?? yesIn

  const learns: FolderLesson | undefined =
    method === 'session.create' ? 'create'
      : method === 'session.resume' ? 'resume'
        : method === 'session.mutate' && params.operation === 'workspace' ? 'workspace'
          : method === 'session.mutate' && params.operation === 'branch' ? 'branch'
            : undefined

  try {
    return {
      answer,
      send: JSON.stringify(read),
      id,
      ...(typeof named === 'string' ? { reads: named } : {}),
      ...(typeof folder === 'string' && place
        ? {
            worksIn: folder,
            sendWith: (judged: string) => {
              const again = structuredClone(read) as { params: Record<string, unknown> }
              place.put(again.params, judged)

              return JSON.stringify(again)
            }
          }
        : {}),
      ...(session === undefined ? {} : { session }),
      ...((method !== null && session !== undefined && RUNS_IN_SESSION(method, params)) || yesIn !== undefined ? { runs: true } : {}),
      ...(NEVER_WAITS.has(method) ? { urgent: true } : {}),
      ...(yes ? { yes } : {}),
      ...(profile === undefined ? {} : { profile }),
      ...(learns ? { learns } : {})
    }
  } catch {
    return { answer: { listed: false, method: answer.method, why: 'not-json' }, id }
  }
}

function judged(frame: unknown, openRequest?: OpenRequest): { answer: SocketDoorAnswer; read?: unknown } {
  try {
    return answerOf(frame, openRequest)
  } catch {
    return { answer: { listed: false, method: null, why: 'not-json' } }
  }
}

function answerOf(frame: unknown, openRequest?: OpenRequest): { answer: SocketDoorAnswer; read?: unknown } {
  let read: unknown = frame
  const answer = (value: SocketDoorAnswer) => ({ answer: value, read })

  if (typeof frame === 'string') {
    // The engine strips the text and reads one JSON value (tui_gateway/ws.py:696-701).
    try {
      read = JSON.parse(frame.trim())
    } catch {
      return answer({ listed: false, method: null, why: 'not-json' })
    }
  }

  if (Array.isArray(read)) {
    return answer({ listed: false, method: null, why: 'batch' })
  }

  // A plain object only: what JSON gives, or what the window built. Bytes, a buffer or any other kind of object are not
  // a frame of this socket.
  if (!isRecord(read) || ![Object.prototype, null].includes(Object.getPrototypeOf(read))) {
    return answer({ listed: false, method: null, why: 'not-an-object' })
  }

  if (!Object.hasOwn(read, 'method')) {
    // An answer to a request the engine sent the window (a `sudo` password, a secret): it names no method
    // (tui_gateway/server_requests.py:428, gateway/session_server_requests.py:72). Listed only in the shapes the window's
    // cards answer with, to an engine's request id (isListedAnswer).
    const answers = Object.hasOwn(read, 'result') !== Object.hasOwn(read, 'error')

    if (answers && isListedAnswer(read, openRequest)) {return answer({ listed: true, method: null })}

    return answer({ listed: false, method: null, why: Object.hasOwn(read, 'result') || Object.hasOwn(read, 'error') ? 'answer' : 'spelling' })
  }

  const method = read.method

  if (typeof method !== 'string' || method.length > LONGEST_METHOD || !PLAIN_METHOD.test(method)) {
    return answer({ listed: false, method: null, why: 'spelling' })
  }

  if (!LISTED.has(method)) {
    return answer({ listed: false, method, why: 'not-listed' })
  }

  const params = Object.hasOwn(read, 'params') ? read.params : undefined

  // The engine refuses params that are not an object (gateway/session_controls.py:299-303); the list does too.
  if (params !== undefined && params !== null && !isRecord(params)) {
    return answer({ listed: false, method, why: 'params' })
  }

  const rule = SOCKET_DOOR_PARAMS[method]

  if (rule && !rule(params ?? {})) {
    return answer({ listed: false, method, why: 'params' })
  }

  // JOYBOT: brief 275, step 3, slice 4. A new conversation that names no folder would work wherever the engine falls
  // back to, the home folder (gateway/session_controls.py). It is refused with a reason of its own, so the person reads
  // words about a folder, not about the list. A conversation already made is opened again by `session.resume`: step 4.
  if (method === 'session.create' && isRecord(params) && (params.cwd === undefined || params.cwd === '')) {
    return answer({ listed: false, method, why: 'no-folder' })
  }

  // A method that answers a request of the engine's names it, and passes only while that request is open on this relay,
  // of its kind, as an answer does (isListedAnswer).
  const answers = QUESTIONS_ANSWERED[method]
  const named = answers && isRecord(params) ? params[answers[0]] : undefined

  if (answers && !(openRequest && typeof named === 'string' && openRequest(named) === answers[1])) {
    return answer({ listed: false, method, why: 'params' })
  }

  return answer({ listed: true, method })
}

/** JOYBOT: brief 275, slice 2. The methods that answer a request of the engine's to the window, by the param that names
 *  it and its kind: `clarify.lock` answers one question of an Agent's (the engine's `clarify` request). */
const QUESTIONS_ANSWERED: Readonly<Record<string, readonly [param: string, kind: string]>> = { 'clarify.lock': ['request_id', 'clarify'] }

const REASONS: Record<NonNullable<SocketDoorAnswer['why']>, string> = {
  answer: '(an answer to a request of the engine\'s)',
  batch: '(a batch of frames)',
  id: '(an id longer than any the window gives)',
  'no-folder': '(a new conversation with no folder)',
  'not-an-object': '(a frame that is not an object)',
  'not-json': '(a frame that is not JSON)',
  'not-listed': '',
  params: '(arguments not on the list)',
  spelling: '(a method written another way)'
}

/** The record's line for a frame not on the list: the method's name when it is plainly written, never its params,
 *  an id, a ticket or an address. */
function recordLine(answer: SocketDoorAnswer): string {
  const head = '[socket-door] not on the list'
  const reason = REASONS[answer.why ?? 'not-listed']

  return [head, answer.method, reason].filter(Boolean).join(' ')
}

const recorded = new Set<string>()

/** Writes down, once per line, a frame from the window that is not on the list. Never throws. */
export function recordSocketDoor(frame: unknown, log: (line: string) => void): void {
  try {
    const answer = socketDoorAnswer(frame)

    if (answer.listed) {
      return
    }

    const line = recordLine(answer)

    if (recorded.has(line)) {
      return
    }

    recorded.add(line)
    log(line)
  } catch {
    // The record never stands in the way of the frame.
  }
}

/** For tests: forget what was written down. */
export function resetSocketDoorRecord(): void {
  recorded.clear()
}
