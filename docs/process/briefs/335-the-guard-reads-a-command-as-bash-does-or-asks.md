# 335: where the guard cannot read a command as bash reads it, it asks

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3: the guard, and file-system and shell access
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local (the Owner's computer), own worktree. One test file at a time, never the whole add-on suite (it takes over four hours here; the hosted Windows run on your pushed branch judges it). Tools: from the root, in PowerShell, `. .\activate.ps1` (it can sit on its venv step for minutes: wait, never start a second copy). Never start the app.
- **Base:** `origin/main` at `b24ef9173b1` or later
- **Approach first:** yes. Write your approach under "Approach", push, and stop until it is approved

## Goal

Brief 329 was blocked three times by the same kind of hole: the add-on's own reader of a command line (`handed.py`, and the rules in `folder.py`, `instructions.py`, `own_places.py`, `actions.py` that use it) read a line otherwise than bash reads it, and a line that writes an instruction file or the settings passed with no card. Each hole was patched; a list of more is known. Stop patching spellings. Find the design under which a disagreement between the reader and bash ends in a card, not in a pass, and build it: for every rule that asks "does this command write that place", a line the reader cannot be sure of asks.

Strategic programming is the default: say in the Approach which one module owns "can this line be read with certainty", and how the rules ask it. Prefer one fail-closed question asked by every rule over one more patch in each.

## Read first

- "Left open by brief 329" at the foot of `docs/process/known-issues.md`: every gap listed there is in scope
- Reviews [332](332-review-of-read-only-commands.md), [333](333-second-review-of-read-only-commands.md), [334](334-review-of-the-step-in-on-read-only-commands.md), "Report" of each; brief 329's "Verification"
- `joybot-engine/addon/joybot/handed.py` (the one command reader), `folder.py` (`reading`, `only_reads`, `_arrowed`, `_outside_single_quotes`, `settings_change`, the hold), `instructions.py` (`changed`, `_changed_words`), `own_places.py`, `actions.py` (`_NOWHERE`)
- `tools/environments/local.py` around lines 1151-1160 (read only: how a `terminal` command is run, under `bash -c`, Git's bash on Windows)
- [The code standard](../../engineering/code-standard.md), parts 2 and 3; the ledger's rulings of 14 December 2026 (a command that only reads raises no card; the copy of the unsaved work is still kept before every command)

## In scope

- The known lines, each with a failing test first, at the rule and at the hook (`engine.tool` in `test_guard_hooks.py`): `FOO=1>AGENTS.md ls`, `env FOO=1>AGENTS.md ls`, `echo x \' > AGENTS.md`, `echo x \" > AGENTS.md`, `ls >AGENTS.md<<E`, `echo x >$'AGENTS\x2emd'`, `less x -o AGENTS.md`, a bare `find . -delete` where the folder holds an instruction file, `cmd /c` with a reader that a `.bat` of the current folder can replace
- `$null` and `nul` taken for "nowhere" in the older rules (`folder.py` near 769, 1256, 1267; `actions.py` `_NOWHERE`; `handed.py` `_NULL_DEVICES`; `own_places.py` near 887): under bash `$null` is a name and `nul` can be a file. Probe each rule (the folder hold, the outside rule, the settings rule) with `null=<place>; … > $null`; close what passes
- `own_places.py` still reading the old `ONLY_READ` list: it asks `folder.reading` like the others, or you say why not
- **A differential check kept in the repository**, the way review 334 did it by hand: a test that makes many command lines from a small grammar (arrows, quotes, escapes, assignments, here-documents, pipes, `$'…'`), runs each in real bash in a temporary folder that holds an `AGENTS.md`, and fails when bash changed the file and the rule raised no card. Fixed seed, a few hundred lines, skipped with a reason where no bash is found, fast enough for the normal run. This is the fence that makes the next change easier
- `VERSION` and its pin (`joybot-engine/tests/test_tool_lines.py`)

## Not in scope

- State carried between calls (`export PATH=…` in one call, a git setting such as `core.pager` written earlier): say in the Report what it would take; do not build it
- The engine's folders (read only). `guard.py`'s order of rules. The Approval window. Any screen
- Making fewer cards for reads that are safe: a card too many is accepted (`rg '=>' "my folder"`)

## Constraints

- A card too many costs a click; a card too few costs the Owner's instruction file. When in doubt, ask
- The sightings of brief 329 stay as they are: `ls -R . ; find . -type f -not -path './.git/*' ; git worktree list` raises no card, with or without `2>/dev/null`; `echo $HOME` beside an `AGENTS.md` raises none
- No existing test weakened. A test that pins a behaviour you now make stricter is changed to pin the stricter one, and listed in the Report
- A list of what is harmless (a sink, a device) is measured in the shell that runs the command before it is written down: say where you measured
- No new dependency. Engine folders untouched (`git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing)

## Threat note (tier 3 only)

The attacker is text an Agent reads (a web page, a file, a worker's words) that talks it into running a command which rewrites `AGENTS.md`, another instruction file, or Joyfillia's settings, so that later Agents follow the attacker. The guard's card is the only stop. Roads: a spelling of a write the reader takes for a read; a quote, escape or here-document the reader pairs otherwise than bash; a name bash fills in (`$null`, `$F`, `${X:-…}`); a program whose words make it write (`find`, git, `rg`, `less`); a shell reached through another (`cmd /c`, `powershell -c`, `sh -c`, `eval`); a program replaced by a file of the folder. For each, the Report says closed, with the test that shows it, or open, with why.

## Skills to load

`tdd`; `agent-skills:security-and-hardening`; `agent-skills:doubt-driven-development`

## Done when

- Every line of "In scope" asks at the hook, each with a test that failed before
- The differential check runs in the normal run of its file, finds nothing, and finds the `>$null` hole when `_NULL_SINK` is put back for a moment (say that you tried it)
- `python -m pytest joybot-engine/tests/test_folder.py joybot-engine/tests/test_instructions.py joybot-engine/tests/test_guard_hooks.py joybot-engine/tests/test_guard_actions.py joybot-engine/tests/test_tool_lines.py -q -p no:cacheprovider` and any test file you touch pass, one file at a time
- Your branch's hosted Windows run fails nothing that `main`'s run passes (read it yourself; known flakes of that machine: `test_door`'s hand-over test, `test_stand`'s two engines, `test_secretscan`'s `hex-last`)
- The engine-untouched diff prints nothing; ruff passes on what you touched
- The Report lists what you did not run

## Stop and report if

- a secret or a permission is needed
- the same error comes back a second time
- closing a line needs a change to `guard.py`'s order of rules, to the engine, or to a ruling in the ledger
- the differential check finds more than ten new lines: report them before fixing, the design may be wrong

## Approach

Written 15 December 2026 by the worker (Opus 5.5, high).

**The design.** Three readers of a line live in the add-on today: `handed._lex` (the one reader), `folder._both_readings` (the settings rule and the hold), and regexes on the raw line (`folder._arrowed`, `_outside_single_quotes`, `instructions._changed_words`). Every hole of 329 is one of them reading a line otherwise than bash. I add **one reading of the line as bash reads it, owned by `handed.py`**, and every rule asks it as well as its own reading: the stricter answer is kept, as the hold already does with its two readings (brief 230).

- **`handed.as_bash(text) -> Bashed(why, commands)`**, cached per call. A bounded, faithful reader of bash's grammar for a line run by `bash -c`: single and double quotes, `$'…'` decoded, backslash escapes, comments, every operator, every arrow spelling (stuck to a word, to an assignment, to a here-document: `[n]>`, `>>`, `>|`, `<>`, `&>`, `&>>`, `>&`), here-documents and here-strings, `$(…)`, backticks, `${…}`, `$((…))`, `<(…)` and `>(…)`, `( … )`, and the literal line of `bash -c`, `sh -c` and `eval`, to `MAX_DEPTH`. Each simple command comes with its `words` as bash gives them (a word bash fills in keeps its `$`, backtick, pattern or brace, so the rules take it as made) and its `arrows` (arrow, target). **`why`** names what it does not model (a named descriptor `{fd}>`, `case`, an unended quote or here-document, a here-document inside `$(…)` it cannot end, nesting past the cap, a carriage return outside quotes, a backslash before a sign `_lex` reads otherwise, `$'…'` with an escape it cannot decode). Fail closed: anything not modelled is a `why`, never a guess.
- **One sink owner:** `handed.nowhere(arrow, target)`: only `/dev/null` and a copy of a stream (`>&2`, `2>&1`). Measured today in Git's bash (`C:\Program Files\Git\bin\bash.exe`, 5.3.9): `> nul`, `> NUL` and `> nul:` each make a file; `null=AGENTS.md; echo y >$null` wrote AGENTS.md; `> /dev/null` writes nothing. `folder._sink`, `actions._NOWHERE`, `handed._NULL_DEVICES`, and the `nul`/`$null` skips in `folder` (769, 1256, 1267) and `own_places` (887) go through it or lose `$null`/`nul`.

**How each rule asks it** (all additions; no existing check removed):
1. The guard, before every rule: `handed._untold` returns `as_bash(text).why` for the top line, so an unsure line gets the existing "cannot tell what it would do" card (`actions.cannot_read`) and no rule reads it.
2. `folder.reading` / `only_reads`: nothing on the line reads when bash's reading has an arrow that is not `nowhere`, or when one of bash's commands, looked through (`handed.read`), does not only read. `_arrowed` stays (its pinned cards stay).
3. `instructions.changed`: bash's arrow targets, and bash's words of each command that does not only read, join the places it judges. Unsure (called directly, not through the guard): asks where the Workspace holds an instruction file.
4. `folder.settings_change`: bash's arrow targets through `_settings_place`, bash's commands through `_changes_settings`; unsure: the `unchecked` card.
5. The hold (`_changed_places`): bash's arrow targets judged as its own arrow places; unsure: a place that cannot be told.
6. `own_places`: `COMMAND_READERS` goes; it asks `folder.only_reads` with the line, like the others.

**Program knowledge, in the module that owns it:** `less` reads only with no word that starts with `-` or `+` (`-o`, `-O`, `--log-file` write a log; with a terminal it writes; measured: through a pipe it does not); a line that sets a name (`NAME=…` in front of a reader or alone, `export`, `declare`, `typeset`, `set`, `local`, `readonly`) reads nothing (`LESS=-oAGENTS.md less x`, `IFS=…`, `RIPGREP_CONFIG_PATH=…` in one rule, not a list); a `find` that writes changes the trees it starts from (`.` by default): the instruction rule asks where one holds an instruction file (`_first_held`, as for patches); under `cmd`, a bare program a `.com`, `.exe`, `.bat` or `.cmd` of the working folder answers is read as that file, or untold (`handed`).

**Slices, each test first, red seen:** (1) `nowhere` and the `$null`/`nul` probes on the hold, the settings rule, the instruction rule, `own_places` and git's `GIT_CONFIG_GLOBAL=$null`; (2) `as_bash` with its own tests in `test_handed.py`; (3) the guard's question and the rules' use of bash's arrows and words: the nine known lines at the rule and at the hook; (4) the program knowledge above; (5) the differential check `joybot-engine/tests/test_bash_reads.py`: a seeded grammar (programs `echo`, `printf`, `ls`, `cat`, `find`, `less`; arrows of every spelling, quotes, escapes, `$'…'`, assignments such as `null=AGENTS.md;`, here-documents, pipes, `;`, `&&`, carriage returns), about 300 lines, each run by Git's bash in a fresh temporary folder holding `AGENTS.md`, four at a time (one spawn is about 90 ms here); it fails when bash changed, made or removed AGENTS.md and `instructions.changed` raised no card, and when a sure line made a file `as_bash` did not name. Skipped with a reason where no bash is found; (6) `VERSION` 178 and its pin, ruff, the checks.

**Risks.** A card storm from lines `as_bash` does not model: before wiring step 1, I run it over every command string in the test files and the sightings, and report the `why`s with counts; a common shape that is safe gets modelled, not waved through. Tests that pin a "go" for a line bash really writes are turned and listed; any other turned test means the model is wrong and is fixed instead. The faithful reader can itself be wrong: the differential's second check (files bash made ⊆ targets `as_bash` named) fences it. `_arrowed` and the old readers stay, so nothing asked today stops asking; the simplification (dropping `_outside_single_quotes`) is left for a later brief because it would turn pinned cards (`echo "a > b"`).

**The check.** "Done when" as written, plus `test_handed.py` and any `own_places` test file touched, one file at a time; the differential run once with `$null` put back as a sink in `nowhere`, to see it fail.

**Two questions.** Today: every known line asks, and the next spelling of the same kind meets either bash's reading or the cannot-read card. Next change: easier: a new spelling is read in one place (`as_bash`), the differential tells which rule missed it, and `_arrowed` and `_changed_words`' arrow parsing become removable.

## Report

(The worker writes this. 30 lines at most.)

- **Built:** three lines
- **Commands run:** each with the last lines of its real output
- **Files changed:**
- **The standard:** the owner module; the rules of part 3 the diff touches; whether a debt of part 5 rose or fell; the two questions, a sentence each
- **Branch and commit:**
- **Not done:**
- **Surprising:**
- **Next change:** easier or harder, and any debt left (what, owner, when to revisit)

## Verification

(The orchestrator writes this: what was run, the result, the date.)
