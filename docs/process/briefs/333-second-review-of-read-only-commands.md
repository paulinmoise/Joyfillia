# 333: second review of a command that only reads raising no card (brief 329, after a block)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You change no code: you read, you run tests and small probes of your own, and you write only "Report" in this file, on your own branch cut from `main`.

- **Tier:** 3: a review of a tier 3 change, by a model that did not build it
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, local (the Owner's computer), own worktree. One test file at a time, never the whole suite: other runs may be going. Tools: from the root, in PowerShell, `. .\activate.ps1`. Never start the app.
- **Base:** `origin/main`; the work under review is `origin/room/329-a-command-that-only-reads-raises-no-bcjg` at `ec2a353ade3` or later
- **Approach first:** no

## Goal

Review 332 blocked brief 329: two kinds of command that `main` stops with a card passed on the branch and overwrote an instruction file. The builder has answered (commit `edd81f393d7`). Say whether the change may be merged now: **pass**, **pass with should-fix**, or **block**. A block is a hole a real attacker could use, a lost or wrong piece of the Owner's data, or a broken rule at a trust boundary of [the code standard](../../engineering/code-standard.md).

The measure is `main`: a writing command that raises a card on `main` and none on the branch is a block. A gap that `main` has too is a note, not a block.

## Read first

- The first review: [332](332-review-of-read-only-commands.md), "Report"
- The brief under review with its Report and the send-back's answer: `git show origin/room/329-a-command-that-only-reads-raises-no-bcjg:docs/process/briefs/329-*.md` (find the exact name with `git ls-tree`)
- The fix alone: `git show edd81f393d7 -- joybot-engine`; the whole change: `git diff origin/main...origin/room/329-a-command-that-only-reads-raises-no-bcjg -- joybot-engine apps/desktop`
- [The code standard](../../engineering/code-standard.md), parts 2 and 3
- The ledger's rulings of 14 December 2026

## What to look at

- Each line review 332 showed: does it ask now, at the hook (`engine.tool`), not only in the unit? `echo x *> AGENTS.md`, `printf x *> AGENTS.md`, `cat x *> AGENTS.md`, `echo x <> AGENTS.md`, `find . -name AGENTS.md ${D:--delete}`, `find . -name AGENTS.md -$(echo delete)`, `git log ${X:---output=AGENTS.md}`, `git log $(echo --output=AGENTS.md)`, the `-exec$E` and `-fprint$E` forms, a made word to `rg --pre=`.
- The fix added more than was asked: "a line that redefines a name, or prints into a writing command, reads nothing (`folder.reading`)". Read it as new code: is it right, is it in the one module that owns the rule, can it be fooled (an alias or function defined on one line and used on the next, `Set-Alias`, `function echo {…}`, `alias ls=`, `doskey`, a name redefined inside `$(…)`, a pipe into a writer reached through a made word)?
- Do the differential run again, your own way: many command shapes, judged on `main` and on the branch, for the settings rule, the instruction-file rule and the folder hold. List every shape whose card went away and say for each why it only reads. Look hardest at spellings the word-reader may not know: PowerShell (`*>`, `2>&1 >`, `| Out-File`, `| Set-Content`, `| Add-Content`, `| tee`, `&`, a call operator, backtick escapes, `--%`), cmd (`^`, `%VAR%`, `&`, `|`), POSIX (`>|`, `<>`, `&>`, `>&`, here-documents, process substitution `>(…)`, brace expansion, `$'…'` quoting, a line continuation, a tab or a new line as separator).
- The other side: the two sightings still raise no card (sighting 1's exact line; `echo $HOME` beside an `AGENTS.md`), and `echo x > $F` still asks. Did the fix bring back false alarms for plain reads?
- The copy of the unsaved work is still tried before every command (ledger, 14 December 2026).
- The tests: a twin for every line above; do they fail without the fix (take one rule out and see); was any existing test weakened.
- The code standard: rules of part 3 broken; a debt of part 5 grown; one owner for the rule.

## Not in scope

Any change to code or to other documents. The engine's folders are read only. The data folders are never read.

## Done when

"Report" holds, in 40 lines at most: the verdict in the first line; each finding with its file and line, what an attacker or a mistake does with it, how you showed it (command and output), whether `main` has it too, and the smallest fix; what you ran and what you did not. Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed

## Report

(The worker writes this.)

## Verification

(The orchestrator writes this: what was run, the result, the date.)
