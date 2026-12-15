# 339: review of the guard reading a command as bash does, or asking (brief 335)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You change no code: you read, you run tests and small probes of your own, and you write only "Report" in this file, on your own branch cut from `main`.

- **Tier:** 3: a review of a tier 3 change (the guard: which command raises a card), by a model that did not build it
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, local (the Owner's computer, Windows; commands run in Git bash), own worktree. One test file at a time, never the whole suite. Tools: from the root, in PowerShell, `. .\activate.ps1` (it can sit on its venv step for minutes: wait). Never start the app. Never stop or touch the Owner's open app or its engine.
- **Base:** `origin/main`; the work under review is `origin/room/335-the-guard-reads-a-command-as-bash-do-mw6g` (code `f0088cb681f`)
- **Approach first:** no

## Goal

Three reviews in a row (332, 333, 334) blocked brief 329 on a spelling of a command that wrote a file with no card. Brief 335 answers the design, not the spelling: a new module, `bash_reading.py`, reads a line as bash does, behind one door, `handed.as_bash`; the instruction rule, the settings rule and the hold judge that reading beside their own and keep the stricter answer; where the reading cannot be made, a card asks. Say whether it may be merged: **pass**, **pass with should-fix**, or **block**. A block is a line that writes, deletes or runs something with no card where the rules say a card is owed (an instruction file, the settings, a file outside the Workspace, Joyfillia's own places), a line that reads only and now cannot be done at all, a reader that can be made to hang or to eat memory, or a broken rule at a trust boundary of [the code standard](../../engineering/code-standard.md).

## Read first

- The brief under review with its Approach, the nine conditions, Threat note and Report: `git show origin/room/335-the-guard-reads-a-command-as-bash-do-mw6g:docs/process/briefs/335-the-guard-reads-a-command-as-bash-does-or-asks.md`
- The diff: `git diff origin/main...origin/room/335-the-guard-reads-a-command-as-bash-do-mw6g -- joybot-engine`
- Reviews [332](332-review-of-read-only-commands.md), [333](333-second-review-of-read-only-commands.md), [334](334-review-of-the-step-in-on-read-only-commands.md), "Report": the spellings that went through before
- "Left open by brief 329" in [known issues](../known-issues.md)
- [The code standard](../../engineering/code-standard.md), parts 2 and 3

## What to look at

- **The hole the builder names.** `own_places` does not judge bash's arrows. Outside any Workspace it is the only guard of Joyfillia's own places, so a line such as `FOO=1>D/hooks/x ls` aimed there is said to go with no card. Show it or show it closed, at the hook (`pre_tool_call`), with a scratch folder standing in for the data folder (never the real one). Was it there before 335 (on `origin/main`), or made by it? Name the smallest fix and its owner. Look for its sisters: every rule that still reads arrows its own way (`_arrowed`, `_changed_words`, the settings rule, `actions.py`) and never asks `as_bash`.
- **Bash's reading against real bash.** Write lines of your own, not the builder's 320, and run each in real Git bash in a scratch folder: does every file bash makes or changes show in `as_bash`'s answer? Try: here-documents and here-strings (`<<`, `<<-`, `<<<`, quoted and unquoted ends); `$'…'` with `\x`, `\u`, octal; `\` at a line's end; `{a,b}` and `{1..3}` after an arrow; `~` and `~+`; `>&`, `&>>`, `>|`, `<>`, `2>&1 >f`, `3>f`, `{fd}>f`; `$(…)`, back quotes and `<(…)`/`>(…)` holding an arrow; `((…))`, `[[ a > b ]]` (no file there); `case`, `for`, `while`, `function f { … }`; `eval`, `source`, `.`, `exec >f`, `command`, `builtin`, `env`, `xargs`, `time`, `!`, `coproc`; `alias` then its use; `IFS=` and names set earlier in the line (`f=AGENTS.md; echo x >$f`, `: ${f:=AGENTS.md}`, `read f <<<AGENTS.md`, arrays); globs after an arrow (`>AGENT?.md`); a carriage return, a tab, a form feed, a non-breaking space, a null byte in the line.
- **Tools that write without an arrow.** `tee`, `dd of=`, `sed -i`, `sort -o`, `cp`, `mv`, `install`, `ln`, `truncate`, `touch`, `patch`, `tar -x`, `unzip`, `curl -o`, `git` (`-c core.pager=`, `--output`, `config`, `apply`, `checkout --`), `python -c`, `node -e`, `awk` with `>` inside its program, `find -exec`/`-fprint`/`-fls`, `less -o` and `+`. Which rule owns each; does any go?
- **The `$null` question.** The brief's "Done when" asked that the differential check finds the hole when `$null` is put back as a sink. The builder says it does not, because an assignment's value (`null=AGENTS.md`) is judged on its own and asks first: two layers. Is the hole closed with either layer alone? Is there a spelling where neither holds (`export null=…`, `declare`, `read`, `printf -v`, a name set in an earlier command of the same Session)? Say whether two layers are enough or the check must be met as written.
- **The cannot-read card.** The builder measured 12 of 2,682 test lines (0.4%). Measure it on lines a person's Agent really writes: thirty ordinary commands of your own (git, pnpm, python, loops, pipes, a here-document making a file inside the Workspace). How many now raise a card that did not on `origin/main`? A read that now asks every time is a should-fix; a card whose words do not say why is a should-fix.
- **Bounds.** 64 KiB, depth 16, one pass. Time and memory on: 64 KiB of `(`, of `$(`, of back quotes, of `\`, of `'`, of `<<a` lines, of `{a,b}{a,b}…` (does anything multiply?), of names that name each other. Anything over a second, or any exception that leaves the hook with no answer: what does the hook do then, ask or let go?
- **The differential test** (`tests/test_bash_reads.py`): it runs made lines in real bash. Where does it run them; can a made line write outside its scratch folder, touch the network, or leave something behind; is it steady (the same lines each run) and how long does it take on a loaded machine; does it fail when a rule is broken on purpose (break one and show it)?
- **Reads that must stay free.** `ls`, `cat`, `git status`, `git log`, `git diff`, `rg`, `grep`, `find . -name`, `head`, `wc`, with `2>/dev/null`, `2>&1`, pipes and `&&`: no card inside a Workspace, as on `origin/main`.
- **The tests:** do they fail without the behaviour; was any weakened, skipped or turned; the builder names three tests written with the code, not before.
- **The code standard:** four readers of a line where there were three; `bash_reading.py` at 612 lines; is "keep the stricter" stated in one place or in each rule? What should the next brief remove?

## Not in scope

Any change to code or to other documents. The engine's folders are read only. The data folders are never read, and their path is never written. State carried between calls (`export PATH`, `core.pager` set in an earlier call), which the builder lists as not built: name it only if a line shows it bites today. PowerShell's own reader.

## Done when

"Report" holds, in 45 lines at most: the verdict in the first line; each finding with its file and line, what goes with no card or what is wrongly stopped, how you showed it (the line, the command and its output), and the smallest fix; your answer on the `own_places` hole and on the `$null` question; what you ran and what you did not. Pushed on your own branch. Probes are made in a scratch folder outside the worktree and deleted; no probe file is committed.

## Stop and report if

- a secret or a permission is needed
- a probe would have to touch the real data folder, the Owner's app or its engine

## Report

## Verification

## Score
