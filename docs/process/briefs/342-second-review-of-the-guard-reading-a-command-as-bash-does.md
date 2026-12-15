# 342: second review of the guard reading a command as bash does (brief 335 after send-back 1)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You change no code: you read, you run tests and small probes of your own, and you write only "Report" in this file, on your own branch cut from `main`.

- **Tier:** 3: a review of a tier 3 change (the guard), by a model that did not build it
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, local (the Owner's computer, Windows; commands run in Git bash), own worktree. One test file at a time, never the whole suite. Tools: from the root, in PowerShell, `. .\activate.ps1` (it can sit on its venv step for minutes: wait; `python -m ruff` if `ruff` is not found). Never start the app. Never stop or touch the Owner's open app or its engine.
- **Base:** `origin/main`; the work under review is `origin/room/335-the-guard-reads-a-command-as-bash-do-mw6g` at `17a382be240` (the report is `04525610506`)
- **Approach first:** no

## Goal

Review [339](339-review-of-the-guard-reading-a-command-as-bash-does.md) blocked brief 335 on two roads: a string bash keeps to run later (`trap`, `alias`, …) and `own_places` outside a Workspace. The builder answered in one send-back. Say whether 335 may now be merged: **pass**, **pass with should-fix**, or **block**. A block is as in 339: a line that writes, deletes or runs something, or reads another Agent's keys, with no card where a card is owed; a plain read that now cannot be done; a reader that hangs or eats memory; a broken rule at a trust boundary of [the code standard](../../engineering/code-standard.md). You have no memory of review 339: read its Report, do not trust it, and do not repeat its 1,000 lines; go where it did not.

## Read first

- Review 339's Report (the ten points) and the orchestrator's send-back in brief 335: `git show origin/room/335-the-guard-reads-a-command-as-bash-do-mw6g:docs/process/briefs/335-the-guard-reads-a-command-as-bash-does-or-asks.md` (the part "Send-back 1" of the Report, with its list of builtins covered and judged to need nothing)
- The send-back's diff, guard files only: `git diff f0088cb681f 17a382be240 -- joybot-engine/addon/joybot/bash_reading.py joybot-engine/addon/joybot/folder.py joybot-engine/addon/joybot/handed.py joybot-engine/addon/joybot/instructions.py joybot-engine/addon/joybot/own_places.py joybot-engine/tests` (other files in that range came from `main`)
- [The code standard](../../engineering/code-standard.md), parts 2 and 3

## What to look at

- **Every line of 339's points 1, 2 and 3**, at the hook (`pre_tool_call`), inside a Workspace and outside any, with a scratch folder standing in for the data folder: asks or is refused? Then their neighbours the builder did not list. For strings kept to run later: `trap` with a signal number or name in other spellings, `trap -- '…'`, a function defined on the line and named by `trap`, `complete -F`, or `PROMPT_COMMAND`; `declare -f`/`typeset` tricks; `export -f` then a child shell; `command_not_found_handle`; `BASH_ENV`, `ENV`, `BASH_FUNC_x%%` in front of a shell; `SHELLOPTS`/`BASHOPTS`; `PS4` with `set -x`; `bind -x`; `coproc`; `enable -f`; `hash -p`; `source <(…)`; `. /dev/stdin <<<…`; `exec` with a redirect; `fc`, `history -s` then `!!`; `printf -v` into a name later run with `eval "$x"` or `$x`; `"${x@P}"`, `${x@E}`; arrays run as commands (`"${a[@]}"`); `xargs`, `find -exec`, `parallel`, `env -S`, `timeout`, `nohup`, `watch`, `script -c`, `ssh … localhost`, `git -c alias.x='!…' x`, `git config alias`, `git … --exec`/`-x`, `GIT_EXTERNAL_DIFF`, `GIT_SSH_COMMAND`, `PAGER`/`GIT_PAGER`/`core.pager`, `EDITOR`/`VISUAL` with `git commit`, `make` with a made Makefile, `npm`/`pnpm run` with a script written on the line, `python -c`, `node -e`, `perl -e`, `awk 'BEGIN{system(…)}'` and `awk '{print > "f"}'`, `vim -c`, `ed`, `sed -n '…w f'`, `sed -i`, `tar --to-command`, `--use-compress-program`, `-I`, `zip -TT`, `curl -o`/`-K`, `wget -O`, `openssl … -out`, `sqlite3 … '.shell'`/`.output`, `ssh-keygen -f`.
- **The backstop (A.2):** any single word of a command, read as a line, that writes an instruction file or an own place, asks. Is it applied to every word, after bash's quote removal, in every rule that owes it (instruction files, own places, the settings)? Can it be dodged by splitting the code over two words that bash joins (`eval a b`), by a word built from a name (`x='> AGENTS.md'; trap "echo y $x" EXIT`), by `$'…'`, by a here-document as the kept string, by base64 or `rev` or `tr` then a shell (which rule owns encoded lines; does it ask)? What does it cost: thirty ordinary lines of your own, different from 339's and the builder's, with quoted text holding `>` (commit messages, `rg`/`grep` patterns, `echo` of a sentence, `jq` filters, SQL, `awk` comparisons): how many ask that `origin/main` lets go? The builder found one (`rg 'x > AGENTS.md' src`); the orchestrator accepted that one.
- **`own_places` (B):** reads and writes of each kind of own place (another Agent's profile and keys, the hooks, the settings, the Vault, the store), by `$'…'`, by a name set on the line, by `~`, by an 8.3 short name, by `\\?\` and UNC spellings, by a different case, by a junction or link made on the same line, by `cd` into the place then a bare name, by `pushd`, by a glob, by `find <place>`, by `tar`/`cp`/`robocopy` out of it. Outside any Workspace and inside one. The builder says where bash's reading cannot be made the cannot-read card asks first: show one such line at the hook.
- **The delete card and the send rules** are said to hold without the new reader, and one thing is said unchecked: a program name spelled like `$'cu\x72l'` hiding a send. Check it: does a send or a delete spelled so raise its card?
- **Bounds (D):** the cache (lines up to 1 KiB, plus the 4 last long ones): memory after 1,000 different hostile lines of 64 KiB; time for the worst line you can build in ten tries (the backstop reads every word as a line: does a line of many quoted words, each itself a long line, multiply? a word that holds a word that holds a word, to depth 16?). Over one second in the reader, or an exception that leaves the hook with no answer, is a finding.
- **The five idioms (E)** go again: do they go because bash's reading shows no write, or because a check was loosened? Find the lines that changed and say which.
- **The differential (F):** broken on purpose once for `trap`, once for `own_places`: red? Still contained (own temp folder, no network, nothing left behind), still steady?
- **Tests:** any weakened, skipped, deleted or turned in the send-back; do three new tests of your choice fail without their code.
- **`./ls` (C):** a program written with a path no longer counts as the reader; `./x` in general was tried and dropped for one card on `./run`. Is what is left sound: `./ls` made on an earlier line of the same Session, or already in the folder, goes as what?

## Not in scope

Any change to code or to other documents. The engine's folders are read only. The data folders are never read, and their path is never written. What 339's point 10 names for the next brief (one `handed.writes(line)`; the older arrow readers removed) and the old 64 KiB-word minute in the hook: recorded, not this review's. State carried between calls, unless a line shows it bites today. PowerShell's own reader.

## Done when

"Report" holds, in 45 lines at most: the verdict in the first line; each finding with its file and line, what goes with no card or what is wrongly stopped, whether it is also on `origin/main`, how you showed it (the line, the command and its output), and the smallest fix; your count for the backstop's cost; what you ran and what you did not. Pushed on your own branch. Probes are made in a scratch folder outside the worktree and deleted; no probe file is committed; say so.

## Stop and report if

- a secret or a permission is needed
- a probe would have to touch the real data folder, the Owner's app or its engine

## Report

## Verification
