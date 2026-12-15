# 336: review of the merge of a copy holding under load (brief 326, on `main`)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You change no code: you read, you run tests and small probes of your own, and you write only "Report" in this file, on your own branch cut from `main`.

- **Tier:** 3: a review of a tier 3 change (the merge into the Owner's folder, and its put-back), by a model that did not build it
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, local (the Owner's computer, Windows), own worktree. One test file at a time, never the whole suite. Tools: from the root, in PowerShell, `. .\activate.ps1` (it can sit on its venv step for minutes: wait). Never start the app.
- **Base:** `origin/main`; the work under review is on `main` since merge `531f99ff23d`: commits `cbfc520d70`, `84a99aefc4`, `4a666b7464`, `78a1b568d2`, `dbd9e03452`, and what brief 330 built on it (`long_acts.py`, the merge started on its own thread)
- **Approach first:** no

## Goal

Brief 326 changed how a worker's copy is merged into the Workspace's folder: git's list of files is brought up to date before the merge writes, and a refused merge puts back only what holds the merge's version, so a line a person typed in between stays. It was built on Linux, never run on Windows by its builder, and merged without a review by another model. Say whether it holds: **pass**, **pass with should-fix**, or **block**. A block is lost or wrong data in the Owner's folder (a typed line gone, a file left half merged with no word of it, a put-back that overwrites newer work), or a broken rule at a trust boundary of [the code standard](../../engineering/code-standard.md).

## Read first

- Brief 326, whole: `docs/process/briefs/326-the-merge-of-a-copy-holds-under-load.md`
- `joybot-engine/addon/joybot/history_copies.py`: `merge_copy`, `_holds`, `_put_back`, `changed_files`, `one_at_a_time`, `_in_use`; `dashboard/plugin_api.py` `files_of`, `_merge_now`; `long_acts.py`
- `joybot-engine/tests/test_history_copies.py`, `test_team_report_doors.py`, `test_history_plants.py` (the fence that counts git starts)
- "Left open by brief 330" at the foot of `docs/process/known-issues.md` (known and accepted: do not report it again)
- Review 286's ruling on why `history.changes` refuses a worker's copy (the ledger; `git log -S` on `_kept`)

## What to look at

- On Windows, in a scratch folder of your own: a merge refused part-way (a file held open by another program, a read-only file, a path too long, a file replaced by a folder). Is everything the merge wrote put back, and nothing else? A line typed into a file between the check and the refusal: still there? A file the merge deleted: back? A file the merge made: gone? Line ends (CRLF) and a file with no final new line: does `_holds` still know the merge's version?
- A second merge, a hidden save or a command's copy of the unsaved work arriving in the middle: does `one_at_a_time` hold per folder, across the add-on's two loads in one program, and now across brief 330's thread?
- `changed_files` and `files_of`: does the one approved line reopen what review 286 closed (a `.git` file an Agent rewrote pointing at another history)? Try it.
- A kill of the program in the middle of a merge (read the code; do not kill anything of the Owner's): what state is the folder left in, and does the next start say so?
- The Windows-only test the builder could not run (`finding_1…fails_after_writing`): run it; does it fail without the put-back?
- The code standard: rules of part 3 broken; a debt of part 5 grown; one owner for the rule.
- The tests: do they fail without the behaviour; was any weakened.

## Not in scope

Any change to code or to other documents. The engine's folders are read only. The data folders are never read. The Owner's open app and its engine are never stopped or touched.

## Done when

"Report" holds, in 40 lines at most: the verdict in the first line; each finding with its file and line, what is lost or wrong, how you showed it (command and output), and the smallest fix; what you ran and what you did not. Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed

## Report

(The worker writes this.)

## Verification

(The orchestrator writes this: what was run, the result, the date.)
