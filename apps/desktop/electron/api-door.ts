import { ENGINE_ROUTES } from './api-door-routes'
import { PLACE_BLOCKED } from './fs-ipc'

// JOYBOT: brief 269. The one place that says what the app's window may ask the engine's server through its `api` door
// (`hermes:api`, main.ts). The server deletes folders, writes files, runs git and starts programs for whoever asks
// through that door (docs/engineering/the-api-door-routes.md), and a command at Low can drive the window. So the window
// may ask only what the beta's screens ask: one line per route, as the server declares it, with the caller in the
// beta's code (`src/`). A new route is a line here. A call not on the list is refused before it leaves main, and
// written down once per method and route (`askApiDoor`).

/** Method, route as the engine declares it, and the beta's caller (a file under `src/`, its line, what it is). */
export type ApiDoorLine = readonly [method: string, route: string, caller: string]

export const API_DOOR: readonly ApiDoorLine[] = [
  // Joyfillia's own screens and the SDK they use (brief 269, Approach, answer 2).
  ['GET', '/api/profiles', 'sdk/bridge.ts:45 the Agents (getProfiles)'],
  ['GET', '/api/profiles/sessions', 'sdk/index.ts:1656 the conversations of every Agent'],
  ['GET', '/api/sessions/{session_id}/mutation-snapshot', 'sdk/index.ts:1688 before a conversation is hidden'],
  ['PATCH', '/api/sessions/{session_id}', 'sdk/index.ts:1694 hiding a conversation'],
  ['GET', '/api/skills', 'sdk/bridge.ts:30 the skills (getSkills)'],
  ['PUT', '/api/skills/toggle', 'sdk/bridge.ts:32 a skill on or off (setSkillEnabled)'],
  ['GET', '/api/tools/toolsets', 'sdk/bridge.ts:37 the tools (getToolsets)'],
  ['PUT', '/api/tools/toolsets/{name}', 'sdk/bridge.ts:39 a tool on or off (setToolsetEnabled)'],
  ['GET', '/api/env', 'plugins/joybot/settings/keys.ts:198 which keys are set'],
  ['PUT', '/api/env', 'plugins/joybot/settings/keys.ts:83 a key saved: only ENV_KEY_NAMES'],
  ['DELETE', '/api/env', 'plugins/joybot/settings/keys.ts:91 a key removed: only ENV_KEY_NAMES'],
  ['POST', '/api/model/set', 'plugins/joybot/settings/keys.ts:158 an Agent\'s model'],
  ['GET', '/api/model/options', 'plugins/joybot/settings/keys.ts:181 the models to choose from'],
  ['POST', '/api/mcp/servers/{name}/auth', 'plugins/joybot/apps/client.ts:420 a connected app\'s sign-in'],
  ['GET', '/api/mcp/oauth/flows/{flow_id}', 'plugins/joybot/apps/client.ts:435 that sign-in, asked again'],
  ['DELETE', '/api/mcp/oauth/flows/{flow_id}', 'plugins/joybot/apps/client.ts:441 that sign-in, given up'],
  // The app's own shell: start-up, connection, status, updates (read, brief 269 slice 0; the record confirms).
  ['GET', '/api/status', 'app/shell/hooks/use-status-snapshot.ts:168 the status bar (getStatus)'],
  ['GET', '/api/profiles/active', 'store/profile.ts:253 the Agent open at start-up'],
  ['GET', '/api/profiles/projects/tree', 'store/projects.ts:604 the projects list'],
  ['GET', '/api/auth/me', 'store/system-actions.ts:94 whether the connection is still signed in'],
  ['GET', '/api/config', 'i18n/context.tsx:33 the language (getHermesConfigRecord)'],
  ['GET', '/api/sessions/{session_id}', 'app/contrib/hooks/remembered-session.ts:21 the conversation open last'],
  ['GET', '/api/sessions/{session_id}/messages', 'store/composer-outbox-landed.ts:55 whether a sent message landed'],
  ['GET', '/api/hermes/update/check', 'store/updates.ts:606 whether an update waits'],
  ['GET', '/api/actions/{name}/status', 'store/updates.ts:1079 how an update goes'],
  ['GET', '/api/logs', 'app/shell/gateway-menu-panel.tsx:47 the engine\'s log in its menu'],
  ['GET', '/api/local-models/hardware', 'app/shell/system-resources-statusbar.tsx:77 the computer\'s resources'],
  // Found by the record on the real app (brief 269, Verification, 29 November 2026): reads, no path, no key in clear.
  ['GET', '/api/model/info', 'app/session/hooks/use-model-controls.ts:200 the model\'s context window'],
  ['GET', '/api/config/defaults', 'app/session/hooks/use-hermes-config.ts:80 the settings\' defaults'],
  ['GET', '/api/audio/voice-live/status', 'store/voice-live.ts:37 whether live voice can start'],
  ['GET', '/api/profiles/sessions/sidebar', 'app/session/hooks/use-session-list-actions.ts:374 the conversations list'],
  ['GET', '/api/cron/jobs', 'app/session/hooks/use-session-list-actions.ts:319 the scheduled jobs list'],
  ['GET', '/api/tools/terminal/backends', 'store/terminal-backend-warning.ts:30 where commands run'],
  ['GET', '/api/sessions/{session_id}/timeline', 'components/assistant-ui/thread/timeline-index.ts:74 a conversation\'s timeline'],
  ['GET', '/api/config/schema', 'app/settings/config-settings.tsx:150 the engine\'s Settings: its fields'],
  ['GET', '/api/audio/elevenlabs/voices', 'app/settings/config-settings.tsx:201 the engine\'s Settings: voices'],
  ['GET', '/api/model/auxiliary', 'app/settings/model-settings.tsx:453 the engine\'s Settings: helper models'],
  ['GET', '/api/model/moa', 'app/settings/model-settings.tsx:454 the engine\'s Settings: model mix'],
  ['GET', '/api/delegation/routing', 'app/settings/delegation/routing-data.ts:46 the engine\'s Settings: delegation'],
  // Found by tracing every path the renderer builds to its callers (brief 269, slice 1): reads of the same kind, from
  // the session, the start-up stores and the engine's Settings tabs. No path, no address, no key in clear.
  ['GET', '/api/sessions/search', 'app/chat/sidebar/use-server-session-search.ts:37 searching conversations'],
  ['GET', '/api/sessions/{session_id}/messages/around', 'app/chat/history-window.ts:60 a conversation\'s earlier messages'],
  ['GET', '/api/cron/jobs/{job_id}/runs', 'app/chat/sidebar/cron-jobs-section.tsx:414 a scheduled job\'s runs'],
  ['GET', '/api/profiles/{name}/soul', 'app/chat/sidebar/profile-switcher.tsx:784 an Agent\'s description'],
  ['GET', '/api/model/recommended-default', 'store/onboarding.ts:458 the suggested model'],
  ['GET', '/api/providers/oauth', 'store/onboarding.ts:642 the sign-in providers'],
  ['GET', '/api/providers/oauth/{provider_id}/poll/{session_id}', 'store/onboarding.ts:1065 a provider sign-in, asked again'],
  ['GET', '/api/providers/oauth/nous/handoff', 'store/free-tier-sign-in.ts:490 the free plan\'s sign-in'],
  ['GET', '/api/providers/custom-endpoints', 'app/settings/custom-endpoints-settings.tsx:134 the engine\'s Settings: own endpoints (key shown masked)'],
  ['GET', '/api/local-models/status', 'components/assistant-ui/thread/status.tsx:93 the local model\'s state'],
  ['GET', '/api/local-models/catalog', 'store/local-setup-offer.ts:111 the local models offered'],
  ['GET', '/api/local-models/jobs', 'store/local-runtime-jobs.ts:223 local model downloads'],
  ['GET', '/api/local-models/search', 'app/settings/local-models-browse.tsx:96 the engine\'s Settings: model search'],
  ['GET', '/api/local-models/search/files', 'app/settings/local-models-browse.tsx:123 the engine\'s Settings: a model\'s files'],
  ['GET', '/api/memory', 'app/settings/memory/memory-layers.tsx:190 the engine\'s Settings: memory'],
  ['GET', '/api/memory/providers/{name}/config', 'app/settings/memory/provider-config-panel.tsx:34 the engine\'s Settings: a memory provider (secrets blank)'],
  ['GET', '/api/memory/providers/{provider}/oauth/status', 'app/settings/memory/connect.tsx:35 the engine\'s Settings: a memory sign-in'],
  ['GET', '/api/tools/computer-use/status', 'app/settings/computer-use-panel.tsx:75 the engine\'s Settings: screen control'],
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
  why?: 'key-name' | 'not-listed' | 'spelling'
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

  for (const sign of requestPath) {
    const code = sign.charCodeAt(0)

    if (code < 0x20 || code === 0x7f || sign === '\\' || sign === '#') {
      return null
    }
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

  try {
    return `/${segments.map(segment => decodeURIComponent(segment)).join('/')}`
  } catch {
    return null
  }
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
  const asked = (request && typeof request === 'object' ? request : {}) as { method?: unknown; path?: unknown; body?: unknown }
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
    return { listed: true, method, route: `${API_DOOR_PLUGIN}…` }
  }

  const route = routeOf(method, decoded)

  if (route === null || !LISTED.has(`${method} ${route}`)) {
    return { listed: false, method, route, why: 'not-listed' }
  }

  if (route === '/api/env' && !envKeyListed(method, asked.body)) {
    return { listed: false, method, route, why: 'key-name' }
  }

  return { listed: true, method, route }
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

  return answer.why === 'key-name' ? `${head} ${answer.method} ${answer.route} (a key name not on the list)` : `${head} ${answer.method} ${answer.route}`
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
