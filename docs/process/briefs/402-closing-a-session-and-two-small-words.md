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

## Verification
