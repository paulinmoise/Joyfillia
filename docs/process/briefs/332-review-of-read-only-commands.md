# 332: review of a command that only reads raising no card (brief 329)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You change no code: you read, you run tests and small probes of your own, and you write only "Report" in this file, on your own branch cut from `main`.

- **Tier:** 3: a review of a tier 3 change, by a model that did not build it
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, local (the Owner's computer), own worktree. One test file at a time, never the whole suite: other runs may be going. Tools: from the root, in PowerShell, `. .\activate.ps1`. Never start the app.
- **Base:** `origin/main`; the work under review is `origin/room/329-a-command-that-only-reads-raises-no-bcjg`
- **Approach first:** no

## Goal

Say whether the change of brief 329 may be merged: **pass**, **pass with should-fix**, or **block**. A block is a hole a real attacker could use, a lost or wrong piece of the Owner's data, or a broken rule at a trust boundary of [the code standard](../../engineering/code-standard.md).

## Read first

- The brief under review, with its Threat note, Approach and Report: `git show origin/room/329-a-command-that-only-reads-raises-no-bcjg:docs/process/briefs/329-*.md` (find the exact name with `git ls-tree`)
- The diff: `git diff origin/main...origin/room/329-a-command-that-only-reads-raises-no-bcjg -- joybot-engine apps/desktop`
- [The code standard](../../engineering/code-standard.md), parts 2 and 3
- The ledger's rulings of 14 December 2026

## What to look at

- `folder.only_reads(words)`: the one place that says a command only reads. For every program it knows as a reader, try to make it write or run something while still being taken for a reader: `find` (`-delete`, `-exec`, `-execdir`, `-ok`, `-okdir`, `-fprint`, `-fprintf`, `-fprint0`, `-fls`, and spellings with a different case or joined arguments), `git` (a listing word with `-c core.pager=…`, `-c alias.…`, `--exec-path`, `--output=`, `-o`, `worktree add` after `worktree list` on one line, `git status` in a folder whose config runs a program: see what the add-on's own git rules already forbid), `echo` and `printf` with an arrow, a pipe into `tee`, `sh`, `xargs`, `rg --pre`, `ls` or `cat` with an arrow, command substitution with a backtick or `$(…)` whose inner command writes, a line of several commands where only the first reads (`;`, `&&`, `||`, a new line), PowerShell and cmd spellings (`>`, `Out-File`, `Set-Content`, `|`), and words that hide a program (`env`, `command`, `nohup`, `time`, a path to the program, a `.exe` ending, upper case on Windows).
- Each rule of the guard that now asks `only_reads`: the settings rule, the instruction-file rule (brief 318), the folder hold, the notes and skills rules. Did any card that fired on `main` for a writing command stop firing? Run the twins the builder wrote, then write your own.
- The orchestrator's ruling (ledger, 14 December 2026): the copy of the unsaved work is still tried before every command. Confirm no path skips it now.
- The two sightings of the brief: the exact line of sighting 1 raises no card; `echo $HOME` beside an `AGENTS.md` raises none; `echo x > $F` beside it still does.

- For each road in the brief's Threat note: is it really closed? Try to break it with a probe or a test of your own (do not commit it; describe it so it can be repeated).
- The code standard: which rules of part 3 does the diff break; did a debt of part 5 grow; does the rule have one owner.
- The tests: do they fail without the behaviour; do they go through the public door; was any existing test weakened, and where an existing test was changed, does it still assert what it asserted.
- Secrets, logs (kinds and counts only), words a person reads (plain, no other product named).

## Not in scope

Any change to code or to other documents. The engine's folders are read only. The data folders are never read.

## Done when

"Report" holds, in 40 lines at most: the verdict in the first line; each finding with its file and line, what an attacker or a mistake does with it, how you showed it (command and output), and the smallest fix; what you ran and what you did not. Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed

## Report

(The reviewer writes this.)

## Verification

(The orchestrator writes this: what was run, the result, the date.)
