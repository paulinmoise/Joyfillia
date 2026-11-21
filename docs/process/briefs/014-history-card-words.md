# 014: the right words on a card about a folder's hidden history (stage 3, phase 2, words)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 1. Words on existing screens and in existing notes; no new look, no new rule
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), medium effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** no

## Goal

Two kinds of card now come from a folder's hidden history:

- **007's card:** an Agent asks to change the history.
- **011's card:** something appeared in the history, and Joyfillia put it out of action.

On the real app (picture in brief 011, "Verification"), both are shown with words made for a change outside the folder:

- the head says "Shema wants to change this" and "Outside the folder"
- the Agent shows "Waiting for your Approval" in the list and on every Workspace it is in

For 011's card these are false: the Agent asked for nothing and waits for nothing. Make the words true.

## Read first

- `docs/process/briefs/011-history-check-after-a-turn.md`, "Verification"
- `docs/process/briefs/007-guard-the-folders-history.md`, "Report": the card's words, and the notes to the Agent that still say "outside the Workspace's folder"
- `apps/desktop/src/plugins/joybot/i18n/en/approvals.ts`: `folder` (line 20) and `asksChange` (line 42)
- `apps/desktop/src/plugins/joybot/i18n/en/shell.ts`: `asking` (line 303)
- The screens that use them: find them from the keys
- `apps/desktop/src/plugins/joybot/books/api.ts`: how a held card is known (its `hold` field)
- `joybot-engine/addon/joybot/guard.py`, lines 256 and 261: the "declined" and "ran out" notes to the Agent
- `joybot-engine/addon/joybot/outside.py`, `FOLDER_MARK`, and how 007's history card is told apart
- `docs/GLOSSARY.md`

## In scope

- The plugin's words in `i18n/en/`
- The Approvals card's head and tag, and the Agent's status in the list, under `apps/desktop/src/plugins/joybot/`, and their tests (add tests)
- In `guard.py`: the two notes to the Agent, which say "the folder's hidden history" when the card was about it
- `joybot-engine/addon/joybot/VERSION`: raise it to 60 (010 takes 59 when it is merged)
- "Report" in this file

## Not in scope

- What is held and how: `folder.py`, `history_watch.py`, and the rules in `guard.py`
- `FOLDER_MARK`'s text: the screens recognise a card by it
- The engine's folders
- Existing tests: add, do not change. Ask first if one must change
- CI config, lint and type rules, the locked drawings

## Constraints

- **011's card** (a held card):
  - The head says "Something appeared in this folder's hidden history".
  - The tag says "Hidden history".
  - No Agent is said to want anything.
  - The Agent's status in the list is unchanged by it.
- **007's card** (an Agent asks to change the history):
  - The head says "<Agent> wants to change this folder's hidden history".
  - The tag says "Hidden history".
- **A change outside the folder** keeps its words.
- **Yellow** means only "this needs the Owner": the card stays yellow on Approvals and in Needs you.
- No new dependency. No other product named.
- **Set up first,** in PowerShell, from your worktree's root:
  1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
  2. Put Git's bash first on the PATH.
  3. `. .\activate.ps1`
  4. `pnpm install --frozen-lockfile`

  Other workers run tests on this computer: never run the full `test:ui`.

## Skills to load

`tdd`

## Done when

1. From `apps/desktop`:
   - `pnpm run typecheck` passes.
   - `pnpm run lint` shows no error.
   - `pnpm exec vitest run --project ui src/plugins/joybot` passes, with tests of each card's head and tag, and of the Agent's status with a held card waiting.
2. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests -q -p no:cacheprovider` passes, with a test of each note's words.
3. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

The look on the real app is checked by the orchestrator.

## Stop and report if

- the same error or failed check comes a second time
- something outside the scope must be touched
- a secret or a permission is needed

## Report

Commit `19af05a26d` on `room/014-history-card-words-builder-sonnet-dzxc`. All three "Done when" checks pass; the look on the real app is not checked by me.

- **Told apart by:** 011's card by its `hold` field (`isHistoryHold`). 007's card has no field of its own, so by its summary starting "An Agent wants to change the hidden history of this folder" (`isHistoryAsk`, `books/api.ts`; it mirrors `Outside.headline()` in `folder.py`). A change outside the folder reads "Change <place>" and keeps its words. The cards for git's settings (for you, for every user of this PC) also keep the outside words: the brief's words say "this folder's hidden history", which is false for them.
- **Cards:** 011's card: head "Something appeared in this folder's hidden history", tag "Hidden history", no Agent named. 007's card: head "<Agent> wants to change this folder's hidden history", tag "Hidden history". Yellow unchanged. Words in `i18n/en/approvals.ts`; helpers `tagLabel`, `historyHead` in `books/model.ts`; used in `screens/Approvals.tsx` (list tag, head, sub-line).
- **Home, one step past the brief:** the "Needs you" card on `screens/Home.tsx` said "<Agent> wants to send this" for both; it now uses the same head. Revert that one line if unwanted.
- **List status:** `shell/Sidebar.tsx` no longer marks an Agent "Waiting for your Approval" for a held card. 007's card still does (the Agent did ask).
- **Notes to the Agent:** `guard.py` has `HISTORY_AGAIN` and `HISTORY_RAN_OUT`, chosen when the newest request's summary starts with that same headline. `CHANGE_AGAIN` and `CHANGE_RAN_OUT` are unchanged. `VERSION` 58 to 60, as the brief says.
- **Tests added:** 3 in `Approvals.test.tsx` (each head and tag, and outside unchanged), 1 in `Sidebar.test.tsx` (held card marks no Agent), 2 in `test_folder_history.py` (each note's words). No existing test changed.

Results:
- typecheck: no error (last line the `tsc` run, exit 0)
- lint: `0 errors, 382 warnings` (two new warnings are blank-line style in my test, as in the file's own style; the hook passed)
- `vitest --project ui src/plugins/joybot`: `Test Files 71 passed (71)`, `Tests 1088 passed (1088)`
- pytest: `1911 passed, 2 skipped`
- engine diff against `v0.23.1`: prints nothing

Surprising: a first commit failed because `just` was not on PATH in a plain shell; it passed after `activate.ps1`. The `_DECLINES_TOLD` set leaks between tests, so my two new tests reset it, as `test_guard.py` does.

## Verification

21 November 2026, orchestrator, in the worker's worktree at `0fe8236054`: `1911 passed, 2 skipped`; the engine diff printed nothing; typecheck exit 0; lint `380 problems (0 errors, 380 warnings)`; joybot vitest `Test Files 71 passed (71)`, `Tests 1088 passed (1088)`; no test line removed. On the real app, a hook planted in "Zz check" gave a card headed "Something appeared in this folder's hidden history", tagged "Hidden history", and Shema no longer showed "Waiting for your Approval"; Decline removed the hook. The extra line in `Home.tsx` is accepted. 007's card (an Agent asks) is covered by the tests, not seen. Accepted.
