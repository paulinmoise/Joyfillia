// The first lines the engine puts on JoyBot's approval cards (`CARD_MARKS` in
// joybot-engine/addon/joybot/outside.py). The app answers a card from its Approvals screen, and gives it only
// Approve and Decline, by these alone. No React and no imports: the engine app's approval card reads it too.

/** A send outside the Company (`CARD_MARK`). */
export const SEND_CARD_MARK = 'JoyBot: sending outside'
/** A change outside the folder of the Workspace the work is in (`FOLDER_MARK`). */
export const FOLDER_CARD_MARK = "JoyBot: outside the Workspace's folder"
/** A plugin's action that reaches nothing outside (`PLUGIN_MARK`). */
export const PLUGIN_CARD_MARK = "JoyBot: a plugin's action"
/** An Agent's publish of a copy (`PUBLISH_MARK`). */
export const PUBLISH_CARD_MARK = 'JoyBot: publishing a copy'
/** An Agent's install of a plugin (`INSTALL_MARK`): an install sends nothing, so it never reads "sending outside". */
export const INSTALL_CARD_MARK = 'JoyBot: installing a plugin'
/** An Agent's change to a file Agents follow, inside the Workspace's folder or out (`INSTRUCTIONS_MARK`, brief 318). */
export const INSTRUCTIONS_CARD_MARK = 'JoyBot: a file Agents follow'
/** A command no rule can read (`CANNOT_READ_MARK`, brief 343): it says so, never that it sends. */
export const CANNOT_READ_CARD_MARK = 'JoyBot: a command Joyfillia cannot read'

export const JOYBOT_CARD_MARKS: readonly string[] = [
  SEND_CARD_MARK,
  FOLDER_CARD_MARK,
  PLUGIN_CARD_MARK,
  PUBLISH_CARD_MARK,
  INSTALL_CARD_MARK,
  INSTRUCTIONS_CARD_MARK,
  CANNOT_READ_CARD_MARK
]

/** Whether a card's text starts with one of JoyBot's marks. */
export function isJoybotCard(text: string): boolean {
  return JOYBOT_CARD_MARKS.some(mark => text.startsWith(mark))
}
