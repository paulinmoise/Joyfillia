# 010: a copy of a folder, and merging it back (stage 3, phase 2, second part)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. It runs git on the Owner's folders, and a mistake can lose his work
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** yes

## Goal

A worker gets its own copy of a Workspace's folder, made inside that folder. A finished copy is merged back into the folder, one at a time. A clash stops the merge and leaves the folder exactly as it was. A copy with unmerged work is never lost except by the Owner's own "Throw this away".

## Read first

- `docs/plan/stage-3-design.md`, items 2 and 4
- `docs/plan/stage-3-plan.md`, "Phase 2"
- `docs/engineering/stage-3-ground.md`:
  - section 1: how the engine makes copies under `.worktrees/` and when it removes them
  - "What this means for the design"
- `joybot-engine/addon/joybot/history.py`, whole. It holds the rules every git call follows here:
  - `_careful`, `_run` and `_refuse_unsafe_settings`
  - `--literal-pathspecs`
  - argument lists, never a shell

  Copy its patterns and do not loosen any of them.
- `docs/process/briefs/006-review-history-of-a-folder.md`, "Report": what the last review found in this module
- `joybot-engine/addon/joybot/dashboard/plugin_api.py`: the doors under `/folders/history/`, and `_folder_of`
- `joybot-engine/tests/test_history.py`: the pattern for tests on a temporary folder

## In scope

- `joybot-engine/addon/joybot/history.py`, or a new `history_copies.py` beside it (your choice; say which in the approach)
- New doors under `/folders/history/copies/...` in `plugin_api.py`
- A new `joybot-engine/tests/test_history_copies.py`
- `joybot-engine/addon/joybot/VERSION`: raise it from 55 to 57 (brief 007 takes 56)
- "Approach" and "Report" in this file

## Not in scope

- Every screen: the dialog and the clash card come in phase 4.
- Mission and board code: a worker's Task is pointed at its copy in phase 4.
- `folder.py`, `guard.py` and `outside.py`: brief 007 is changing them.
- The engine's folders.
- Existing tests: add, do not change. Ask first if one must change.
- CI config, and lint and type rules.

## Constraints

- **Making a copy.** Make it the engine's way: inside the folder under `.worktrees/`, with its own branch, so the hold on the Workspace's folder keeps covering it. Say in the approach how the engine names and cleans its copies. Do not fight its clean-up.
- **When a copy may be made.** Only from a folder with a history and at least one save. If the folder has unsaved changes, refuse with a sentence. Save first only if the caller asked for it.
- **Merging.** Merge one copy at a time, into the folder's current branch.
- **On a clash:**
  - Stop.
  - Put the folder back exactly as it was: its files byte for byte, its index, and `git status` as clean as before.
  - Return the clashing files, with both versions readable for "Show me both".
  - Never leave a half-done merge.
- **Keeping work safe:**
  - A copy with unmerged work survives the add-on being loaded again and the app being closed.
  - "Throw this away" needs an explicit yes in the call and is refused without it.
  - A merged copy is removed, with its branch.
- **Refusals and git calls:**
  - Every refusal is one plain sentence.
  - Every git call follows `history.py`'s careful rules.
  - `_refuse_unsafe_settings` runs on the copy too: a copy has its own `.git` file and shares the folder's settings.
- No new dependency. No other product named.
- **Set up first,** in PowerShell, from your worktree's root:
  1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
  2. `. .\activate.ps1`

  Other workers run tests on this computer: run only the add-on's tests, never the full `test:ui`.

## Threat note

What could go wrong:

- A merge stops half-way and leaves the Owner's folder broken.
- A clash is "resolved" by silently taking one side.
- A clean-up deletes a copy's unmerged work.
- A path, branch name or file name that starts with `-` is read as an option.
- A copy is made outside the Workspace's folder.
- A merge runs the settings or hooks of a copy's own `.git`, which it shares with the folder.

The tests must show that none of these happens.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`

## Done when

1. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests/test_history_copies.py -q -p no:cacheprovider` passes, with tests that show:
   - two copies that change different files both merge cleanly
   - two copies that change the same lines stop at the second, and after it the folder's `git status --porcelain` and every file's bytes are exactly as before that merge
   - an unmerged copy is still listed after the module is loaded again
   - "throw away" without the yes is refused, and with the yes it removes the copy
   - a merged copy is gone
   - a name starting with `-` is not read as an option
   - each line of the threat note
2. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests -q -p no:cacheprovider` passes: what `main` has, plus yours.
3. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the approach has to change
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

Written 21 November 2026 by the builder (Opus 5.5, high).

**Files.** A new `joybot-engine/addon/joybot/history_copies.py` beside `history.py`, which it imports and does not change: every git call goes through `history._run`, so `_careful`, `--literal-pathspecs`, argument lists, time limits and plain-word refusals all hold. Also four doors in `plugin_api.py`, `tests/test_history_copies.py` (module and door tests; `test_api.py` is not touched), and `VERSION` 55 to 57.

**How the engine names and cleans its copies (read, not run).**
- Desktop app: `<main checkout>/.worktrees/<slug>` on branch `hermes/<slug>` (`git-worktree-ops.ts:332`). Board Tasks: `.worktrees/<task id>` on `wt/<task id>` (`kanban_db_workspace.py:710`).
- Board clean-up removes a Task's copy only when it is clean and every commit is on a remote (`:426`). The engine's sweep (`worktree_sweep.py`) archives an idle copy that is dirty or unpushed to `refs/hermes/archive/<name>`, removes it and deletes its branch. Idle means 72 hours for a named copy. It treats a lock whose reason does not start with `hermes ` as dead. The sweep reaches a folder only when the engine itself made a copy there (`-w` launches, its web git, a cron job's workdir: `worktree_registry`, `cron/scheduler.py:4033`). Joyfillia's own path never registers a folder.
- I do not fight it: no spoofed lock or name. See risk 1.

**What I build.**
- `make_copy(folder, name, line=None)`:
  - Refused when the folder has no history or no save. Refused when it has unsaved changes, unless `line` is given; then `history.save` runs first.
  - Refused when the folder is not the main checkout (its `--git-common-dir` must be `<folder>/.git`, a real folder). Refused when `.worktrees` resolves outside the folder (a link).
  - The name must match `^[a-z0-9][a-z0-9-]{0,39}$`, so `-x` and `--output=x` are refused in words. The path is always absolute and the branch is `joyfillia/<name>`, so neither can start with `-`.
  - It runs `worktree add --lock --reason "Joyfillia: work not yet merged" -b joyfillia/<name> <folder>/.worktrees/<name> HEAD`. The lock makes a plain `worktree remove` or `prune` refuse.
  - It adds `/.worktrees/` to `<folder>/.git/info/exclude` once, when missing. Without that, `changes` lists every copy as a new file and Save commits it as an embedded history (seen: `?? .worktrees/`). The Owner's tracked `.gitignore` is not written.
- `copies(folder)`: read from git itself (`worktree list --porcelain -z` plus branches), so it survives a reload of the add-on and a closed app. Only `joyfillia/` copies whose resolved path is exactly `<folder>/.worktrees/<name>`, and whose own common dir is the folder's `.git`, are listed. A rewritten `.git` file pointing elsewhere is not followed. Each copy shows: name, path, unmerged saves (`rev-list --count HEAD..branch`), and unsaved changes.
- `merge_copy(folder, name, line=None)`:
  - One at a time: a module lock. A second call meanwhile is refused in a sentence.
  - Refused when the folder has unsaved changes, or is not on a branch. Refused when the copy has unsaved changes, unless `line` saves the copy first.
  - The merge is worked out **without touching the folder**: `git --attr-source=<empty tree> -c rerere.enabled=false merge-tree --write-tree -z --no-messages HEAD refs/heads/joyfillia/<name>`. The empty attribute source matters: a `.gitattributes` with `merge=union` made git merge a real clash silently. I tried it, and with the empty source the clash came back.
  - **Clash** (exit 1): nothing in the folder was written, so its files, index, `HEAD` and `git status` are as before, and no `MERGE_HEAD` exists. It returns `{"merged": false, "clash": [{"path", "folder": {"is", "text"}, "copy": {"is", "text"}}]}`. `is` is `text`, `removed`, `not text` or `too large` (cap 300 000 bytes, as `files.py`). Both versions are read with `cat-file blob <id>` from merge-tree's stage 2 and 3 ids, so no path reaches git. The copy is kept.
  - **Clean**: `commit-tree <tree> -p HEAD -p <copy>` with the line "Merged the copy <name>". Then `read-tree -m -u HEAD <new>`, which refuses before writing if any untracked file, ignored ones included, is in the way. So a merge never overwrites an ignored `.env`. Then `update-ref HEAD <new> <old>`; if that fails, `read-tree` back. Then `worktree unlock`, `worktree remove` (no force: git refuses a dirty copy) and `branch -d` (refuses unless merged). If removal fails, the result says `removed: false` in a sentence, and the copy stays listed with 0 unmerged.
  - A copy with nothing new is just removed.
- `throw_away(folder, name, yes)`: refused unless `yes is True`. It runs `worktree unlock`, `worktree remove --force`, `branch -D joyfillia/<name>`.
- Every call that touches a copy first runs `_refuse_unsafe_settings(copy)`, which also reads its `config.worktree` when `extensions.worktreeConfig` is on.
- Doors: `POST /folders/history/copies/make`, `/list`, `/merge`, `/throw-away`, each through `_folder_of` and `_refusals` like the history doors.

**Slices, each test first.** 1 make and list, and the refusals. 2 clean merge and removal. 3 clash: bytes, index, status and `HEAD` unchanged; the `merge=union` and rerere cases; an ignored file in the way. 4 throw away, and listing after a reload. 5 the threat note: planted `post-checkout`, `post-merge` and `reference-transaction` hooks leave no marker; an fsmonitor in a copy's `config.worktree` and a filter in the shared config are refused; a `.worktrees` link outside the folder; a Workspace folder that is itself a copy; files named `-rf` and `--help` merge fine. 6 doors and VERSION.

**Risks and open points for the orchestrator.**
1. If the engine's sweep reaches a Workspace folder (only when the engine's own copy feature was used there), an unmerged copy idle for 72 hours is archived (not deleted) and leaves the list; the archive expires after 30 days by default. I propose a known-issue entry now, and listing `refs/hermes/archive/` later if it is ever seen. Say if you want it handled in this brief.
2. Phase 4: if board Tasks make their own copies (`wt/<task id>`), this module would have to accept those too. As built, a worker's copy is made here and the Task is pointed at it.
3. `merge-tree --write-tree` needs git 2.38 and `--attr-source` needs 2.42. This computer has 2.54. On an older git, merging is refused in a sentence ("update git"), never done the unsafe way.
4. "Keep the price list" (take one side, by the Owner's choice) is not here; the brief's clash only stops and shows both. It is a door for phase 4.
5. The check: Done when 1 to 3, then the fast loop's add-on tests.

## Report

Builder, Opus 5.5 high, 21 November 2026. Commits: `529cee0d72` (module, doors, tests, VERSION 57), `afe9e66228` (origin/main with 007 merged in; VERSION kept at 57), `084e6ed3f0` (path comparison that cannot throw).

**Built.** `history_copies.py`: `make_copy`, `copies`, `merge_copy`, `throw_away`, all through `history._run`. Doors `POST /folders/history/copies/{make,list,merge,throw-away}`. 42 tests in `test_history_copies.py`, each written and seen failing first, except slice 2: those tests were written before the code, but I did not run them red.

**Checks, run in this session, from the activated shell:**
- Done when 1, `pytest joybot-engine/tests/test_history_copies.py`: `42 passed in 348.54s`. Run after the merge of main; the file passed again inside both runs below, after `084e6ed3f0`.
- Done when 2, `pytest joybot-engine/tests`, on `084e6ed3f0`: `1872 passed, 2 skipped in 708.64s`.
  - An earlier run failed `test_api.py::test_attaching_also_writes_the_companys_own_settings`. That was me: I edited with `perl -pi` during the run, and its temporary file sat in the add-on folder while the test copied it. Re-run alone: `169 passed` (test_api plus mine).
- Done when 3: prints nothing.
- Lint (the hook's ruff config): `All checks passed!`. The commit hook ran on every commit and passed.

**Surprising:**
- My approach said `read-tree -m -u` refuses to overwrite an ignored file. It does not: tried by hand, it replaced an ignored `.env` silently. `merge_copy` now checks every file the merge would add, and every folder above one. If a file the history does not keep stands there, the merge is refused before anything is written. Two tests cover it.
- When a file of a copy is in use (Windows), `git worktree remove` unregisters the copy, then fails on its folder. That leaves loose files with no copy. Now, before any removal, the copy's folder is moved aside and back. Windows refuses that while a file is in use, so nothing is touched, and the copy stays listed and locked. In that case a merge says so in `note`, and "throw away" refuses with a sentence.
- `history._refuse_unsafe_settings` refuses a folder with `extensions.worktreeConfig=true` and no `config.worktree` of its own. It says "try again", which is wrong words for a safe refusal. I did not change `history.py`; one test gives the folder its own harmless setting so it reaches the copy's.
- A copy's `.git` file is read as text first. Git runs inside a copy only when that file points into the folder's own `.git/worktrees`. Otherwise the copy is listed as `usable: false`, and merge and throw-away refuse it.
- No instructions were found in files or tool output.

**For known issues (as agreed):** the engine's worktree sweep can reach a Workspace folder, but only when the engine's own copy feature (`-w`, its web git, a cron workdir) was used there. It treats Joyfillia's lock as dead. An unmerged copy idle for 72 hours is then archived to `refs/hermes/archive/<name>` (kept 30 days by default), removed, and its branch deleted, so it leaves Joyfillia's list.

**Left for phase 4:** "Keep the price list" (merging with one side chosen by the Owner); pointing a worker's Task at its copy.

### Send back 1 (21 November 2026, from review 013)

Read `docs/process/briefs/013-review-copies-and-merge.md`, "Report". Every finding names its place and its trial. Fix, test-first with the review's own trials:

1. **Finding 1, a half-done merge.** Any failure after the first file is written puts the folder back exactly as it was before the merge: its files, its index and its `HEAD`. Then it says in plain words what happened ("a file is open in another program: name"). Use the check-then-write order you already have, and add a real roll-back for a failed `read-tree -m -u`. Its test holds a file open, as the review did.
2. **Finding 2, writing outside.** A merge refuses before it writes anything if any path it would write passes through a link or a junction, tracked or ignored. Judge this by what the path resolves to, not by `islink`; on Windows a junction is not a link to `islink`.
3. **Finding 3, outside files read in.** A save or merge refuses when the folder or a copy holds a junction or link that leads outside it, and names it. Do this for the copy's save in `merge_copy`. Removing a copy never unregisters it before its folder is safely gone. If removal fails, the copy stays listed and locked, and the note says so truly.
4. **Finding 4.** `_belongs` checks that a copy's `.git` file points at that copy's own admin folder, the one named by the copy. Anything else is refused.
5. **Finding 5.** The merge also neutralises `.git/info/attributes` and `core.attributesFile`, for example with `-c core.attributesFile=<empty file>`. If `info/attributes` exists and names a merge driver, refuse in a sentence; do not overwrite it.
6. **Finding 6.** Before a copy is removed after a merge, its ignored files are listed. If there are any, the copy is kept, and the result names them, so nothing is lost silently.
7. **Finding 7.** `_leave_out_copies` runs before any save in `make_copy`.
8. **Finding 8.** Windows reserved names (`con`, `prn`, `aux`, `nul`, `com1`-`com9`, `lpt1`-`lpt9`, in any capitals, with or without an extension) are refused by name, with a sentence that says why.
9. **Finding 9.** A clash with no file stage still returns the paths involved.
10. **Finding 10.**
    - `/folders/history/save`, `undo-all` and `bring-back` take the same lock as the copy calls, for the same folder.
    - A half-done move in `_free` is put back.

**Allowed beyond the first scope, for findings 3 and 5 only:**

- In `history.py`, Joyfillia's own Save refuses a folder holding a junction or link that leads outside it, and names it.
- `core.attributesFile` joins `UNSAFE_SETTINGS`.

Add tests for both in `test_history.py`, and change no existing test there.

`VERSION` stays 57. Done when is unchanged. This is the first of at most two send-backs. Commit from the activated PowerShell, with Git's bash first on the PATH.

### Send back 1, the builder's report

Builder, Opus 5.5 high, 21 November 2026. Commit `25d6b21985`, on top of origin/main merged in (`66f7ea5e42`). 22 new tests, each built from the review's trial and seen failing first: 20 in `test_history_copies.py`, 2 added to `test_history.py`. No existing test changed. VERSION 57.

**Fixed:**
- **1.** Before anything is written, the merge moves each file it changes or removes aside and back; Windows refuses that for an open file. The merge then stops, naming the file. If `read-tree` still fails part-way, `_put_back` restores each touched file from the last save (only where it differs), removes the added files and folders, and resets the list of staged files. Tested with a file held open, with the check both on and off.
- **2.** Every path the merge writes or removes is judged by where it really leads (`history.leads_outside`, `realpath`), so a junction is caught.
- **3.**
  - Save in `history.py` refuses a change that lies through a link leading outside, naming it. The copy's save in `merge_copy` goes through it.
  - Removal no longer uses `git worktree remove`. It moves the folder aside, deletes it, and only then deletes the copy's place in `.git/worktrees` and its branch. If the move fails, the copy is untouched, listed and locked.
- **4.** The admin folder must point back at this very copy.
- **5.**
  - `-c core.attributesFile=<empty file>` is added on the merge.
  - A `merge` rule in `.git/info/attributes` is refused, and the file is left as it is.
  - `core.attributesfile` joins `UNSAFE_SETTINGS`.
  - The Owner's own attributes file does not settle a clash either; tested.
- **6.** A merged copy with ignored files is kept, and `kept_files` and `note` name them.
- **7.** `.worktrees/` is excluded before any save.
- **8.** Reserved Windows names are refused, saying why.
- **9.** The clash list also reads git's messages. A file against a folder is listed as `prices.md~HEAD` with its stages, plus `prices.md` "not shown".
- **10.**
  - `one_at_a_time(folder)` holds a folder for the copy calls and for the save, undo-all and bring-back doors.
  - The add-on loads twice in one process under different package names, so the set of held folders is kept process-wide (`sys.modules["joyfillia_folders_being_changed"]`). It does not cover another process.
  - Moves are tried again up to 5 times.

**Checks, this session, on `25d6b21985`, from the activated shell:**
- Done when 1: `62 passed in 259.25s`.
- Done when 2: `1894 passed, 2 skipped in 546.83s`.
- Done when 3: printed nothing.
- Lint: `All checks passed!`. The hook ran with Git's bash first on the PATH: `✓ lint python`.

**Surprising:** none beyond the review. No instructions were found in files or output.

### Send back 2 (21 November 2026, from the re-check by review 013; the last)

The re-check closed findings 1 to 10; it is in `docs/process/briefs/013-review-copies-and-merge.md`, "Re-check". One gap of the same kind as finding 3 is left:

1. `history.ensure_history` (a folder's first save) and `undo_all` (its hidden save) run `git add -A` without the link check. Both refuse, with the same sentence as Save, when a change lies through a link or junction leading outside the folder. A test for each, from the re-check's trial (a junction `jn` to an outside folder holding `secret.txt`).

Note 2 of the re-check (a merged copy holding ignored files stays listed) stays as it is, by ruling. `VERSION` stays 57. Done when is unchanged. This is the last send-back: if a check fails again, stop and report.

### Send back 2, the builder's report

Builder, Opus 5.5 high, 21 November 2026. Commit `0dfeb50ce1`, on top of origin/main merged in (`ffc79ef940`).

**Fixed:**
- `ensure_history` runs `_refuse_links_outside` after `git init` and before its `git add -A`. A refused first save leaves the folder with a started history but no save; the next try checks again.
- `undo_all` runs it before its hidden save.
- Both use Save's sentence, which names the link.
- Two tests in `test_history.py`, from the re-check's trial (junction `jn` to an outside folder holding `secret.txt`), each seen failing first. After a refusal there is no save, no hidden save, and `secret` appears nowhere in the history.
- No existing test was changed. VERSION 57.

**Checks, this session, on `0dfeb50ce1`, from the activated shell:**
- `test_history.py`: `52 passed, 2 skipped` (the same 2 skipped as before).
- Done when 1: `62 passed in 243.33s`.
- Done when 2: `1896 passed, 2 skipped in 633.78s`.
- Done when 3: printed nothing.
- Lint: `All checks passed!`. Hook: `✓ lint python`.

**Surprising:** none. No instructions were found in files or output.

## Verification

21 November 2026, orchestrator.
- First report, at `357c0c8adc`: `1872 passed, 2 skipped`; review 013 found findings 1 to 10 by trials on real folders. Sent back.
- After send back 1, at `6df405c930`: `1894 passed, 2 skipped`; the re-check closed findings 1 to 10 and found one gap of the same kind (the first save and Undo all). Sent back.
- After send back 2, at `baf505dd2f`, in the worker's worktree: `1896 passed, 2 skipped in 623.69s`; the engine diff printed nothing; no test line removed. Scope: `history_copies.py`, its doors, `history.py` (the link check and `core.attributesFile`, allowed), their tests, `VERSION`.
- Merged with 011 on `main` (`VERSION` 59): `1975 passed, 2 skipped in 558.54s` on the merge, and the engine diff printed nothing.
- Nothing on screen: the doors are used by the screens of phase 4, where the real-app check of a merge belongs.
Accepted. Written limits: the lock covers one app process; a merged copy holding ignored files stays listed (ruling); the engine's tidy-up (known issues).
