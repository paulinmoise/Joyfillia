# 385: a save can always be brought back, and so can what Undo all took away (review 382, S2, S3)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3 (it writes over a person's files)
- **Way of working:** turn-based
- **Runs on:** Opus 5.6 (`claude-opus-5-6`), high effort, cloud (why: no Windows needed to build; the computer is held by the whole suite)
- **Base:** `origin/joint-2027-01-01` (everything built on 1 January, joined, not merged to `main` yet). "Done when" compares against it
- **Approach first:** yes: write it under "Approach" (files, slices, risks, the tests you will see fail first), push, and stop until it is approved

## Goal

The panel says "A save can always be brought back", as the approved drawing JF-11 does, and no button does it. "You can bring them back" after Undo all holds only until the person leaves the view or any file changes. Make both true: in "Saved", a save can be brought back; what Undo all took away stays listed until it is brought back or the person lets it go.

The rule belongs in `history.py` (what a folder can go back to, and how nothing is lost on the way); the panel only asks it. Does it solve today's problem; does it make the next change easier.

## Read first

- `design/screens/JF-11-save-and-share.png`; `docs/plan/stage-3-design.md`, paragraph 6
- `joybot-engine/addon/joybot/history.py`: `save`, `undo_all`, `bring_back`, `_saves`, `_UNDONE`; its doors in `joybot-engine/addon/joybot/dashboard/plugin_api.py`
- `apps/desktop/src/plugins/joybot/shell/SaveAndShare.tsx`, `history.ts`, `i18n/en/shell.ts`, and brief 365's part "Copies" in the same panel (the same shape of row and question)
- [The code standard](../../engineering/code-standard.md), parts 1 to 4
- `docs/process/briefs/382-closing-review-of-stage-3.md`, Report: the findings named here, each with its lines

## In scope

- `history.py` (new functions and `bring_back`), its doors, `SaveAndShare.tsx` and the parts it is made of, their words, tests
- One proposal picture beside JF-11, in `docs/process/daily/`, at the approach: the row with its control, the question, the line for what was undone

## Not in scope

What `undo_all`, `_changes` and a copy's removal keep or delete (brief 384 changes them at the same time: do not touch those functions, call them). Going back part of a save, comparing saves, anything online. The engine's folders, existing tests (a test that holds the old fault is named in the Report before it is changed), CI config, "Done when", `VERSION` (the orchestrator sets it).

## Constraints

- **Ruling of the orchestrator, to build by:** bringing back an old save makes the folder's files as they were at that save, as changes not saved yet, on top of everything: no save is ever removed or rewritten, and the next Save keeps it. It is refused while the folder has changes not saved, with the sentence that says so. Files the history never kept are not touched. The person is asked once, in a question that says what will change (how many files) and that the newer saves stay.
- What Undo all took away: one row each, with when and how many files, "Bring them back"; kept ones are not removed by time. Say in the approach how one is let go, or that none is.
- The panel never reads a list kept only on the screen.
- `RemoveItem.tsx` is the pattern for a question that holds what it was opened about.
- git is run only through the add-on's own way of running it (`history._run` and its siblings): its settings are what keep a folder's own git rules from running.
- Every sentence a person reads is plain, true, in Joyfillia's words (`docs/GLOSSARY.md`), and never names git. No new dependency. The documents name no other product.

## Threat note

A press that writes over work is the harm. Try: a save that holds a link out of the folder or a name Windows cannot write; files in use; a file the history leaves out standing where the old save has a file or a folder; a folder now where a file was; two windows; an Agent writing while it runs; a stop half-way (what does the person see, and can they go on); an id that is not a save of this folder, a hidden ref's id, a remote's commit; a copy's folder in place of the folder.

## Your machine

A Linux sandbox. The add-on's tests need Python 3.12 or later with SQLite 3.42 or later; the screens' tests need the pinned node and pnpm, then `pnpm install --frozen-lockfile` at the root. Such tools go into your own sandbox, never into the project. Run only the test files of what you change, and `ruff`, types and lint for what you touch; the whole suite runs on Windows afterwards. A test that fails: run it on the base before you judge it. Name what only Windows or the real app can show.

## Skills to load

`agent-skills:test-driven-development`, `agent-skills:security-and-hardening` (work on if your machine lacks them)

## Done when

- New tests, each seen failing first: back to an older save and forward again, byte for byte; refused with unsaved changes; each row of the threat note that the sandbox can show; what Undo all took away listed after the panel is closed, after a save, after a second Undo all, and brought back.
- `test_history.py`, the history's door tests and the panel's tests (`SaveAndShare*.test.tsx`, `history.test.ts`) pass.
- `ruff check joybot-engine` is clean; for a changed screen `pnpm run typecheck` and eslint on the changed files give no error. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.
- "Report" (30 lines at most) says what was built, the two questions, what was run with counts, what was not done or not seen. Push your own branch; never `main`.

## Stop and report if

- the same error or failed check comes a second time
- the approach has to change, or something outside the scope must be touched
- a secret or a permission is needed

## Approach

## Report

## Verification
