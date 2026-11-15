/**
 * GwizaBot: the screens that make this fork GwizaBot and not Hermes.
 *
 * The plugin adds GwizaBot's pages. Its sidebar is mounted by the app shell
 * itself (`src/app/contrib/controller.tsx`), because a plugin cannot replace
 * the left pane; its design tokens are loaded from `src/styles.css`.
 */
import { type HermesPlugin, host, type RouteContribution, ROUTES_AREA } from '@hermes/plugin-sdk'

import { MissionControl } from './screens/MissionControl'

const HOME = '/mission-control'

const plugin: HermesPlugin = {
  id: 'gwizabot',
  name: 'GwizaBot',
  description: "GwizaBot's own screens: Mission Control and the pages that follow it.",
  register(ctx) {
    ctx.registerMany([
      {
        id: 'mission-control',
        area: ROUTES_AREA,
        data: { path: HOME } satisfies RouteContribution,
        render: () => <MissionControl />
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
