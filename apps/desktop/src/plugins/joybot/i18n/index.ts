// Every word JoyBot's own screens show, in one place, so another language can
// be added later by adding a folder beside `en`.
import { accounts } from './en/accounts'
import { approvals } from './en/approvals'
import { brain } from './en/brain'
import { copies } from './en/copies'
import { hiring } from './en/hiring'
import { home } from './en/home'
import { inbox } from './en/inbox'
import { installSheet } from './en/installSheet'
import { library } from './en/library'
import { licence } from './en/licence'
import { loops } from './en/loops'
import { missions } from './en/missions'
import { prompts } from './en/prompts'
import { settings } from './en/settings'
import { setup } from './en/setup'
import { shell } from './en/shell'
import { store } from './en/store'
import { team } from './en/team'

export const t = {
  accounts,
  approvals,
  brain,
  copies,
  hiring,
  home,
  inbox,
  installSheet,
  library,
  licence,
  loops,
  missions,
  prompts,
  settings,
  setup,
  shell,
  store,
  team
} as const
