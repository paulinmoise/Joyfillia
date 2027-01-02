# 403: a narrow window keeps its side and its bar

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 1: layout only
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.6 (`claude-sonnet-5-6`), medium, local, own worktree (no cloud credits)
- **Base:** `origin/main` with 397 and 402 merged (`45b04d8ec5c` or later)
- **Approach first:** no: the cause is found and the shape is below

## Goal

Below 640 px wide (a window put in a third of the screen, or in half of a small laptop's) Joyfillia loses its side and its top bar, and with a preview filling the window everything is empty: nothing is left to press. Seen on 2 January 2027 on the real app. The app lets a window go down to 400.

Today's problem: nobody is stranded in an empty window. The next change: easier, when our own fold (`shell/narrow.ts`, `ui/shell.css`) is the only one.

## What the orchestrator found (tried on the running app)

- The engine takes a "collapsible" pane out of the grid under 640 px (`layout-constants.ts:31`). The pane `sessions` in `apps/desktop/src/app/contrib/controller.tsx` is ours and holds the side **and** the bar. With `collapsible: false` there, the side stays as its rail of 102 px and the bar stays, at 700, 600 and 450.
- What then shows is the next fault: Home's three columns ("Needs you", "Workspaces", "Missions") stay side by side and run into each other; at 450 "Inbox" runs off the bar. Picture: [Home at 600](../daily/2027-01-02-home-at-600.png).

## The shape

1. `collapsible: false` on that pane, with a `JOYBOT:` comment that says why. Say in the Report what else in the engine's app reads that word for this pane (the edge overlay, "Hide" in a menu), and that nothing lost a way in.
2. Home: the three columns stand one under the other when the room for them is less than what three columns need (a width of the page's own, not of the window, if a pattern for that is already in the plugin; otherwise the number in `shell/narrow.ts` or one beside it, owned there). "Needs you" first.
3. The bar: nothing in it runs off its edge at 640, 500 and 400. Its words may go and its icons stay, in this order: the Session's title is cut first, then "Search" becomes its icon, then "Inbox" its number. Each keeps its name for a screen reader.
4. Look at the other pages of ours at 600 by reading (Session, Brain, Inbox, Loops, Roadmap, Library, Settings): name what you expect to run off, do not change it.

## Read first

- `shell/narrow.ts`, `ui/shell.css` (top), the bar's file, Home's file, their tests
- [Foundations](../../engineering/foundations.md#what-costs-time-when-forgotten)

## In scope

The files those need and their tests.

## Not in scope

Any size at or above 1360 px: nothing may look different there. `electron/` (the smallest window stays 400). The locked drawings. The add-on, the engine's folders.

## Constraints

Tests first, one commit for each of the three. No new dependency. No JavaScript measuring where CSS can do it. [The code standard](../../engineering/code-standard.md), parts 1 to 4. **One test run at a time on this computer: another worker has it. Write and commit first, then ask the orchestrator before the first run.** Never start the app.

## Skills to load

`mattpocock-skills:tdd`

## Done when

- A test that fails today: the pane is not taken out of the grid when the window is narrow.
- From `apps/desktop`: types 0; lint no error and no new warning; `pnpm exec vitest run --project ui src/plugins/joybot` passes; the contrib tests pass.
- The engine's `git diff --stat v0.23.1` prints nothing.
- On the real app, by the orchestrator: Home and a Session with a filled preview at 1690, 1298, 900, 640, 500 and 400: nothing runs off, and there is always a way back.

## Stop and report if

- the same error or failed check comes a second time
- item 1 takes away a way to show or hide the side that a person has today
- something outside the scope must be touched

## Approach

## Report

**All three items are written and pushed:** `0e472c46409` (pane), `5a6787c73a7` (Home), `28d91d808a2` (bar). Solves today's problem: by its tests; **not seen on the app**. Next change: easier (one height, `--joy-head`).

**Item 1.** `collapsible: false` on `sessions`. Read by `tree-split.tsx`, `tree-group.tsx`, `store.ts` `shownPanesInGroup`, `narrow-overlays.tsx`; no menu "Hide" reads it. Ctrl+B below 640 would have gone dead (`store/layout.ts` `revealNarrowPane`): fixed and tested. The edge overlay and its hover are gone; the side is always there. The engine's titlebar buttons in a browser host still send the overlay event; JoyBot's skin hides them.

**Item 2.** Home's page is a `@container`: three columns from 760 px of page, else stacked, "Needs you" first.

**Item 3.** Below 860 px the bar is a two-row grid; `--joy-head` is 118 px there, 78 above. The break, and every width at which words go, are in `ui/shell.css` (860 is written there as `max-width: 859px` and `min-width: 860px`).
- One difference between the break and 1360: from 860 to about 900, on a Session with tools, "Search" is its picture. By my sums the title had almost no room there.
- Rows of two: the list button is in the button row, before the tools. Buttons are 32 px in the narrowest windows (about 400 to 480). The Agent's note hides when there is no room for it.
- A page's own controls (Roadmap, Library) scroll sideways in the button row.
- The widths are sums, not measured: the test runner draws no stylesheet. Please look at 400 with a preview open first.

**Item 4, by reading, at 600 and below:** Brain runs off (a fixed 328 px column). Roadmap's five columns squeeze together. Library's two-column view squeezes the first column. Settings and Inbox hold at 600 and run off near 450. Loops' rows get crowded. Session: not judged.

**Checks run:** the new tests red (fix removed) then green. `narrow-window` + `Home`: 49 passed. `Bar.narrow` + `Bar` + `ToolPanel`: 46 passed; after an attribute-order lint fix, `Bar.narrow` + `Bar`: 25 passed. The hook's lint passes. The engine's diff prints nothing.
**Not run:** typecheck, full lint, the whole plugin set, the contrib, store and pane-shell sets.

**Surprising:** the worktree had no packages; ran the documented set-up (frozen lockfile, no new dependency). Single test files take 1 to 6 minutes on this computer just now.

## Verification

The orchestrator, 2 January 2027, `VERSION` 194 on the Owner's computer, real app.

- Home and a Session with its preview open, at 1690, 1298, 900, 860, 800, 640, 500 and 400: the side and the bar are there at every width, nothing stands over the bar. Ctrl+B at 600 hides the side and brings it back. The focus outline of a button in the bar is whole. Roadmap seen at 640 and 400.
- Changed after seeing it: between 860 and about 1,000 a Session's name was cut to "S..". The two rows now start under 1,000.
- Types 0, lint 0 errors (438 warnings), screens 219 files with 2,810 passed, build 0; after the last change the shell's 37 files, 482 passed.
- Left for a later brief: at 640 with the preview open the conversation is 100 px wide; the Roadmap's columns are squeezed under about 800. Library was not opened at a narrow width.
