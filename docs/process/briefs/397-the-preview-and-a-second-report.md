# 397: the preview stays white, its buttons run off the edge, and a second report raises a false error

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 1. Three faults a person meets, each in one place; the window's door stays as it is
- **Way of working:** turn-based
- **Runs on:** Opus 5.6 (`claude-opus-5-6`), medium, local, own worktree (the real app is here; no cloud credits)
- **Base:** `origin/main` after `VERSION` 191
- **Approach first:** yes: the cause of each, shown, before any code

## Goal

A person who comes back to a Session sees their page, can press every button of the preview, and is not told of a failure when nothing failed. All three were seen on the real app on 1 January 2027 ([known issues](../known-issues.md), "Found by the walk of 190").

1. **White page.** Open Preview in a Session, go to another Session, come back: the page's place stays white, the address is right, and the reload button does not help. Closing the preview and opening it does. The page itself is loaded (its title is there), so it is not painted, or stands behind something.
2. **Buttons off the edge.** In a window of 1690 by 908 the preview's top row ends after "Send a picture": "Comment", "Share", full size and close are out of sight. Every button must be reachable at every width the panel can have, by mouse and by keyboard.
3. **A false error.** A Boss is at work on one worker's report when a second one arrives: "Prompt failed: Joyfillia does not allow this from its window." stays on screen, and the report is queued as it should be. The app asks `session.redirect`, which the door refuses on purpose (`apps/desktop/electron/socket-door.ts`, the note on it: "Joyfillia makes it queue"). A report that finds the Boss busy must wait in the queue without asking to redirect.

## Read first

- `apps/desktop/src/plugins/joybot/shell/ToolPanel.tsx` (the header, lines 70 to 260), `shell/Bar.tsx`, `shell/PreviewBoard.tsx`
- `apps/desktop/src/app/chat/right-rail/` (`preview-browser-frame.ts`, `preview-guest-offscreen.ts`, `preview-browser-bar.tsx`): the engine's app; a change there needs a `JOYBOT:` line that says why
- `apps/desktop/src/plugins/joybot/team/reports.ts` (`ready`, `submit`), `team/watchReports.ts`; `apps/desktop/src/app/session/hooks/use-prompt-actions/index.ts` (about line 915); `apps/desktop/src/app/chat/composer/busy-submit-state.ts`
- The drawing of the preview in `design/screens/` (JF-08 and its like): what the row holds, and how it folds

## In scope

The three faults, in the files above, and their tests. Also, if it is the same place: "2 files changed" still said after a save.

## Not in scope

The "Done when" check, existing tests, CI, the engine's folders, `design/screens/`, the door's list (`session.redirect` stays refused), every file not named.

## Constraints

- Reproduce each the way a person meets it before you change a line.
- No new button and no new word, unless the row's folding needs one: then say so in the approach.
- No new dependency. [The code standard](../../engineering/code-standard.md), parts 1 to 4.
- One test run at a time on this computer: ask the orchestrator before the first, and before you start the app. A test app runs only against `D:\jf-r5`; never read its `round5.env`.

## Skills to load

`mattpocock-skills:diagnosing-bugs`, `mattpocock-skills:tdd`

## Done when

- A test for each, seen failing first. Types, lint and our screens' tests: nothing fails that passed on your base.
- Real app, with pictures: two Sessions, back and forth three times with the preview open; the top row at 1690, 1298 and the narrowest window; two reports that arrive while the Boss works, with no error message.

## Stop and report if

- the same error or failed check comes a second time
- the approach has to change, or the engine's app must change in more than one place
- a secret or a permission is needed

## Approach

## Report

## Verification
