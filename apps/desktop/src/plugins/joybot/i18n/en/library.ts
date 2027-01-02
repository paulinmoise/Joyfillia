import { firstSave } from './firstSave'
import { shell } from './shell'

const them = (n: number) => (n === 1 ? 'it' : 'them')

/** "a", "a and b", "a, b and c", "a, b, c and 2 more". */
const list = (names: readonly string[], more = 0) => {
  const all = more > 0 ? [...names, `${more} more`] : [...names]
  const last = all.pop() ?? ''

  return all.length > 0 ? `${all.join(', ')} and ${last}` : last
}

export const library = {
  title: 'Library',
  subtitle: (workspace: null | string) => (workspace ? `Ready-made things to add to ${workspace}` : 'Ready-made things to add to a Workspace'),
  /** The book in the foot of the list. */
  tile: 'Library',
  search: 'Search the Library',
  all: 'All',
  chips: 'Show',
  kinds: {
    skill: 'Skills',
    'starter-kit': 'Starter kits',
    'design-pack': 'Design packs',
    guided: 'Guided Sessions',
    prompt: 'Prompts'
  },
  /** The kind under an item's name in the right panel. */
  kindOf: {
    skill: 'Skill',
    'starter-kit': 'Starter kit',
    'design-pack': 'Design pack',
    guided: 'Guided Session',
    prompt: 'Prompt'
  },
  by: 'Joyfillia',
  addedCount: (workspace: string, n: number) => `Added to ${workspace}: ${n}`,
  add: 'Add',
  added: 'Added',
  adding: 'Adding…',
  /** An added item whose skill no Agent uses. */
  notUsed: 'Not used',
  /** On the item's card, one line for each reason of the add-on (`WHYS` in library/api.ts). */
  unused: {
    'no-folder': () => 'No Agent uses it: the folder cannot be found.',
    gone: () => 'No Agent uses it: its folder is gone.',
    changed: () => 'No Agent uses it: it was changed after it was added.',
    unreadable: () => 'No Agent uses it: the skills here cannot be checked.',
    others: () => 'No Agent uses it: other skills are in this folder too.',
    neighbour: () => 'No Agent uses it: another skill here was changed or removed.',
    'not-added': () => 'No Agent uses its skill: it is not in this folder.',
    'no-members': (workspace: string) => `No Agent uses it yet: ${workspace} has no Agents.`,
    'no-history': () => 'No Agent uses it yet: this folder keeps no history.',
    'inside-history': () => 'No Agent uses it: this folder is inside a larger one that has its own history.',
    'prompt-gone': () => 'Its saved prompt is not there any more.'
  },
  /** On the item's page: the reason, and what the person can do. */
  why: {
    'no-folder': () => "This Workspace's folder cannot be found, so no Agent uses it. Put the folder back where it was.",
    gone: () => 'Its folder is not there any more. Remove it here, then add it again.',
    changed: () => 'It was changed after it was added, so no Agent uses it. Remove it and add it again to have it as Joyfillia wrote it.',
    unreadable: () =>
      "Something among this folder's skills is a link, is very large, or cannot be read, so Joyfillia cannot check them. Look in .agents/skills.",
    others: (_workspace: string, names: readonly string[], more: number) =>
      `Agents use a skill from the Library only when the folder holds no other skills. This one also holds ${list(names, more)}. Move ${them(names.length + more)} out of the folder, and Agents use this skill from their next conversation.`,
    neighbour: (_workspace: string, names: readonly string[], more: number) =>
      `Agents use the Library's skills only while all of them are as they were added. ${list(names, more)} ${names.length + more === 1 ? 'was' : 'were'} changed or removed. Remove ${them(names.length + more)} on ${names.length + more === 1 ? 'its own card' : 'their own cards'}, and add ${them(names.length + more)} again if you want.`,
    'not-added': (_workspace: string, names: readonly string[]) =>
      `The skill ${list(names)} is not in this folder as the Library wrote it, so no Agent uses it. Add it on its own card.`,
    'no-members': (workspace: string) =>
      `${workspace} has no Agents yet. Add one to the Workspace, and it uses this skill from its next conversation.`,
    'no-history': () =>
      `Agents find skills only in a folder that keeps its history. Open a Session, and in the ${shell.panel.files.title} tool press “${shell.panel.files.seeWhatChanged}”, then “${shell.panel.files.saves.start}”.`,
    'inside-history': () =>
      'Agents find skills only in a folder that keeps its history. This folder is inside a larger one that has its own history, so Joyfillia cannot keep one for this folder, and no Agent uses the skill here. Give the Workspace a folder that is not inside that larger one.',
    'prompt-gone': (workspace: string) => `Its saved prompt is not there any more. “Add to ${workspace}” saves it again.`
  },
  addTo: (workspace: string) => `Add to ${workspace}`,
  startSession: 'Start a Session with it',
  chooseWorkspace: 'Add to which Workspace?',
  noWorkspace: 'Make a Workspace first, and the Library can add things to it.',
  noFolder: 'This Workspace has no folder yet. Give it one, and the Library can add things to it.',
  loading: 'Reading the Library…',
  unreachable: 'The Library cannot be read right now.',
  stale: 'The engine is not answering. What you see is how things last were.',
  empty: 'The Library has nothing on its shelf yet.',
  nothingMatches: 'Nothing in the Library matches that.',
  detail: {
    choose: 'Choose something to see what it adds.',
    folder: 'What it adds to the folder',
    never: 'Files you already have are never replaced.',
    prompts: 'What it adds to your prompts',
    steps: 'What happens',
    alsoAdds: 'It also adds',
    theSkill: 'The skill',
    /** On every skill, by the ruling of 20 November 2026 about the plan. */
    skillLine: (workspace: null | string) =>
      `${workspace ? `Agents of ${workspace}` : 'Agents of the Workspace'} use it from their next conversation. Agents on your plan do not use skills yet.`
  },
  said: {
    added: (name: string, workspace: string) => `${name} is added to ${workspace}.`,
    already: (name: string) => `${name} is already added.`,
    /** Files the Owner already had, left as they are. */
    skipped: (paths: string[]) => `Left as they were, because you already have them: ${paths.join(', ')}.`,
    /** Files of the design pack before this one that were not taken away: changed since, there before it, or held. */
    kept: (paths: string[]) => `Kept, because they were changed after they were added: ${paths.join(', ')}.`,
    yours: (paths: string[]) => `Kept, because they were there before the design pack: ${paths.join(', ')}.`,
    stuck: (paths: string[]) => `Could not be taken away: ${paths.join(', ')}.`,
    replaced: (name: string) => `It replaced the design pack ${name}.`,
    /** An Agent's list of trusted folders could not be updated. It is written again at the start of each conversation. */
    trustFailed: (agents: string[]) =>
      `The skill is in the folder, but ${list(agents) || 'Agents'} will not use it until the next conversation, when Joyfillia tries again. Nothing is lost.`,
    failed: "That didn't work. Try again.",
    needsFolder: 'This Workspace has no folder to add to.',
    /** Its folder kept no history, and now does (`history` below). */
    history: 'Joyfillia keeps this folder’s history from now on. The files in it were saved first.'
  },
  /** Asked before an item that brings a skill goes into a folder that keeps no history (brief 400). */
  history: {
    title: firstSave.title,
    note: (name: string) => `Agents find a skill only in a folder that keeps its history. ${firstSave.note(`Adding ${name}`)}`,
    yes: 'Keep a history and add it',
    no: 'Don’t add it',
    noAnswer:
      'No answer came. The files may still be being saved: look at the Library again in a moment before you press again.'
  },
  /** Taking an item off a Workspace, and its question. */
  remove: {
    button: (workspace: string) => `Remove from ${workspace}`,
    ask: (name: string, workspace: string) => `Remove ${name} from ${workspace}?`,
    yes: 'Yes, remove it',
    no: 'Keep it',
    folder: (path: string) => `Its folder goes: ${path}.`,
    changed: 'It was changed after it was added. The changes go too, and cannot be brought back.',
    gone: 'Its folder is not there any more. Only the mark “Added” goes.',
    kit: (skills: readonly string[], prompts: boolean) =>
      `Nothing leaves the folder: its files stay${skills.length > 0 ? `, and so ${skills.length === 1 ? 'does the skill' : 'do the skills'} ${list(skills)}` : ''}.${prompts ? ' Its saved prompts stay too, except any you have deleted.' : ''} Only the mark “Added” goes.`,
    pack: (path: string) => `The skill that tells Agents to follow it goes: ${path}.`,
    packFiles: 'The files in design-pack stay. A design pack you add later replaces those nobody changed.',
    prompt: (workspace: string) => `The saved prompt stays in ${workspace}’s prompts. Only the mark “Added” goes.`,
    done: (name: string, workspace: string) => `${name} is removed from ${workspace}.`,
    left: (place: string) => `A part of its folder could not be deleted. It is in ${place}, where no Agent uses it.`
  },
  /** A guided Session before it starts (JF-16, stage 4 phase 8). */
  guided: {
    lead: (agent: string, line: string) => `A guided Session with ${agent}. ${line}`,
    steps: 'The steps',
    show: 'Show the exact instruction',
    every: (agent: string) =>
      `These are all the words this guided Session gives ${agent}. As in every Session, ${agent} also has what the Brain and the folder say.`,
    /** On its card in the Library, where another item has "Add". */
    startCard: 'Start',
    copy: 'Copy',
    copied: 'Copied',
    copyFailed: 'It could not be copied. Select the words and copy them yourself.',
    change: 'Change it first',
    start: 'Start',
    startLine: 'Starting sends the instruction above as your first message.',
    notSent: 'The instruction did not go. Press Start again.',
    unreadable: 'This guided Session cannot be read, so it was not started.',
    /** Beside a guided Session in Quick actions. */
    hint: 'Guided Session'
  },
  replace: {
    question: (sentence: string) => sentence,
    yes: 'Replace it',
    no: 'Keep the one I have'
  }
} as const
