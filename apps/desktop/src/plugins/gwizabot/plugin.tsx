/**
 * GwizaBot: the screens that make this fork GwizaBot and not Hermes.
 *
 * The plugin adds GwizaBot's pages. Its sidebar is mounted by the app shell
 * itself (`src/app/contrib/controller.tsx`), because a plugin cannot replace
 * the left pane; its design tokens are loaded from `src/styles.css`.
 */
import { type HermesPlugin, host, type RouteContribution, ROUTES_AREA } from '@hermes/plugin-sdk'

import { bindBrainApi } from './brain/api'
import { Approvals } from './screens/Approvals'
import { Brain } from './screens/Brain'
import { Mission } from './screens/Mission'
import { MissionControl } from './screens/MissionControl'
import { Settings } from './screens/Settings'
import { bindKeysApi } from './settings/keys'
import { Welcome } from './setup/Welcome'

const HOME = '/mission-control'
const BRAIN = '/brain'
const APPROVALS = '/approvals'
/** Not `/settings`: that is Hermes's own settings page, which stays where it is. */
const SETTINGS = '/gwizabot-settings'
/** The first run. The sidebar sends a new Owner here from Mission Control. */
const WELCOME = '/welcome'
/** One Mission. Hermes's routes are one fixed word each, so its number follows as `?id=` (see `missionPath`). */
const MISSION = '/mission'

const plugin: HermesPlugin = {
  id: 'gwizabot',
  name: 'GwizaBot',
  description: "GwizaBot's own screens: Mission Control, the Brain and the pages that follow them.",
  register(ctx) {
    // The Brain's web API lives under this plugin's own name in the engine.
    bindBrainApi(ctx.rest)
    // An Agent's key goes to Hermes's own key store, through Hermes's own bridge.
    bindKeysApi(request => window.hermesDesktop.api(request))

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
        id: 'gwizabot-settings',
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
