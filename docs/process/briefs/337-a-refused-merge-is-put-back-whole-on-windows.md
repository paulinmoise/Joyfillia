# 337: a refused merge is put back whole on Windows, whatever git's line ends

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3: the merge into the Owner's folder and its put-back (the Owner's files)
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local (the Owner's computer, Windows), own worktree. One test file at a time, never the whole add-on suite (the hosted Windows run on your pushed branch judges it). Tools: from the root, in PowerShell, `. .\activate.ps1` (it can sit on its venv step for minutes: wait, never start a second copy). Never start the app. Never stop or touch the Owner's open app or its engine.
- **Base:** `origin/main`
- **Approach first:** yes, short (ten lines): how "is this file what the merge wrote" is decided, and how a file is put back. Push it and stop until it is approved

## Goal

Review [336](336-review-of-the-merge-of-a-copy-under-load.md) blocked brief 326, which is on `main`: with `core.autocrlf=true`, git's default on Windows, a merge that is refused part-way leaves the files it already wrote in the folder and names them as the person's own ("as you left it: a.txt, c.txt"), while the file that stopped it is unmerged. "Save" would then keep half a merge. The cause: `_holds` and `_put_back` in `history_copies.py` compare the file's raw bytes with git's stored version, and git wrote the file with other line ends. After this brief a refused merge leaves the folder as it was before the merge, on every line-end setting, and still keeps a line a person typed in between.

Name the one place that answers "does this file hold the merge's version" and make every caller ask it. Do not add a second comparison beside the first.

## Read first

- Review 336's "Report", whole (it has the probe that shows the fault and a suggested fix: compare what git would store, restore through git's own line-end conversion)
- Brief 326 (`docs/process/briefs/326-the-merge-of-a-copy-holds-under-load.md`) and brief 320's history of the same family of fault (`versions.py` `_same_line_ends`: CRLF, and `\r\r\n` from text-mode writing)
- `joybot-engine/addon/joybot/history_copies.py`: `merge_copy`, `_holds`, `_put_back`, `_in_use`, `one_at_a_time`; `history.py` (how git is called); `joybot-engine/tests/test_history_copies.py` and its fixture (it sets `GIT_CONFIG_NOSYSTEM=1`, which is why no test met the fault); `test_history_plants.py` (the fence that counts public calls and git starts: a new git call must be registered there)
- "Left open by brief 330" in `docs/process/known-issues.md`

## In scope

- Finding 1 of review 336, tests first: a merge of three files refused at the second (a file held open), under `core.autocrlf` `true`, `input` and `false`, with files that have LF, CRLF, mixed line ends, no final new line, and a `.gitattributes` that sets `eol`. After the refusal: every file is byte for byte what it was before the merge; a line typed into one of them between the check and the refusal is still there; a file the merge made is gone; a file the merge deleted is back. The refusal's words name as "yours" only what a person changed
- Finding 2: a file left under `*.joyfillia-check` by a program killed in `_in_use`. A merge refuses in plain words while one exists, and the words say which file and that nothing was merged; say in the Approach whether the next start can safely move it back by itself (only if nothing by the real name exists)
- The tests run with the setting given by the test itself (a repository-level `core.autocrlf`), so the hosted machine and a builder on Linux meet the same thing
- `VERSION` and its pin (`joybot-engine/tests/test_tool_lines.py`); the fence in `test_history_plants.py` for any new git call

## Not in scope

- The hidden save not taking `one_at_a_time` (a note of the review): write what it would take under "Next change"
- A kill in the middle of the merge itself (known issues, brief 330). Any screen. The engine's folders

## Constraints

- Words a person reads are plain and name no other product; a refusal says what was done and what was not
- No existing test weakened. No new dependency. Engine folders untouched
- Git is called the way `history.py` calls it (its locks, timeouts and environment); count the git starts you add, the merge is already slow under load (brief 330 measured 6.7 s for one copy)
- Proof on this computer, which is Windows with `core.autocrlf=true` in its own git settings: say so in the Report, with the real output

## Threat note (tier 3 only)

What can be lost is the Owner's own work in the folder. Roads: a put-back that overwrites a line typed after the merge began; a put-back that is skipped, so half a merge stays and is saved; a file taken for the merge's that is a person's (deleted or overwritten); a path from git's output used without being held inside the folder (`..`, an absolute path, a link that leads out); a leftover `*.joyfillia-check` an Agent plants to make merges refuse for ever or to have a file of its choosing moved over a real one. For each, the Report says closed, with the test that shows it, or open, with why.

## Skills to load

`tdd`; `diagnosing-bugs` (reproduce review 336's probe first, as a failing test)

## Done when

- The tests of "In scope" pass on this computer and failed before the fix (say which were red)
- `python -m pytest joybot-engine/tests/test_history_copies.py joybot-engine/tests/test_session_copies.py joybot-engine/tests/test_team_report_doors.py joybot-engine/tests/test_history_plants.py joybot-engine/tests/test_tool_lines.py -q -p no:cacheprovider`, one file at a time, pass; the merge tests of `test_team_api.py` (`-k "merge or clash"`) pass
- Your branch's hosted Windows run fails nothing that `main`'s run passes (read it yourself; known flakes there: `test_door`'s hand-over test, `test_stand`'s two engines, `test_secretscan`'s `hex-last`)
- The engine-untouched diff prints nothing; ruff passes on what you touched (if the commit hook says lefthook is not on the PATH, commit from the shell where `activate.ps1` ran, or run ruff by hand and say so; never `--no-verify`)
- The Report lists what you did not run

## Stop and report if

- a secret or a permission is needed
- the same error comes back a second time
- the fix needs a change to how the merge itself is done (not only to how its work is recognised and put back)

## Approach

1. **The one place:** `_as_they_are(folder, changing, merged)` in `history_copies.py` replaces `_holds`. For each path the merge touches it answers one of: `before` (the bytes it had before the merge), `merge` (the bytes git's checkout writes for the merge's version), `missing`, or `other` (a person's). `_put_back`, both its loops, and the `update-ref` put-back ask only it.
2. **Before:** just before `read-tree -m -u`, one `hash-object -w --no-filters --stdin-paths` over the regular files the merge changes or deletes keeps their exact bytes as loose objects (no line-end conversion, so LF, CRLF, mixed and no final new line all come back exactly as they were). `before` = the file's raw id now (one more `hash-object --no-filters --stdin-paths`, failure path only) equals the kept one.
3. **The merge's:** `git --attr-source=<merged tree> cat-file --filters --path=<p> <into>`: the same line-end conversion and `.gitattributes` (`eol`) checkout applies, one call per file, failure path only (`--batch --filters` gives a wrong size in its header on git 2.54, tried). `merge` = the file's bytes equal that. Links: compared by where they lead, as today.
4. **Put back:** `merge` or `missing` → the kept bytes written raw, through a temporary file and `os.replace` (never through a link); a made file that is `merge` → removed; `other` → left and named "yours"; `before` → untouched. Then `read-tree old` as today.
5. **Git starts added:** one on a merge that succeeds (the keep-the-bytes step); on a refused one, two plus one per changed file.
6. **Paths:** `_what_changes` refuses a path from git with `..`, `.`, an empty part, a leading `/`, a drive or a `.git` part (nothing merged); links out stay refused by `_in_the_way`.
7. **Finding 2:** at the start of `merge_copy`, a `*.joyfillia-check` among the folder's changes (the status read it already makes, no git start added) refuses: "A file was left at b.txt.joyfillia-check by an earlier merge that was stopped. Nothing was merged. Move it back to b.txt, or remove it, then merge again." No automatic move back: an Agent could plant one to have Joyfillia put a file of its choosing at a real name past the guard. It does not refuse merges for ever: the person removes it, and any untracked file already blocks a merge today.
8. **Slices, tests first:** (a) the three-file refusal under `autocrlf` true/input/false × LF/CRLF/mixed/no-final-newline, plus `eol` in `.gitattributes`, a made and a deleted file; refused at the second file by holding it open on Windows and by a read-only folder elsewhere; the typed-line test under `autocrlf=true`; red first. (b) the fix. (c) finding 2. (d) the path check. (e) `VERSION` 178 and its pin, the fence.
9. **Risks:** the keep-the-bytes step writes each changed file once more into `.git` (a large file costs its size; removed by git's own clean-up); attributes during checkout are read from the merged index then the folder, mine from the merged tree only: where they differ, a merged file is named "yours" (kept, not lost).
10. **Check:** "Done when" as written, one file at a time, with this computer's own `core.autocrlf=true` shown in the Report.

## Report

- **Built:** `_as_they_are` (`history_copies.py`) is the one place that answers what a file holds: `before`, `merge` (git's checkout bytes, `--attr-source=<merged> cat-file --filters`), `missing` or `other`. `_keep_bytes` stores each changed or deleted file's exact bytes just before the write; `_put_back` writes them back through a temporary file and `os.replace`, and names as "yours" only changed files it did not have to put back. A leftover `*.joyfillia-check` refuses the merge in one sentence; a path git names that is not plain (`..`, `.`, `.git`, `/`, a drive, `\`, a line break) is refused before writing (`_plain_path`, now also `_clash_paths`' rule). `get_latest` uses the same put-back. VERSION 178.
- **This computer:** Windows 11, git 2.54.0.windows.1, `git config --show-origin core.autocrlf` → `file:C:/Program Files/Git/etc/gitconfig true`. Tests set `core.autocrlf` at the folder's level; the fixture keeps `GIT_CONFIG_NOSYSTEM=1`.
- **Red before the fix** (run on `origin/main`'s code with the new test file): the reviewer's probe (`…as you left it: a.txt, c.txt`), the matrix ×3 (`false` too, through `eol`), typed-before-write under `autocrlf=true` (main named 5 untouched files the person's), the leftover check file, and the path test ×3 (with the check switched off). The two tests that patch `_as_they_are` cannot run on old code.
- **Commands run:** `test_history_copies.py` → `77 passed in 512.00s`; `test_history_plants.py` → `1229 passed, 143 skipped, 18 xfailed in 2027.36s`; `test_session_copies.py` → `28 passed in 238.86s`; `test_team_report_doors.py` → `9 passed in 180.19s`; `test_tool_lines.py` → `522 passed, 1 skipped`; `test_team_api.py -k "merge or clash"` → `19 passed, 33 deselected`; engine diff against `v0.23.1` → 0 lines; ruff by hand on the five touched files → `All checks passed!` (lefthook is not on the PATH even after `activate.ps1`: the hook printed "Can't find lefthook in PATH" and ran nothing).
- **Hosted run** 49468230324 (Windows): 18 failures; 17 are the same as `main`'s run 49450501469 (`test_door`, `test_low`, `test_low_wall`, `test_paths`, `test_plan_board_task`, `test_vault`, `test_history_unsaved`); the one more is `test_secretscan` `hex-last`, a known flake. No copy or merge test failed.
- **Git starts and time:** a merge that changes a saved file: 39 → 40 git starts (new fence count `MERGE_CHANGING_A_SAVED_FILE_CALLS`); a merge that only adds files: unchanged (39); a refused one: +2, plus one per file not as before. Three-file merge, 5 runs each, back to back, busy computer: `main` 2.34–4.13 s (median 2.56), this branch 3.03–4.30 s (median 3.24). Noisy; one git start costs well under that difference when idle.
- **Kept bytes:** loose objects in the folder's own `.git/objects`, written by `hash-object -w --no-filters`; no ref, index or save points to them, so they never appear in a save, in "Save"'s changes or in a worker's report; only `_put_back` of the same merge reads them; git's own tidy-up removes them (unreachable, after two weeks by default). A merge that succeeds leaves nothing in the folder.
- **Files changed:** `history_copies.py`, `history_online.py` (the put-back's new argument), `VERSION`, `test_history_copies.py`, `test_history_plants.py`, `test_tool_lines.py`.
- **The standard:** owner `history_copies.py`. Grep: no other comparison of a file's bytes with a git version in `history_copies.py`, `session_copies.py` or `teams.py` (left: `_one_version` reads a clash's text; `cat-file -e` checks existence). Rule 4 broken: the file grew 726 → 836 lines (debt, below). Rule 3: `history_online` still calls `_copies._put_back`/`_write` (older). Debt 15 rose slightly: two new tests patch `_as_they_are`, one calls `_what_changes`. Q1: yes, a refused merge leaves every file byte for byte on true/input/false. Q2: easier: one answer to ask, one way to write back.
- **Threat note:** typed line overwritten: closed (`test_under_autocrlf_a_line_typed_before…`, `…into_a_file_git_already_wrote…`, the 326 test). Half a merge left: closed (`test_review_336…`, `…byte_for_byte…`[true,input,false]); a file the put-back cannot write is named, never "nothing was merged" (`test_a_file_the_put_back_cannot_write…`). A person's file taken for the merge's: closed unless they wrote exactly the merge's bytes (nothing of theirs lost); where attributes differ from checkout's the file is named "yours" and kept. Paths: `..`, `.GIT`, `.` closed (`test_a_save_that_names_a_path…`); `/`, drive, `\` held by the same rule, not tested (git trees cannot hold `/`); a link out: `_in_the_way` (older test); open: a folder above a file swapped for a link between `_in_the_way` and the put-back (older, a race). Leftover `*.joyfillia-check` moved over a real file: closed, nothing moves it (`test_a_file_left_aside…`); planted to stop every merge: open, a nuisance: the words name it and deleting it lets the merge go on, and any untracked file already stops a merge.
- **Branch and commit:** `room/337-a-refused-merge-is-put-back-whole-on-ueri`, code `1c7daa74cc8`.
- **Not done / not run:** the whole add-on suite locally; the app; a real kill in `_in_use`; Linux (the read-only-folder variant of the held file runs there only). The brief was not on `main` when the orchestrator named it: I renamed my copy to its name (`efee9e72d12`).
- **Surprising:** `cat-file --batch --filters` gives the unconverted size in its header (git 2.54), so the merge's bytes are read one file at a time.
- **Next change:** debt: `history_copies.py` over rule 4; the write and put-back (`_in_use` to `_write`, ~230 lines) belong in a module of their own with public names, which also ends `history_online`'s private calls; owner: the next brief on merging; revisit with debt 15. `get_latest` should also say `_left_by_a_check`'s words (today: "unsaved changes"). The hidden save taking `one_at_a_time`: move `one_at_a_time` into `history.py` (it cannot import `history_copies`), and a hidden-save step that finds the folder busy skips that step instead of failing; tests: a step during `_in_use` records no file as removed.

### Send-back 1 (review 338), 15–16 December 2026

- **Built** (`b2367871f47`): (1) a fifth answer, `unread`: a file the put-back cannot read is named under "could not be put back", never the person's; every file is now read on its own in Python (`_raw_id`, `_holds`), so one locked file changes no other answer, and the batched `hash-object` of the put-back is gone. (2) Links: where the merge's entry is a link, a plain file is compared with the link's stored text (`core.symlinks=false`); a link that was there before is kept as `was_link` and put back as a link (`core.symlinks=true`). (3) Ceiling: bytes are kept for files up to `MOST_KEPT` = 4 MB, and 16 MB a merge; a bigger file is only hashed (about 1.5 ms a MB), put back from its last save as git writes it, and named under "could not be put back" when that is not byte for byte. (4) Words: a file holding the merge's new lines beside a person's says so ("these files hold its changes beside yours"), never "Nothing was merged"; a leftover beside its real name says to compare the two and delete the copy.
- **Ceiling, measured on this computer** (busy, git 2.54): keeping 16 MB 0.8 s, 64 MB 2.6 s, 100 MB 5.8 s; 32 MB in four new files 3.5 s, so I lowered the first choice (8 MB/32 MB) to 4 MB/16 MB: four new 4 MB files 0.7 to 1.9 s. Hashing alone: 100 MB 0.15 s.
- **Red first** (`… -k "beside_its_real_name or cannot_read or changed_link or over_the_ceiling or already_wrote"` before the code): 6 failed, each with the review's symptom ("as you left it: a/lf.txt" for the locked file and for the typed-into file, "as you left it: l" with `core.symlinks=false`, "could not be put back as they were: l" with `core.symlinks=true`, "rename it back to b.txt", `MOST_KEPT` missing). After the code: the 14 put-back tests `14 passed in 147.20s`.
- **Git starts:** a merge that works: unchanged, 40 for one that changes a saved file (the fence's `MERGE_CHANGING_A_SAVED_FILE_CALLS`), 39 for one that only adds. A refused one: one `cat-file --batch` for the kept bytes, one `cat-file` for each file that is not as before, one more for each file a person changed (to tell whether it holds the merge's lines); the batched `hash-object` is gone.
- **Commands run, this send-back:** `test_history_copies.py` → `82 passed in 633.82s`; `test_session_copies.py` → `28 passed in 376.50s`; `test_team_report_doors.py` → `9 passed in 180.66s`; `test_tool_lines.py` → `522 passed, 1 skipped in 303.24s`; `test_team_api.py -k "merge or clash"` → `19 passed, 33 deselected in 358.23s`; `test_history_plants.py` → `1229 passed, 143 skipped, 18 xfailed in 1821.99s`; ruff by hand on `history_copies.py` and `test_history_copies.py` → `All checks passed!` (lefthook is still not on the PATH: the hook printed "Can't find lefthook in PATH"). Engine-untouched diff against `v0.23.1`: 0 lines (run 16 December).
- **Hosted run** 49482416236 (Windows, `b2367871f47`): 17 failures, every one also failing in `main`'s run 49450501469 (`test_door` 3, `test_low` 6, `test_low_wall`, `test_paths`, `test_plan_board_task`, `test_vault` 4, `test_history_unsaved`); none beyond `main`'s; no copy or merge test failed.
- **The standard:** owner still `history_copies.py`, now 932 lines (726 on `main`): rule 4 broken more; the split is the orchestrator's next brief. Rule 2 held: one `_as_they_are`; `_as_git_writes` is the one place that says what git writes for a version, used by the merge's compare, the big-file put-back and the both-lines check. Two more tests patch `_as_they_are` (debt 15).
- **Not run:** the whole add-on suite locally; Linux (the read-only-folder and the link tests run there only on the hosted Linux loop, if any); a real program locking a file (the test locks it with `CreateFileW`, no sharing); files over 200 MB through a real merge; the app.
- **Next change:** `_plain_path`'s Windows quirks (a trailing dot or space, device names, `GIT~1`) are closed today by git itself and by `_in_the_way`, not by `_plain_path`: one rule per quirk would make its sentence true by itself. When a put-back cannot put a file back and a person's lines sit in another, the words still advise Undo all, which would take their lines too: the words should name that risk. On Linux `_write_file` gives a put-back file mode 0600 (review 338, note 5).

## Verification

Run by the orchestrator, 15 and 16 December 2026, on this computer (Windows, `core.autocrlf=true`) and on the hosted Windows machine.

- **First version (`1c7daa74cc8`), 15 December:** `test_history_copies.py`, `test_history_online.py`, `test_team_api.py`, `test_tool_lines.py` in a clean checkout of the branch merged with `main`: 636 passed, 1 skipped. The engine-untouched diff printed nothing.
- **Review [338](338-review-of-a-refused-merge-put-back-whole.md)** (Sonnet 5.5, a model that did not build it): pass with should-fix: a file that cannot be read and a changed link were still called the person's; the cost on big files; words. Sent back once.
- **After the send-back (`b2367871f47`), 16 December:** the same four files, same way: **641 passed, 1 skipped** in 25 minutes 34 seconds; the merge with `main` was clean; the engine-untouched diff printed nothing. Hosted run 49482416236 of that commit: the 17 names that fail on every run, none new, none of the four that come and go.
- **The diff, read by me** (`git diff 1c7daa74cc8..b2367871f47 -- joybot-engine/addon`): in scope (`history_copies.py`, `history_online.py`, the tests, VERSION and its pin); no test weakened, skipped or deleted (5 added); no dependency; no secret; no debug code. `_as_they_are` now answers `unread` and `missing` apart from the person's own change; a link is kept and compared as a link; kept bytes have a ceiling (4 MB a file, 16 MB in all), above it the file is named in the refusal's words and not said to be put back.
- **Not seen on the real app:** a merge refused part-way needs a file held open by another program at the right moment; it is proven by the tests with the system's own line-end setting and by review 338's probes, not by a picture. Not run here: `test_history_plants.py` (25 minutes; the hosted run has it and it passed).
- **The builder's Report on the send-back** came after the merge (`df130d73654`, the brief file only) and is copied in above: `test_history_plants.py` 1229 passed, 143 skipped, 18 xfailed on its computer (its claim; here that file was the hosted run's).
- **Left open:** `history_copies.py` is now above 800 lines; a brief to cut it by job (keep, compare, put back) follows. Review 338's notes stay in [known issues](../known-issues.md).

Merged into `main` 16 December 2026 as VERSION 178.

Score: done-when=2 scope=2 checks=2 proof=1 strategic=2 record=2
