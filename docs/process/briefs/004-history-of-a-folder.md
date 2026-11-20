# 004: the history of a folder, at the bottom (stage 3, phase 1)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. It runs a program (`git`) on the Owner's folders and can undo his work
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** yes

## Goal

Stage 3 needs Joyfillia to read and keep the history of a Workspace's folder in plain words: what changed, save, undo all, the list of saves. Build that as one module of the add-on, with its doors, and with tests. No screen in this job.

## Read first

- `docs/plan/stage-3-design.md`, "What stage 3 builds", items 6 and 2
- `docs/plan/stage-3-plan.md`, "Where the code goes" and "Phase 1"
- `docs/engineering/stage-3-ground.md`, sections 1 and 3
- `joybot-engine/addon/joybot/files.py`: the pattern for staying inside a folder (`_inside`, lines 29 to 41) and for its docstrings
- `joybot-engine/addon/joybot/dashboard/plugin_api.py` lines 339 to 410: the pattern for a door that takes a Workspace and works in its folder (`_folder_of`, `_refusals`)
- `joybot-engine/tests/test_files.py` and `test_api.py`: the patterns for tests on a temporary folder and for doors
- `apps/desktop/electron/git-worktree-ops.ts` lines 189 to 215: how the engine's app gives a folder a history (read only, do not call it)

## In scope

- New `joybot-engine/addon/joybot/history.py`
- New doors in `joybot-engine/addon/joybot/dashboard/plugin_api.py`, under `/folders/history/...`
- New `joybot-engine/tests/test_history.py`, and door tests added to `joybot-engine/tests/test_api.py`
- `joybot-engine/addon/joybot/VERSION`: raise it from 53 to 54
- "Approach" and "Report" in this file

## Not in scope

Every other file. No screen. No merge, no copies, no online copy (pull, push, review): those are later briefs. The engine's folders and the engine's app. Existing tests, CI config, lint and type rules.

## Constraints

- Functions, at least: `ensure_history(folder)` (gives a folder with none a history: `git init`, then a first save of what is there, with a line saying Joyfillia made it; returns whether it was made now), `changes(folder)` (each changed, new or removed file since the last save), `save(folder, line)`, `undo_all(folder)` (first keeps what is undone as a hidden save that the list does not show but that can be brought back; then the folder is as at the last save, new files included), `saves(folder, most=50)` (line, time, and whether each is only on this computer or also on the online copy).
- `git` runs through `subprocess.run` with a list of arguments, never `shell=True`, with a time limit, with `--` before every path, and with `-C <folder>`. Every path given from outside goes through the same check as `files._inside`. A name that starts with `-` must never be read as an option.
- The identity of a save: if the folder's git has no name and email, use `-c user.name=Joyfillia -c user.email=` with an empty or local value for that one call; never change the Owner's own git settings, global or of the folder.
- A missing `git` program gives a plain refusal in words, not a crash.
- Nothing is printed or logged that holds the content of a file.
- Plain words in every message a person can see; the glossary's words; no other product named.
- No new dependency.
- Set up first, in PowerShell, from your worktree's root: `. $env:TEMP\joyfillia-worker-env.ps1`, then `. .\activate.ps1`. Never print the first file's contents or write them anywhere. The add-on's tests need no `pnpm install`.

## Threat note

What could go wrong: a path from a screen leads outside the folder; a file name is read as an option of `git`; Undo all loses work the Owner wanted; a save is made under the Owner's own name or changes his git settings. The tests must prove: a path outside is refused; a file named `--output=x` or `-rf` is handled as a file; Undo all can be undone; the folder's and the global git settings are the same before and after.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`

## Done when

From the root, with the tools active:

1. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests/test_history.py joybot-engine/tests/test_api.py -q -p no:cacheprovider` passes, and `test_history.py` holds a test for each line of the threat note.
2. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests -q -p no:cacheprovider` passes (1,377 passed in the baseline, plus yours).
3. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.
4. `git grep -n "shell=True" -- joybot-engine/addon/joybot/history.py` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the approach has to change
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

Written 21 November 2026 by the worker (Opus 5.5).

**Files.** New `history.py`, new `test_history.py`, six doors and their tests in `plugin_api.py` / `test_api.py`, `VERSION` 53 → 54. Nothing else.

**`history.py`, how it works**

- One runner `_git(folder, *args, timeout=30)`: `subprocess.run(["git", "--literal-pathspecs", "-C", folder, "-c", "core.quotepath=off", *args], capture_output=True, timeout=…)`, never a shell; `GIT_TERMINAL_PROMPT=0` in its environment so nothing waits for a password. Missing program (`FileNotFoundError`) → `ValueError` "This computer cannot keep a folder's history: the program for it is not installed." Time limit → `ValueError` in words. A failure → `ValueError` in words; git's own output is never put in a message or a log (it can name files; it never holds their content, but it is not shown either). `--literal-pathspecs` makes `*.md` a name, not a pattern.
- **The folder must be the history's own top.** If `rev-parse --show-toplevel` gives a folder *above* the Workspace's folder, every function refuses ("This folder is part of a larger history…"). Otherwise Save would take files outside the folder and Undo all would wipe them. `ensure_history` refuses too, instead of making a history inside another.
- `ensure_history(folder)`: no history → `git init`, then the first save of what is there (`add -A -- .`, commit "Joyfillia started keeping this folder's history"). A history with no save yet (an earlier start cut short) → the first save is made. Returns `True` only when it made the save now. Read functions never start a history.
- `changes(folder)`: `status --porcelain=v1 -z --untracked-files=all`; each `{path, kind}` with kind `changed`, `new`, `removed` or `renamed` (with `was`). `-z` means no quoting, so `--output=x` and `-rf` come back as plain names. No history → `{"history": False, "changes": []}`. "Who changed it" is not known to the add-on yet; that field is left out and said so in the report.
- `save(folder, line, files=None)`: line stripped, one line, 1 to 200 characters. `files=None` saves everything (`add -A -- .`); a list saves only those files, **each through `files._inside`** (reused, not copied) and passed after `--`. This is the one place a path enters from a screen, and it is what the threat test "a path outside is refused" tests; strike it at approval if you would rather have Save take no paths, and I will test the refusal on `bring_back`'s id instead. Nothing to save → refused in words.
- **Identity.** `config --get user.name` / `user.email` read (all levels, nothing written). If either is missing, that one commit gets `-c user.name=Joyfillia -c user.email=joyfillia@localhost`. The Owner's own settings are never written.
- `undo_all(folder)`: (1) the hidden save, without touching the real index: a temporary index file (`GIT_INDEX_FILE` in the call's environment), `read-tree HEAD`, `add -A -- .`, `write-tree`, `commit-tree -p HEAD`, kept under `refs/joyfillia/undone/<UTC time>`. Not on the branch, so `saves` never shows it; the ref keeps it from being thrown away by git's clean-up. (2) `reset --hard HEAD`, then `clean -fd` (new files and folders go; ignored files are neither kept nor removed, same rule both ways; a nested history such as an engine copy under `.worktrees` is skipped by git without `-ff`). Returns `{"kept": <id> or None}`; nothing changed → nothing done.
- `bring_back(folder, kept)`: the id must be 40 or 64 hex letters **and** be the target of a ref under `refs/joyfillia/undone/`; anything else refused. Refused while the folder has changes ("Save or undo what changed first"), so nothing is mixed. Then `restore --source=<id> --worktree -- .`; the ref is removed once back.
- `saves(folder, most=50)`: `log -n most --format=%H%x00%s%x00%an%x00%cI -z` on the branch; each `{id, line, by, at, shared}`. `shared` = reachable from any `refs/remotes/*` (`rev-list HEAD --not --remotes`, no network). Also `online`: the folder has a remote. `most` held to 1–200.

**Doors** (all POST, `workspace_id` → `_folder_of`, inside `_refusals`): `/folders/history/start`, `/changes`, `/save`, `/undo-all`, `/bring-back`, `/saves`. The Owner's doors only, like the others; Agents do not reach them.

**Slices, each test first:** (1) runner + missing program + start; (2) changes, with odd names; (3) save + identity + settings unchanged + path outside refused; (4) undo all + hidden save + bring back; (5) saves list with a local "online copy" (a bare repo in the temp folder, no network); (6) the larger-history refusal; (7) doors; (8) VERSION, Done when, fast loop.

**Threat-note tests:** path outside refused (`../x`, absolute, link out); files named `--output=x` and `-rf` listed, saved, undone and brought back as files, and no file `x` appears; Undo all then bring back gives the folder byte for byte; folder and global git settings read before and after are equal (global pointed at a temp file with `GIT_CONFIG_GLOBAL`, so the real one is never touched).

**Risks.** A first save of a very large folder can pass the time limit (120 s for `add`/`commit`), leaving a history with no save: the next start finishes it, and the refusal says so. A cut-off call can leave git's lock file; later calls refuse in words. The Owner's own commit hooks and signing settings are respected, so a signing prompt can only cost the time limit. Undo all is the Owner's own press; an Agent cannot reach these doors, so no Approval is added in this job.

**The check:** "Done when" 1 to 4 as written, then the fast loop's Python and engine-untouched lines (no screen changes, so typecheck, lint and vitest are run once as a guard only).

## Report

21 November 2026, Opus 5.5, high. Code in commit `a2612ced92` on `room/004-history-of-a-folder-builder-opus-hig-d4wu`.

**Built.** `history.py`: `ensure_history`, `changes`, `save(folder, line)` (no paths, as approved), `undo_all` (hidden save under `refs/joyfillia/undone/`, then `reset --hard` and `clean -fd`), `bring_back(folder, kept)`, `saves(folder, most=50)` with `shared` and `online`. Six doors under `/folders/history/` (`start`, `changes`, `save`, `undo-all`, `bring-back`, `saves`). VERSION 53 → 54. 25 tests in `test_history.py`, 2 door tests in `test_api.py`; both files were seen failing before the code.

**Threat note → tests** (`test_history.py`): path outside → `test_a_folder_inside_a_larger_history_is_refused…`, `test_a_folder_that_is_not_there_is_refused`, `test_bring_back_refuses_an_id_that_is_not_one_undo_all_kept`, door test `…refuse_what_is_not_a_workspaces_folder…`; `--output=x` / `-rf` → `test_a_file_whose_name_looks_like_an_option…` (listed, saved, undone, brought back, no file `x`); Undo all undone → `test_what_undo_all_took_away_is_hidden…` (byte for byte); settings → `test_the_owners_git_settings_are_the_same_before_and_after` (global file and `.git/config`, bytes equal) and `test_a_save_is_made_as_joyfillia…`. Tests point git's global settings at a temporary file; the real ones are never read.

**Checks run here, from the root:**
1. `pytest test_history.py test_api.py` → `152 passed, 2 skipped in 136.29s`
2. `pytest joybot-engine/tests` → `1404 passed, 2 skipped in 403.00s` (1,377 + 27). The 2 skipped are mine: names with `*` and `:` cannot exist on Windows.
3. engine `git diff --stat v0.23.1 …` → printed nothing
4. `git grep -n "shell=True" -- …history.py` → printed nothing
- ruff on the four files → `All checks passed!`; commit hook `✓ lint python`
- `pnpm run typecheck` → no errors; `pnpm run lint` → `0 errors, 380 warnings` (baseline 380)
- `vitest run --project ui src/plugins/joybot` → `Test Files 63 passed (63)`, `Tests 1028 passed (1028)` (`pnpm install --frozen-lockfile` first: `node_modules` was missing)

**Left out, as agreed.** "Who changed it" per file: the add-on does not know it yet; `changes` has no such field.

**Surprising.**
- `just ruff` fails from PowerShell (its `bash` resolves to WSL with no `/bin/bash`); ruff run directly and the commit hook both work.
- The refusal for a missing program names it: "(git)", so the person knows what to install. Strike it if no tool may be named on screen.
- `test_history.py` takes about 2 minutes on Windows (each git call costs about 0.1 s).
- Risks kept from the approach: a very large first save can pass the 120 s limit (the next start finishes it); a cut-off call can leave git's lock file (later calls refuse in words); the Owner's commit hooks and signing run on a save. (Hooks: no longer, see Send back 1.)

**Send back 1** (21 November 2026; the security review's finding: the folder's own `.git` settings and hooks could start a program). Fix in commit `6585cdb2df`, `history.py` and `test_history.py` only.
- `_run` now gives every call `core.fsmonitor=false`, `core.hooksPath=<an empty folder Joyfillia makes in the temp folder>`, `core.sshCommand=false`, `core.editor=true`, `core.pager=cat`, `diff.external=`; every commit has `--no-verify`, and the one `diff` has `--no-ext-diff`. System settings are left on, as asked.
- `UNSAFE_SETTINGS`, one tuple at the top: the 17 keys of the finding, plus 6 I added: `*.cmd`, `core.gitProxy`, `core.worktree` (could point Undo all at another folder), `core.alternateRefsCommand`, `remote.*.uploadpack`, `remote.*.receivepack`. Read with `git config --local --list --null` (includes not followed; `--worktree` too when that extension is on), before any other call on a kept history; refused with the words asked for.
- Tests: fsmonitor command, `filter.x.clean` + `.gitattributes`, `include.path` to a file with a filter: each first shown to really run under plain git, then all six functions refuse and the marker never appears. Hooks (`pre-commit`, `commit-msg`, `post-commit`, `reference-transaction`, `post-index-change`) shown to run under plain git, then never run through all six functions. Each of the 17 keys refused; a history with no save yet is checked before its first save; every call carries the settings.
- Checks, run again: (1) `175 passed, 2 skipped in 129.11s`; (2) `1427 passed, 2 skipped in 375.77s` (1,404 + 23); (3) and (4) printed nothing; ruff `All checks passed!`; hook `✓ lint python`. Typecheck, lint and vitest not run again: no file of the app changed.
- My slip, nothing came of it: once I sourced the env file in the wrong shell (bash, not PowerShell); it printed nothing and was not written anywhere.

## Verification

21 November 2026, by the orchestrator, in the worker's folder:

- First report (`a2612ced92`): the four checks pass; all add-on tests 1,404 passed, 2 skipped; the doors take a Workspace's number, never a path; the diff is in scope and no test line was removed.
- Security review 006 (Sonnet 5.5, high) found one must-fix: git obeyed settings and hooks in the folder's own `.git`, which an Agent can write. Sent back once.
- After the fix (`6585cdb2df`): the diff touches only `history.py` and its tests; every call carries the safe settings; a folder whose own settings name a program is refused before git is used; all add-on tests 1,427 passed, 2 skipped (run by the orchestrator, 5 min 53 s); the engine is unchanged; no `shell=True`.
- Verified. Merged to `main`.
