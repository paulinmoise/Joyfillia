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

2 January 2027. **By reading only:** no test, build, type check or app was run. Faults 2 and 3 have their cause in the code. Fault 1 has not: reading narrows it, and only the real app can name it. Paths are under `apps/desktop/src/` unless said.

### 3. The false error. Cause found; very sure

- `app/chat/composer/hooks/use-composer-submit.ts`, `onComposerSubmitRequest`, the busy branch (from "A hidden note never becomes a user turn" down): words handed to the box from outside go to `current.onSteer(text)` whatever the setting says. `onSteer` without a mode is `interrupt`, so `redirectPrompt` asks `session.redirect` (`app/session/hooks/use-prompt-actions/index.ts:851` and on), the door refuses, `notifyError(err, copy.promptFailed)` shows the message, and the `.catch` queues the words. That is the whole of what was seen.
- A message typed by hand does not do this: `submitWhileBusy` in the same file reads `busyInputMode`, which the add-on sets to `queue` (`joybot-engine/addon/joybot/attach.py:318`). One road obeys the setting, the other does not. The same false error must come for every send of ours to a busy Agent (`host.composer.submit`), not only reports.
- **Fix:** the outside road obeys the same setting. `queue`, or not known yet (null): straight to the queue. `steer`: `onSteer(text, 'steer')`, which the door allows. `interrupt`: as now. One place in the engine's app, with a `JOYBOT:` line. The door, `reports.ts` and the hidden-note road stay.
- **Rejected:** hiding the message (the wrong request would still go out); making `sendReport` wait until the Boss is idle (only reports would be mended, and a claim could run out).
- **Would prove it:** the test below red first; on the real app no `session.redirect` in the door's record.

### 2. The buttons off the edge. Cause found; very sure of the cause, the widths are estimates

- `plugins/joybot/shell/ToolPanel.tsx`, the `<header>`: one row that cannot wrap, and every item but the note is `shrink-0`. The panel is `clamp(420px, 40vw, 720px)` less 18 px (`shell/Sidebar.tsx`, `--joy-right`): 658 px at 1690, 501 at 1298, never more than 702 beside the chat. The row needs about 950. So it runs over at **every** window width unless the panel is filled.
- The approved drawings never had that row. JF-01, JF-09 and JF-24: the heading holds title, note, Share and full size; the sizes stand inside the white card; One page / Board beside them (JF-24); **Comment is in the foot**. (The brief names JF-08, which is quick actions.)
- **Fix, back to the drawings:** heading: title, note, Share, full size, close. A row at the top of the card: the sizes, then One page / Board. Foot: what the Agent does, files changed, "Send a picture", "Comment". The row and the foot wrap when there is no room; nothing shrinks or hides. No new button, no new word, no menu.
- **For you to judge:** "Send a picture" and close are in no drawing. I put the picture beside Comment and leave close where it is. In One page the drawing has the sizes on the address row; that row is the engine's, so ours stands above it and costs the page about 48 px of height.
- **The narrowest window is 400 px** (`apps/desktop/electron/window-state.ts:11`). There the panel beside the chat is 402 px wide and stands about 14 px out on the left (its title, not its buttons), and a filled panel is only about 280 px, less than even the short heading needs. So the heading may wrap too. The 14 px come from the `420px` in `Sidebar.tsx`; I leave them unless a button is cut.
- **Risk:** the foot comes after the page in Tab order, and Tab may not come out of a page. Looked at first on the real app. If it does not, the two buttons go in the card's row, before the page.

### 1. The white page. Cause NOT found; what reading gives

Ruled out, or unlikely:

- Not a failed load or a blank address: both draw a card of their own over the page (`app/chat/right-rail/preview-pane.tsx`, `loadError`, `isBlankPage`). White is the page element's own `bg-white` with nothing painted in it.
- `preview-browser-frame.ts` is for the app in a browser; it is not used here. `preview-guest-offscreen.ts` only tells main about gestures and mutes; it does not touch painting.

What the code does show:

- **Every page is open twice.** The engine keeps its own live copy of each tab (`app/chat/preview-tile.tsx`, `watchPreviewTileMirror`; parked, not closed, when its Session leaves), and `plugins/joybot/ui/shell.css` hides it with `display: none`. Our panel makes a second one (`PreviewTab` in `ToolPanel.tsx`). Both write the title under the same tab id, so **the title being there does not prove that our copy loaded.**
- Going to a Session with no page closes our panel (`noPage` in `Sidebar.tsx`); coming back opens it by itself (`somethingToShow`) in the same moments as the Session changes and the engine's copy is docked again. Closing and opening by hand makes a new element when all is still. Reload keeps the same element. So the fault sits in the element made during the change, which fits all that was seen.

Guesses, in order, each with what would settle it, read from the running app before any code:

1. **Our copy loaded but is held as hidden, so it does not paint** (about 60%). Then inside it `document.visibilityState` is `hidden` or no frame is drawn, while its element has a real size.
2. **The engine's copy is part of it** (about 20%). Then, with that copy taken out by hand in a trial, the fault goes.
3. **Our element has no size, or something stands over it** (about 15%). Then its rectangle is empty, or `elementFromPoint` at its middle gives another element.
4. **Our copy never loaded** (about 5%). Then its own address or `readyState` says so.

**No fix is chosen.** I do not want to make the page again after a delay, as the terminal does (`place`, 700 ms, in `ToolPanel.tsx`): that would be the same workaround a second time. I also would not simply drop the engine's copy: Agents' tools that read and drive a page are registered by tab id, and may need it while our panel is shut.

### Order of slices

1. **Fault 3:** red test, fix, green.
2. **Fault 2:** red test, the move, green; then the widths on the real app.
3. **Fault 1, look only:** reproduce it, read the four points above, write the cause here and **stop for your yes** on the fix. Then a red test at the place the cause names. If a plain test cannot show it (jsdom paints nothing), I say so, and a repeatable check on the real app stands in its place.

### Files

- `app/chat/composer/hooks/use-composer-submit.ts` (the one engine-app change), its `use-composer-submit.joybot.test.tsx`
- `plugins/joybot/shell/ToolPanel.tsx`, and a new `ToolPanel.row.test.tsx`; existing tests unchanged
- Fault 1: unknown until slice 3. If it needs the engine's app, that is a **second** place there, which the brief makes a stop: it comes to you first.

### Tests I will see fail first

- Busy, mode `queue`: an outside send is in the queue once and `onSteer` was not called. The same with the mode unknown. Busy, mode `steer`: `onSteer` called with `steer`.
- The heading holds only Share, full size and close; the card's row holds both choices and may wrap; the foot holds picture and comment and may wrap. This guards the structure; only the real app proves the widths.

### On the real app (`D:\jf-r5`, after your word; new Sessions on a free model)

- Two Sessions, back and forth three times with the preview open, once with a page in both and once with a page in one only.
- The panel at 1690, 1298 and the narrowest window, beside the chat and filled: each button's rectangle inside the panel, and each reached by Tab.
- Two reports while the Boss works: no message, both handled once, in order.

### Left out

"2 files changed" after a save is **not** the same place: the foot counts what the Agent changed in the whole conversation (`changedFiles`, `plugins/joybot/work.ts:127`), which a save never lowers. Mending it means asking the folder's history, so a brief of its own.

### What I need from you

Yes or no to: the fix of 3; the layout of 2, with "Send a picture" in the foot; 1 as look first, then a second yes. And word when the computer is free.

## Report

2 January 2027. Real app: `D:\jf-r5`, new Sessions on the free model only. Pictures: `D:\jf-r5\kit\pics\397-*.png`.

- **Built:** fault 3: words handed to a busy Agent's box obey `display.busy_input_mode`. Fault 2: the preview's buttons stand where the drawings have them, and the rows fold. **Fault 1: not reproduced, nothing changed for it.**
- **Tests, types, lint, build:** not run by me; the orchestrator ran them on `3202f5f62b4`. I wrote the code before any test was seen to fail (the computer was held).
- **Fault 3, seen:** two reports sent while the Agent worked, with what the window posts to the engine recorded, and the old file put in for a control and taken out again:
  - with the change: `session.redirect` 0, `prompt.submit` 2, no message; both waited, then were answered once each, in order
  - old file: `session.redirect` 2, and "Prompt failed ... does not allow this from its window." on screen
  - **Not a real team:** they went through the watcher's own sender (`appReportDeps.send`), after the claim. A team needs "Allow", which is refused while the debugging port is open.
- **Fault 2, seen:** 1690, 1298 and 640 px inside, beside the chat and filled: all 10 buttons inside the panel, none covered. At 1298 and 640 beside the chat, and at 640 filled, the foot takes two rows. Tab at 1690 goes heading, card, through the page (with and without a link), foot. Not walked by Tab: the board and the narrow widths.
- **Fault 1, roads tried: 16 returns to a Session with its preview open, all painted** (window picture, and frames drawn inside the page): from Home or the Brain 4; between two Sessions, both with a page, 6; first opens after a restart 2; after 65 s minimised 1; its file saved while it was off screen 3.
  - Not tried: the window covered by another; going to a Session with no page (a closed one shows no preview, and there was no room for a third).
  - While minimised the window still called itself `visible`, so that road may not be what a person's app does.
  - Measured on a good page, to compare with a white one: ours `visible`, draws frames, its real size, itself on top, right address. The engine's second copy is there each time, 0 by 0, and draws nothing. So the two copies alone do not make the page white.
- **Files changed:** `use-composer-submit.ts` (the one engine-app place), `use-composer-submit.busy.joybot.test.tsx`, `ToolPanel.tsx`, `ToolPanel.row.test.tsx`, a comment in `ui/shell.css`
- **The standard:** owners: the box's submit hook; `ToolPanel.tsx`. Rules 4, 20, 29 (broken in order, see Tests), 32. No debt rose. Today's problem: two of three solved. Next change: easier, both roads into the box obey one setting.
- **Branch and commits:** `room/397-the-preview-and-a-second-report-i6tm`, `2b265e24440` and `3202f5f62b4`
- **Not done:** the cause of fault 1; "2 files changed" (left out, agreed)
- **Surprising:** below about 640 px the whole window is empty: no side, no bar, no panel (`397-row-400.png`). The smallest window allowed is 400. Older than this brief or not: not checked. Also, "NEXT" is still drawn over a waiting report's first word (known). No commit hook ran on the two code commits (`lefthook` was not found then; it is now).
- **Next change:** the probe for a white page is kept: `node cdp.mjs eval:397sum.js` in `D:\jf-r5\kit`, to run the moment one is seen, before closing the preview.

## Verification

The orchestrator, 2 January 2027, on the Owner's computer.

- **Tests:** the new ones, 7 failed on the old screens code and pass on the new. Joined with 402 on `VERSION` 193: types 0, lint 0 errors (438 warnings, as before), screens 217 files, 2,773 passed and 1 failed (`SignIn.test.tsx`, which this does not touch: its countdown could start after the test moved the clock; mended in the test, `34c97b2e061`; alone 5 of 5), the 14 files outside the plugin 174 passed, build 0. Engine's diff empty.
- **Pictures looked at:** the preview beside the chat at 1298, filled at 640: every button inside. The empty window below 640: real, and older than this brief (the engine folds the pane our side and bar stand in); brief 403.
- **The white page stays open** in known issues, with the probe to run when it is seen. The two reports were sent through the watcher's own sender, not by a real team: owed on a walk without the debugging port.
- Merged as `45b04d8ec5c`.
