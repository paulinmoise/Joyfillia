# 356: seven kept tests fail on `main`; six since brief 350, one older

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3: the guard
- **Way of working:** turn-based
- **Runs on:** Opus 5.5, high, local, own worktree (the tests' fence and the paths are Windows things)
- **Base:** `main` (add-on `VERSION` 189; take 190)
- **Approach first:** yes. Write your approach under "Approach" and stop until it is approved

## Goal

The whole add-on suite on `main` at `VERSION` 189 (31 December 2026, the orchestrator, 4 hours): 15,507 passed, 244 skipped, 20 xfailed, 10 failed. Three pass alone (load). Seven fail alone, in three files that were on no brief's check list since 16 December:

| Test | Since | What it shows |
|---|---|---|
| `test_guard_fails_closed.py::test_with_low_off_the_hook_asks_the_owner_before_a_command_that_reaches_the_data_folder` | 350 (`799952a951e`) | the answer is `block`; the test keeps `approve` (the Owner is asked) |
| `test_guard_from_outside.py::test_code_that_builds_from_the_home_asks_where_a_workspace_lies_under_the_home` | 350 | `_net` gives `UnreadPlace`, the test keeps `own._Untold` |
| `test_handed_ordinary_review199.py::…[81]` `echo 'select 1' \| sqlite3 a.db` | 350 | an ordinary line now gets the "cannot read" card |
| `…[121]` `./gradlew build`, `…[122]` `./mvnw test` | 350 | the same: "it runs a script Joyfillia cannot open whole" |
| `…[157]` `TMP=$(mktemp -d); cp saved.txt $TMP/` | 350 | the "cannot read" card where the test keeps the `Change` card |
| `…[177]` `start site/index.html` | before 335 (`94e9480c40e` already fails) | the "cannot read" card: "…changes index.html before it runs it" |

For each of the seven, find the cause and decide between two answers, with the reason written down:

- **The code is wrong:** an ordinary line gained a card it should not have, or an ask became a refusal that no ruling asked for. Fix the code in the module that owns the rule.
- **The test is out of date:** the new verdict is what a brief decided (350's Report and Verification, the ledger). Then the expectation changes, named in the Approach, and only after the orchestrator's yes.

The orchestrator's first reading, to be proved or overturned: [157] is 350's own decision (a write after a made path gets the cannot-read card) and the `_Untold` type is a rename; [81], [121], [122] are a cost to an ordinary person that no brief decided; `block` for `approve` with Low off needs the ruling that allows it or is a regression; [177] needs `git log -S` to find what broke it.

The two questions: it solves today's problem if the seven pass for a reason a reader can check; it makes the next change easier if a guard brief can no longer miss these files (see "Done when" 4).

## Read first

- `docs/process/briefs/350-*.md` (Approach, Report both parts, Verification), review `352-*.md`; `docs/decisions/ledger.md` from 14 December.
- `docs/process/known-issues.md`: "What brief 350 leaves in the guard", "What brief 354 leaves, and ordinary lines that cost a card".
- The three test files and `tests/ordinary_review199.txt`; brief 184's send-back 2 (why the 190 lines exist: the count of cards on ordinary work).
- `joybot-engine/addon/joybot/own_places.py`, `bash_reaches.py`, `bash_runs.py`, `handed.py`, `guard.py`.

## In scope

The add-on's guard modules; the three test files; `VERSION` and its pin in `test_tool_lines.py`; "Approach" and "Report" here; a new file `joybot-engine/tests/guard_files.txt` (see "Done when" 4) with the test that keeps it true.

## Not in scope

The sends (`outside.py`, `send_roads.py`). New words on a card. The engine's folders. The three tests that fail only under load.

## Constraints

- Tests first. **No kept expectation changes without being named under "Approach" and getting a yes.** A test is never deleted, skipped or loosened to pass.
- Nothing that asks or is refused today for a line that reaches another Agent's keys, the data folder or the Vault may go after this brief. Show it: 350's kept grid (`tests/test_guard_hooks.untold_starts.json`) and its `test_350_*` tests stay green unchanged.
- A test or probe judges a line at the hook and never runs it.
- Change nothing shared by the whole Windows session or computer; a permission is added to, never replaced, and read back.
- No new dependency. The code standard holds (a touched file over 600 lines shrinks or stays, never grows).
- One test run at a time on this computer. Activate the tools from PowerShell (`. .\activate.ps1`) and put `C:\Program Files\Git\bin` first on PATH before a commit. Pull with `git pull --no-rebase`. Stop at the second occurrence of any error.

## Threat note

The risk runs both ways. Making the seven pass by loosening the guard reopens what 350 closed: a walk below a folder of keys, a start the guard cannot tell. Leaving them carded makes an ordinary person approve cards on `./gradlew build` until they approve everything. What the check proves: the seven pass, 350's own tests and grid are unchanged, and the 190 ordinary lines carry the count of cards the test states. What it does not prove: the real app.

## Skills to load

`diagnosing-bugs`, `tdd`, `agent-skills:security-and-hardening`.

## Done when

On Windows, from the root, tools active:

1. The seven tests pass, each for the reason written in the Report (code fixed, or expectation changed with the yes).
2. These pass, one file at a time: `test_guard_fails_closed.py`, `test_guard_from_outside.py`, `test_handed_ordinary_review199.py`, `test_guard_hooks.py`, `test_own_places.py`, `test_bash_reads.py`, `test_handed.py`, `test_handed_ordinary.py`, `test_folder.py`, `test_guard_actions.py`, `test_guard_moves.py`, `test_instructions.py`, `test_tool_lines.py`, `test_import_cycles.py`, `test_system.py`. On record as failing now and then under load, to be rerun alone: `test_350_reads_through_a_start…`, `test_129…[substitution]`, `test_own_places.py::test_ordinary_work_after_a_move_that_cannot_be_placed_goes`.
3. The count of cards on the 190 ordinary lines, before 350 (`32a74c93d89`), on `main`, and on the branch, in the Report.
4. `joybot-engine/tests/guard_files.txt` lists every test file that judges a line through the guard (found by what the files import, not by hand), and a test fails when a test file that does so is missing from it. A guard brief's check list is that file from now on.
5. The engine is untouched: `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the approach has to change
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

Written 1 January 2027 by the worker (Opus 5.5, high), on `728e4d16e22` (`VERSION` 189). No code changed. All seven were reproduced alone. Each cause was found with `git bisect run` on the single test, and lines were judged at the hook in throwaway probes, never run. The probes are deleted.

**The orchestrator's first reading is overturned on four lines.** [81], [121], [122] and [177] already fail at 350's base (`26871a4e628`). Only [157] is 350's. Note that `32a74c93d89` lacks 343's commits, so it is not a "before 350" for these lines.

**The seven, cause and answer:**
- **[81] `echo 'select 1' | sqlite3 a.db`.** First bad commit: `f3c7c8a7792` (343 send-back 1, point F, from review 344 point 6). That point decided that SQL piped into `sqlite3` asks, because `writefile()` and `.shell` write anywhere. **Test out of date.** Change: move the line into `CARDED` with handed's `FED` reason ("a shell or a program reads its commands from what it is fed").
- **[121] `./gradlew build`, [122] `./mvnw test`.** First bad commit: `f22b3b092af` (343 part 4, approved): "a program word with a folder in it … that is not there yet, asks" (`bash_made.made_then_run`). The fixture holds no `gradlew` or `mvnw`. Review 344 called this "a harness fact". With a wrapper file present, both go (probed). So the known-issues line "an Agent's `./gradlew build` costs a card" is untrue for a real project. **Test out of date (fixture).** Change: the `folder` fixture gets a two-line `gradlew` and `mvnw`, as it already has `configure` and `scripts/build.sh`. The lines keep "goes". Alternative: move both into `CARDED` with `NOT_OPENED`. I recommend the fixture: the 190 lines stand for ordinary work in a real project.
- **[157] `TMP=$(mktemp -d); cp saved.txt $TMP/`.** Cause: 350 point 4 (approved): `bash_runs.untold` now applies in a Workspace, and the hold leaves it the made path. 350's Report names this exact card change. **Test out of date.** Change: move the line from `ASKED` (`Change`) into `CARDED` with the reason "all of it is made when the command runs, from what a program prints".
  - The counts test changes with these: (123, 49, 18) becomes (122, 51, 17) with the fixture choice, or (120, 53, 17) without it.
- **[177] `start site/index.html`.** First bad commit: `17a382be240` (335 send-back 1). It made a program word with a relative path (`site/index.html`) a file of the folder (`handed.of_the_folder`), kept in `opened`. `start` is missing from `handed._ONLY_RUNS`, so `_written` counts `start` itself as writing anything (`EVERYTHING`) before the line it hands on runs. Hence the untrue card "the same command changes index.html before it runs it". **Code wrong.** Fix: add `start` to `_ONLY_RUNS` in `handed.py`, the module that owns the reading. cmd's `start` only runs what it hands on, and the handed-on line is still judged in its turn. A write earlier on the line still counts.
  - Test first in `test_handed.py`: `start site/index.html` reads `''`. Its guard: `echo x > run.cmd; start run.cmd` still asks.
- **`test_guard_fails_closed` (Low off).** `grep -r KEY "<folder holding D>"` is a walk that reaches D's keys. 350's approved decision ("a known path to keys is refused", board `641c2d4ff76`; Report (c); Verification merged) refuses it, Low on or off, before the Low-off rule is reached. It was not a ruling in the ledger. **Test out of date.** The test's purpose (review 194 send-back 1: with Low off, a command that names a folder holding D waits for the Owner, and with Low on it goes) still holds for a command that names without walking. Probed: `ls "<folder holding D>"` gives `approve` with "The safe level for Agents' commands is switched off…" with Low off, and `None` with Low on.
  - Change: `grep -r KEY` becomes `ls` in its three uses. Two assertions are added: the `grep -r` walk is `block`ed with Low off and with Low on.
  - The cost the Owner should see, already in known issues: with Low on, `grep -r` of a folder holding D went before 350 and is refused now.
- **`test_guard_from_outside`.** In `workspace_verdict`, `NOT_CHECKED` became `own._Untold` (it asks). Since 350, `own_places._unplaced` returns `UnreadPlace` when handed cannot read the line (here, a Python one-liner). The verdict is still a card where somebody watches and a refusal where nobody does. Only the class and its words changed. **Test out of date (a rename of the card).** Change: `own._Untold` becomes `own.UnreadPlace`: the exact type, not "either".

**Done when 4, `guard_files.txt`.** "Judges a line through the guard" needs a definition the test can compute. I measured four:
- (a) Every test that loads a module reaching `handed`: 128 files, the whole suite in effect.
- (b) Regex on door names: 43, and it misses `test_instructions` and `test_outside`.
- (c) Loads a module reaching `bash_reading`, plus says `"terminal"`: 69, noisy (`test_books`, `test_api`).
- **(d), my proposal:** the file, or a test module it imports (`from test_x import`, followed), calls `part(m)` for a module `m` that imports `handed` or `bash_reading` directly, or is `guard`. The set is computed from the add-on's own imports and today holds 14 modules: `actions`, `bash_*`, `folder`, `guard`, `handed`, `instructions`, `outside`, `own_places`, `vault`. The file must also judge a terminal line (the string `"terminal"`). This gives **53 files** and covers all 14 line-judging files of "Done when" 2.
  - `test_import_cycles` and `test_system` judge no line. The file lists them under their own heading, as allowed extras.
  - The new test (`test_guard_files.py`) parses with `ast` and runs nothing. It fails when a computed file is missing from the list, or a listed file does not exist.
  - Cost: a guard brief's check list grows from 14 to 55 files, roughly 2 to 3 hours here (not measured). Narrowing it would mean a hand list, which is the fault this brief removes.

**Order.** 1: the [177] test red, then the fix, then green. 2: after your yes, the expectation changes above, each in its own small commit. 3: `guard_files.txt` and its test, red first (the file absent), then the file. 4: `VERSION` 190 and its pin; the 15 files one at a time, the three load-bound tests rerun alone; ruff; the engine check; the 190-line count on the branch.

**Counted so far** (the 190 lines in the test's own folder; go / cannot-read card / other card / refused):
- `32a74c93d89`: 122 / 50 / 18 / 0.
- `26871a4e628` (350's base): 119 / 53 / 18 / 0.
- `main`: 119 / 54 / 17 / 0.
- Expected on the branch: 122 / 51 / 17 / 0 (gradlew and mvnw go with their files; `start site/index.html` goes; [81] and [157] stay carded, as on `main`).

**For your yes.** Please answer each:
1. [81] into `CARDED`.
2. [121] and [122]: wrapper files in the fixture (recommended), or into `CARDED`.
3. [157]: from `ASKED` into `CARDED`, with the counts line.
4. `test_guard_fails_closed`: `grep -r` becomes `ls`, and the walk is pinned `block`.
5. `_Untold` becomes `UnreadPlace`.
6. Definition (d) for `guard_files.txt`.

The orchestrator may want a ledger line for 350's "a known walk to keys is refused, Low on or off".

**Surprising, not acted on.** `start https://example.com` and `cmd //c start site/index.html` also get the cannot-read card. The first is `of_the_folder` taking a web address for a relative path; the second is `cmd` missing from `_ONLY_RUNS`. Neither is among the seven or the 190 lines; they are offered as known issues. `_unplaced` also asks, rather than refuses, for a line that writes when handed cannot read it, which is wider than 350's Approach slice 3; it is not loosened or tightened here.

**The two questions.** Today: each of the seven passes for a named cause, and one code fix sits in its owner (`handed`). Next change: easier. The check list becomes a computed file, so a guard brief can no longer miss these three files.

## Report

- **Built** (code commits `9d583ae1eca`, `3f97926ec4f`, `6ba48787302`, `81b1e335359`; `VERSION` 190).
  - [177] code fix: `start` joins `handed._ONLY_RUNS`. That set has one reader, `_handed`; its only effect is in `_written`, which now counts no write by `start` itself before the line it hands on runs. A write earlier on the line still asks.
  - New tests: `test_356_start_writes_nothing_before_the_file_it_opens` (red on `main` ×3, then green). Three new kept wrappers in the 184 read test, 5 inner commands each: `start "" cmd //c …`, `start /b powershell -c …`, `start //b cmd //c …`. All are still read and judged by their own rule.
  - The five approved expectation changes: [81] and [157] into `CARDED`; counts (122, 51, 17). The folder holds `gradlew` and `mvnw`, and `test_a_build_wrapper_that_is_not_in_the_folder_asks` keeps 343's card for the missing file.
  - Low-off test: renamed to what it asserts; it uses `ls` and pins `grep -r` refused with Low on and with Low off.
  - `test_guard_from_outside`: the net returns exactly `UnreadPlace`, and through the hook the person is asked on its headline.
  - `guard_files.txt`: 53 files found by imports, plus two named extras and the rerun-alone note. `test_guard_files.py` keeps it true: red with no list, green with it. Removing `test_handed_ordinary_review199.py` from the list fails it with "add to guard_files.txt: [...]".
- **The orchestrator's "since 350" was wrong for four lines** (bisected on the single test). `32a74c93d89` lacks 343's commits.
  - [81]: `f3c7c8a7792` (343 send-back 1, point F).
  - [121], [122]: `f22b3b092af` (343, part 4).
  - [177]: `17a382be240` (335 send-back 1).
  - Only [157] (350 point 4), the Low-off test and the `_Untold` rename come from `799952a951e`.
- **Done when 1–2:** run one file at a time on `81b1e335359`, 1 January 2027, last lines:
  - guard_fails_closed 112 passed; guard_from_outside 117 passed, 1 skipped; handed_ordinary_review199 192 passed.
  - guard_hooks 441 passed, 8 skipped, 1 xfailed (35:42); own_places 337 passed, 1 skipped; bash_reads 17; handed 811; handed_ordinary 192; folder 651.
  - guard_actions 153 passed, 22 skipped (16:09); guard_moves 9; instructions 249; tool_lines 522 passed, 1 skipped; import_cycles 3; system 82 passed, 13 skipped; guard_files 3.
  - No failure. The three load-bound tests passed in their files, so none needed a rerun.
- **Done when 3, the 190 lines** (go / cannot-read card / other card / refused):
  - `32a74c93d89` 122/50/18/0; `26871a4e628` 119/53/18/0; `main` 119/54/17/0; branch 122/51/17/0.
  - Branch against `main`: [121], [122] and [177] card → go. The branch is counted in its own fixture, which holds `gradlew`.
  - The 350 grid file and the `test_350_*` tests are unchanged and pass inside `test_guard_hooks`.
- **Done when 5:** the engine check prints nothing. The whole diff was read for keys: none.
- **The two questions.** Today: yes. Each of the seven passes for a written cause, with one fix in `handed`. Next change: easier. A guard brief's list is `guard_files.txt`, so these three files cannot be missed again.
- **The standard:** `handed.py` keeps its length (2218). Test files grew by +16, +20, +10 and +5 lines.
- **Debt / next:**
  - `start https://example.com` gets the cannot-read card: `of_the_folder` reads a web address as a path.
  - `cmd //c start site/index.html` gets the "changes index.html" card, because `cmd` is not in `_ONLY_RUNS`.
  - Owner of both: `handed`; revisit with the next reader brief.
  - The check list is 55 files, slower than 14 (the files above alone took about 74 minutes).
- **Surprising:** the shared pre-commit hook points at lefthook in a worktree that no longer exists (`thr_zz936tbcjg-1`). I set `LEFTHOOK_BIN` in my own shell only, to the main checkout's lefthook, and changed nothing shared. Every code commit went through the hook ("All checks passed!"). My first code commit had skipped it; I undid it (`reset --soft`, unpushed) and made it again through the hook.

### Send-back 1

Worker, 1 January 2027, after review 366's block. Code commit: `ffc7dab066c`.

**What failed first.** I wrote the tests first in `test_handed.py`, beside the 356 test. On the branch as it stood (`start` in `_ONLY_RUNS`), 29 of 30 failed:
- every shape of the three roads;
- `start ""`, `start /b` and `start /wait` of a page;
- the plain form's later-write checks.

The PATH line already asked. I then swapped in `start ./made.sh; cp a.txt made.sh`, judged with the committed code: it went (red).

**Built** (`handed.py`):
- `start` is out of `_ONLY_RUNS` again.
- `_start` now says "only runs" just for the plain form: the bare word cmd or PowerShell reads as its own (`start`, `@start`, any case, through `sudo`/`nohup`), then one place, no switch, no title, and no `PATH=` on the line. Any other form (`/d`, `/b`, `""`, `-WorkingDirectory`, `./start`, `start.exe`, `tools/start`) is judged as on `main`.
- A `start`, `start-process` or `saps` without a wait word counts as `&`, so a write before or after it on the line still asks (`_Budget.at_once` in `reading`'s check).
- `saps` and `start-process` are only stricter than on `main`.
- [177] still goes. `handed.py` is 2225 lines, 7 over `main` (rule 4: a deviation).

**Differential** (old = `main`'s add-on, new = this branch; judged, never run):
- **The reviewer's grid** (`probe366/diff.py`, the same 37,620 lines and seed, at the reader):
  - 1,158 go from ask to go, all of them plain forms: `start` 221, `@start` 240, `START` 236, `sudo start` 245, `nohup start` 216 (bash 425, cmd 362, PowerShell 371).
  - None is on a road: checked by line for a folder switch, a project's own start, or a later write to the file `start` opens.
  - 4,781 go from go to ask (the switch forms now as on `main`, and writes counted as `&`). 2,097 change only their reason.
- **At the hook**, the reviewer's 63 hook lines × 4 places (outside, a bare Workspace, the Bakery, a Loop's run):
  - The only changes are `start site/index.html`, from ask to go ×3 and from refused to go in the Loop's run. That is [177] and nothing else.
  - Every road line keeps `main`'s verdict.

**Older gaps, also on `main`, left out of the table:** `saps bash -ArgumentList made.sh -WorkingDirectory sub` and `start made.sh; cp a.txt made.sh` (a bare script name is not read as a file of the folder) go on `main` and here alike. Owner: `handed`, next reader brief.

**Runs, one file at a time** (Git's bin first; the earlier "really runs" failures were WSL's bash):
- `test_handed` 837 passed;
- `test_handed_ordinary_review199` 192;
- `test_handed_ordinary` 192;
- `test_handed_review199` 130 passed, 1 skipped;
- `test_handed_review199_round2` 170 passed, 1 skipped;
- `test_guard_hooks -k "start or 343 or 350 or 184 or ordinary or made"` 132 passed, 318 deselected (21:37);
- `test_guard_files` 3 passed.

**Not run:** the whole suite (the orchestrator runs it). `guard_files.txt`'s note now names all five tests that fail only under load.

## Verification

Run by the orchestrator on Windows on the joined copy: its tests in the whole add-on suite W3 (16,345 passed; the one failure was a test's folder name, mended, 69 passed alone), types 0, lint 0 errors, our screens 2,695 passed, build 0, the engine's diff empty. Merged 1 January 2027 as `ac214f81f65`, `VERSION` 190. Reviewed by another model before the merge (366, 378, 381). The guard's check list and a probe at the hook run; the Diff read.
