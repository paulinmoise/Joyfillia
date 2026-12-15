# 338: review of a refused merge put back whole on Windows (brief 337)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You change no code: you read, you run tests and small probes of your own, and you write only "Report" in this file, on your own branch cut from `main`.

- **Tier:** 3: a review of a tier 3 change (the merge into the Owner's folder and its put-back), by a model that did not build it
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, local (the Owner's computer, Windows, `core.autocrlf=true` in its own git settings), own worktree. One test file at a time, never the whole suite, and not `test_history_plants.py` (25 minutes here; the hosted run has it). Tools: from the root, in PowerShell, `. .\activate.ps1` (it can sit on its venv step for minutes: wait). Never start the app. Never stop or touch the Owner's open app or its engine.
- **Base:** `origin/main`; the work under review is `origin/room/337-a-refused-merge-is-put-back-whole-on-ueri` (code `1c7daa74cc8`)
- **Approach first:** no

## Goal

Review 336 blocked brief 326: where git changes line ends, a merge refused part-way left the files it had written and called them the person's. Brief 337 answers it: the exact bytes of each file are kept before git writes and written back on a refusal; one function, `_as_they_are`, says what a file holds now. Say whether it may be merged: **pass**, **pass with should-fix**, or **block**. A block is lost or wrong data in the Owner's folder (a typed line gone, a file left half merged with no word of it, a put-back that overwrites newer work, a file of the person's deleted), a path that leaves the folder, or a broken rule at a trust boundary of [the code standard](../../engineering/code-standard.md).

## Read first

- The brief under review with its Approach, Threat note and Report: `git show origin/room/337-a-refused-merge-is-put-back-whole-on-ueri:docs/process/briefs/337-a-refused-merge-is-put-back-whole-on-windows.md`
- The diff: `git diff origin/main...origin/room/337-a-refused-merge-is-put-back-whole-on-ueri -- joybot-engine`
- Review [336](336-review-of-the-merge-of-a-copy-under-load.md), "Report"; the orchestrator's seven points on the approach are in the brief's Approach or Report
- [The code standard](../../engineering/code-standard.md), parts 2 and 3

## What to look at

- Run review 336's probe again on the branch (three files, the second held open, the system's own `core.autocrlf=true`, no `GIT_CONFIG_NOSYSTEM`): is the folder byte for byte as before? Then vary: `autocrlf` `input` and `false`; `.gitattributes` with `eol=crlf`, `eol=lf`, `-text`, `binary`; mixed line ends; no final new line; an empty file; a file with a byte order mark; a file of some megabytes; a name with a space, a non-ASCII letter, upper and lower case twins of one name; a file the merge deletes; a file the merge makes in a new folder (is the empty folder gone after the put-back?); a file that is a link.
- The typed line: a person changes a file after the bytes were kept and before the refusal. Is the person's newer text kept, never overwritten by the kept bytes? And a person's change to a file the merge had already written?
- The put-back that cannot write (the file still held open): do the words name it, and is nothing said to be untouched that was touched?
- Where the kept bytes live: can they show in "Save"'s list, a worker's report, the folder's history, or be read back by anything else; do they pile up (a merge refused a hundred times)?
- A leftover `*.joyfillia-check`: the refusal's words; an Agent planting one; one whose real name also exists; one in a subfolder; upper case.
- Paths from git: `..`, `.`, `.GIT`, a drive letter, a leading slash or backslash, a trailing dot or space (Windows drops them), an alternate data stream (`a.txt:x`), a reserved name (`NUL`, `CON`), a short name (`GIT~1`). Each refused before anything is written?
- `get_latest` now uses the same put-back: is its behaviour changed for a person in any way the brief does not say?
- Speed: the added git starts (39 to 40) and the time of a three-file merge; anything that grows with the number of files beyond one call per changed file on a refusal?
- The tests: do they fail without the behaviour; was any weakened; do they give the line-end setting themselves.
- The code standard: `history_copies.py` grew to 836 lines (the builder says so): is the rule itself in one place?

## Not in scope

Any change to code or to other documents. The engine's folders are read only. The data folders are never read. What "Left open by brief 330" and the section on review 336 in `docs/process/known-issues.md` already list.

## Done when

"Report" holds, in 40 lines at most: the verdict in the first line; each finding with its file and line, what is lost or wrong, how you showed it (command and output), and the smallest fix; what you ran and what you did not. Pushed on your own branch. Probes are made in a scratch folder outside the worktree and deleted.

## Stop and report if

- a secret or a permission is needed

## Report

**Verdict: PASS WITH SHOULD-FIX.** Reviewed 15 December 2026, Sonnet 5.5, Windows 11, git 2.54.0.windows.1, system `core.autocrlf=true` and `core.symlinks=false` (`git config --show-origin`, `C:/Program Files/Git/etc/gitconfig`). Code `1c7daa74cc8`. No lost typed line, no file of the person's deleted, no path out of the folder. Review 336's block is closed.

**Held up (ran, real merges, system git settings, no `GIT_CONFIG_NOSYSTEM`, a file held open at git's write):**
- 336's probe (three files, second held): folder byte for byte as before, `git status` clean, HEAD unchanged. Same under `autocrlf` true, input, false.
- A twelve-file set (LF, CRLF, mixed, no final new line, lone CR, empty, becomes-empty, BOM, 3.6 MB, space and non-ASCII names, a file the merge removes, one made in a new folder) × `autocrlf` true/input/false × `.gitattributes` `eol=crlf`, `eol=lf`, `-text`, `binary`, `text=auto`: all identical to before, new folder gone (no empty folder left).
- Typed line after the check (LF, CRLF), typed into a file git had written: kept, only that file named. A file deleted by the person after the check is not a put-back matter (the merge writes it; nothing lost, last save has it).
- Tests: the 12 new or changed tests pass here (`test_history_copies.py -k ...`, 91 s). With `_put_back` made a no-op, 8 of 8 targeted tests fail; with `_keep_bytes` made a no-op, 5 fail, 2 pass. Fence: `test_history_plants.py -k git_calls_of_a_merge` passes (40 starts). No test weakened found; the fixture still has `GIT_CONFIG_NOSYSTEM=1` but each test sets `core.autocrlf` itself.
- Leftover `*.joyfillia-check`: real name gone, planted with the real name present, in a subfolder: all refused in the one sentence, folder untouched. Upper case falls to the old "unsaved changes" words. A real `_in_use` refusal leaves no aside file.
- Paths: case twin `README.md` beside `readme.md` is refused by `_in_the_way` (`lexists` sees the alias). `readme.md.` and `readme.md ` never reach the merge (the copy's own save drops them). Plain git on this machine refuses `.git.`, `.git `, `GIT~1`, `NUL`, `con.txt`, `AUX`, `a.txt:x`, `.GIT`, and `a.txt.` (it names `a.txt`). Nothing was written in any case.
- Kept bytes: loose objects, no ref; `merge_copy`/`get_latest` share `_write`; repeated refusals of the same bytes store one object. Nothing in `history*.py` lists unreachable objects.

**1. SHOULD-FIX, certain: a changed link, with `core.symlinks=false` (this machine's setting), is left merged and called the person's.** `history_copies.py` `_as_they_are`, the line `if version is None or one["into_mode"] == _LINK: continue` (about 507). Git then writes the link as a plain file holding its target; it can never equal "other" → `merge`. Shown (scratch folder; copy changes `a.txt`, `b.txt`, and adds or changes a mode 120000 entry `l`; `b.txt` held): "Nothing was merged: a file changed while the merge ran, and it is as you left it: l. Save or undo it" and `l` = `new-target.txt` (`?? l` for an added one, `M l` for a changed one). The same false sentence as 336's finding 1, for one file. With `core.symlinks=true`, a changed link comes back as a plain file with the old target (`T l`, because `_write_file` writes `blob` text; the words say honestly "could not be put back... Undo all"). Rare on Windows (needs a link in the saved history). Smallest fix: when `into_mode` is a link and the path is a plain file, compare its bytes with `cat-file blob <into>` (and the old blob for `before`); or refuse such a merge up front in `_what_changes`/`_in_the_way` with plain words.

**2. SHOULD-FIX, certain: a file the put-back cannot read is called the person's.** `_as_they_are`, the raw hash call (`check=False`) and the `open()` in the `merge` test. An exclusive lock (a program with no sharing, usual on Windows) on a file git wrote makes it unreadable → `other`. Shown: `a.txt` merge-written then exclusively locked (`CreateFileW` share 0) at put-back; `b.txt` held: "Nothing was merged: a file changed while the merge ran, and it is as you left it: a.txt" with `a.txt` = `a after` (merged, `M a.txt`). Read, not run: `hash-object --stdin-paths` stops at the first unreadable path, so every later file is `other` too, and an untouched later file is named "yours". 326's `_holds` did the same (not worse). Fix: an unreadable file is neither `merge` nor `other`; send it to the "could not be put back" sentence, and hash one file per call or read the files in Python.

**3. NOTE, certain: `_plain_path` is narrower than the brief's list** (no trailing dot or space, device name, `GIT~1`); it also refuses `:` for every Linux name. Closed in practice by git and `_in_the_way` (above), not by this function. A one-line rule per Windows quirk would make the sentence "refused before anything is written" true by itself.

**4. NOTE, certain: the cost is on every successful merge, not only on a refusal.** `_keep_bytes` runs `hash-object -w` on every changed saved file: 200 MB of random bytes took 9.4 s here (busy computer) and doubles that file in `.git` until git's clean-up; about 2.5 GB would reach the 120 s `slow` limit and the merge would be refused with "try again" where `main` merged. Fix if it matters: keep only files under a size, and name larger ones in the words.

**5. NOTE, unsure (Linux/macOS only, not run): `_write_file` uses `mkstemp` (mode 0600)**, so a put-back file loses its mode and exec bit; git then shows a mode change. The product is Windows only.

**6. NOTE: words.** "Nothing was merged" is said when a person's typed line sits in a file that holds the merge's lines (test `…already_wrote…` asserts exactly that mix). The leftover sentence says "rename it back to b.txt" when `b.txt` exists. Code standard rule 4: `history_copies.py` grew 726 → 836 lines (the builder says so; the debt note names the split). Rule 2: held; there is one `_as_they_are`, `_plain_path` is shared with `_clash_paths`.

**Ran:** probes above (scratch folder in `%TEMP%`, deleted at the end); 12 tests of `test_history_copies.py` and the one fence test on the branch's code; two mutation runs. **Not run:** the whole add-on suite, `test_history_plants.py` whole, `test_session_copies.py`, `test_team_report_doors.py`, `get_latest` end to end (read only), Linux, any kill in `_in_use`, files over 200 MB, the hosted run.

## Verification

15 December 2026, the orchestrator. The reviewer's worktree did not hold this file, so it wrote its report in a copy under another name on its branch (`room/338-…-dmgq`, one file changed); the Report above is copied from there word for word and the branch is not merged. Findings 1 and 2 are taken as real on the reviewer's probes (not repeated by me) and went back to 337's builder with note 4 (send-back 1). My own run of 337's four touched test files: 636 passed, 1 skipped.

Score: done-when=2 scope=2 checks=2 proof=1 strategic=2 record=2
