// The first lines of JoyBot's approval cards, as the app answers them (brief 140). Brief 166, fault 3: an install's
// card has a first line of its own, so it never reads "sending outside" for a plugin that sends nothing.
import { describe, expect, it } from 'vitest'

import {
  CANNOT_READ_CARD_MARK,
  INSTALL_CARD_MARK,
  INSTRUCTIONS_CARD_MARK,
  isJoybotCard,
  JOYBOT_CARD_MARKS,
  SEND_CARD_MARK
} from './cardMarks'

describe("JoyBot's card marks", () => {
  it("know an install's card by its own first line", () => {
    expect(INSTALL_CARD_MARK).toBe('JoyBot: installing a plugin')
    expect(JOYBOT_CARD_MARKS).toContain(INSTALL_CARD_MARK)
    expect(isJoybotCard(`${INSTALL_CARD_MARK}\nInstall the plugin cake-orders 1.0.0: look at it on the install sheet.`)).toBe(true)
  })

  it("know the card for a file Agents follow by its own first line, which never says outside", () => {
    expect(INSTRUCTIONS_CARD_MARK).toBe('JoyBot: a file Agents follow')
    expect(JOYBOT_CARD_MARKS).toContain(INSTRUCTIONS_CARD_MARK)
    expect(isJoybotCard(`${INSTRUCTIONS_CARD_MARK}\nAn Agent wants to use or change a file that Agents read as instructions`)).toBe(true)
  })

  it('know the card for a command no rule can read by its own first line, which never says it sends', () => {
    expect(CANNOT_READ_CARD_MARK).toBe('JoyBot: a command Joyfillia cannot read')
    expect(JOYBOT_CARD_MARKS).toContain(CANNOT_READ_CARD_MARK)
    expect(isJoybotCard(`${CANNOT_READ_CARD_MARK}\nRun a command Joyfillia cannot read`)).toBe(true)
  })

  it('know a send, and nothing that only looks like a mark further down', () => {
    expect(isJoybotCard(`${SEND_CARD_MARK}\nTo: a@b.example`)).toBe(true)
    expect(isJoybotCard(`A note\n${INSTALL_CARD_MARK}`)).toBe(false)
  })
})
