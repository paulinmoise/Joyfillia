# 405: five small things from the walk of stage 4

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 1: what is drawn, what is said, and with whom a Session starts; no rule of the guard changes
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.6 (`claude-sonnet-5-6`), medium, local, own worktree (no cloud credits)
- **Base:** `origin/main` (add-on `VERSION` 193)
- **Approach first:** no: the shape is below. Write under "Approach" only what you find different

## Goal

Five places where the real app showed a person something untrue or something not meant for them (2 January 2027, test data). Today's problem: those five. The next change: easier, when a file's name has one place that says how it is drawn, as a Memory's words have.

## The five things

1. **A prompt from Quick actions starts with the Agent the person is with.** Standing in a Session with Con, a prompt chosen in Quick actions started one with Frank, the Workspace's first member (`prompts/usePromptActions.tsx`, `workspace.memberIds[0]`). It starts with the Agent of the Session on screen when that Agent is a member of the Workspace; otherwise the first member, as today. Use what the plugin already has for "the Session on screen"; look at how `screens/Library.tsx` picks the Agent, and use one rule for both if they differ only by accident.
2. **A file's name is drawn with its hidden signs visible.** A file named `invoice`, U+202E, `gpj.txt` shows as "invoicetxt.jpg" in Files' list and in its heading, so a text file passes for a picture. `visible` in `brain/notes.ts` owns the rule ("[U+202E]"); the cards use it. Every place in our plugin that draws a name or path of a file in a Workspace uses it: Files (list, heading, `aria-label`s, the questions), Quick actions, the panel's tabs and previews, the list of saves and what changed in them, the work rows in the chat. `git grep` for them and list in the Report what you changed and what you left. What is opened, saved, searched or sent keeps the true name.
3. **Joyfillia's own mark `.joyfillia-notes` is not listed in Files.** It is the file that says "this folder holds my notes" (`folder.py`, `NOTES_MARK`). The add-on's list (`files.py`) leaves it out, only where it is that mark: directly in the notes folder (`brain/` or the one beside it), by the rule `folder.py` already has. Nothing else is hidden. The guard, the hold and the saves still see it.
4. **While the model's company is busy the Session says it in our words.** The engine's line "⏳ Provider temporarily unavailable — retrying automatically in 5s (cycle 1/5); press Esc to stop" (`agent/turn_recovery_autorecover.py:66`) reaches the screen through `src/store/provider-wait.ts` and `components/assistant-ui/thread/status.tsx`. Say: "The model is busy. Trying again in 5 seconds." Its other lines that `providerWaitText` lets through (waiting on, no output, rate limited, overloaded, reconnect): read each in the engine and give each a plain sentence with no "provider", "cycle" or "Esc"; a line you do not know shows "Waiting for the model." The words live in our plugin's `i18n/en`; the one call outside the plugin carries a `JOYBOT:` comment. The loading bar of a local model is not touched.
5. **At Home, Quick actions says why a prompt is not found.** Saved prompts belong to a Workspace; searching for one at Home says "Nothing by that name". When nothing is found at Home, add: "Saved prompts are in their Workspace." Nothing more.

## Read first

- [Known issues](../known-issues.md), "Found on the walk of stage 4"; `joybot-engine/addon/joybot/files.py`; `brain/notes.ts:120-280`; [foundations](../../engineering/foundations.md#what-costs-time-when-forgotten)

## In scope

The files those five need, and their tests. Outside the plugin only with a `JOYBOT:` comment that says why.

## Not in scope

The engine's folders. `joybot-engine` beyond `files.py` and its test. `app/contrib/controller.tsx` and the columns of Home (brief 403 is in them). Do not raise `VERSION`: the orchestrator does at the merge. Existing tests, unless one pins a sentence named here: list each.

## Constraints

Tests first, one commit for each of the five. No new dependency. [The code standard](../../engineering/code-standard.md), parts 1 to 4. **The computer runs one test run at a time: write and commit first, then ask the orchestrator before the first run.** Never start the app.

## Skills to load

`mattpocock-skills:tdd`

## Done when

- New tests for each of the five, seen failing on the old code.
- From `apps/desktop`: `pnpm run typecheck` 0; `pnpm run lint` no more than `main`'s warnings and no error; `pnpm exec vitest run --project ui src/plugins/joybot` passes, and the test files of what you touched outside the plugin.
- From the root: `& $env:__HERMES_TEST_PYTHON -m pytest` on the files list's tests passes.
- The engine's `git diff --stat v0.23.1` prints nothing.
- On the real app, by the orchestrator: 1, 2, 3 and 5; 4 when a free model happens to be busy.

## Stop and report if

- the same error or failed check comes a second time
- something outside the scope must be touched

## Approach

## Report

(30 lines at most.)

## Verification
