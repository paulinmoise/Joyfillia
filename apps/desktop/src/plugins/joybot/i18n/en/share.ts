// Share to the web (drawings JF-28 and JF-28-b). The key check's sentences, and every refusal, are the
// add-on's own (`secretscan.py`, `publish.py`), shown as they come; these are the words around them.
export const share = {
  title: 'Share to the web',
  tabs: 'How to share',
  publishTab: 'Publish a copy',
  liveTab: 'Show it live',
  liveLater: 'Not available yet.',
  lead: 'A copy of this goes online, at a link anyone can open. It stays as it is until you press Update.',
  whatIsPublished: 'What is published',
  files: (files: number, size: string) => `${files} ${files === 1 ? 'file' : 'files'}, ${size}`,
  leftOut: (names: string) => `Left out, never sent: ${names}`,
  checking: 'Checking the files for keys and passwords…',
  offKeys: (count: number) => `Publish is off: ${count} ${count === 1 ? 'thing looks like a key' : 'things look like keys'}`,
  offOther: (count: number) => `Publish is off: ${count} ${count === 1 ? 'thing stands' : 'things stand'} in the way`,
  offLead: 'A key in a published copy can be read by anyone with the link.',
  /** "Looks like a key, in `config.js`, line 12": the sentence without its full stop, then where. */
  inFile: ', in ',
  line: (line: number) => `, line ${line}`,
  sameAsVault: 'The same as a key in your Vault',
  notSecret: 'This is not a secret',
  openFile: 'Open the file',
  names: 'These names cannot go on the web',
  cancel: 'Cancel',
  close: 'Close',
  publish: 'Publish',
  update: 'Update',
  takeDown: 'Take down',
  copy: 'Copy',
  copied: 'Copied',
  link: 'The link',
  takenDown: 'The copy is no longer online.',
  /** The foot, as drawn: how many links the account has of Free's limit. */
  onFree: (used: number, limit: number) => `${used} of ${limit} links on Free`,
  failed: 'Joyfillia could not do that. Try again.'
} as const
