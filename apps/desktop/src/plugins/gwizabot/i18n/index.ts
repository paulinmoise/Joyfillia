// Every word GwizaBot's own screens show, in one place, so another language can
// be added later by adding a folder beside `en`.
import { approvals } from './en/approvals'
import { brain } from './en/brain'
import { missionControl } from './en/missionControl'
import { settings } from './en/settings'
import { shell } from './en/shell'

export const t = { approvals, brain, missionControl, settings, shell } as const
