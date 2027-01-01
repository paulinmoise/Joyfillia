# 386: a team starts in any folder, its reports hide nothing, and a long merge is waited for (review 382, S4, S5, S6, N3)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3 (a worker's words reach the Boss; a first save is made)
- **Way of working:** turn-based
- **Runs on:** Opus 5.6 (`claude-opus-5-6`), high effort, cloud (why: no Windows needed to build; the computer is held by the whole suite)
- **Base:** `origin/joint-2027-01-01` (everything built on 1 January, joined, not merged to `main` yet). "Done when" compares against it
- **Approach first:** yes: write it under "Approach" (files, slices, risks, the tests you will see fail first), push, and stop until it is approved

## Goal

Four small faults where a team meets a person. **S4:** a worker's report reaches the Boss with invisible signs kept (hidden letters, direction marks, in file names too): the Owner cannot see what the Boss reads. **S5:** "Merge into the folder" gives up after 30 seconds and says it was not done while it goes on. **S6:** a team on a folder with no history is turned away, though the ledger (21 November) says the folder gets one the first time a team needs it. **N3:** on a copy, an answer made only of Joyfillia's own lines says "The changes are in Save and share", where they are not.

Each rule has its owner: what the Boss reads, `reports.py`, by `shown.visible`, the one list of what does not show; how long a press waits, the one place the other long presses say it; the first save of a team, `teams.py` by `history.py`; the line, the component of brief 379. Does it solve today's problem; does it make the next change easier.

## Read first

- `joybot-engine/addon/joybot/reports.py` (`290-318`), `board.py:391`, `shown.py` (`visible`, `unseen_said`), `teams.py:200-260`
- `apps/desktop/src/plugins/joybot/chat/copies.ts`, and how "Merge what is done", "Save, merge and close all" and `team/api.ts` wait longer; `screens/SplitDialog.tsx:345`; brief 379's Report for the line
- `docs/decisions/ledger.md`, the rulings of 21 and 23 November on the folder's history and the Boss; `design/screens/JF-03`
- [The code standard](../../engineering/code-standard.md), parts 1 to 4
- `docs/process/briefs/382-closing-review-of-stage-3.md`, Report: the findings named here, each with its lines

## In scope

- The files above and their tests; the words that change in `i18n/en`

## Not in scope

The Boss merging or sending a worker back: ruled out on 1 January (ledger). What a merge keeps or removes (brief 384). Save and share's rows (brief 385). The engine's folders, existing tests (a test that holds the old fault is named in the Report before it is changed), CI config, "Done when", `VERSION` (the orchestrator sets it).

## Constraints

- **Ruling of the orchestrator, to build by:** the dialog that starts a team says, where the folder has no history, that Joyfillia will start one and make a first save of what is there now, before the press; the press does both and then starts the team. Nothing is started without that sentence having been on screen. A folder too large, or that cannot be kept, is refused in words, and nothing is half made.
- A report is made safe where it is put together for the Boss, once, not at each reader.
- No new layout: a line where a line stands today.
- git is run only through the add-on's own way of running it (`history._run` and its siblings): its settings are what keep a folder's own git rules from running.
- Every sentence a person reads is plain, true, in Joyfillia's words (`docs/GLOSSARY.md`), and never names git. No new dependency. The documents name no other product.

## Threat note

A worker that read a planted page writes a report the Owner cannot see whole: hidden letters that give the Boss orders, a direction mark that turns a file's name round, in the words, the file names, the worker's name, a command's output shown in its pane (brief 363: say whether it has the same fault). Real languages must stay readable: Arabic, Hebrew, Hindi, emoji. A first save of a folder that holds keys or a very large file: what does the existing first save do, and is it said.

## Your machine

A Linux sandbox. The add-on's tests need Python 3.12 or later with SQLite 3.42 or later; the screens' tests need the pinned node and pnpm, then `pnpm install --frozen-lockfile` at the root. Such tools go into your own sandbox, never into the project. Run only the test files of what you change, and `ruff`, types and lint for what you touch; the whole suite runs on Windows afterwards. A test that fails: run it on the base before you judge it. Name what only Windows or the real app can show.

## Skills to load

`agent-skills:test-driven-development`, `agent-skills:security-and-hardening` (work on if your machine lacks them)

## Done when

- New tests, each seen failing first: hidden letters and marks in every part of a report the Boss reads; a team started in a folder with no history, in an empty one, and in one that is refused, with nothing half made; the merge's wait; N3 on a copy and off one.
- `test_team_reports.py`, `test_team_api.py`, `test_history.py`, the dialog's, `copies.ts`'s and the chat's tests pass.
- `ruff check joybot-engine` is clean; for a changed screen `pnpm run typecheck` and eslint on the changed files give no error. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.
- "Report" (30 lines at most) says what was built, the two questions, what was run with counts, what was not done or not seen. Push your own branch; never `main`.

## Stop and report if

- the same error or failed check comes a second time
- the approach has to change, or something outside the scope must be touched
- a secret or a permission is needed

## Approach

## Report

## Verification
