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

**Verdict: BLOCK.** The step-in itself holds, but the tree still has a line that overwrites an instruction file with no card where `9c8bc627a91` asks: the `$null` sink (older than the step-in, from send-back 2; `main` has it).

**1. Blocks: `null=AGENTS.md; echo x >$null` raises no card.** `folder._NULL_SINK` (folder.py:2213) and `_sink`/`without_sinks` (2220-2237) treat `>$null`, `2>$null`, `*>$null` as thrown away. A `terminal` command runs under `bash -c` (tools/environments/local.py:1151-1160, Git's bash on Windows); there `$null` is an ordinary variable. `instructions._changed_words` never reads the assignment word `null=AGENTS.md` (words[0]) and the sink word is stripped before any made-word check.
- Shown: real Git bash writes AGENTS.md and `instructions.changed` returns None for `null=AGENTS.md; echo x >$null`, `null=AGENTS.md; echo x 2>$null`, `NULL=AGENTS.md; ls >$NULL`, `a=AGENTS; null=$a.md; echo x >$null`. At the hook (`engine.tool`, same file on both trees): `9c8bc627a91` asks, `main` goes. Differential on 5,604 shapes: 258 cards went; bash really writes for exactly these 4, the other 254 are reads.
- Smallest fix, tried in a scratch tree: `_sink` returns `word in _SINKS` (drop `_NULL_SINK`). All four ask; no new hole in c3/c4 probes. PowerShell is reached only as `powershell -c …`, which `reading` never lets read (`_HANDS_ON`, folder.py:2314), so the form buys nothing. Cost: 4 tests that pin `$null` as a sink fail and must be turned (`test_instructions.py` `test_output_thrown_away_keeps_a_reading_line_a_read[>$null|*>$null|2>$null|2>$NULL]`; `test_guard_hooks.py:1099` lists the same words). A card too many on a bash line with `2>$null`.

**2. Should fix: the `cut` word skips `_changed_words`' spellings.** instructions.py:243-245 adds `words[0]` bare. `echo x >| AGENT\S.md` and `echo x >| \AGENTS.md` overwrite with no card; `echo x > AGENT\S.md` asks. Same on `9c8bc627a91` (go), so not a block; the step-in closes `>| AGENTS.md` but not its spellings. Fix: `first = _changed_words(["", ">", words[0]], False) if cut else []` (scratch: both ask, `test_instructions.py` otherwise unchanged).

**3. Notes, older than 329, go on both trees, write (the reader's, not `_outside_single_quotes`):** `FOO=1>AGENTS.md ls` and `env FOO=1>AGENTS.md ls` (`handed.read` drops the assignment word before `_changed_words`, so the words[0] fix does not reach it); `echo x \' > AGENTS.md` and `\"` (the word reader takes the escaped quote as opening one); `ls >AGENTS.md<<E` (arrow stuck to a here-document); `echo x >$'AGENTS\x2emd'`. For each the function leaves the line unblanked and `_arrowed` is True; the miss is later.

**Held (what I tried)**
- `_outside_single_quotes`: a bash fuzz with real Git bash as the oracle, 4,992 random lines (quotes, `\`, `#`, `$'`, `$(`, here-docs, `<(`, CR/NL/tab, `‘’`, sinks, `>|`, `&>`, `*>`): 2,581 judged go, 7 really wrote, all 7 also go on `9c8bc627a91` (all in note 3). Plus 75 hand lines (comment with a quote then a new line, `'$(echo x > AGENTS.md)'` in a here-document, `\<newline>`, `''`, `'a'' > AGENTS.md '`, quote stuck to a word, CR in quotes): every one that writes asks. Why it holds: a hidden `>` needs a dead quote (comment, here-document body, escape, `$'`) to shift the pairing, and the regex pairs only on one line, with no `\`, `"` or backtick anywhere, so a dead quote leaves a lone `'` and the line stays unblanked.
- Shells: `cmd` and PowerShell are reached only by `cmd /c`, `powershell -c`, `| sh`, `eval`, `source`: all in `_HANDS_ON`, none reads; `bash -c`, `sh -c`, `| bash`, `eval`, `source` ask in my run. So `''` and `@'…'@` never meet the function on a reading line.
- Sinks: `echo x 2>&1 AGENTS.md`, `>/dev/null 'AGENTS.md'`, `>&/dev/null`, `1>/dev/null`: reads, correct. `> /dev/null > AGENTS.md`, `2>&1 > AGENTS.md`, `>(…)`, `<>`, `>&2` all ask. `/dev/null` as a sink is only wrong outside Git's bash, which no `terminal` path uses.
- `_changed_words` with an arrow in the program's word: `ls>AGENTS.md`, `FOO=1 ls>AGENTS.md`, `env ls>AGENTS.md`, `exec/time/nice ls>`, `>AGENTS.md ls`, `ls &&>AGENTS.md`, `exec >AGENTS.md` ask now (all but `FOO=1 ls>` and `2>` went before). `cut` at the end of an inner line (`bash -c 'echo x >|'` then a new line) asks too much, never too little.
- Hook differential, 88 shapes on both trees: 72 differ. Cards gone: sighting 1 and plain reads with output thrown away or an arrow in a plain-quoted word; plus the 3 `null=` lines above. Cards new: `>|`, `ls>x`, `*>`, `>&2`, `<>`, `$'>'` (false alarms: `rg x $'>' AGENTS.md >&2`, `ls; cat <> AGENTS.md`). Sighting 1 and `grep 'a > b' AGENTS.md`, `rg '=>' . 2>/dev/null` go.
- Tests: the step-in adds 24 lines and removes none. With the step-in taken out (scratch), 7 of the 11 `HIDDEN` lines fail in `test_instructions.py`; 4 pass without it (pins only). `test_33` `test_guard_hooks.py:1085-1090` not mutated.

**Ran:** my probes in scratch trees (deleted); `test_instructions.py` on the tree with the step-in removed (7 failed, 181 passed) and with fix 1+2 (4 failed, the `$null` pins). **Not run:** full suites, the app, PowerShell or `cmd` by hand, the settings rule and folder hold at the hook (unit entry only), `test_guard_hooks.py`. One slip of mine: a nested here-document ran my probe lines in this worktree and overwrote `AGENTS.md`; restored at once with `git checkout -- AGENTS.md`, tree clean, nothing committed.

## Verification

15 December 2026, the orchestrator.

- The report's branch changed one file (`git diff --stat main...`), merged.
- **The block is real and was the orchestrator's own mistake:** send-back 2 of brief 329 told the builder to count PowerShell's `>$null` forms as sinks. A `terminal` command runs under bash, where `$null` is a name like any other: `null=AGENTS.md; echo x >$null` overwrote the file with no card. On `main` from the merge of 329 until this fix, the same day; no build was made from it.
- Fix on `main`, tests first (11 red: the review's four lines, `2>$null` and `*>$null` twins, the two `>|` spellings, four unit lines): `folder._NULL_SINK` is gone, so every `>$null` form is an arrow; `instructions.changed` reads the file after a cut `>|` through `_changed_words`, in every spelling. Four tests that pinned `$null` as a sink now pin the opposite. `VERSION` 177.
- Run after the fix: `test_instructions.py`, `test_folder.py`, `test_tool_lines.py`, and `test_guard_hooks.py` with the probe (65 lines now): 1,626 passed, 9 skipped, 1 xfailed. ruff passes.
- Hosted Windows run of the push (49450501469): 18 failing names; 17 are `main`'s own; the other, `test_cloud_pack.py::test_a_workspace_of_two_thousand_small_files_is_packaged_in_one_ask`, also failed on `main`'s earlier run 49418861787 and passed on a branch's: a fourth test that comes and goes on that machine, not touched by this change.
- Not run: the real app again (the change removes a sink and nothing else a person meets).
- The four notes of the report (an arrow in an assignment word, an escaped quote, an arrow stuck to a here-document, `$'…'` in the file's name) are older than 329 and go to known issues with the reader's other gaps.

Score: done-when=2 scope=2 checks=2 proof=2 strategic=2 record=2
