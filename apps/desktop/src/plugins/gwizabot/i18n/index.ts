// Every word GwizaBot's own screens show, in one place, so another language can
// be added later by adding a folder beside `en`.
import { approvals } from './en/approvals'
import { brain } from './en/brain'
import { hiring } from './en/hiring'
import { missionControl } from './en/missionControl'
import { missions } from './en/missions'
import { settings } from './en/settings'
import { setup } from './en/setup'
import { shell } from './en/shell'

export const t = { approvals, brain, hiring, missionControl, missions, settings, setup, shell } as const
