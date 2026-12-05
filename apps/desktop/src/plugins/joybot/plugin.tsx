/**
 * JoyBot: the screens that make this fork JoyBot and not Hermes.
 *
 * The plugin adds JoyBot's pages. Its sidebar is mounted by the app shell
 * itself (`src/app/contrib/controller.tsx`), because a plugin cannot replace
 * the left pane; its design tokens are loaded from `src/styles.css`.
 */
import { COMPOSER_AREAS, type HermesPlugin, host, type RouteContribution, ROUTES_AREA } from '@hermes/plugin-sdk'

import { Account } from './account/Account'
import { bindAppsEngine } from './apps/client'
import { bindBrainApi, call } from './brain/api'
import { AsksFirst } from './chat/AsksFirst'
import { OnACopy } from './chat/OnACopy'
import { ReadOnlyBoxHere } from './chat/ReadOnlyBoxHere'
import { bindAgentFolders, bindGroupApprovals, bindNewConversation } from './hermes'
import { Shelf } from './plugins/Shelf'
import { bindReadOnlyBox } from './readOnly'
import { AiAccounts } from './screens/AiAccounts'
import { Brain } from './screens/Brain'
import { ConnectedApps } from './screens/ConnectedApps'
import { Home } from './screens/Home'
import { Inbox } from './screens/Inbox'
import { Library } from './screens/Library'
import { Loops } from './screens/Loops'
import { Mission } from './screens/Mission'
import { Roadmap } from './screens/Roadmap'
import { Settings } from './screens/Settings'
import { Vault } from './screens/Vault'
import { bindKeyCheck, bindKeysApi, bindKeysVault, type KeptIn, type KeyCheck } from './settings/keys'
import { Welcome } from './setup/Welcome'
import { startCommentCatch } from './shell/Comments'
import { BossStrip } from './team/BossStrip'
import { MissionCard } from './team/MissionCard'
import { startReportWatch } from './team/watchReports'

const HOME = '/home'
const BRAIN = '/brain'
/** The Inbox. Its address is still Approvals', which it replaced. */
const APPROVALS = '/approvals'
/** Not `/settings`: that is Hermes's own settings page, which stays where it is. */
const SETTINGS = '/joybot-settings'
/** The plans the Owner already pays for, and the keys. */
const AI_ACCOUNTS = '/ai-accounts'
/** The first run. The sidebar sends a new Owner here from Home. */
const WELCOME = '/welcome'
/** One Mission. Hermes's routes are one fixed word each, so its number follows as `?id=` (see `missionPath`). */
const MISSION = '/mission'
/** The Roadmap of the Workspace the list shows. */
const ROADMAP = '/roadmap'
/** The Library of ready-made things to add to a Workspace. */
const LIBRARY = '/library'
/** Your account (stage 7, phase 9): signing in to Joyfillia's online service, which is optional. */
const ACCOUNT = '/account'
/** The Plugins page (stage 6, phase 5b): what is installed, what each reaches, what Agents may do with it. */
const PLUGINS = '/plugins'
/** Loops (stage 5, phase 12b): the week's runs, a row per Loop, New Loop. */
const LOOPS = '/loops'
/** The Vault (stage 5, phase 9): keys, passwords and saved logins, by name. */
const VAULT = '/vault'
/** Connected apps (stage 5, phase 10b): the apps Agents may use, and what they may do there. */
const APPS = '/connected-apps'

const plugin: HermesPlugin = {
  id: 'joybot',
  name: 'JoyBot',
  description: "JoyBot's own screens: Home, the Brain and the pages that follow them.",
  register(ctx) {
    // Brief 195: the engine's comments on a page are caught from the start, before any message box listens.
    ctx.onDispose?.(startCommentCatch())
    // The Brain's web API lives under this plugin's own name in the engine.
    bindBrainApi(ctx.rest)
    // Brief 275, slice 3, step 3: an Agent's own chat is created in the Agent's own folder, which the add-on lists.
    bindAgentFolders()
    // Brief 296, item 4: a new conversation that would have no folder opens the Chief of Staff's chat.
    bindNewConversation()
    // Brief 282, slice 5b: a room's approval card says it is answered in Joyfillia's own window, with "Show the question".
    bindGroupApprovals()
    // Brief 275, part B (drawing JF-32): a conversation started in the home folder gets this box in place of its
    // message box, with "New Session" (readOnly.ts).
    bindReadOnlyBox(ReadOnlyBoxHere)
    // An Agent's key goes to Hermes's own key store, through Hermes's own bridge.
    bindKeysApi(request => window.hermesDesktop.api(request))
    // Stage 5, phase 10b: an app's connector goes into each allowed Agent's settings through the engine's own routes.
    bindAppsEngine(request => window.hermesDesktop.api(request))
    // Before a model key is kept, JoyBot's own web API asks the provider whether it knows it.
    bindKeyCheck(async key => (await call<{ result: KeyCheck }>('/keys/check', { method: 'POST', body: { provider: 'openrouter', key } })).result)
    // Stage 5, phase 7: once an Agent's keys are in the Vault, a typed key goes there; the add-on says which place keeps it.
    bindKeysVault({
      save: async (agent, key, value) => (await call<{ kept: KeptIn }>('/vault/keys/save', { method: 'POST', body: { agent, key, value } })).kept,
      remove: async (agent, key) => (await call<{ kept: KeptIn }>('/vault/keys/remove', { method: 'POST', body: { agent, key } })).kept,
      held: async agent => (await call<{ in_vault: string[] }>(`/vault/keys/${encodeURIComponent(agent)}`)).in_vault
    })

    ctx.registerMany([
      {
        id: 'home',
        area: ROUTES_AREA,
        data: { path: HOME } satisfies RouteContribution,
        render: () => <Home />
      },
      {
        id: 'brain',
        area: ROUTES_AREA,
        data: { path: BRAIN } satisfies RouteContribution,
        render: () => <Brain />
      },
      {
        id: 'approvals',
        area: ROUTES_AREA,
        data: { path: APPROVALS } satisfies RouteContribution,
        render: () => <Inbox />
      },
      {
        id: 'joybot-settings',
        area: ROUTES_AREA,
        data: { path: SETTINGS } satisfies RouteContribution,
        render: () => <Settings />
      },
      {
        id: 'ai-accounts',
        area: ROUTES_AREA,
        data: { path: AI_ACCOUNTS } satisfies RouteContribution,
        render: () => <AiAccounts />
      },
      {
        id: 'welcome',
        area: ROUTES_AREA,
        data: { path: WELCOME } satisfies RouteContribution,
        render: () => <Welcome />
      },
      {
        id: 'mission',
        area: ROUTES_AREA,
        data: { path: MISSION } satisfies RouteContribution,
        render: () => <Mission />
      },
      {
        id: 'roadmap',
        area: ROUTES_AREA,
        data: { path: ROADMAP } satisfies RouteContribution,
        render: () => <Roadmap />
      },
      {
        id: 'library',
        area: ROUTES_AREA,
        data: { path: LIBRARY } satisfies RouteContribution,
        render: () => <Library />
      },
      // Stage 7, phase 9 (brief 098): Your account.
      {
        id: 'account',
        area: ROUTES_AREA,
        data: { path: ACCOUNT } satisfies RouteContribution,
        render: () => <Account />
      },
      // Stage 6, phase 5b (brief 121): the Plugins page.
      {
        id: 'plugins',
        area: ROUTES_AREA,
        data: { path: PLUGINS } satisfies RouteContribution,
        render: () => <Shelf />
      },
      // Stage 5, phase 12b (brief 185): Loops.
      {
        id: 'loops',
        area: ROUTES_AREA,
        data: { path: LOOPS } satisfies RouteContribution,
        render: () => <Loops />
      },
      // Stage 5, phase 9 (brief 159): the Vault.
      {
        id: 'vault',
        area: ROUTES_AREA,
        data: { path: VAULT } satisfies RouteContribution,
        render: () => <Vault />
      },
      // Stage 5, phase 10b (brief 204): Connected apps.
      {
        id: 'connected-apps',
        area: ROUTES_AREA,
        data: { path: APPS } satisfies RouteContribution,
        render: () => <ConnectedApps />
      },
      // Under the message box: how much the Agent of this conversation asks.
      {
        id: 'asks-first',
        area: COMPOSER_AREAS.bottom,
        render: () => <AsksFirst />
      },
      // Above the message box: the split the Agent proposed opens "Split this into workers"; a team's clash card.
      {
        id: 'boss-strip',
        area: COMPOSER_AREAS.top,
        render: () => <BossStrip />
      },
      // Above the message box of a Session on its own copy: Merge into the folder, or Throw it away (brief 040).
      {
        id: 'on-a-copy',
        area: COMPOSER_AREAS.top,
        render: () => <OnACopy />
      },
      // Above the box of the Chief of Staff's conversation: a job for a team, proposed from Home (brief 040).
      {
        id: 'mission-card',
        area: COMPOSER_AREAS.top,
        render: () => <MissionCard />
      }
    ])

    // The one watcher of the teams while the app is open: the Boss acting on its workers' reports (brief 039).
    ctx.onDispose?.(startReportWatch())

    // The app opens on Home. `/` itself stays Hermes's new-conversation
    // page, which the engine's own flows still navigate to.
    if (typeof window !== 'undefined' && ['', '#', '#/'].includes(window.location.hash)) {
      host.navigate(HOME)
    }
  }
}

export default plugin
