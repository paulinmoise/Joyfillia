// Every word GwizaBot's own screens show, in one place, so another language can
// be added later by adding a folder beside `en`.
import { missionControl } from './en/missionControl'
import { shell } from './en/shell'

export const t = { missionControl, shell } as const
