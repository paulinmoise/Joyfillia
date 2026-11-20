# 017: security review of 015, Get the latest and Share them

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. It talks to the folder's online copy over the network with the Owner's own git sign-in
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, local, its own worktree. A different model from the builder's
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** no

## Goal

Find what is wrong in brief 015's code before it reaches `main`. Look for any way that a screen, an Agent or a folder's content makes Joyfillia:

- send more than the current branch, or send to a place other than the folder's own online copy
- leave the folder half-merged, or overwrite unsaved work
- hang
- run a program a folder names
- show or log a password, key or token
- share without the Owner's own press

The work is on the local branch `room/015-get-the-latest-and-share-builder-opu-cieb`, with the report at `a8d166b36b`. Read it with git (`git show`, `git diff origin/main...a8d166b36b`, `git archive` into a temporary folder). Do not check it out over your own tree.

## Read first

- `docs/process/briefs/015-get-the-latest-and-share.md`: the brief, its threat note, its approach and its report
- `docs/decisions/ledger.md`, 21 November 2026: the ruling on the doors' trust in the app's sign-in
- `joybot-engine/addon/joybot/history_online.py`, whole, and how it uses `history.py` and `history_copies.py`
- The doors under `/folders/history/online/` in `dashboard/plugin_api.py`
- `apps/desktop/src/plugins/joybot/shell/SaveAndShare.tsx` and `history.ts`

## In scope

"Report" in this file. Temporary folders outside the repository for trials.

## Not in scope

Every file in the repository except this brief's "Report". Do not fix anything; report it.

## Constraints

Check each of these by name:

- **What is sent:**
  - a push with a refspec, `--all`, `--mirror` or `--tags` brought in by settings: `remote.*.push`, `push.followTags`, `remote.*.mirror`
  - a branch whose upstream is another remote or another branch
  - a detached `HEAD`
  - a branch name that starts with `-`
- **Where it goes:**
  - `url.*.insteadOf` and `pushInsteadOf`, also in an included config or the global config
  - `remote.*.url` with `ext::`, `fd::`, `file://` or a path to another folder
  - `remote.*.vcs`, `remote.*.receivepack` and `uploadpack`
  - `core.sshCommand`, `GIT_SSH` and `credential.helper` with `!`
  - `http.proxy`, and a proxy from the environment
- **Getting the latest:**
  - unsaved and ignored files in the way
  - a clash
  - a forced update on the online copy
  - a failure part-way
  - a time limit hit part-way
- **Hangs:**
  - a sign-in prompt, from the terminal or a window
  - a server that never answers
  - the Windows launcher, and whether the whole process tree is ended
- **Secrets:** a token in a remote's address or in git's output, and whether it ever reaches a message, a log or the screen.
- **The doors:**
  - the 401 without the app's sign-in
  - the input checks
  - whether an Agent's own `git push` still gets its card
- **Ordinary work refused by mistake:** an ordinary GitHub-style remote over https or ssh with the Owner's existing sign-in; a single `pushurl`.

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
