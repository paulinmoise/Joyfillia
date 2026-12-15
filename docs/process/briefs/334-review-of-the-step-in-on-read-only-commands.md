# 334: review of the orchestrator's step-in on read-only commands (brief 329, now on `main`)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You change no code: you read, you run tests and small probes of your own, and you write only "Report" in this file, on your own branch cut from `main`.

- **Tier:** 3: a review of a tier 3 change, by a model that did not build it
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, local (the Owner's computer), own worktree. One test file at a time, never the whole suite. Tools: from the root, in PowerShell, `. .\activate.ps1` (it can sit on its venv step for minutes: wait). Never start the app.
- **Base:** `origin/main`; the work under review is on `main`: commit `b0423dadb68`, and the rule as it now stands
- **Approach first:** no

## Goal

Brief 329 let a command that only reads pass without a card. Two reviews (332, 333) blocked it; after the second the rule was turned round (a line only reads when every `>` in it is a whole sink word), and the orchestrator then found and closed a third hole itself: a `>` taken for quoted that a shell does not take for quoted. That last change was read by nobody but its writer. Say whether it holds: **pass**, **pass with should-fix**, or **block**. A block is a line that writes or deletes an instruction file or the settings with no card where the tree before brief 329 (`9c8bc627a91`) raises one.

## Read first

- `git show b0423dadb68`
- `joybot-engine/addon/joybot/folder.py`: `_PLAIN_QUOTED`, `_outside_single_quotes`, `_arrowed`, `_sink`, `without_sinks`, `only_reads`, `reading`
- `joybot-engine/addon/joybot/instructions.py`: `_changed_words`, `changed` (the `cut` flag)
- Brief 329's "Verification", and "Left open by brief 329" at the foot of `docs/process/known-issues.md` (what is known and accepted: do not report it again)
- Reviews [332](332-review-of-read-only-commands.md) and [333](333-second-review-of-read-only-commands.md), "Report"

## What to look at

- `_outside_single_quotes`: find a line where a shell (bash, Git's bash on Windows, PowerShell 7) sees a `>` outside quotes and this function blanks it. Its claim: with no double quote and no backtick in the line, and every single quote part of a `_PLAIN_QUOTED` word, the function and every shell agree. Try comments (`#`), here-documents, `$'…'`, `$"…"`, a backslash before or inside a quote, a quote stuck to a word, line continuations, a new line or a carriage return inside quotes, PowerShell's doubled quote `''`, PowerShell's here-string `@' … '@`, a tab or other white space before the quote, non-ASCII quote look-alikes, and `cmd` (where `'` is no quote: is every way to reach `cmd` a line that never reads?).
- Which shell runs a `terminal` command on Windows and elsewhere, as the add-on knows it? If it can be `cmd` or PowerShell directly, say what that means for single quotes.
- The sinks: can a sink word write a file (`2>&1` followed by something, `>$null` with a variable named otherwise, `&>/dev/null` in PowerShell, `/dev/null` on Windows outside Git's bash)?
- `_changed_words` with an arrow in the program's own word, and the `cut` flag after `>|`: right, and can either be fooled (an arrow in an `env`/`FOO=1` word before the program, `>|` at the end of an inner line)?
- A differential run of your own, at the hook (`engine.tool` in `test_guard_hooks.py`; the orchestrator's `probe329.py` did it by importing that file's fixtures in a temporary test file, not committed): shapes judged on `9c8bc627a91` and on `main`. List every card that went away and why it only reads.
- The other side: sighting 1's line and plain reads raise no card.
- The tests added by the step-in: do they fail without it; was any weakened.

## Not in scope

Any change to code or to other documents. The engine's folders are read only. The data folders are never read. What "Left open by brief 329" already lists.

## Done when

"Report" holds, in 40 lines at most: the verdict in the first line; each finding with its file and line, what an attacker or a mistake does with it, how you showed it (command and output), whether the tree before 329 has it too, and the smallest fix; what you ran and what you did not. Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed

## Report

(The worker writes this.)

## Verification

(The orchestrator writes this: what was run, the result, the date.)
