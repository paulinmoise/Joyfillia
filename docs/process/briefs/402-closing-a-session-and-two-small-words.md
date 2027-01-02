# 402: closing a Session, and two small words

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 1: where the app lands and what it says; no rule of the guard changes
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.6 (`claude-sonnet-5-6`), medium, local, own worktree (no cloud credits)
- **Base:** `origin/main` (add-on `VERSION` 192)
- **Approach first:** no: the shape is below. Write under "Approach" only what you find different

## Goal

A person who closes the Session they are reading, who starts Joyfillia in a way it cannot run safely, or who listens to an answer, meets Joyfillia's own plain words and a page that makes sense. Seen on the real app on 2 January 2027: "Close" on the open Session lands on the engine's empty page ("JOYBOT. Drop a file path, a traceback, or a rough idea…") with the message "Archived", while our button and our list say "Close" and "Closed".

Today's problem: three places where the engine's own words come through. The next change: easier, when every way of closing goes through `landing.ts`.

## The four things

1. **Closing the open Session from the list lands in a new Session with the same Agent in the same folder**, as after "Merge into the folder" (`apps/desktop/src/plugins/joybot/landing.ts`, `closeAndLand`; brief [361](361-three-small-faults-in-a-team.md)). The line: "Closed. You find it under Closed in the list." Closing a Session that is not open moves nobody. Brief 361 found that the "did not close" path in `Sessions.tsx` never fires: make it tell the truth ("This Session could not be closed. Close it from the list." is the old sentence; from the list itself say "This Session could not be closed. Try again."). On Free a Workspace has 5 open Sessions: say in the Report what happens at the limit, before and after the close.
2. **One message, not two, and it says "Closed"**, never "Archived", wherever a person closes a Session from Joyfillia's screens. Find who sends the engine's message (`git grep` `archived:` in `apps/desktop/src`). Prefer not sending it over changing the engine's word.
3. **The start page when no safe folder can be made** (`electron/engine-client-folder.ts`, "no folder the engine could be started in safely"; known issues, "Joyfillia does not start when it is launched from a program that holds"): the page says "Joyfillia was started by a program with special Windows rights and cannot run safely that way. Close it and start it from the Start menu." "Repair install" and "Retry" do not help there: offer neither as the first button if the page can tell this case from the others. The check itself does not change by one letter.
4. **A voice conversation does not read an answer's `CHANGED:` and `SAVE:` lines aloud** (known issues; brief [379](379-an-answer-does-not-show-the-lines-joyfillia-reads.md) or `git grep "CHANGED:"`): what is spoken is what is drawn, from the one reader that already takes those lines off.

## Read first

- The three known issues named above, `landing.ts`, `Sessions.tsx`, `chat/OnACopy.tsx` (how it uses `closeAndLand`), [foundations](../../engineering/foundations.md#what-costs-time-when-forgotten)
- Words: `apps/desktop/src/plugins/joybot/i18n/en/`

## In scope

The files those four need, and their tests. Outside the plugin only with a `JOYBOT:` comment that says why.

## Not in scope

`shell/ToolPanel.tsx`, `shell/shell.css`, `use-composer-submit.ts` (brief 397 is in them). The add-on. The engine's folders. The safety check of the client folder. Existing tests, unless one pins a sentence named here: list each.

## Constraints

Tests first, one commit for each of the four. No new dependency. [The code standard](../../engineering/code-standard.md), parts 1 to 4. **The computer runs one test run at a time: write and commit first, then ask the orchestrator before the first run.** Never start the app.

## Skills to load

`mattpocock-skills:tdd`

## Done when

- New tests for each of the four, seen failing on the old code.
- From `apps/desktop`: `pnpm run typecheck` 0; `pnpm run lint` no more than `main`'s warnings and no error; `pnpm exec vitest run --project ui src/plugins/joybot` passes, and the test files of what you touched outside the plugin; the platform test of the client folder, if you touched its words.
- The engine's `git diff --stat v0.23.1` prints nothing.
- On the real app, by the orchestrator: close the open Session, close another one, at the limit of 5 too.

## Stop and report if

- the same error or failed check comes a second time
- item 3 or 4 needs a change in how something works, not in what is said
- something outside the scope must be touched

## Approach

As shaped. Items 3 and 4 change only what is said. Item 2 needs the app's own archive to accept `quiet` (four files outside the plugin, each with a `JOYBOT:` line).

## Report

(30 lines at most.)

Code at `27bf0db146`. All four items built. Nothing run on the real app.

1. "Close" on the open Session lands in a new one (same Agent, folder). Another moves nobody. Not closed: the row comes back and says "This Session could not be closed. Try again."
2. `host.archiveSession` asks the app's archive to be quiet (success and failure); every road says its own "Closed" line. A finished team not on screen shows its card only.
3. The start page: the sentence, and only "Open logs". The folder check is unchanged.
4. Voice conversation and read-replies-aloud use `inJoyfilliasWords`, the screen's reader.
- Added on the orchestrator's word: "Throw it away" under Copies lands like the strip when its Session is on screen (`OnACopy` did not handle it). `Copies` now takes the `workspace`.
- Free's limit of 5 (read in code, not run): before the close "+" is refused. Closing the open one leaves 4 and the new one makes 5. Closing another leaves 4.
- Both questions: solves today's; next change easier (closing goes through `landing.ts`; `CloseAllKeeper` still calls `closeSession` for a team not on screen).
- Strategic debt: none.

Existing tests changed: `Sessions.test.tsx` (the failure sentence), `Copies.test.tsx` (the prop, mocks, the one message), `use-composer-voice.test.tsx` (mocks).

Checks, 2 January 2027:
- New tests on the old source: `Tests 11 failed | 72 passed (83)`; the voice ones again after their mock was mended: `2 failed | 1 passed (3)`.
- `typecheck`: exit 0. `lint`: exit 0, 0 errors; changed files hold one warning, which the base has too.
- `vitest … src/plugins/joybot` + voice: `Test Files 217 passed (217)`, `Tests 2770 passed (2770)`. After a blank line in `Copies.tsx`: Copies and SaveAndShare `62 passed (62)`.
- Wider run (composer hooks, session actions, `src/sdk`, boot failure): 3 failures in `ambient-local-owner.test.tsx`, the same 3 with the base source (known on Windows). Its other failures were mine and are mended.
- Engine `git diff --stat v0.23.1`: empty. Platform tests: not run (no word in `electron/` changed).
- Early commits ran no hook (no lefthook before the install); the last one passed it.

## Verification

The orchestrator, 2 January 2027, on the Owner's computer.

- **Tests:** joined with 397 on `VERSION` 193; the counts stand in 397's Verification. Diff read: one owner (`landing.ts`); the only two callers of the app's close both say a failure themselves; the safety check of the client folder unchanged.
- **Real app:** the open Session closed: a new Session with Frank, one message, "Closed. You find it under Closed in the list." Another Session closed: nobody moved, the same message. With 5 open, the open one and another one: the same, and the new Session is given.
- **Not seen on the app:** the start page's sentence (the app was seen refusing at 07:48 with the old words), a voice conversation, "Throw it away" under Copies. By tests only.
- Merged as `45b04d8ec5c`.
