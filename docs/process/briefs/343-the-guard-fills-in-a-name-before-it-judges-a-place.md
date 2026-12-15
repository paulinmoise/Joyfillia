# 343: the guard fills in a name before it judges a place, and names a program as bash would

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3: the guard (which command raises a card); another Agent's keys can be read today with no card
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local (the Owner's computer, Windows; commands run in Git bash), own worktree. One test file at a time, never the whole suite. Tools: from the root, in PowerShell, `. .\activate.ps1` (it can sit on its venv step for minutes: wait; `python -m ruff` if `ruff` is not found). Never start the app. Never stop or touch the Owner's open app or its engine. The commit hook may say "Can't find lefthook in PATH": run ruff by hand.
- **Base:** `origin/main` after brief 335 is merged (the orchestrator starts you then; `bash_reading.py` exists on your base)
- **Approach first:** yes. For each of the four parts: the one owner module, the rule in a sentence, what asks that went before and what it costs in new cards (measured, see Constraints). Stop until it is approved

## Goal

Two reviews of brief 335 ([339](339-review-of-the-guard-reading-a-command-as-bash-does.md), [342](342-second-review-of-the-guard-reading-a-command-as-bash-does.md)) left four roads open, all older than 335. This brief closes them as rules, not as spellings: review 342's lines are the test, not the design.

1. **A place written through a name or an expansion is judged as the place it will be** (342, point 2). `d=<data folder>; cat $d/profiles/gina/.env` reads another Agent's keys with no card, inside a Workspace and outside one; so do `${HERMES_HOME/frank/gina}/.env`, `"$(echo …)/…"`, a positional (`set -- …; cat $1/…`), an array, a function's argument, a `for` name; outside a Workspace `tee`, `cp`, `touch`, `sed -i`, `mv` write through them. The rule to build: bash's reading fills in what it can know (a name set on the line, the environment names the guard already knows, the plain forms of `${…}`), and **a word whose root the guard cannot tell is not judged as a name inside the folder: it asks**, with words that say why. Where the root is known and inside the Workspace (`src/$f`, `./$name.txt`, a `for f in *.md` name), nothing new asks.
2. **A program is named after bash's quote removal** (342, point 3): `$'cu\x72l'`, `c\url`, `$'gi\x74' push`, `env $'cu\x72l'`, `bash -c $'cu\x72l …'` send with no card. Owner: the one place that names a command's program (`folder._program` or what replaced it in 335); every rule that asks "which program is this" uses it.
3. **Programs that write without an arrow, as far as a list can honestly go** (342, point 4; 339, point 3): `gunzip -f`/`gzip -d`, `tar -x` (with `--transform`), `sqlite3` with `writefile(` or `.output`/`.shell`, `git difftool --extcmd`, `make`, `cmd //c` with `^`. One list where `find`, `less`, `sed` and `tar`'s exec options already are. Say in the Approach where a list ends and what the guard relies on beyond it (the hold on the folder, the copy kept before every command): the Report must not claim more.
4. **A program made on the line and run by another spelling of its path** (342, point 5): `$PWD/ls`, the whole path, `trap ./s.sh EXIT` after the line wrote the file. A file the line itself made or changed, then run by any word that names it, asks.

The two questions. Today: every line of 342's points 2 to 5 and 339's point 3 asks or is refused at the hook. The next change: easier only if this also does what 339's point 10 asks, so do it here: **one `handed.writes(line)`** (places written, places read by a program's words, and an "untold" flag) that every rule calls; "keep the stricter" stated once; `_arrowed`, `_outside_single_quotes` and `_changed_words`' own arrow code removed where bash's reading now answers. If that removal cannot be made safe inside this brief, say so in the Approach and leave it, named as debt.

## Read first

- Review 342's Report, whole; review 339's Report, points 2, 3, 5 and 10
- Brief [335](335-the-guard-reads-a-command-as-bash-does-or-asks.md): Approach, the nine conditions, Report with "Send-back 1"
- `joybot-engine/addon/joybot/bash_reading.py`, `handed.py` (`as_bash`), `own_places.py` (`_by_bash`), `folder.py` (`bash_commands`, `only_reads`, the program lists), `instructions.py`, `actions.py`
- "Outside a Workspace, Joyfillia's own places are not guarded against every spelling" in [known issues](../known-issues.md)
- [The code standard](../../engineering/code-standard.md), parts 1 to 4; the ledger's rulings of 14 and 16 December on reads and on the backstop

## In scope

The guard's modules named above and their tests; `tests/test_bash_reads.py` (its grammar gains reads of own places by a program's words, names and expansions, spelled program words, and a program made then run); `addon/joybot/VERSION` and its pin (ask the orchestrator for the number when you finish).

## Not in scope

The engine's folders. The data folders: never read, their path never written; a scratch folder stands in. PowerShell's own reader. State carried between calls. Reading the contents of a script that already exists in the folder (review 342, point 5, last sentence: recorded, not this brief). The old slow cases (a 64 KiB word, `while … cd` ×800) unless your change makes one slower. Any other test, CI, a new dependency.

## Constraints

- Tests first, red shown in the Report, at the hook (`pre_tool_call`) and at the rule.
- **Measure the cards before keeping a rule.** On the 2,682 recorded lines of the guard's test files and on at least sixty ordinary lines of your own that use names and expansions the way an Agent does (`for f in …`, `"$file"`, `$(git rev-parse --show-toplevel)`, `$HOME`, `$PWD`, `${1:-x}`, `$TMPDIR`, `cd "$dir" && …`, `xargs`, `find … -exec`): how many ask that `main` lets go. The ruling of 14 December stands: a plain read inside the Workspace raises no card. If part 1 makes more than 2 in 100 ordinary lines ask, stop and report the numbers with the choices; do not tune it quietly.
- A card's words say the real reason ("Joyfillia cannot tell where this path leads") and name what was written, never a nonsense path.
- Bounds as 335: 64 KiB, depth 16, one pass; no new work that multiplies; the cache rule of send-back 1 kept.
- Read every finding as "is this a spelling or a rule?" If a fix is a new entry in a list of spellings where a rule could be written, write the rule.

## Threat note

Who: an Agent (a Member or a worker) steered by text it read, running a command to read another Agent's keys, the Vault or the settings, to plant a hook that runs later with more rights, or to send data out, while the line looks harmless to the guard. What the check proves: for the shapes tried, the line raises a card or is refused before it runs. What it does not prove: that no shape exists; the guard is one layer, beside the hold on the Workspace's folder and the copy kept before every command. The Report says which roads were closed by a rule, which by a list, and which stay open.

## Skills to load

`tdd`. `agent-skills:security-and-hardening` for the trust boundary (text from an Agent is input).

## Done when

- Every line of review 342's points 2, 3, 4 and 5 (except "a script already in the folder" and `make`, absent here) and of review 339's point 3 asks or is refused at the hook, inside a Workspace and outside any: tests named in the Report.
- The differential check holds the new grammar and is red on your base for each of the four parts (shown), green after.
- The card measurement, with the numbers, in the Report.
- These pass, one at a time: `test_bash_reads.py`, `test_handed.py`, `test_folder.py`, `test_instructions.py`, `test_own_places.py`, `test_guard_hooks.py`, `test_guard_actions.py`, `test_tool_lines.py`, `test_handed_ordinary.py`, `test_outside_ways_around.py`, `test_guard_moves.py`, `test_system.py`.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing. Hosted: say "hosted: not run" unless the orchestrator tells you the machine is back.

## Stop and report if

- the card measurement passes the limit
- the same error or failed check comes a second time
- the approach has to change, or something outside the scope must be touched
- a secret or a permission is needed

## Approach

## Report

## Verification
