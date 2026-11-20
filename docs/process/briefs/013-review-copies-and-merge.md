# 013: security review of 010, a copy of a folder and merging it back

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. It runs git on the Owner's folders and can throw work away
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, local, its own worktree. A different model from the builder's
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** no

## Goal

Find what is wrong in brief 010's code before it reaches `main`. Look for any way that a screen, an Agent or a folder's content makes Joyfillia:

- lose or corrupt the Owner's work in the folder or in a copy
- leave a half-done merge
- take one side of a clash silently
- run a program a folder names
- read or change files outside the Workspace's folder

The work is on the local branch `room/010-copies-and-merge-builder-opus-high-4j7r`, with the report at `357c0c8adc`. Read it with git (`git show`, `git diff origin/main...357c0c8adc`, `git archive` into a temporary folder). Do not check it out over your own tree.

## Read first

- `docs/process/briefs/010-copies-and-merge.md`: the brief, its threat note, its approach and its report
- `docs/process/briefs/006-review-history-of-a-folder.md`, "Report": what the review of the history module found
- `joybot-engine/addon/joybot/history_copies.py`, whole
- `joybot-engine/addon/joybot/history.py`: the careful runner it uses
- The doors under `/folders/history/copies/` in `dashboard/plugin_api.py`
- `docs/engineering/stage-3-ground.md`, section 1: the engine's copies and its clean-up

## In scope

"Report" in this file. Temporary folders outside the repository for trials.

## Not in scope

Every file in the repository except this brief's "Report". Do not fix anything; report it.

## Constraints

Check each of these by name:

- **A merge that stops half-way:** a crash, a timeout, a file locked by another program, a disk-full error. Is the folder always left as it was?
- **Clashes:**
  - `.gitattributes` merge drivers (`merge=union`, a named driver) and filters
  - line endings (`core.autocrlf`, `text=auto`)
  - binary files
  - a rename on one side and a change on the other
  - a delete on one side and a change on the other
  - a file that differs only in capitals, on Windows
  - a submodule
- **What a merge may write into:**
  - ignored files (`.env`)
  - untracked files
  - a symlink or junction in the folder or in a copy
  - a path that leads out of the folder
- **Names that could be read as something else:** names, branch names and file names that start with `-`, contain `..`, or contain `:`; Windows reserved names (`con`, `nul`).
- **The copies themselves:**
  - a copy whose `.git` file points elsewhere
  - a copy made, listed or merged from outside the Workspace's folder
  - the engine's clean-up and Joyfillia's lock
  - two merges at once
- **Throwing away:** whether it can be called without the yes, or steered at another copy or another folder.
- **Settings and hooks:** settings or hooks in the folder's `.git` or a copy's run by any call.
- **The doors:** whether each one checks the Workspace, the copy's name and its own input.
- **Ordinary work refused by mistake:** a folder with per-copy settings (the report's note on `history.py`).

Set up first, in PowerShell, from your worktree's root:

1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print the first file's contents.
2. Put Git's own bash first on the PATH if `bash` resolves to WSL.
3. `. .\activate.ps1`

Another worker runs tests on this computer: run only single test files, never the full suite or `test:ui`.

## Skills to load

`agent-skills:security-and-hardening`

## Done when

A finding list in "Report", most serious first. Each finding gives:

- where it is (file and line)
- what goes wrong
- how it was shown (a trial that was run, or a reading, said which)
- how sure you are

Then a table with one row per heading in "Constraints", saying what was found or "none found".

## Stop and report if

- the same error or failed check comes a second time
- something outside the scope must be touched
- a secret or a permission is needed

## Report

### Review of brief 010, a copy of a folder and merging it back

Brief 013 reviewed commits `origin/main...357c0c8adc`, read with git and run from an extracted copy in `%TEMP%\rv-src`. I changed nothing in the repository.

**Result:** the work does not pass. Findings 1 to 3 should block the merge to `main`. The trials ran the builder's code on real temporary git folders on Windows, with git 2.54.

**Not run:**
- `test_history_copies.py` (the builder's 350-second file) and the full suite.
- Scope and tests were checked from the diff only: only 010's own files changed, the test file has 562 additions and no deletions, and VERSION is 57.
- Not tried: a submodule, a rename against a change, a delete against a change, `core.autocrlf`, capitals-only names, a real disk-full error, and two merges at once from different processes.

#### Findings, most serious first

**1. A file locked by another program leaves the folder half-merged. Blocks.**
- Where: `history_copies.py:344-350`. A failed `read-tree -m -u` is reported as "a file … is in the way", and nothing is rolled back. Only the `update-ref` failure path at line 352 undoes anything.
- What goes wrong: git writes some files, then fails on the locked one. `HEAD` stays old and the index is mixed.
- Trial: a copy changed `a.txt`, `b.txt` and `c.txt`. I held `b.txt` open and merged.
  - The merge raised the wrong sentence ("a file … is in the way").
  - `HEAD` was unchanged, but `a.txt` and `c.txt` now held the copy's content.
  - `git status` showed `M a.txt` (staged) and ` M c.txt` (not staged).
  - The copy stayed listed.
  - A retry is refused with "unsaved changes". If the Owner presses Save, the half-merge becomes his own commit.
- This fails "leave a half-done merge" and "is the folder always left as it was?".
- Sure: certain, trial.

**2. A junction in the folder lets a merge write outside the folder. Blocks.**
- Where: `_in_the_way`, `history_copies.py:301`. `os.path.islink` is False for a Windows junction, so the junction counts as an ordinary folder.
- Trial: the folder had an ignored junction `link` pointing at an outside folder. The copy added a tracked file `link/new.txt`.
  - The merge returned `merged: True`.
  - `new.txt` appeared in the outside folder.
- This fails "read or change files outside the Workspace's folder".
- Sure: certain, trial.

**3. A junction in a copy pulls outside files into the history, and the copy is then orphaned. Blocks.**
- Where: `merge_copy` calls `history.save(copy)`, which runs `git add -A`, and `_remove` at lines 268-280.
- Trial: a junction `jn` inside a copy pointed at an outside folder holding `secret.txt`.
  - `git status` in the copy listed `jn/secret.txt`.
  - The merge committed `jn/secret.txt` and wrote it into the Owner's folder. Any folder an Agent can reach by junction can be read into the history this way.
  - Removal then failed after `git worktree remove` had already unregistered the copy. `worktree list` no longer showed it, but the `.worktrees/w1` folder was still on disk.
  - The copy is unlisted, so merge and throw-away both say "no copy of that name". Making a new copy with that name says "already exists". The result note ("merge it again later") is wrong.
  - The outside folder's own file was not deleted.
- The `_free` rename guard only covers open files, not this case.
- Sure: certain, trial.

**4. A rewritten `.git` file in a copy points it at another copy, and a save lands in the wrong branch. Should fix.**
- Where: `_belongs`, `history_copies.py:118-136`. It only checks that the pointed-at admin folder sits under `.git/worktrees`, not that it is this copy's own.
- Trial: copy `a1`'s `.git` file was rewritten to point at `b1`'s admin folder, then I merged `a1` with a `line`.
  - The save was committed on `joyfillia/b1`.
  - `b1`'s tip then lacked `bonly.txt`.
  - `a1` was reported as merged, but its branch had not moved, so none of its work reached the folder.
- An Agent can rewrite its own `.git` file, so this is realistic.
- Sure: certain, trial. Impact: work misplaced and hidden behind a "merged" answer, still recoverable in git.

**5. The folder's `.git/info/attributes` makes git silently settle a clash. Should fix.**
- Where: `history_copies.py:333`. `--attr-source=<empty tree>` blocks `.gitattributes` in the tree, but not `.git/info/attributes` or `core.attributesFile`.
- Trial: `*.txt merge=union` in `.git/info/attributes`, with the same line edited on both sides.
  - The merge was clean.
  - The file got both versions of the line.
  - There was no clash card.
- Anyone who can write the folder's `.git`, an Agent included, can do this, which is the module's own stated threat model.
- Sure: certain, trial. `core.attributesFile` is not in `UNSAFE_SETTINGS`, so that route is likely too.

**6. Merging deletes a copy's ignored files without a word. Should fix.**
- Where: `_remove`, line 275. `git worktree remove` without force does not count ignored files as unsaved changes.
- Trial: the copy had `out/result.bin` and `.env`, both ignored. After the merge the copy was gone and they were gone with it.
- A worker's ignored output is lost silently.
- Sure: certain, trial.

**7. Making a copy with a `line` can put the engine's own copy into the Owner's history. Should fix.**
- Where: `make_copy`, lines 189-193. `save` runs before `_leave_out_copies`.
- Trial: the engine had already made `.worktrees/x` there, not yet excluded, and I called `make_copy(line=…)`.
  - The history now tracks `160000 commit … .worktrees/x`.
  - That entry is then no longer hidden by `info/exclude`.
- Without `line` it is refused, correctly.
- Sure: certain, trial.

**8. Reserved Windows names are refused with the wrong sentence. Note.**
- Where: `_NAME`, line 42, accepts `con`, `aux`, `com1`, `lpt1`, `prn` and `nul`.
- Trial: all were refused, `nul` with "already a copy" and the rest with "try again in a moment". No branch or folder was left behind.
- This is the right outcome with the wrong words.
- Sure: certain.

**9. A merge can return `merged: False` with an empty clash list. Note.**
- Where: `_clashes`, line 239 (a reading only, not run).
- With `--no-messages`, a clash with no file stage, such as a directory against a file, would come back with nothing to show.
- Sure: unsure. A trial of that clash type would settle it.

**10. Unlocked races and a half-undone move. Note.**
- Where: the module lock at line 46, and `_free` at lines 261-265.
  - The lock covers only copy calls. `/folders/history/save` and `undo-all` take no lock, so they can run during a merge between the checks and `read-tree`.
  - If the second rename in `_free` fails, the copy stays at `<name>.moving`.
- Both are readings, not run. Sure: unsure.

#### One row per heading in "Constraints"

| Heading | Result |
|---|---|
| A merge that stops half-way | Finding 1 (locked file), finding 3 (orphaned copy). Disk-full not run, but it takes the same path as finding 1 |
| Clashes | Finding 5 (`merge=union` via `.git/info/attributes`; `.gitattributes` is blocked). Finding 9 (empty clash list, reading). Named drivers and filters: refused by `UNSAFE_SETTINGS`, read only. Not run: line endings, binary, rename or delete against a change, capitals, submodule |
| What a merge may write into | Finding 2 (junction in the folder, written outside). Ignored `.env`: refused as the builder says, read only. Symlink in the folder: `_in_the_way` handles it, read only |
| Names that could be read as something else | A leading `-`, `..` and `:` fail `_NAME`, read only. Reserved names: finding 8 |
| The copies themselves | Finding 4 (`.git` retargeted). Finding 3 (junction in a copy). Finding 7 (engine copy committed). Two merges at once: the lock holds within one process, but see finding 10. The engine's clean-up: only read, as the builder did |
| Throwing away | Needs `yes is True` and goes through `_copy` on this folder's copies only, so it cannot be steered elsewhere (read, plus the throw-away call in trial 3). Blocked in a copy with a junction (finding 3) |
| Settings and hooks | Hooks are off through `core.hooksPath`, and `_refuse_unsafe_settings` runs on each copy, read only. The gap: `core.attributesFile` and `info/attributes` (finding 5) |
| The doors | Each of the four goes through `_folder_of`, and the module checks the name and its own input, read only. `line` is validated by `save`, and `yes` is strictly `True`. Nothing found beyond the findings above |
| Ordinary work refused by mistake | The reserved-name sentence (finding 8). Folders with per-copy settings: not run beyond the builder's own note |

## Verification

21 November 2026, orchestrator: findings 1 to 7 rest on trials the reviewer ran on real temporary folders. My own run of 010 at `357c0c8adc` gave `1872 passed, 2 skipped`, and the engine was untouched; the tests did not cover these cases. 010 is sent back once with findings 1 to 10; findings 3 and 5 also reach `history.py`'s Save, which is allowed in the send-back. Each trial becomes a test in 010, which I check at verification.
