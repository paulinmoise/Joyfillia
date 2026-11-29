// JOYBOT: brief 275. The one place that says which methods the app's window may send on the engine's main socket
// (`/api/ws`). That socket starts a shell command for any folder (`shell.exec`), runs the engine's own command line
// (`cli.exec`), switches Approval cards off and answers them (docs/engineering/the-main-socket-methods.md, "What was
// run"), and a command at Low can drive the window. So the window may send only what the beta's screens send: one line
// per method, with its caller in the beta's code (`src/`) and its kind, and for some lines the arguments their caller
// sends (`SOCKET_DOOR_PARAMS`). Slice 0 only writes down what is not on the list (`recordSocketDoor`, called by the
// window's `openGatewaySocket`); nothing is refused yet. In slice 1 main owns the socket and asks this module; it then
// forwards the frame as this module read it, never the text it was given. Nothing here may import Node: the window
// imports it too.

/** What a method does, for the Owner: P starts a program or an Agent, W writes a file or a setting, A answers a card or
 *  a question, K reads or hands over a key or private data, O sends something out or spends money; '' none of these. */
export type SocketDoorKind = '' | 'A' | 'K' | 'O' | 'P' | 'W' | 'WK'

/** Method as the engine names it, the beta's caller (a file under `src/`, its line, what it is), and its kind. */
export type SocketDoorLine = readonly [method: string, caller: string, kind: SocketDoorKind]

export const SOCKET_DOOR: readonly SocketDoorLine[] = [
  // Joyfillia's own screens (brief 275, Approach, answer 5).
  ['cli.exec', 'plugins/joybot/hermes.tsx:153 an Agent\'s first instructions refreshed: only that command (SOCKET_DOOR_PARAMS)', 'P'],
  ['config.get', 'plugins/joybot/chat/AsksFirst.tsx:47 how an Agent asks first', ''],
  ['config.set', 'plugins/joybot/chat/AsksFirst.tsx:63 Asks first, and hermes.tsx:600 a running conversation queues: only those keys (SOCKET_DOOR_PARAMS)', 'W'],
  ['approval.pending', 'plugins/joybot/hermes.tsx:389 the cards waiting', ''],
  ['approval.respond', 'plugins/joybot/hermes.tsx:397 the Owner\'s answer to a card: once or deny only (SOCKET_DOOR_PARAMS)', 'A'],
  ['profiles.configure', 'plugins/joybot/hermes.tsx:160 an Agent\'s description; the bots pane\'s editor (hermes-bots/profile-config.tsx)', 'W'],
  ['profiles.create', 'plugins/joybot/hermes.tsx:666 an Agent hired', 'W'],
  ['profiles.list', 'plugins/joybot/engine.ts:1 the Agents', ''],
  ['reload.env', 'plugins/joybot/hermes.tsx:638 the keys read again after one was saved', 'WK'],
  ['setup.runtime_check', 'plugins/joybot/hermes.tsx:612 whether an Agent can start', ''],
  ['session.active_list', 'plugins/joybot/engine.ts:1 the conversations that are running', ''],
  // The engine's conversation screen, which the beta shows (plugins/joybot/hermes.tsx:137): what its client sends.
  ['ping', 'components/ui/status-pulse.tsx:83 the connection is alive', ''],
  ['gateway.ping', 'lib/gateway-liveness-policy.ts:46 the socket is alive (answered by the engine\'s reader itself)', ''],
  ['session.create', 'api/client.ts:74 a new conversation (its folder is judged by main in slice 2)', 'P'],
  ['session.resume', 'api/canonical-protocol.ts:353 a conversation opened again', ''],
  ['session.info', 'api/canonical-protocol.ts:628 a conversation\'s state', ''],
  ['session.events.since', 'api/canonical-protocol.ts:695 what happened while away', ''],
  ['session.interrupt', 'api/client.ts:54 a turn stopped', ''],
  ['session.list', 'sdk/index.ts:2151 the conversations', ''],
  ['session.history', 'app/session/hooks/use-prompt-actions/rewind.ts:209 a conversation\'s messages', ''],
  ['session.mutate', 'api/canonical-protocol.ts:144 a conversation renamed, archived, branched or moved', 'W'],
  ['session.steer', 'api/canonical-protocol.ts:452 a correction to a running turn', 'P'],
  ['session.redirect', 'api/canonical-protocol.ts:452 a running turn redirected', 'P'],
  ['prompt.submit', 'api/client.ts:51 a message to an Agent', 'P'],
  ['prompt.cancel', 'api/client.ts:57 a queued message taken back', ''],
  ['prompt.replace_queued', 'api/client.ts:60 a queued message changed', 'P'],
  ['prompt.steer_queued', 'api/client.ts:59 a queued message sent as a correction', 'P'],
  ['prompt.resolve_unknown', 'api/canonical-protocol.ts:460 a message whose fate was unknown', 'A'],
  ['clarify.respond', 'api/canonical-protocol.ts:468 the Owner\'s answer to an Agent\'s question', 'A'],
  ['clarify.lock', 'api/client.ts:520 a question taken by this window', 'A'],
  ['connection.respond', 'api/canonical-protocol.ts:216 the Owner\'s answer to a connection request', 'A'],
  ['slash.exec', 'api/canonical-protocol.ts:278 a slash command typed in the composer', 'P'],
  ['command.dispatch', 'app/session/hooks/use-prompt-actions/slash.ts:561 a slash command typed in the composer', 'P'],
  ['commands.catalog', 'app/chat/composer/hooks/completion-route.ts:8 the slash commands offered', ''],
  ['complete.slash', 'app/chat/composer/hooks/completion-route.ts:8 a slash command completed', ''],
  ['complete.path', 'app/chat/composer/hooks/completion-route.ts:9 a file name completed', ''],
  ['model.options', 'sdk/index.ts:2050 the models to choose from', ''],
  ['i18n.languages', 'sdk/i18n.ts:20 the languages', ''],
  ['file.attach', 'plugins/hermes-bots/group-turns.ts:946 a file put in a message', ''],
  ['image.attach_bytes', 'plugins/hermes-bots/group-turns.ts:958 a picture put in a message', ''],
  // Found by the record on the second app (brief 275, slice 1; the orchestrator's walk, 30 November 2026): start-up and
  // the screens, sent by the app by itself.
  ['client.capabilities', '../../shared/src/json-rpc-channel.ts:276 the client says what it is: only those two shapes (SOCKET_DOOR_PARAMS)', ''],
  ['pet.info', 'components/pet/floating-pet.tsx:196 the floating pet', ''],
  ['onboarding.state', 'store/onboarding-run.ts:257 whether the first-run chat ran', ''],
  ['wake.status', 'store/wake-word.ts:272 whether the wake word is on', ''],
  ['mcp.servers.status', 'store/mcp-health.ts:200 the app servers\' health, read without connecting', ''],
  ['shared_metrics.status', 'store/shared-metrics.ts:48 whether the Owner shares usage numbers', ''],
  ['shared_metrics.startup_latency', 'app/gateway/report-startup-latency.ts:24 how long start-up took, shared if the Owner agreed', 'O'],
  ['setup.status', 'lib/runtime-readiness.ts:109 whether the engine is set up', ''],
  ['free_tier.status', 'store/free-tier.ts:65 the free plan\'s state', ''],
  ['billing.state', 'app/settings/billing/api.ts:160 the account\'s credits', ''],
  ['subscription.state', 'app/settings/billing/api.ts:161 the account\'s plan', ''],
  ['plugins.manage', 'store/agent-plugins.ts:167 the engine\'s plugins listed by Settings (app/settings/plugin-settings.tsx:179): the list only (SOCKET_DOOR_PARAMS)', 'P'],
  // The bots pane the beta draws (plugins/hermes-bots) and the SDK: each P, W, A, K or O line is the Owner's call.
  ['bot_relay.deliver', 'sdk/index.ts:1571 a message handed to a bot', 'O'],
  ['bot_relay.outbox.drain', 'plugins/hermes-bots/relay.ts:585 a bot\'s messages sent on', 'O'],
  ['bot_relay.reply', 'plugins/hermes-bots/relay.ts:733 a bot\'s reply sent on', 'O'],
  ['bot_relay.roster.sync', 'plugins/hermes-bots/relay.ts:438 the bots\' list sent on', 'O'],
  ['cron.manage', 'plugins/hermes-bots/cron.tsx:125 a bot\'s schedules', 'P'],
  ['display.install', 'plugins/hermes-bots/screen-install.tsx:5 the bots\' desktop installed', 'P'],
  ['display.lease.acquire', 'plugins/hermes-bots/screen-pane.tsx:397 the bots\' desktop held', ''],
  ['display.lease.release', 'plugins/hermes-bots/screen-pane.tsx:422 the bots\' desktop let go', ''],
  ['display.observe', 'plugins/hermes-bots/screen-connection.ts:8 the bots\' desktop watched', ''],
  ['display.start', 'plugins/hermes-bots/screen-pane.tsx:359 the bots\' desktop started', 'P'],
  ['display.status', 'plugins/hermes-bots/screen-pane.tsx:4 the bots\' desktop\'s state', ''],
  ['display.switchSandboxImage', 'plugins/hermes-bots/screen-pane.tsx:376 the bots\' desktop changed', 'P'],
  ['display.thumbnail', 'plugins/hermes-bots/screen-hero.tsx:4 a picture of the bots\' desktop', ''],
  ['groups.approve', 'plugins/hermes-bots/canonical-group-details.tsx:132 a group\'s card answered', 'A'],
  ['groups.attachment.download', 'plugins/hermes-bots/canonical-group-attachments.tsx:15 a group\'s file read', ''],
  ['groups.attachment.upload', 'plugins/hermes-bots/canonical-group-attachments.tsx:85 a file put in a group', ''],
  ['groups.capabilities', 'plugins/hermes-bots/canonical-group-capabilities.ts:40 what groups can do', ''],
  ['groups.context', 'plugins/hermes-bots/canonical-group-room-settings.tsx:26 a group\'s settings', 'W'],
  ['groups.continue', 'plugins/hermes-bots/canonical-group-workspace.tsx:27 a group goes on', 'P'],
  ['groups.create', 'plugins/hermes-bots/canonical-group-capabilities.ts:31 a group made', 'W'],
  ['groups.disband', 'plugins/hermes-bots/canonical-group-peer-join.tsx:122 a group ended', 'W'],
  ['groups.discard', 'plugins/hermes-bots/canonical-group-details.tsx:132 a group\'s turn discarded', 'W'],
  ['groups.list', 'plugins/hermes-bots/canonical-group-registry.tsx:14 the groups', ''],
  ['groups.log', 'plugins/hermes-bots/canonical-group-workspace.tsx:192 a group\'s log', ''],
  ['groups.peer.invite', 'plugins/hermes-bots/canonical-group-peers.ts:19 another computer invited to a group', 'O'],
  ['groups.peer.register', 'plugins/hermes-bots/canonical-group-capabilities.ts:256 another computer joined', 'O'],
  ['groups.peer.revoke', 'plugins/hermes-bots/canonical-group-peers.ts:217 another computer sent away', 'O'],
  ['groups.rename', 'plugins/hermes-bots/canonical-group-workspace.tsx:463 a group renamed', 'W'],
  ['groups.retry', 'plugins/hermes-bots/canonical-group-details.tsx:132 a group\'s turn again', 'P'],
  ['groups.send', 'plugins/hermes-bots/canonical-group-history.tsx:42 a message to a group', 'P'],
  ['groups.state', 'plugins/hermes-bots/canonical-group-activity.tsx:10 a group\'s state', ''],
  ['groups.stop', 'plugins/hermes-bots/canonical-group-workspace.tsx:392 a group stopped', ''],
  ['image.generate', 'plugins/hermes-bots/avatar-image.ts:2 a bot\'s picture drawn by a model', 'O'],
  ['mcp.catalog', 'plugins/hermes-bots/create-dialog.tsx:441 the apps offered', ''],
  ['mcp.servers.add', 'sdk/index.ts:674 an app server added: a program the engine starts', 'P'],
  ['mcp.servers.list', 'plugins/hermes-bots/mcp-setup.tsx:77 the app servers', ''],
  ['mcp.servers.set_api_key', 'plugins/hermes-bots/mcp-setup.tsx:214 an app server\'s key', 'W'],
  ['mcp.servers.test', 'plugins/hermes-bots/mcp-setup.tsx:230 an app server tried: started', 'P'],
  ['pet.gallery', 'plugins/hermes-bots/pet.tsx:18 the pets', ''],
  ['pet.thumb', 'plugins/hermes-bots/pet.tsx:19 a pet\'s picture', ''],
  ['profiles.describe', 'plugins/hermes-bots/create-dialog.tsx:438 a bot\'s description', ''],
  ['profiles.get_asset', 'plugins/hermes-bots/profile-ops.ts:48 a bot\'s picture', ''],
  ['profiles.set_asset', 'plugins/hermes-bots/create-dialog.tsx:608 a bot\'s picture saved', 'W'],
  ['skills.manage', 'plugins/hermes-bots/skills-hub.tsx:146 skills listed and installed from the network', 'P']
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
  why?: 'answer' | 'batch' | 'not-an-object' | 'not-json' | 'not-listed' | 'params' | 'spelling'
}

const LISTED = new Map(SOCKET_DOOR.map(line => [line[0], line]))

/** What the list says of one frame the window sends: its text, or the object it holds. Never throws. */
export function socketDoorAnswer(frame: unknown): SocketDoorAnswer {
  try {
    return answerOf(frame)
  } catch {
    return { listed: false, method: null, why: 'not-json' }
  }
}

function answerOf(frame: unknown): SocketDoorAnswer {
  let read: unknown = frame

  if (typeof frame === 'string') {
    // The engine strips the text and reads one JSON value (tui_gateway/ws.py:696-701).
    try {
      read = JSON.parse(frame.trim())
    } catch {
      return { listed: false, method: null, why: 'not-json' }
    }
  }

  if (Array.isArray(read)) {
    return { listed: false, method: null, why: 'batch' }
  }

  // A plain object only: what JSON gives, or what the window built. Bytes, a buffer or any other kind of object are not
  // a frame of this socket.
  if (!isRecord(read) || ![Object.prototype, null].includes(Object.getPrototypeOf(read))) {
    return { listed: false, method: null, why: 'not-an-object' }
  }

  if (!Object.hasOwn(read, 'method')) {
    // An answer to a request the engine sent the window (a `sudo` password, a secret): it names no method
    // (tui_gateway/server_requests.py:428, gateway/session_server_requests.py:72).
    return { listed: false, method: null, why: Object.hasOwn(read, 'result') || Object.hasOwn(read, 'error') ? 'answer' : 'spelling' }
  }

  const method = read.method

  if (typeof method !== 'string' || method.length > LONGEST_METHOD || !PLAIN_METHOD.test(method)) {
    return { listed: false, method: null, why: 'spelling' }
  }

  if (!LISTED.has(method)) {
    return { listed: false, method, why: 'not-listed' }
  }

  const params = Object.hasOwn(read, 'params') ? read.params : undefined

  // The engine refuses params that are not an object (gateway/session_controls.py:299-303); the list does too.
  if (params !== undefined && params !== null && !isRecord(params)) {
    return { listed: false, method, why: 'params' }
  }

  const rule = SOCKET_DOOR_PARAMS[method]

  if (rule && !rule(params ?? {})) {
    return { listed: false, method, why: 'params' }
  }

  return { listed: true, method }
}

const REASONS: Record<NonNullable<SocketDoorAnswer['why']>, string> = {
  answer: '(an answer to a request of the engine\'s)',
  batch: '(a batch of frames)',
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
