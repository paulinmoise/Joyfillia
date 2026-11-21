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

(The worker writes this. 20 lines at most.)

## Verification

(The orchestrator writes this.)
