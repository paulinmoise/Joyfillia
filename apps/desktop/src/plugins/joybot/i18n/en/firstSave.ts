// What a person reads before a press starts a folder's history and saves what is in it. One text for every press that
// does, for the add-on does the same thing behind each (`ensure_history` in `history.py`).
export const firstSave = {
  title: 'This folder has no history yet.',
  /** `doing`: the press, as the start of the sentence. */
  note: (doing: string) =>
    `${doing} keeps one from now on, and first saves the files in it, those with keys or passwords too. It does not save what the folder’s own rules leave out, a folder with a history of its own, or Joyfillia’s notes. The history stays on this computer unless you share it.`
} as const
