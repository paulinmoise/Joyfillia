# 006: security review of 004, the history of a folder

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You review; you change no code.

- **Tier:** 3. The code runs a program on the Owner's folders and can undo his work
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, local, its own worktree. The work was built by Opus 5.5
- **Base:** your worktree starts at `origin/main`; fetch nothing. The work is on the local branch `room/004-history-of-a-folder-builder-opus-hig-d4wu`, commits `a2612ced92` and `64123a82e5`, against `origin/main` at `269123e5a2`
- **Approach first:** no

## Goal

Find what is wrong in brief 004's code before it reaches `main`: anything that lets a screen, an Agent or a folder's content make Joyfillia read, change or lose files outside a Workspace's folder, lose the Owner's work, run something it should not, or write his git settings.

## Read first

- `docs/process/briefs/004-history-of-a-folder.md`: the brief, its threat note, its approach and its report
- The diff: `git diff 269123e5a2 64123a82e5 -- joybot-engine`
- `joybot-engine/addon/joybot/history.py`, whole
- The doors under `/folders/history/` in `joybot-engine/addon/joybot/dashboard/plugin_api.py`, and `_folder_of` and `_refusals` in the same file
- `joybot-engine/tests/test_history.py`

## In scope

Reading, and running the code and its tests on temporary folders you make. You are read-only: you commit nothing. Your report is your final message; the orchestrator copies it under "Report".

## Not in scope

Every file. No fix: describe each finding with file, line, what goes wrong, and how it could be shown. Never run anything on a folder you did not make for the review.

## Constraints

Check by name: argument injection into `git` (a name or line beginning with `-`, a ref, an id), path traversal and links (a Workspace folder that is a link, a file inside that is a link to outside, a `.git` file pointing elsewhere), a folder inside a larger history, hooks and settings inside the folder's own `.git` that `git` would run or obey (`core.hooksPath`, `core.fsmonitor`, filters, `commit` hooks), what Undo all can lose (ignored files, files in use, a failed step half-way), the bring-back id, time limits, what reaches a message or a log, and the identity used for a save.

Set up first, in PowerShell, from your worktree's root: `. $env:TEMP\joyfillia-worker-env.ps1`, then `. .\activate.ps1`. Never print the first file's contents. The add-on's tests need no `pnpm install`. Another worker runs tests on this computer: run only `test_history.py` and your own trials.

## Skills to load

`security-review`

## Done when

"Report" lists every finding with a severity (must fix before `main`, should fix, note), file and line, and a way to show it; or says plainly that none was found for a heading of "Constraints", heading by heading.

## Stop and report if

- the same error comes a second time
- something outside the scope must be touched
- a secret or a permission is needed

## Report

Copied by the orchestrator from the reviewer's final message, 21 November 2026.

# Vuln 1: Command execution: `joybot-engine/addon/joybot/history.py:61-64` (`_run`), reached by every `/folders/history/*` door in `plugin_api.py`

* Severity: High
* Category: `command_injection` / privilege escalation (git config and hooks taken from the folder's own `.git`)
* Confidence: 9/10, from reading the code. I did not run it.
* Description: `_run` runs `git -C <workspace folder> …` with no override of repo-local config or hooks. `_kept()` only checks that the toplevel is the folder itself. It does not check that `.git` is trusted. Git reads `<folder>/.git/config` and `<folder>/.git/hooks/` and runs what they name:
  - `core.fsmonitor=<command>` runs on `status`, `add`, `diff` and `reset`.
  - `filter.<name>.clean` and `.smudge` run when a `.gitattributes` in the folder selects them, on `add -A` and `status`.
  - `pre-commit` and `commit-msg` hooks run on `git commit`.
  
  Brief 004 notes that "the Owner's own commit hooks … are respected". That covers the Owner's hooks, but it also covers hooks that came with the folder's contents.
* Exploit Scenario: The folder's content is untrusted by the project's own threat model (an Agent, a downloaded project, a cloned or zipped repo).
  1. An Agent working in a Workspace folder, or a project folder the Owner downloaded or unzipped that already contains `.git`, has `.git/config` with `[core] fsmonitor = <command>`. It could also have `.git/hooks/pre-commit`, or a `.gitattributes` plus a `filter` entry.
  2. `.git` sits inside the folder, so an Agent can write it with an ordinary file edit. That edit is an ordinary in-folder write and needs no Approval.
  3. `safe.directory` does not help. The folder belongs to the Owner, and the check only catches folders owned by someone else.
  4. The Owner opens the changes list (`/folders/history/changes`, which runs `git status`). Or they press Save or Undo all.
  5. Git runs the planted command as the Owner, outside the Agent's tool guard, Approvals and Budgets. This is arbitrary code execution on the Owner's PC, and a full escape from the Workspace's folder.
* Recommendation: Run git with repo-controlled execution switched off, in `_run`, for every call:
  - Pass `-c core.fsmonitor=false`, `-c core.hooksPath=<empty temp dir>` and `-c core.sshCommand=` (or the equivalent).
  - Pass `-c core.editor=true`.
  - Use `--no-verify` on `commit`.
  - Neutralise filters. Either refuse any folder whose `.git/config` defines `filter.*`, `core.fsmonitor` or `core.hooksPath`, or strip the repo-local config. For example, set `GIT_CONFIG_GLOBAL` to a clean file and use `-c` overrides, or run with `GIT_ATTR_NOSYSTEM` and `--no-ext-diff`.
  - Alternatively, create the history in a Joyfillia-owned git dir (`--git-dir` outside the folder, `--work-tree` the folder). Then the folder's own `.git` is never read.
  - Add a test with a planted `core.fsmonitor`, `pre-commit` hook and `filter.*.clean` that writes a marker file. The test asserts the marker never appears after `changes`, `save`, `undo_all` and `ensure_history`.

## Checked, no finding (by heading of "Constraints")

I read the code only. I ran nothing and made no changes.

* **Argument injection into git:** None found.
  - File names never reach git as arguments; every call uses `-- .` with `--literal-pathspecs`.
  - The save line goes in as the value of `-m`, so a leading `-` is harmless.
  - The bring-back id is checked with a full-match regex for 40 or 64 hex characters and then compared to the refs Joyfillia made.
  - `most` is a bounded int.
* **Path traversal and links:** None found.
  - `_folder` resolves the folder, and `_kept` requires the git toplevel to be that same folder.
  - Git does not follow symlinks inside the folder on `add`, `restore` or `reset`.
  - A `.git` file or `core.worktree` pointing elsewhere changes the toplevel, which `_kept` then refuses.
* **Folder inside a larger history:** Refused, through the `samefile` toplevel check.
* **Hooks and settings in the folder's `.git`:** This is the finding above.
* **What Undo all can lose:** No unrecoverable loss found.
  - `clean` has no `-x` and a single `-f`, so ignored files and nested repos are left alone.
  - What is removed is first committed to a hidden ref through a temporary index.
  - A failed step part-way leaves the hidden ref in place.
* **Bring-back id:** Validated and tied to Joyfillia's own refs. The refusal while the folder has changes avoids mixing.
* **Time limits:** Every call has a timeout of 30 s or 120 s, and it raises words, not git output.
* **What reaches a message or log:** None found. Git's stderr is never returned. Only fixed phrases are returned.
* **Identity for a save:** None found. The code reads with `config --get` and writes nothing. It passes `-c user.*` for that one call only when none exists.
* **Authorization of the doors:** Each door resolves the folder from a Workspace id the store already holds through `_folder_of`, which refuses a missing or invalid folder.

## Verification

21 November 2026: the finding was read against `history.py` and is real: `_run` overrides none of the folder's own settings or hooks, and an Agent's write inside the folder needs no Approval. 004 is sent back once with the fix. The other headings were checked by the reviewer and found clean.
