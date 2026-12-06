import { ENGINE_ROUTES } from './api-door-routes'
import { WINDOW_MAY_WRITE } from './asking-level'
import { PLACE_BLOCKED } from './fs-ipc'

// JOYBOT: brief 269. The one place that says what the app's window may ask the engine's server through its `api` door
// (`hermes:api`, main.ts). The server deletes folders, writes files, runs git and starts programs for whoever asks
// through that door (docs/engineering/the-api-door-routes.md), and a command at Low can drive the window. So the window
// may ask only what the beta's screens ask: one line per route, as the server declares it, with the caller in the
// beta's code (`src/`). A new route is a line here. A call not on the list is refused before it leaves main, and
// written down once per method and route (`askApiDoor`). Not every line is a read: each line that is not a GET names the
// body its caller sends (`API_DOOR_BODIES`), and anything else in the body refuses the call; a GET that starts a program
// or calls a host on the internet says so in its note. `GET /api/config` reaches the window only as the fields its
// callers read (`apiDoorShape`), because the engine answers it with the settings' keys in clear (review 280), and the
// three model answers that hold an endpoint's address pass it without user, password or query.

/** Method, route as the engine declares it, and the beta's caller (a file under `src/`, its line, what it is). */
export type ApiDoorLine = readonly [method: string, route: string, caller: string]

export const API_DOOR: readonly ApiDoorLine[] = [
  // Joyfillia's own screens and the SDK they use (brief 269, Approach, answer 2).
  ['GET', '/api/profiles', 'sdk/bridge.ts:45 the Agents (getProfiles)'],
  ['GET', '/api/profiles/sessions', 'sdk/index.ts:1656 the conversations of every Agent'],
  ['GET', '/api/sessions/{session_id}/mutation-snapshot', 'sdk/index.ts:1688 before a conversation is hidden'],
  ['PATCH', '/api/sessions/{session_id}', 'sdk/index.ts:1694 hiding a conversation; the sidebar\'s archive, pin, read, rename (api/sessions.ts:427-435, 723)'],
  ['GET', '/api/skills', 'sdk/bridge.ts:30 the skills (getSkills)'],
  ['GET', '/api/tools/toolsets', 'sdk/bridge.ts:37 the tools (getToolsets)'],
  ['GET', '/api/env', 'plugins/joybot/settings/keys.ts:198 which keys are set'],
  ['PUT', '/api/env', 'plugins/joybot/settings/keys.ts:83 a key saved: only ENV_KEY_NAMES'],
  ['DELETE', '/api/env', 'plugins/joybot/settings/keys.ts:91 a key removed: only ENV_KEY_NAMES'],
  ['POST', '/api/model/set', 'plugins/joybot/settings/keys.ts:158 an Agent\'s model: the main slot by name, no address'],
  ['GET', '/api/model/options', 'plugins/joybot/settings/keys.ts:181 the models to choose from (calls the providers\' hosts; addresses shaped)'],
  ['POST', '/api/mcp/servers/{name}/auth', 'plugins/joybot/apps/client.ts:420 a connected app\'s sign-in'],
  ['GET', '/api/mcp/oauth/flows/{flow_id}', 'plugins/joybot/apps/client.ts:435 that sign-in, asked again'],
  ['DELETE', '/api/mcp/oauth/flows/{flow_id}', 'plugins/joybot/apps/client.ts:441 that sign-in, given up'],
  // The app's own shell: start-up, connection, status, updates (brief 269 slice 0; the record confirms).
  ['GET', '/api/status', 'app/shell/hooks/use-status-snapshot.ts:168 the status bar (getStatus)'],
  ['GET', '/api/profiles/active', 'store/profile.ts:253 the Agent open at start-up'],
  ['GET', '/api/profiles/projects/tree', 'store/projects.ts:604 the projects list'],
  ['GET', '/api/auth/me', 'store/system-actions.ts:94 whether the connection is still signed in'],
  ['GET', '/api/config', 'i18n/context.tsx:33 the language; answered only as CONFIG_FIELDS (apiDoorShape)'],
  ['GET', '/api/sessions/{session_id}', 'app/contrib/hooks/remembered-session.ts:21 the conversation open last'],
  ['GET', '/api/sessions/{session_id}/messages', 'store/composer-outbox-landed.ts:55 whether a sent message landed'],
  ['GET', '/api/hermes/update/check', 'store/updates.ts:606 whether an update waits (calls the update host)'],
  ['GET', '/api/actions/{name}/status', 'store/updates.ts:1079 how an update goes'],
  ['GET', '/api/logs', 'app/shell/gateway-menu-panel.tsx:47 the engine\'s log in its menu'],
  ['GET', '/api/local-models/hardware', 'app/shell/system-resources-statusbar.tsx:77 the computer\'s resources (runs nvidia-smi)'],
  // Found by the record on the real app (brief 269, Verification, 29 November 2026): GETs, no path.
  ['GET', '/api/model/info', 'app/session/hooks/use-model-controls.ts:200 the model\'s context window (may call the provider\'s host)'],
  ['GET', '/api/config/defaults', 'app/session/hooks/use-hermes-config.ts:80 the settings\' defaults: the built-in ones, no saved value'],
  ['GET', '/api/audio/voice-live/status', 'store/voice-live.ts:37 whether live voice can start'],
  ['GET', '/api/profiles/sessions/sidebar', 'app/session/hooks/use-session-list-actions.ts:374 the conversations list'],
  ['GET', '/api/cron/jobs', 'app/session/hooks/use-session-list-actions.ts:319 the scheduled jobs list'],
  ['GET', '/api/tools/terminal/backends', 'store/terminal-backend-warning.ts:30 where commands run (runs docker version)'],
  ['GET', '/api/sessions/{session_id}/timeline', 'components/assistant-ui/thread/timeline-index.ts:74 a conversation\'s timeline'],
  ['GET', '/api/config/schema', 'app/settings/config-settings.tsx:150 the engine\'s Settings: its fields\' definitions, no value'],
  ['GET', '/api/audio/elevenlabs/voices', 'app/settings/config-settings.tsx:201 the engine\'s Settings: voices (sends the saved key to ElevenLabs)'],
  ['GET', '/api/model/auxiliary', 'app/settings/model-settings.tsx:453 the engine\'s Settings: helper models (addresses shaped, ADDRESS_ROUTES)'],
  ['GET', '/api/model/moa', 'app/settings/model-settings.tsx:454 the engine\'s Settings: model mix'],
  ['GET', '/api/delegation/routing', 'app/settings/delegation/routing-data.ts:46 the engine\'s Settings: delegation'],
  // Found by tracing every path the renderer builds to its callers (brief 269, slice 1): GETs from the session, the
  // start-up stores and the engine's Settings tabs. No path. Those that call out or start a program say so.
  ['GET', '/api/sessions/search', 'app/chat/sidebar/use-server-session-search.ts:37 searching conversations'],
  ['GET', '/api/sessions/{session_id}/messages/around', 'app/chat/history-window.ts:60 a conversation\'s earlier messages'],
  ['GET', '/api/cron/jobs/{job_id}/runs', 'app/chat/sidebar/cron-jobs-section.tsx:414 a scheduled job\'s runs'],
  ['GET', '/api/profiles/{name}/soul', 'app/chat/sidebar/profile-switcher.tsx:784 an Agent\'s description'],
  ['GET', '/api/model/recommended-default', 'store/onboarding.ts:458 the suggested model (may call the provider\'s host)'],
  ['GET', '/api/providers/oauth', 'store/onboarding.ts:642 the sign-in providers'],
  ['GET', '/api/providers/oauth/{provider_id}/poll/{session_id}', 'store/onboarding.ts:1065 a provider sign-in, asked again'],
  ['GET', '/api/providers/oauth/nous/handoff', 'store/free-tier-sign-in.ts:490 the free plan\'s sign-in'],
  ['GET', '/api/providers/custom-endpoints', 'app/settings/custom-endpoints-settings.tsx:134 the engine\'s Settings: own endpoints (key shown masked; addresses shaped, ADDRESS_ROUTES)'],
  ['GET', '/api/local-models/status', 'components/assistant-ui/thread/status.tsx:93 the local model\'s state'],
  ['GET', '/api/local-models/catalog', 'store/local-setup-offer.ts:111 the local models offered (calls Hugging Face)'],
  ['GET', '/api/local-models/jobs', 'store/local-runtime-jobs.ts:223 local model downloads'],
  ['GET', '/api/local-models/search', 'app/settings/local-models-browse.tsx:96 the engine\'s Settings: model search (calls Hugging Face)'],
  ['GET', '/api/local-models/search/files', 'app/settings/local-models-browse.tsx:123 the engine\'s Settings: a model\'s files (calls Hugging Face; one repo, QUERY_RULES)'],
  ['GET', '/api/memory', 'app/settings/memory/memory-layers.tsx:190 the engine\'s Settings: memory'],
  ['GET', '/api/memory/providers/{name}/config', 'app/settings/memory/provider-config-panel.tsx:34 the engine\'s Settings: a memory provider (secrets blank; loads the provider\'s code)'],
  ['GET', '/api/memory/providers/{provider}/oauth/status', 'app/settings/memory/connect.tsx:35 the engine\'s Settings: a memory sign-in'],
  ['GET', '/api/tools/computer-use/status', 'app/settings/computer-use-panel.tsx:75 the engine\'s Settings: screen control (runs cua-driver --version)'],
  ['GET', '/api/tools/toolsets/{name}/config', 'app/settings/toolset-config-panel.tsx:571 the engine\'s Settings: a tool (keys as set or not)'],
  ['GET', '/api/tools/toolsets/{name}/models', 'app/settings/toolset-config-panel.tsx:439 the engine\'s Settings: a tool\'s models'],
  ['GET', '/api/webapp-access/status', 'app/settings/web-access-settings.tsx:111 the engine\'s Settings: web access']
]

/** Every route under this is Joyfillia's add-on: its own door decides who (`plugin_api.py`, `_below_medium`) and each
 *  route its own places. Every screen of Joyfillia's asks it through `ctx.rest` (`plugins/joybot/brain/api.ts:131`). */
export const API_DOOR_PLUGIN = '/api/plugins/joybot/'

/** The key names `PUT` and `DELETE /api/env` take: the ones the Keys screen writes (`plugins/joybot/settings/keys.ts`):
 *  the mail key, and the first name of each model provider the add-on knows (`keycheck.py`, `PROVIDERS`), which is
 *  what it gives the screen. Any other name is not on the list: `.env` holds the engine's settings too. */
export const ENV_KEY_NAMES: readonly string[] = [
  'AGENTMAIL_API_KEY',
  'OPENROUTER_API_KEY',
  'ANTHROPIC_API_KEY',
  'OPENAI_API_KEY',
  'GOOGLE_API_KEY'
]

const ENV_FIELDS: Record<string, readonly string[]> = { PUT: ['key', 'value', 'profile'], DELETE: ['key', 'profile'] }
const METHODS = new Set(['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS', 'HEAD'])
const LONGEST_PATH = 4096

/** On the list or not; the method (null when the server knows no such method), the route the server would run (null
 *  when none), and why a call is not on the list. */
export interface ApiDoorAnswer {
  listed: boolean
  method: string | null
  route: string | null
  why?: 'body' | 'key-name' | 'not-listed' | 'query' | 'spelling'
}

interface Route { method: string; route: string; pattern: RegExp }

/** A route's pattern as the server matches it (Starlette): `{x}` one segment, `{x:path}` anything; a `MOUNT` (a
 *  socket or a mounted app) its path and all below it. Matched on the path decoded once, as the server decodes it. */
function compile(line: string): Route {
  const [method, route] = line.split(' ')

  const body = route
    .split(/(\{[^}]+\})/)
    .map(part => (part.startsWith('{') ? (part.endsWith(':path}') ? '.*' : '[^/]+') : part.replace(/[.*+?^$()|[\]\\]/g, '\\$&')))
    .join('')

  return { method, route, pattern: new RegExp(method === 'MOUNT' ? `^${body}(?:/.*)?$` : `^${body}$`) }
}

const ROUTES = ENGINE_ROUTES.map(compile)
const LISTED = new Set(API_DOOR.map(([method, route]) => `${method} ${route}`))

/** The path the server will match, decoded once: null when it is written any way but the plain one. The check reads
 *  the path that is sent: main sends `${baseUrl}${path}` (main.ts, `fetchJsonForBackend`), so the path must parse to
 *  itself. No `\`, encoded `/`, `\` or `.`, empty or dot segment, `#`, control sign, or sign the address would change. */
function plainPath(requestPath: unknown): string | null {
  if (typeof requestPath !== 'string' || !requestPath.startsWith('/') || requestPath.length > LONGEST_PATH) {
    return null
  }

  if (hasControlSign(requestPath) || requestPath.includes('\\') || requestPath.includes('#')) {
    return null
  }

  const query = requestPath.indexOf('?')
  const written = query === -1 ? requestPath : requestPath.slice(0, query)

  if (/%(?:2f|5c|2e)/i.test(written)) {
    return null
  }

  let parsed: URL

  try {
    parsed = new URL(requestPath, 'http://engine.invalid')
  } catch {
    return null
  }

  if (`${parsed.pathname}${parsed.search}` !== requestPath || parsed.pathname !== written) {
    return null
  }

  const segments = written.slice(1).split('/')

  if (segments.some(segment => segment === '' || segment === '.' || segment === '..')) {
    return null
  }

  let decoded: string

  try {
    decoded = `/${segments.map(segment => decodeURIComponent(segment)).join('/')}`
  } catch {
    return null
  }

  // Decoded, a control sign is refused too: the server matches with Python's `$`, which also matches before a final
  // newline, so `/api/sessions/stats%0a` would run `/api/sessions/stats` (review 280, finding 2).
  return hasControlSign(decoded) ? null : decoded
}

function hasControlSign(text: string): boolean {
  for (const sign of text) {
    const code = sign.charCodeAt(0)

    if (code < 0x20 || code === 0x7f) {
      return true
    }
  }

  return false
}

/** The route the server runs for this method and path: the first in its order whose path and method both match. */
function routeOf(method: string, decoded: string): string | null {
  const found = ROUTES.find(entry => (entry.method === method || entry.method === 'MOUNT') && entry.pattern.test(decoded))

  return found ? found.route : null
}

/** Whether an `/api/env` change names a key the Keys screen writes, with only the fields it sends. */
function envKeyListed(method: string, body: unknown): boolean {
  const fields = ENV_FIELDS[method]

  if (!fields) {
    return true
  }

  if (!body || typeof body !== 'object' || Array.isArray(body)) {
    return false
  }

  const record = body as Record<string, unknown>

  return (
    Object.keys(record).every(name => fields.includes(name)) &&
    typeof record.key === 'string' &&
    ENV_KEY_NAMES.includes(record.key) &&
    (method !== 'PUT' || typeof record.value === 'string')
  )
}

const isRecord = (value: unknown): value is Record<string, unknown> => !!value && typeof value === 'object' && !Array.isArray(value)
const isText = (value: unknown) => typeof value === 'string'
const isFlag = (value: unknown) => typeof value === 'boolean'
const isCount = (value: unknown) => Number.isSafeInteger(value) && (value as number) >= 0

/** A body that holds only these fields, each of its kind, and the ones named required. */
function fields(kinds: Record<string, (value: unknown) => boolean>, required: readonly string[] = []) {
  return (body: unknown) =>
    isRecord(body) &&
    required.every(name => name in body) &&
    Object.entries(body).every(([name, value]) => Object.hasOwn(kinds, name) && kinds[name](value))
}

/** No body at all: absent, null or `{}`. */
const nothing = (body: unknown) => body === undefined || body === null || (isRecord(body) && Object.keys(body).length === 0)

/** Each line that is not a GET, and the body its callers send: anything else in the body refuses the call. The server's
 *  models ignore a field they do not know and take some they do (an address, a key, another slot), so main narrows the
 *  body itself (review 280, finding 1). */
export const API_DOOR_BODIES: Readonly<Record<string, (body: unknown) => boolean>> = {
  // sdk/index.ts:1694 sends `hidden` with the conversation's fence; the engine's sidebar (api/sessions.ts:427, 431, 435,
  // 723) sends one of `archived`, `pinned`, `unread`, `title`. Never `sessions`, nothing that names another place.
  'PATCH /api/sessions/{session_id}': fields({
    hidden: isFlag,
    archived: isFlag,
    pinned: isFlag,
    unread: isFlag,
    title: isText,
    profile: isText,
    request_id: isText,
    expected_revision: isCount,
    expected_generation: isCount
  }),
  'PUT /api/env': body => envKeyListed('PUT', body),
  'DELETE /api/env': body => envKeyListed('DELETE', body),
  // plugins/joybot/settings/keys.ts:158 and 191, api/models.ts:87: the main slot, a provider and a model by name. Never
  // `base_url`, `api_key`, `task` or another scope (the helper models' slots).
  'POST /api/model/set': fields({ scope: value => value === 'main', provider: isText, model: isText, profile: isText }, ['scope', 'provider', 'model']),
  // plugins/joybot/apps/client.ts:420 and 441 send no body.
  'POST /api/mcp/servers/{name}/auth': nothing,
  'DELETE /api/mcp/oauth/flows/{flow_id}': nothing
}

/** JOYBOT: brief 304, slices 1 and 4. The add-on's routes that change how an Agent asks first: from the window, only a
 *  value that never loosens (asking-level.ts `WINDOW_MAY_WRITE`), with the one field its caller sends. A freer value is
 *  written by main after a yes in its own window (setting-door.ts). Matched on the path as the server reads it. */
const ADD_ON_ASKING: readonly { route: RegExp; body: (body: unknown) => boolean }[] = [
  // plugins/joybot/chat/AsksFirst.tsx writeAsks: read only, given.
  { route: /^\/api\/plugins\/joybot\/agents\/[^/]+\/reads-only$/, body: fields({ reads_only: value => (WINDOW_MAY_WRITE.readsOnly as readonly unknown[]).includes(value) }, ['reads_only']) },
  // plugins/joybot/plans/api.ts setThinks: back on a key.
  { route: /^\/api\/plugins\/joybot\/agents\/[^/]+\/thinks$/, body: fields({ on: value => (WINDOW_MAY_WRITE.thinks as readonly unknown[]).includes(value) }, ['on']) },
  // plugins/joybot/plans/api.ts setNewAgents: new Agents on a key.
  { route: /^\/api\/plugins\/joybot\/plans\/new-agents$/, body: fields({ on: value => (WINDOW_MAY_WRITE.newAgents as readonly unknown[]).includes(value) }, ['on']) }
]

/** Whether a change of the window's to one of the add-on's routes about asking is refused: any method but a read, with
 *  a body that is not a careful value, or with bytes in place of a body (the door does not read those). */
function addOnAskingRefused(method: string, decoded: string, asked: { body?: unknown; upload?: unknown }): boolean {
  const rule = ADD_ON_ASKING.find(entry => entry.route.test(decoded))

  if (!rule || method === 'GET' || method === 'HEAD' || method === 'OPTIONS') {return false}

  return asked.upload !== undefined || !rule.body(asked.body)
}

/** A Hugging Face repo as the browse screen sends it: owner/name in letters, digits, `-`, `_` and `.`, no `..`. */
const HF_REPO = /^[A-Za-z0-9][A-Za-z0-9._-]{0,95}\/[A-Za-z0-9][A-Za-z0-9._-]{0,95}$/

/** GETs whose query the engine puts into an address: the query they take, and nothing else (review 280, finding 5). */
const QUERY_RULES: Readonly<Record<string, (query: URLSearchParams) => boolean>> = {
  // app/settings/local-models-browse.tsx:123 → api/local-models.ts:181 sends `?repo=` and nothing else; the engine
  // builds a Hugging Face address from it (`hf_browse.priced_repo_files`).
  '/api/local-models/search/files': query => {
    const repos = query.getAll('repo')

    return [...query.keys()].every(name => name === 'repo') && repos.length === 1 && HF_REPO.test(repos[0]) && !repos[0].includes('..')
  }
}

/** What the list says of one request from the window: on it, or not and why, with the route the server would run.
 *  Reads the request as main will send it; never throws. */
export function apiDoorAnswer(request: unknown): ApiDoorAnswer {
  try {
    return answerOf(request)
  } catch {
    return { listed: false, method: null, route: null, why: 'spelling' }
  }
}

function answerOf(request: unknown): ApiDoorAnswer {
  const asked = (request && typeof request === 'object' ? request : {}) as { method?: unknown; path?: unknown; body?: unknown; upload?: unknown }
  const rawMethod = asked.method === undefined || asked.method === null || asked.method === '' ? 'GET' : asked.method
  const method = typeof rawMethod === 'string' ? rawMethod.toUpperCase() : ''

  if (!METHODS.has(method)) {
    return { listed: false, method: null, route: null, why: 'not-listed' }
  }

  if (!request || typeof request !== 'object') {
    return { listed: false, method, route: null, why: 'spelling' }
  }

  const decoded = plainPath(asked.path)

  if (decoded === null) {
    return { listed: false, method, route: null, why: 'spelling' }
  }

  if (decoded.startsWith(API_DOOR_PLUGIN) && decoded.length > API_DOOR_PLUGIN.length) {
    if (addOnAskingRefused(method, decoded, asked)) {
      return { listed: false, method, route: `${API_DOOR_PLUGIN}…`, why: 'body' }
    }

    return { listed: true, method, route: `${API_DOOR_PLUGIN}…` }
  }

  const route = routeOf(method, decoded)

  if (route === null || !LISTED.has(`${method} ${route}`)) {
    return { listed: false, method, route, why: 'not-listed' }
  }

  const bodyRule = API_DOOR_BODIES[`${method} ${route}`]

  if (bodyRule && !bodyRule(asked.body)) {
    return { listed: false, method, route, why: route === '/api/env' ? 'key-name' : 'body' }
  }

  const queryRule = method === 'GET' ? QUERY_RULES[route] : undefined

  if (queryRule && !queryRule(new URL(asked.path as string, 'http://engine.invalid').searchParams)) {
    return { listed: false, method, route, why: 'query' }
  }

  return { listed: true, method, route }
}

const REASONS: Partial<Record<NonNullable<ApiDoorAnswer['why']>, string>> = {
  'key-name': ' (a key name not on the list)',
  body: ' (a body not on the list)',
  query: ' (a query not on the list)'
}

/** The record's line for a call not on the list: its method and route, never a value of the path, its query or body. */
function recordLine(answer: ApiDoorAnswer): string {
  const head = '[api-door] not on the list'

  if (answer.method === null) {
    return `${head} (a method the server does not know)`
  }

  if (answer.why === 'spelling') {
    return `${head} ${answer.method} (a path written another way)`
  }

  if (answer.route === null) {
    return `${head} ${answer.method} (no route of the engine)`
  }

  return `${head} ${answer.method} ${answer.route}${(answer.why && REASONS[answer.why]) || ''}`
}

/** The fields of `GET /api/config` the beta's callers read; `true` passes a field as it is. The engine answers that
 *  route with the whole settings file, keys in clear (`auxiliary.*.api_key`, `custom_providers`, `mcp_servers.*.env`
 *  and `headers`, `tts.*.api_key`; review 280, finding 3), and the window needs only these:
 *  - `display.language`: i18n/context.tsx:33;
 *  - `display.*`, `agent.*`, `personalities`, `voice.*`, `stt.enabled`, `terminal.font_family`, `desktop.font_family`:
 *    app/session/hooks/use-hermes-config.ts:80 and the voice settings it applies (store/voice-prefs.ts);
 *  - `desktop.repo_scan_*`: store/projects.ts:943;
 *  - `mcp_servers.<name>.enabled` and its address's origin: store/mcp-health.ts:196 (on or off, local or not) and
 *    app/command-palette/index.tsx:630 (the names).
 *  The engine's Settings screens read the same route and see only these fields. */
type Shape = true | { readonly [field: string]: Shape }

const CONFIG_FIELDS: Shape = {
  display: {
    language: true,
    personality: true,
    busy_input_mode: true,
    timestamps: true,
    show_reasoning: true,
    tool_progress: true,
    platforms: { cli: { show_reasoning: true } }
  },
  agent: { reasoning_effort: true, service_tier: true, personalities: true },
  personalities: true,
  desktop: { font_family: true, repo_scan_enabled: true, repo_scan_exclude_paths: true, repo_scan_roots: true },
  terminal: { font_family: true },
  stt: { enabled: true },
  voice: {
    auto_tts: true,
    stop_phrases: true,
    barge_in: true,
    barge_in_threshold_multiplier: true,
    silence_duration: true,
    thinking_sound: true,
    max_recording_seconds: true
  }
}

function shapeOf(value: unknown, shape: Shape): unknown {
  if (shape === true) {
    return value
  }

  if (!isRecord(value)) {
    return undefined
  }

  const kept: Record<string, unknown> = {}

  for (const [field, inner] of Object.entries(shape)) {
    const shaped = Object.hasOwn(value, field) ? shapeOf(value[field], inner) : undefined

    if (shaped !== undefined) {
      kept[field] = shaped
    }
  }

  return kept
}

/** An app server's entry as the window needs it: on or off, and for an address only its origin (local or not), never
 *  its path, query, user or password, its command, arguments, environment or headers. */
function mcpServerOf(entry: unknown): Record<string, unknown> | undefined {
  if (!isRecord(entry)) {
    return undefined
  }

  const kept: Record<string, unknown> = {}

  if (Object.hasOwn(entry, 'enabled')) {
    kept.enabled = entry.enabled
  }

  if (typeof entry.url === 'string') {
    try {
      const origin = new URL(entry.url).origin

      if (origin !== 'null') {
        kept.url = origin
      }
    } catch {
      // Not an address: the window reads the server as local, as it does with no address.
    }
  }

  return kept
}

/** The GETs that answer with a model endpoint's address as written, which may hold `user:password@` or `?key=`
 *  (review 280, second look, finding A): the helper models (`models.py:219`, app/settings/aux-task-rows.tsx:110), the
 *  own endpoints (`config_env.py:737`, app/settings/custom-endpoints-settings.tsx:374) and the model options, whose
 *  own endpoints carry it as `api_url` (`model_switch_providers.py:1013`, app/settings/model-settings.tsx:896). */
const ADDRESS_ROUTES = new Set(['/api/model/auxiliary', '/api/providers/custom-endpoints', '/api/model/options'])
const ADDRESS_FIELDS = new Set(['base_url', 'api_url'])
const DEEPEST = 64

/** An address as scheme, host, port and path: no user, password, query or fragment. Anything that is not an http or
 *  https address becomes empty text. A root written without its `/` stays without it. */
function plainAddress(value: unknown): string {
  if (typeof value !== 'string') {
    return ''
  }

  let url: URL

  try {
    url = new URL(value.trim())
  } catch {
    return ''
  }

  if ((url.protocol !== 'http:' && url.protocol !== 'https:') || !url.host) {
    return ''
  }

  const path = url.pathname === '/' && !value.trim().split(/[?#]/)[0].endsWith('/') ? '' : url.pathname

  return `${url.protocol}//${url.host}${path}`
}

/** The answer with every `ADDRESS_FIELDS` value, at any depth, as its `plainAddress`; everything else as it is. */
function addressesShaped(value: unknown, depth = 0): unknown {
  if (depth > DEEPEST) {
    return null
  }

  if (Array.isArray(value)) {
    return value.map(each => addressesShaped(each, depth + 1))
  }

  if (!isRecord(value)) {
    return value
  }

  return Object.fromEntries(
    Object.entries(value).map(([field, inner]) => [field, ADDRESS_FIELDS.has(field) ? plainAddress(inner) : addressesShaped(inner, depth + 1)])
  )
}

/** What main hands the window for a call on the list: the engine's answer as it is, except `GET /api/config`, which
 *  passes only `CONFIG_FIELDS` and each app server's `mcpServerOf` (anything but an object there becomes `{}`), and
 *  the `ADDRESS_ROUTES`, whose addresses pass as `plainAddress`. */
export function apiDoorShape(request: unknown, answer: unknown): unknown {
  const asked = apiDoorAnswer(request)

  if (!asked.listed || asked.method !== 'GET' || asked.route === null) {
    return answer
  }

  if (ADDRESS_ROUTES.has(asked.route)) {
    return addressesShaped(answer)
  }

  if (asked.route !== '/api/config') {
    return answer
  }

  const kept = (shapeOf(answer, CONFIG_FIELDS) ?? {}) as Record<string, unknown>

  if (isRecord(answer) && isRecord(answer.mcp_servers)) {
    // Built with fromEntries, so a server named `__proto__` stays an entry and does not become the map's prototype.
    kept.mcp_servers = Object.fromEntries(
      Object.entries(answer.mcp_servers).flatMap(([name, entry]) => {
        const shaped = mcpServerOf(entry)

        return shaped ? [[name, shaped]] : []
      })
    )
  }

  return kept
}

/** The refusal: the one sentence the bridge's other doors give for a refused place (brief 269, ruling 3). */
export const API_DOOR_REFUSED = PLACE_BLOCKED

const recorded = new Set<string>()

/** Writes down, once per line, a call from the window that is not on the list. Never throws. */
export function recordApiDoor(request: unknown, log: (line: string) => void): void {
  try {
    const answer = apiDoorAnswer(request)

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
    // The record never stands in the way of the answer.
  }
}

/** The door, asked first by `hermes:api` (main.ts): a call not on the list is written down (`recordApiDoor`) and
 *  refused with `API_DOOR_REFUSED` before anything else happens; a call on it passes. Fails closed: a request that
 *  cannot be read is refused. */
export function askApiDoor(request: unknown, log: (line: string) => void): void {
  let listed = false

  try {
    listed = apiDoorAnswer(request).listed
  } catch {
    listed = false
  }

  if (!listed) {
    recordApiDoor(request, log)

    throw new Error(API_DOOR_REFUSED)
  }
}

/** For tests: forget what was written down. */
export function resetApiDoorRecord(): void {
  recorded.clear()
}
