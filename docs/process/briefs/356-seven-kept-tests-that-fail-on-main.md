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

(the worker writes here, then stops)

## Report

(the worker writes here)

## Verification

(the orchestrator writes here)
