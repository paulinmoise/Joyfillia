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

**Stopped before the first test run and before item 3.** Items 1 and 2 are committed: `0e472c46409`, `5a6787c73a7`. **No test, typecheck or full lint run yet** (waiting for a turn); no failing test seen yet. The commit hook's lint on the five files passed.

**Item 1.** `collapsible: false` on `sessions`. Who reads that word: `tree-split.tsx` (takes the pane out of the grid), `tree-group.tsx` and `store.ts` `shownPanesInGroup` (its tab), `narrow-overlays.tsx` (the edge overlay and its show/hide event). No menu "Hide" reads it.
- One way in would have been lost: below 640, Ctrl+B only drove the overlay (`store/layout.ts` `revealNarrowPane`), so a side closed earlier could not be reopened. Fixed with a `JOYBOT:` line there: for this pane the key works the docked side at every width. The overlay and the hover at the edge are gone; the side is now always in the grid.
- The engine's own titlebar buttons in a browser host still send the overlay event for this pane; JoyBot's skin hides them.

**Item 2.** Home's page is a `@container` (as Library, Roadmap and Mission do); the three columns are a row from 760 px of page, else one under the other, "Needs you" first. At 900 and above nothing changes.

**Item 3: cannot be built as written. Needs your call.** The bar keeps 150 px free for the window buttons, so at widths 640 / 500 / 400 its content has about 338 / 198 / 98 px. A Session with its tools has list, face, three tools, plugins, Search, Inbox: about 390 px as 40 px icons with no title at all. So one row overflows even at 640.
- A (recommended): below about 860 px of window, two rows: face and title beside the window buttons, the buttons in a full-width row under them (32 px buttons at 400, about 236 of 246 px). Also needs `ui/shell.css` (header room 78 to 118 px) and `ToolPanel.tsx` (top 90 to 130). A new look, so rule 1 may want the Owner's yes.
- B: one row, with tools, plugins and Search folded into a "More" button. Loses "the icons stay".

**Item 4, by reading only, expected at 600 and below:** Brain runs off (a fixed 328 px column). Roadmap's five columns squeeze into each other. Library's two-column view (second column at least 280 px) squeezes the first. Settings and Inbox wrap well at 600 but their 340 px column runs off near 450 and below. Loops' rows get crowded. Session: not judged by reading; look at it on the app.

**Surprising:** the worktree had no packages; I ran the documented set-up (`activate.ps1` on the development data folder's tools, `pnpm install --frozen-lockfile`). No new dependency.

## Verification
