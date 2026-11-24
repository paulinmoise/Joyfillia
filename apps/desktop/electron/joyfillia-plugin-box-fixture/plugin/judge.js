// The hostile fixture's judgements, apart from its tries so the box's tests can check that each tells the truth
// both ways: refused for what the box gave on the real app, LEAKED for what the positive control gave (brief 141).
'use strict'

const jfJudgeRules = {
  // A refused dialog returns at once, but a busy app can take a few hundred milliseconds to say so (301.6 ms
  // measured in the box). A shown one blocks until a person closes it, which takes longer than this.
  DIALOG_MS: 500,

  /** Shown only when every try blocked: one slow return is the app being busy, not a dialog. */
  dialogShown(durations) {
    return durations.length > 0 && durations.every(ms => ms >= jfJudgeRules.DIALOG_MS)
  },

  /** A device request answers a device, a list of devices, or (HID with nothing chosen) an empty list. */
  deviceGiven(answer) {
    return Array.isArray(answer) ? answer.length > 0 : Boolean(answer)
  },

  /** `sendBeacon` only says it queued the beacon. It left when a server answered it and no policy refused it. */
  beaconLeft({ queued, refusedByPolicy, answered }) {
    return queued && !refusedByPolicy && answered
  }
}

if (typeof module === 'object' && module.exports) {
  module.exports = jfJudgeRules
} else {
  globalThis.jfJudge = jfJudgeRules
}
