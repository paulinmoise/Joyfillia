# 412: the other pages in a narrow window

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 1: layout only
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.6 (`claude-sonnet-5-6`), medium, local, own worktree (no cloud credits)
- **Base:** `origin/joint-2027-01-02-night` (`VERSION` 195; it goes to `main` after tonight's whole suite)
- **Approach first:** five lines under "Approach" (which pages, what each does when narrow), push, and go on unless the orchestrator answers

## Goal

In a window put in half or a third of the screen every page can be read and every button pressed. 403 did it for Home, the side and the bar; the others still keep columns side by side.

Today's problem: under about 500 px the Library has no room for a card, so "Add" cannot be pressed; with a preview open at 640 px the conversation is 100 px wide. The next change: a new page gets its narrow shape from the one pattern, not from a number of its own.

## Read first

- Brief 403's Report and Verification, `ui/shell.css` (top), Home's page (`@container`, 760 px), `shell/narrow.ts`
- Known issues, "Seen on the real app with 194"
- The pages: `screens/Library.tsx`, `Brain.tsx`, `BrainCards.tsx`, the Roadmap, the Inbox, Loops, Settings (AI accounts, Team, Budgets), a Mission's page, New Mission

## The shape

1. **Pages with a list and a detail beside it** (Library, Brain, Inbox, whatever you find): when the page's own width has no room for both, the detail stands under the list, or over it with a way back where the list is long. The same way on every page. A width of the page, not of the window (`@container`), as Home has it.
2. **Rows and chips** wrap; nothing runs off the edge; no page scrolls sideways. A table or a map that must be wide scrolls inside itself.
3. **The preview beside a conversation:** when the conversation would be under 360 px, the preview covers it, and closing it brings the conversation back. If the fold already has a state for that (397, 403), use it.
4. Name what the engine's own screens do that we do not own, and leave them.

## In scope

The files those need and their tests.

## Not in scope

Anything at or above 1360 px: nothing may look different there. The locked drawings. `electron/`. The add-on, the engine's folders. Words on screen.

## Constraints

Tests first, one commit for each page. No new dependency. No JavaScript measuring where CSS can do it. [The code standard](../../engineering/code-standard.md), parts 1 to 4. **The whole suite runs on this computer tonight (from about 18:00 to 23:00): write and commit, run no tests and install nothing until the orchestrator says so.** Never start the app.

## Skills to load

`mattpocock-skills:tdd`

## Done when

- From `apps/desktop`: types 0; lint no error and no new warning; `pnpm exec vitest run --project ui src/plugins/joybot` passes.
- The engine's `git diff --stat v0.23.1` prints nothing.
- On the real app, by the orchestrator: each page at 1690, 1298, 900, 640, 500 and 400: nothing runs off, every button can be reached.

## Stop and report if

- the same error or failed check comes a second time
- a page needs another design, not another width
- something outside the scope must be touched

## Approach

1. One owner, `ui/components/columns.tsx`: `Split` (columns side by side only when the page's own width has room, else stacked) and `WIDE_COLUMN` (a wrapping column never wider than its page). Page widths, by `@container`.
2. Library: detail over the list with a way back (existing word "Close"). Brain (List, Notes): columns stack. Inbox, Approvals, Settings, AI accounts, Vault, Connected apps: already wrap; lose the 340 px floor.
3. Roadmap's five columns and Loops' week scroll inside themselves; rows and chips wrap. Mission page and dialogs already fit (by reading).
4. Preview: CSS only, under 882 px of window (side 102 + panel 420 + 360) the panel takes the fold's "filled" place; closing brings the conversation back.
5. Risk: widths are sums, not seen; source-reading tests as 403's, **not run** (the night's suite), so no red step was seen.

## Report

**Written, not run: no test, types, lint or build, and nothing seen on the app.** No red step. Code ends at `652e6d191a4`. Solves today's problem: by reading. Next change: easier (`ui/components/columns.tsx`).

- **Pattern:** `Split` (side by side from 760 px of page, three columns from 960, else stacked) and `WIDE_COLUMN` (no 340 px floor).
- **Library:** under 760 the pressed item stands in the list's place; a "Close" button (existing word, new place) goes back.
- **Brain** (list, notes): columns stack. **Inbox, Approvals, Settings, AI accounts, Connected apps, Vault:** wrap without running off.
- **Roadmap, Loops' week:** scroll inside themselves. Loops' rows wrap.
- **Preview:** under 882 px of window the panel covers the conversation (the "filled" place); closing it brings it back. "Fill" then does nothing visible.
- **Left:** Mission's page and New Mission (they wrap already, by reading). The engine's own screens (its keys page, pages opened in a conversation's place) are not ours and were not judged.
- **Look at first:** 900 on the Brain's notes (stacked there); 640 and 400 with a preview open; the Roadmap at 1360 (min widths are sums: 170/238 against about 174/243).
- **Nothing at 1360 and above should change:** by sums, not seen.

**Checks:** engine diff against `v0.23.1` prints nothing. The rest **not run** (the night's suite). `lefthook` is not on PATH here, so **no commit hook ran**; imports sorted by hand. To run: `pnpm run typecheck`, `pnpm run lint`, `pnpm exec vitest run --project ui src/plugins/joybot`.

**Surprising:** the brief asks for the night's base and for merging `origin/main`; I merged it (documents only).

## Verification
