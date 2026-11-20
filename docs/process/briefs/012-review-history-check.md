# 012: security review of 011, the history check after an Agent's tool call

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The guard and Approval
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, local, its own worktree. A different model from the builder's
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** no

## Goal

Find what is wrong in brief 011's code before it reaches `main`. Look for any way that an Agent can leave a code-running hook or setting in a Workspace folder's hidden history, past this check, for the Owner's own git to run. Look also for anything ordinary that is now wrongly held, and anything that could lose or corrupt the Owner's own history.

The work is on the local branch `room/011-history-check-after-a-turn-builder-o-wzrp`:

- `3ae48c037c`: the work
- `8fefc8462e`: the merge of main
- `024a8d0439`: the report

Read it with git (`git show`, `git diff b881bb98d5 024a8d0439`, `git archive` into a temporary folder). Do not check it out over your own tree.

## Read first

- `docs/process/briefs/011-history-check-after-a-turn.md`: the brief, its threat note, its approach and its report
- `docs/process/briefs/009-review-guard-the-folders-history.md`, "Report" and "Re-check": what the guard before this one let through, and why this check exists
- `docs/decisions/ledger.md`, 21 November 2026: the rulings on the history check
- The diff: `git diff b881bb98d5 024a8d0439`
- `joybot-engine/addon/joybot/history_watch.py`, whole
- How `guard.py` calls it, before and after a tool call
- The new door in `dashboard/plugin_api.py`
- The change in `books.py`
- `apps/desktop/src/plugins/joybot/books/useAnswers.ts` and `api.ts`

## In scope

"Report" in this file. Temporary folders outside the repository for trials.

## Not in scope

Every file in the repository except this brief's "Report". Do not fix anything; report it.

## Constraints

Check each of these by name:

- **Plants the check can miss:**
  - a hook or setting written in the same call that the check reads its "before"
  - a hook with a name git runs that is not in a list (every name git runs from `hooks/`)
  - `core.hooksPath` pointing outside `.git`
  - `include.path` and `includeIf`, with a relative path, a `~` path, or a chain of includes
  - the config of a copy under `.worktrees/` (`config.worktree`, `extensions.worktreeConfig`)
  - a `.git` file that points elsewhere
  - a history moved by `--separate-git-dir`
  - a nested history
- **Gaming the check:**
  - a race between the check and a command that keeps running after its call ends
  - symlinks and junctions inside `.git` or `hooks/`
  - a very large file
  - a file the check cannot read (permissions, locked by another program)
- **Keep and Remove:**
  - Keep restores exactly what was held, and only that
  - Remove deletes only the held thing
  - neither can be steered by an id or path from the request to touch a file outside `joyfillia-held/` or outside the folder's history
- **The new door:** who can call it, and whether its input is checked.
- **The `books.py` change:** a held card must survive a restart, and no other kind of card may be kept by mistake.
- **The allow-list of settings:** every key git or its tools write on init, clone, worktree add, fetch and pull that is wrongly held. Every code-running key that is wrongly free.
- **Where nobody can be asked:** a Task, a schedule, or Approvals switched off.
- **What the log holds:** nothing from the folder printed whole.
- **Speed:** a call with nothing new runs no git process.
- **Ordinary work wrongly held:** the Owner's own `git commit`, `git pull`, `git worktree add` between calls; Joyfillia's own history module (Save, Undo all, copies).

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

(Copied by the orchestrator from the reviewer's final message.)

## Verification

(The orchestrator writes this.)
