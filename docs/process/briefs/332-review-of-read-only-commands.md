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

**Verdict: BLOCK.** Two doors the card used to shut on `main` are open on the branch: a line that overwrites an instruction file raises no card. Everything else I tried held.

**1. `echo`, redirected with PowerShell's `*>`, writes an instruction file with no card.** `folder.only_reads` (folder.py:2204) now calls `echo` and `printf` readers, so `instructions._changed_words` (instructions.py:176) keeps only the word after an arrow. Its `_ARROW` (instructions.py:152) and the new `_arrowed` (instructions.py:187) do not know `*>` or `*>>`, so the file after it is dropped.
- Shown: `echo x *> AGENTS.md` through the hook (`engine.tool`, temp test, not committed): `main` asks, branch `go`. `printf x *> AGENTS.md` likewise. In PowerShell it overwrites the file (`echo x *> AGENTS.md; Get-Content AGENTS.md` printed `x`).
- Smallest fix: let both `_ARROW` and `_arrowed` take a leading `*` (`^(?:\d*|&|\*)>>?[|&]?$`), and add twins. I did not run the fix. `cat x *> AGENTS.md` goes on `main` too: older gap, the same fix covers it.

**2. A word made when the command runs, given to `find` or `git`, becomes a writing option and no card is raised.** `only_reads` judges the literal words only, and a made name is no longer asked for a command that "only reads" (instructions.py:164, `_changed_words`).
- Shown, hook level, all `go` on the branch (all asked on `main`): `find . -name AGENTS.md ${D:--delete}`, `find . -name AGENTS.md -$(echo delete)`, `git log ${X:---output=AGENTS.md}`, `git log $(echo --output=AGENTS.md)`. Real shell: `git log ${X:---output=AGENTS.md}` replaced AGENTS.md with the log text. The `-exec$E`, `-fprint$E` forms ask on `main` and not on the branch.
- Smallest fix: in `only_reads`, `find`, `git` and `rg` (the programs read by their words) count as writing when any word holds `$`, a backtick or `{`. A made word to `echo`, `ls`, `cat` stays harmless. Add twins for each of the four lines. This also closes the made-word `rg --pre=` door, which is older than this change.

**Held, tried and checked.**
- Differential run: 619 command shapes x 5 judgements (settings from a profile and from outside, instruction file with a name and with `$F`, folder hold) on `main` and on the branch. Every other card that went away is a command that only reads, or a no-op: `echo x > /dev/null AGENTS.md`, `echo x >&2 AGENTS.md`, `git log -- AGENTS.md`, `rg --pre` now asks.
- `find` (`-delete`, `-exec*`, `-ok*`, `-fprint*`, `-fls`, upper case, joined `-fprint=x`, `.exe`, path, `env`/`nohup`/`time` in front), `git` (`-c`, `-C`, `--exec-path`, `--output`/`--out`/`--ou`, `worktree list; worktree add`, `branch -d/-f/new`), arrows of every spelling, `| tee`, `| sh`, `&&`, `;`, new line, `$(…)` and backtick with an inner writer, `cmd /c`, `powershell -c`: still ask.
- `echo AGENTS.md | xargs rm`, `find . -name AGENTS.md | xargs rm`, `git ls-files AGENTS.md | xargs rm`: the instruction rule no longer asks them, but the hook still asks ("sending outside" card). Not a hole.
- The copy of the unsaved work: `guard.py` and `actions.py` are untouched by the diff, so it is still tried before every command.
- Sightings: sighting 1's exact line, and `echo $HOME` beside `AGENTS.md`, raise no card; `echo x > $F` still does (the builder's tests, which I ran, and my own probe).
- Tests: additions only (the only edited line is the `VERSION` pin); the builder's red-first claim was not re-run. They go through `folder.only_reads`, `settings_change`, `instructions.changed` and the hook. They do not twin a made word for `find` or `git`, nor `*>`: the two holes above.
- Engine-untouched diff prints nothing.

**Nits and older gaps (not blocking).**
- `echo x <> AGENTS.md` creates an empty file with no card (`main` asked; `ls <> x` never did). The fix of finding 1 does not cover `<>`.
- `echo x >| AGENTS.md` raises no card on `main` either: the reader splits at the `|`.
- `find . -delete` alone deletes instruction files with no card on `main` too; `echo $(find . -delete)` was caught on `main` only by accident.
- `own_places.py:207` still reads `ONLY_READ`: builder's debt (a).

**Ran:** `test_instructions.py` + `test_folder.py` (620 passed); 37 selected tests of `test_guard_hooks.py` (passed); my probes (`/tmp`, not committed); the hook-level probe, deleted. **Not run:** the full suites, the app, `test_guard_actions.py` (not touched by the diff), the fixes above.


## Verification

15 December 2026, the orchestrator. The report's branch changed one file, merged. The block was real: both lines are twins in brief 329's tests now and failed before its fix. The reviewer's differential run was not repeated by me; my own probe (62 lines) came later, on the fixed branch.

Score: done-when=2 scope=2 checks=2 proof=1 strategic=2 record=2
