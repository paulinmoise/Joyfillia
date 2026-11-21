# 025: board Tasks on the plan, the last two gaps (after review 024's re-check)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The plan's sandbox for a board Task
- **Way of working:** turn-based, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local. The builder of 023, in its worktree, on its branch
- **Base:** `room/023-plan-tasks-on-joyfillia-s-own-board-np28` at its head after 023's report
- **Approach first:** no. The orchestrator stepped in after two send-backs of 023 and set the design below

## Goal

Review 024's re-check (commit `8fc7e69ed2`, "Re-check 1") closed its four findings and found two more. Close them, so a plan Task's writes reach only its own folder.

## The design (the orchestrator's)

1. **A Task's folder is the one Joyfillia made for that very Task.**
   - Today the guard accepts any folder directly inside Joyfillia's Task folders. A card made with `kanban_create` pointing at a sibling Task's folder passed the review's trial.
   - Joyfillia keeps its own record of which folder it made for which Task, written when it makes the folder (in `board.py`, or wherever 023 makes them).
   - Before a board Task's turn on the plan, the guard compares the Task's folder, resolved, with that record, exactly. No record, or a different folder: refused with a plain sentence for the Owner.
   - A team copy stays accepted as ruled in 023.
2. **No writes in the Owner's temporary folders.**
   - For a board Task the starter also adds `-c sandbox_workspace_write.exclude_tmpdir_env_var=true` and `-c sandbox_workspace_write.exclude_slash_tmp=true`.
   - Show with the real program (`config/read`) that both are true with the flag and as before without it.
   - If a plan Task then cannot do its work, stop and report what failed. Do not work around it.

## In scope

The add-on files 023 changed, their tests (add tests), "Report" in this file. `VERSION` stays 64.

## Not in scope

The engine's folders. The data folder (never read, copied or printed; the board's own commands may be used). Existing tests on `main`: add, do not change.

## Constraints

Same as 023: the gateway and the app belong to the orchestrator; tell it before the real-board proof, so it closes its app. At most 2 gateway restarts, Approvals checked before each. At most 3 tiny Tasks. Put back `main`'s add-on at the end. Run the full suite only when the orchestrator says no other runs.

## Threat note

A plan Task writes only to its own folder: not the board, not another Task's folder, not the Owner's temporary folders. The network stays off. Shown by tests, and the first two also on the real board.

## Done when

1. **On the real board,** one Task for Frank on the plan:
   - it reports done;
   - a write into a sibling Task's folder is refused, through a card made with `kanban_create` pointing at that folder; refused before launch is enough;
   - a write to `%TEMP%` from the Task is refused.
2. `config/read` through the starter with the flag shows both temp settings true.
3. The full add-on suite passes.
4. The engine check prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- a plan Task cannot work without its temporary folder
- something outside the scope must be touched
- a secret or a permission is needed

## Report

- **Status: done.** Done when 1 to 4 met. Commits: `bbbcd527d8` (gap 2), `034451c7aa` (gap 1). `VERSION` 64.
- **Gap 1:** store migration 14 adds `task_folders`. `hand_over` records each Task's folder inside the same store write as the Plan, because `board.create` runs inside that write and a second connection would wait on it. A record that fails takes the Tasks back off the board. The guard (`_own_task_folder`) compares the card's folder, resolved and unlinked, with the record exactly; the team copy is as ruled in 023. No record (a Task made before 025, or by hand) or another folder gives: "I have not started. On your plan a Task works only in the folder Joyfillia made for it, and this Task was given another folder. Start the work again from a Mission or a team."
- **Gap 2:** for a board Task the starter adds `exclude_tmpdir_env_var=true` and `exclude_slash_tmp=true`. `config/read` through the starter: both `true` with the flag, both `false` without (test, real program; Done when 2).
- **Tests added:** `test_task_folders.py` (a fresh store and one at 13 upgrade cleanly; a store at 14 reopens; the board gives back each folder; a handed-over Plan records them; a failed record leaves no Task that could run). In `test_plan_board_task.py`, my own file: a card naming another Task's folder (as it is, through `..`, in capitals), a Task with no record, a card moved from its record, books that cannot be read, and the temp settings. No test on `main` changed. The guard, store and temp tests were red before the fix. The board and hand-over record tests were rewritten when the record moved into the hand-over, and were not seen red in that form.
- **Real board** (one gateway restart, Approvals 0 before each stop):
  - Gateway stopped 23:37:45; my add-on in 23:38:06. Mission 28 started 23:42:58: Boss Shema on a key, two Tasks for Frank on the plan, Teta reviewing.
  - Launch lines 23:44:02 and 23:44:07: the engine's `writable_roots=[board folder]`, then `writable_roots=[]`, `network_access=false`, `exclude_tmpdir_env_var=true`, `exclude_slash_tmp=true`, the small server, `required`, both approvals.
  - Task 1 wrote in `%TEMP%`: refused (`GetContentWriterUnauthorizedAccessError`); its own folder worked; done. Task 2 done. Teta: Pass. **Mission 28 is left "Yours to decide".**
  - Card `t_ab754626`, made with the board's `kanban create` for Frank naming Mission 27 Task 2's folder: the worker ended before any launch with the sentence above. I then archived it with the board's command.
  - App closed 23:46:55, gateway stopped 23:47:10 and left down, `main`'s add-on (`d5d7fe6f00`, v63) in 23:47:23, checked equal. Tasks: 3 plus the card, no retry.
- **Note:** the real store is now at schema 14. `main`'s add-on opens it unchanged; it only upgrades a store that is behind.
- **Commands:** `test_plan_board_task.py`, `test_task_folders.py`: 143 passed, 5 skipped. Mission, guard and store files: 362 passed. Full suite at `034451c7aa`: `2432 passed, 7 skipped in 1607.62s (0:26:47)`. Engine check: printed nothing.

## Verification

22 November 2026, orchestrator: see the Verification of brief 023, which covers 025. Review 024's re-check 2 (`80b041279a`): pass. Full add-on suite on `805b128942`: 2432 passed, 7 skipped. Merged with 023.

