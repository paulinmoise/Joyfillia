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

**Verdict: BLOCK.** One finding that loses no typed line but leaves the Owner's folder half merged under a false sentence, on a setting git for Windows ships with. Reviewed 15 December 2026, Sonnet 5.5, Windows, git 2.54.0.windows.1.

**1. BLOCK, certain: with `core.autocrlf=true` a merge refused part-way leaves files merged and says they are "as you left them".** `history_copies.py:427-441` (`_holds`) and `:469-486` (`_put_back`). `read-tree -m -u` (`_write`, line 509) is run through `_run`, whose `_careful` settings do not turn `core.autocrlf` off (only the hidden save does, `history.py:824`), so it writes CRLF; `_holds` compares the file's raw bytes with the LF blob, so it never matches. A file the merge wrote holds neither the old nor the merge's blob, so `_put_back` takes it for a person's and leaves it. This machine's system git config has `core.autocrlf=true` (`git config --show-origin`), so this is the Owner's default; the tests never see it because the fixture sets `GIT_CONFIG_NOSYSTEM=1` (`test_history_copies.py:28`).
- Shown (a scratch folder, global config `core.autocrlf=true`; three files changed in a copy, `_in_use` skipped, `b.txt` held open): the merge was refused with "Nothing was merged: a file changed while the merge ran, and it is as you left it: a.txt, c.txt. Save or undo it, then merge again." Afterwards `a.txt` = `a.txt after\r\n`, `c.txt` = `c.txt after\r\n`, `b.txt` = `b.txt before\n`, and `git status` = ` M a.txt`, ` M c.txt`. So: the merge's version stands in two files, the old in the third, and the word says they are the person's. "Save" (the sentence's advice) would commit a half merge as the person's own save. The same bytes mismatch makes a file the merge made (`A`) stay behind.
- Not a loss of typed work: with the same setting, a line typed between the check and the write is kept (`b.txt` CRLF, refused, still there).
- Smallest fix: `_holds` compares what git would store (`hash-object --path` with the folder's line-end setting, equal to the blob's id), and `_put_back` writes a restored file through the same conversion (`checkout-index` or `cat-file --filters`), not raw LF (today it writes LF over a CRLF file even when it does restore). Add a test with `core.autocrlf=true` in the fixture's settings, where Windows-only and where not.

**2. Should-fix, certain: a kill in `_in_use` leaves a file under another name, and the next start does not say so.** `_in_use` (`:410-424`) moves each file to `<name>.joyfillia-check` and back; a program killed between the two moves leaves `b.txt` missing and `b.txt.joyfillia-check` present. Nothing sweeps it (grep: the name is in `history_copies.py` and its test only). The next start sees a deleted file and a new one as unsaved changes; the merge then says "This folder has unsaved changes. Save or undo them first"; "Save" commits the deletion. A kill during `read-tree` leaves some files merged, no index of it, and the same advice. The kill-with-no-put-back part is already in known issues (brief 330); the `.joyfillia-check` leftover is not. Read, not run (no process killed). Fix: at the start of `merge_copy`, refuse in words when a `*.joyfillia-check` file exists, naming it.

**3. Note: a hidden save (`history.keep_unsaved`) does not take `one_at_a_time`** (`grep`: only `plugin_api.py`, `session_copies.py`, `history_online.py` and `history_copies.py` do). It reads the folder through a private index, so it cannot break the merge, but one that starts while `_in_use` has a file moved aside records that file as removed in the safety copy. Window: milliseconds; read, not run.

**4. Tests:** with `_put_back` made a no-op, `finding_1_a_merge_that_fails_after_writing_puts_the_folder_back` fails (the Windows-only test the builder could not run: it does what it should) and so does the typed-line test (wrong sentence). None was weakened that I found; but no test runs with `core.autocrlf=true`, which is how finding 1 got through.

**Held up (tried):**
- Read-only `b.txt`: merged, `b.txt after`. A line typed between check and write (LF and CRLF): refused, line kept, others untouched.
- `changed_files`: a copy's `.git` rewritten to point at another repository (its config named `core.fsmonitor=calc.exe`) and a copy whose `.git` is a folder: both refused ("This copy no longer belongs to the folder's history"), nothing run in them. Review 286 stays closed; the existing three-refusal test passes.
- `one_at_a_time`: keyed by real path, in a module shared by every load of the add-on (`sys.modules`); Save, Undo all, Bring back, the copy calls, the online calls and session copies take it; brief 330's thread starts `merge_done` through `merge_copy`, which takes it, so a second merge or a Save in that window gets the refusal in words. `long_acts` itself has one act per key, a second start is refused. Read, and the existing test at `test_history_copies.py:821` passes.
- Code standard: rule 4 (file length, 726 lines) is the debt the brief names; no new part-5 count.

**Ran:** `test_history_copies.py` whole (66 passed, Windows-only ones included, 353 s); `test_team_report_doors.py` (9 passed); my own probes in a temp folder (removed, nothing committed): CRLF clean merge (merged, CRLF files), CRLF part-way (finding 1), CRLF typed line, read-only file, the Windows put-back tests with `_put_back` neutralised, `.git` rewrites. **Not run:** `test_session_copies.py`, `test_team_api.py`, `test_history_plants.py`, the Linux loop, the whole suite, any kill, the app.


## Verification

15 December 2026, the orchestrator. The report's branch changed one file, merged. The block is taken as real on the reviewer's probe (not repeated by me): this computer has `core.autocrlf=true` and the tests' fixture hides the system's git settings. It becomes brief 337, whose first test is that probe. On `main` since 14 December (merge `531f99ff23d`); in no build.

Score: done-when=2 scope=2 checks=2 proof=1 strategic=2 record=2
