/**
 * JoyBot: the screens that make this fork JoyBot and not Hermes.
 *
 * The plugin adds JoyBot's pages. Its sidebar is mounted by the app shell
 * itself (`src/app/contrib/controller.tsx`), because a plugin cannot replace
 * the left pane; its design tokens are loaded from `src/styles.css`.
 */
import { COMPOSER_AREAS, type HermesPlugin, host, type RouteContribution, ROUTES_AREA } from '@hermes/plugin-sdk'

import { bindBrainApi, call } from './brain/api'
import { AsksFirst } from './chat/AsksFirst'
import { Approvals } from './screens/Approvals'
import { Brain } from './screens/Brain'
import { Mission } from './screens/Mission'
import { MissionControl } from './screens/MissionControl'
import { Settings } from './screens/Settings'
import { bindKeyCheck, bindKeysApi, type KeyCheck } from './settings/keys'
import { Welcome } from './setup/Welcome'

const HOME = '/mission-control'
const BRAIN = '/brain'
const APPROVALS = '/approvals'
/** Not `/settings`: that is Hermes's own settings page, which stays where it is. */
const SETTINGS = '/joybot-settings'
/** The first run. The sidebar sends a new Owner here from Mission Control. */
const WELCOME = '/welcome'
/** One Mission. Hermes's routes are one fixed word each, so its number follows as `?id=` (see `missionPath`). */
const MISSION = '/mission'

const plugin: HermesPlugin = {
  id: 'joybot',
  name: 'JoyBot',
  description: "JoyBot's own screens: Mission Control, the Brain and the pages that follow them.",
  register(ctx) {
    // The Brain's web API lives under this plugin's own name in the engine.
    bindBrainApi(ctx.rest)
    // An Agent's key goes to Hermes's own key store, through Hermes's own bridge.
    bindKeysApi(request => window.hermesDesktop.api(request))
    // Before a model key is kept, JoyBot's own web API asks the provider whether it knows it.
    bindKeyCheck(async key => (await call<{ result: KeyCheck }>('/keys/check', { method: 'POST', body: { provider: 'openrouter', key } })).result)

    ctx.registerMany([
      {
        id: 'mission-control',
        area: ROUTES_AREA,
        data: { path: HOME } satisfies RouteContribution,
        render: () => <MissionControl />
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
        render: () => <Approvals />
      },
      {
        id: 'joybot-settings',
        area: ROUTES_AREA,
        data: { path: SETTINGS } satisfies RouteContribution,
        render: () => <Settings />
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
      // Under the message box: how much the Agent of this conversation asks.
      {
        id: 'asks-first',
        area: COMPOSER_AREAS.bottom,
        render: () => <AsksFirst />
      }
    ])

    // The app opens on Mission Control. `/` itself stays Hermes's new-conversation
    // page, which the engine's own flows still navigate to.
    if (typeof window !== 'undefined' && ['', '#', '#/'].includes(window.location.hash)) {
      host.navigate(HOME)
    }
  }
}

export default plugin
