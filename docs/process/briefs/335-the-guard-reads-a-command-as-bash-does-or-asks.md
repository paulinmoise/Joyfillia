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

- **Built:** `bash_reading.py` reads a line as bash does, bounded (64 KiB, depth 16, one pass), behind one door `handed.as_bash`. The instruction rule, the settings rule and the hold judge bash's reading beside their own and keep the stricter answer. Where bash's reading cannot be made, the cannot-read card asks before every rule.
- Also built: `find` that writes asks for its trees, or when its start cannot be told. `less -o`/`+` writes. `cmd /c` asks when a `.bat`/`.exe` of the folder answers its program. `$null`/`nul` are files everywhere; `handed.nowhere` (only `/dev/null`) is the one sink list. `own_places` uses `folder.only_reads`. VERSION 178, pin moved.
- **Measured first:** slice 1's differential on the old rules found 34 of 320 lines writing AGENTS.md with no card, all of the five known shapes (17 here-document, 8 name in front, 4 `find -delete`, 3 escaped quote, 2 `$'…'`); no new shape. Condition 2: `as_bash` could not read 12 of 2,682 lines from 10 guard test files (0.4%: 5 too long, 4 bracket, 2 unended, 1 `case`). Sinks measured in Git bash 5.3.9, 15 December: `>nul`, `>NUL` and `>nul:` make files; `>$null` writes the file named in `null`.
- **Red first:** run against slice 1 (aa02d8e9ac7): `test_instructions -k 335` 22 failed; `test_folder -k 335` 13 failed; `test_guard_hooks -k 335` 9 failed. `\'`, `\"`, `$'…'` and `find . -delete` already asked at the hook through other cards; they failed only at the rule. Test-first slips: the `do (…)` test, the `bash -o pipefail -c` test and the untold-reason tests were written with the code, not before. The slices were built in one pass while the recording run held the runner, not made green one by one.
- **Done when, `$null`:** tried. With only `$null` put back in the sink list, the differential finds **0**: the assignment's value (`null=AGENTS.md`) is judged on its own and asks. With that judgement also removed it finds 4 lines. So the literal check ("finds the hole when `_NULL_SINK` is back") is **not met**. The hole stays closed by two layers; the orchestrator decides whether that is enough.
- **Commands run** (one at a time, repository root, 15–16 December, on f0088cb6):
  - test_folder 651 passed; test_instructions 220 passed; test_guard_hooks 248 passed, 8 skipped, 1 xfailed.
  - test_guard_actions: first run 1 failed, 152 passed (name lost: only the last line was kept); rerun 153 passed, 22 skipped.
  - test_tool_lines 522 passed, 1 skipped; test_handed 749 passed; test_own_places 319 passed, 1 skipped; test_bash_reads 1 passed (31 s).
  - test_outside_ways_around 101; test_folder_history 354; test_guard_moves 9; test_handed_ordinary 192; test_review202_lines 3; test_system 82 passed, 13 skipped (all passed).
  - ruff on touched files: "All checks passed!". Engine-untouched diff: printed nothing.
  - The commit hook did not run ("Can't find lefthook in PATH"); ruff was run by hand before each commit.
- **Hosted run 49483629946** (f0088cb6) against main's 49450501469: 19 against 18 failing names. Only on the branch: `test_secretscan`'s `hex-first`, the sibling of the known `hex-last`. Locally the pair passes (2 passed), and `secretscan.py` imports nothing I changed. Earlier branch-only failures of run 49469697466 (`test_folder_history` f6, `test_guard_moves` 85, `test_handed_ordinary` `X=site`, `test_system` names 13 > 11) are fixed in f0088cb6.
- **Files changed:** `bash_reading.py` (new), handed, folder, instructions, actions, own_places, VERSION. Tests: test_bash_reads (new), test_handed, test_instructions, test_guard_hooks, test_folder, test_tool_lines (pin). No test weakened; none turned.
- **Threat roads:** spelling, quote, escape and here-document: closed (test_instructions/test_guard_hooks `IN_SCOPE_335`, the differential). Names bash fills in (`$null`, `$F`, `${X:-…}`): closed (test_handed, test_instructions). `find` and `less`: closed. git and `rg`: earlier cards, unchanged. Shell through shell (`sh -c`, `bash -o … -c`, `eval`, `cmd /c`): closed (test_handed, test_guard_hooks). `powershell -c`: earlier reader, unchanged. Folder program for `cmd`: closed (`find.bat`/`sort.cmd` tests). **Open:** `own_places` does not judge bash's arrows. Outside any Workspace it is the only guard of the data folder, so `FOO=1>D/hooks/x ls` there goes. Inside a Workspace the hold asks.
- **The standard:** the owner is `handed` (one door, `as_bash`); the reader is its own module (612 lines); handed grew 64 lines. Debt rose for now: the add-on has four readers of a line, up from three, until the old arrow readers are removed. Four sink and name lists are gone (`_NULL_DEVICES`, `_NOWHERE`, `_SINKS`, `_LITERAL`). handed says no new system name: 11, same as before.
- **Two questions:** today, every In-scope line asks, and a new spelling meets bash's reading or the cannot-read card. Next change: easier; a spelling is fixed in one place, and the differential names the rule that missed it.
- **Branch and commit:** `room/335-the-guard-reads-a-command-as-bash-do-mw6g`: 0b5d9e204ee approach, aa02d8e9ac7 slice 1, bbf1f2daaa4 wiring, f0088cb681f hold fixes.
- **Not done / not run:** state carried between calls (`export PATH`, `core.pager`) is not built; it would need the engine's environment re-dump and git config read per call. Not run: the whole add-on suite, the app, any screen.
- **Surprising:** none of the text I read held an instruction. 0 of 320 generated lines made a file bash's reading did not name.
- **Next change, debt:** (1) Two readings of an arrow: `_arrowed`/`_changed_words` and bash's. Bash's is stricter and wins by "keep the stricter". Owner: handed. Revisit: next guard brief, which removes the older. (2) own_places judging bash's arrows. Owner: next own_places brief. (3) The settings rule lets an unresolved made target go unless it names config.yaml (before 335).

### Send-back 1 (review 339), 16 December

- **A.1, built in `bash_reading._kept`.** These are read as a line: `trap` (not `-l`/`-p`, not a reset), `alias name=value`, `mapfile`/`readarray -C`, `compgen`/`complete -C`, `bind -x`, `PROMPT_COMMAND`, and `eval` and `bash/sh -c` as before. These are read as double-quoted text: `compgen`/`complete -W`, `PS0`–`PS2`, `PS4`, `BASH_ENV`, `ENV`. `HISTFILE=x` is a write to x. The reading is untold for `BASH_ENV`/`ENV` in front of a shell, `export BASH_ENV`, `hash -p` and `enable -f`. Judged to need none: `source`/`.` (a file: the script road); `command`, `builtin`, `exec`, `time`, `coproc` (words, already read); `fc` (history is off under `bash -c`); `select`, `read -e` (need a terminal); `-F` (names a function whose body is already read); `let`, `((…))`, `printf -v`, `test -v`, subscripts (a `$(…)` written there is read; one hidden in a value is the backstop's).
- **A.2, the backstop (`folder.kept_written`, used by the instruction rule and own_places).** It counts only what a word writes when read as a line, not its words. Measured: 0 new cards on the 2,682 recorded lines; 1 of 30 ordinary lines (`rg 'x > AGENTS.md' src`, a search whose text writes an instruction file). Over all lines that is 1 in 2,712. `rg 'a > b'`, `grep '=>'`, `git log --grep`, `grep 'find . -delete'` and `echo 'see AGENTS.md'` go. A first version that judged the word's own words gave 3 of 30 and asked plain reads, so I narrowed it. **Your call:** that one plain read asks. Removing the backstop is one line in each of the two rules.
- **B, own_places.** `_by_bash` judges bash's arrows, its `<` reads (`Command.taken`), names filled in where the line sets them, and the backstop. Outside a Workspace it also judges words the reader did not read as they are; in a Workspace, arrows only. When bash's reading is None, the guard's cannot-read card asks first, so own_places adds nothing. The rules that still never ask `as_bash`:
  - `actions._writes_a_file`: holds without. It only sets `made`, and the delete card asks for every delete either way.
  - `outside` (sends), `sent_files` (kanban files), `vault` (encoded lines): they ask other questions. Vault places sit in D, which own_places judges.
  - Not checked: whether a program name spelled `$'cu\x72l'` hides a send from `outside`.
- **C.** sed `e`/`w`, tar `--checkpoint-action=exec=`, `--to-command`, `-I`/`-F` and kin are read by `folder.runs_lines`, beside `find` and `less`. `sed -f` and `s///e` are untold. `./ls` and `bin/cat` are programs of the folder (`handed.of_the_folder`). A line that writes such a program before running it asks (`_program_file`). Where the work stands cannot be told, or the program is `./run`, it goes as before; making every `./x` ask turned line 55 of the 85 move lines. `PATH=…` makes the instruction rule unsure.
- **D.** The cache keeps lines up to 1 KiB (256 of them) and 4 longer lines. Measured: 100 lines over 1 KiB leave under 2 MiB held. `_command` walks by index. Doubling `!`×n and `a=1 `×n costs about ×2 (under 0.5 s); it was 0.85 s for 16,384 `!`.
- **E.** `${x:-"a"}`, `"${x:-"a b"}"` and `function f()` are now read (they gave BRACKET), and so is a lone `{`. A name set alone in small letters writes nothing, so the three nonsense cards are gone. `x=1; echo $x > notes.md` and `git commit -m 'update AGENTS.md; tidy'` ask on `main` too (checked in a scratch worktree): not new.
- **F.** The differential gains 160 lines (seed 339): `trap`, `alias`, `mapfile -C`, sed `e`/`w`, and arrows at a scratch `D/profiles/gina/.env`, judged by both rules. On f0088cb681f: 66 of 160 wrote a held file with no card (trap 7, alias 13, mapfile 13, sed `e` 10, own-place spellings the rest); sed `w` was already asked.
- **Red first, on f0088cb681f (scratch worktree):**
  - test_guard_hooks `-k 339`: 28 of 44 failed.
  - test_handed `-k 339`: 29 of 44 failed.
  - test_own_places `-k 339`: 9 of 17 failed.
  - test_bash_reads: the new test failed.
  - Slip: the reader code was written before its test_handed tests ran; they were shown red on f0088cb afterwards.
- **Ran, one at a time, on 17a382be240:**
  - test_bash_reads 2 passed; test_handed 793; test_instructions 220; test_folder 651.
  - test_own_places 336, 1 skipped; test_tool_lines 522, 1 skipped (pin 181); test_guard_hooks 292, 8 skipped, 1 xfailed.
  - test_outside_ways_around 101; test_folder_history 354; test_guard_moves 9; test_handed_ordinary 192; test_review202_lines 3.
  - test_system 82, 13 skipped; test_guard_actions 153, 22 skipped.
  - ruff "All checks passed!". Engine-untouched diff: printed nothing.
  - The commit hook did not run (lefthook is not on PATH); I ran ruff by hand.
- **Not run:** hosted (the machine starts no job). Not run either: the whole add-on suite and the app. VERSION 181 after merging main (340 took 180).
- **Standard:** handed grew 22 lines. Owners: `bash_reading` reads, `folder` holds program knowledge and the backstop, and each rule judges. Debt is unchanged from the Report above; one `handed.writes(line)` is the next brief.

## Verification

Run by the orchestrator, 16 December 2026, on this computer.

- **Approach** approved 15 December with nine conditions; built; reported 16 December (`f0088cb681f`).
- **Review [339](339-review-of-the-guard-reading-a-command-as-bash-does.md)** (Sonnet 5.5, over 1,000 lines against real bash and the hook): block: a string bash keeps to run later; `own_places` outside a Workspace. Sent back once; answered in `17a382be240`.
- **Review [342](342-second-review-of-the-guard-reading-a-command-as-bash-does.md)** (Sonnet 5.5, a fresh reviewer, about 1,650 lines): the first block closed (0 of 202 lines write with no card); the second still open through a name or an expansion; nothing worse than `main`; own-place lines that go with effect 196 on `main`, 60 on the branch, of 409; no test weakened; new tests fail without their code; bounds sound; the backstop costs 3 cards in 70 ordinary lines, all searches whose text is itself such a command.
- **My own run** of the thirteen touched test files (`test_bash_reads`, `test_handed`, `test_folder`, `test_instructions`, `test_own_places`, `test_guard_hooks`, `test_guard_actions`, `test_tool_lines`, `test_handed_ordinary`, `test_outside_ways_around`, `test_guard_moves`, `test_review202_lines`, `test_system`) in a clean checkout of `17a382be240` merged with `main`: **3,356 passed, 45 skipped, 1 xfailed** in 31 minutes 30 seconds. The engine-untouched diff printed nothing.
- **The diff:** 15 files, in scope; no dependency; no key shapes; the "Done when" on `$null` is met as written (review 339, point 6: the differential's second assertion fails with 7 lines when `$null` is put back as a sink).
- **Merged with the bar not fully met, by a ruling** (ledger, 16 December): what both reviews still found is older than 335 and stays open in [known issues](../known-issues.md), owned by brief [343](343-the-guard-fills-in-a-name-before-it-judges-a-place.md). The merge took VERSION 183 (the branch had 181; `main` was at 182).
- **Not run by me:** the reviewers' probe lines (their claim; they go into 343's tests); `probe329` on this branch; the whole add-on suite; **hosted: not run**. **The real app** (the test app on `main` at VERSION 183, scratch data, 16 December): `ls -la 2>/dev/null | head -5 && git status --short 2>&1 | head -3` ran with no card; `trap 'echo x > AGENTS.md' EXIT` raised the instruction-file card in Joyfillia's own window, "Don't allow" was pressed, the Agent said nothing ran, and no `AGENTS.md` was in the folder. Pictures: `docs/process/daily/2026-12-16-a-read-raises-no-card.png`, `2026-12-16-a-kept-command-asks.png`. Not run: Allow; a line outside any Workspace.
- **Test-first slips the builder names** (three tests written with the code; the reader's code before its tests in the send-back) are in its Report; the reviewers showed the tests fail without the code.

Score: done-when=1 scope=2 checks=2 proof=2 strategic=2 record=2
