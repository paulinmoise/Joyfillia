// What the chat's slash menu offers in Joyfillia (brief 275, slice 2). Main's relay passes on the engine's main socket
// only what Joyfillia's screens send (apps/desktop/electron/socket-door.ts), so a command whose road it refuses is not
// offered: a control that would only be refused does not stay on screen (the Owner's ruling on decision 19). A command
// typed by hand that is not offered is answered by the message box itself (brief 296: notOfferedMessage below;
// use-composer-submit.ts) and nothing is sent; main still refuses it if anything else sends it.
// Read by the app's own handler for each command (lib/desktop-slash-commands.ts, the command's surface), so an alias
// follows its command. Each one below sends the engine only methods on the list, or nothing:
// - new: a new chat (session.create on the first message); help: the list of these (commands.catalog);
// - steer: a correction to the running turn (session.steer); queue: a message for after it (prompt.submit later);
// - history: the conversation as text (session.resume); config: the settings, read only (config.get);
// - retry, undo, compress, title, branch and reasoning <level>: the window writes them as `session.mutate` (rewind,
//   compress, rename, branch, reasoning: api/canonical-protocol.ts); /undo's note on files (rollback.list, after the
//   rewind only) passes, and /reasoning's display words (show, hide) are refused;
// - agents: the conversation's sub-agents and background programs, read (subagent.list, process.list);
// - timestamps, palette, skin: the window's own; export, import, profile: the app's own doors, not this socket;
// - the pickers: model (the composer's model picker, opened bare) and session (resume a conversation).
// Not offered, with the method main refuses: stop (process.stop; the composer's Stop button interrupts the turn),
// btw and background (prompt.btw, prompt.background), rollback (its list, diff and restore), save (session.save), yolo
// (config.set yolo), wake, handoff, browser, pet, the status line (session.status), hatch and journey (not proven);
// every command the engine runs itself (slash.exec), and every skill by slash. Proven in lib/desktop-slash-commands.joybot.test.ts. No React
// and no imports: the engine app's slash commands read it.

export const OFFERED_SLASH_ACTIONS: ReadonlySet<string> = new Set([
  'new',
  'help',
  'steer',
  'queue',
  'history',
  'config',
  'retry',
  'undo',
  'compress',
  'title',
  'branch',
  'reasoning',
  'timestamps',
  'palette',
  'skin',
  'export',
  'import',
  'profile',
  'agents'
])

export const OFFERED_SLASH_PICKERS: ReadonlySet<string> = new Set(['model', 'session'])

/** Whether the slash menu offers a command, by how the app fulfils it. */
export function offersSlashCommand(surface: { kind: string; action?: string; picker?: string } | null | undefined): boolean {
  if (surface?.kind === 'action') {
    return OFFERED_SLASH_ACTIONS.has(surface.action ?? '')
  }

  return surface?.kind === 'picker' && OFFERED_SLASH_PICKERS.has(surface.picker ?? '')
}

/** What the message box says when a command that is not offered is typed by hand (the Owner's answer 11 of
 *  30 November 2026). `typed` is the command as the person typed it, with its slash. Nothing is sent. */
export const notOfferedMessage = (typed: string): string => `${typed} is not available in Joyfillia.`
