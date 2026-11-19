// Every word the app shows, in one place, so another language can be added
// later by adding a folder beside this one. Sample content (names, messages,
// figures) is data and lives in src/data/sample instead.
import { agentWorkspace } from './agentWorkspace'
import { approvals } from './approvals'
import { brain } from './brain'
import { missionControl } from './missionControl'
import { room } from './room'
import { settings } from './settings'
import { shell } from './shell'

export const t = { shell, missionControl, agentWorkspace, room, approvals, brain, settings } as const
