# 237a: the path module, beside the old helpers: no caller changes

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The one function every wall and net will ask
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, cloud, its own branch
- **Base:** `main` (wave 24, `VERSION` 150, with brief 237's plan merged)
- **Approach first:** no. The approach is the approved plan: `docs/process/briefs/237-one-path-module-approach.md`, "Approach", parts 3, 4 and the row 237a of part 5. Build exactly that. Where the plan and the code disagree, stop and report

## Goal

Slice one of the path module (the Owner's direction of 27 November 2026, item 4; his yes to start it, the ledger, 27 November). Add `joybot-engine/addon/joybot/paths.py` with `where()`, `Where`, `Verdict` and `one_call()` as the plan's part 3 gives them, its own tests, and the three test files of part 4 that compare today's helpers with it. **No caller changes: no rule of Joyfillia behaves differently after this slice.**

Today's problem: nine helpers answer the same question differently. This slice does not fix that yet; it makes the fix provable. The next change gets easier: every later slice moves one module onto a function that is already measured against what it replaces. The rule belongs in `paths.py`; calls into Windows go through `system.py`.

## Read first

- The plan, whole: `docs/process/briefs/237-one-path-module-approach.md` (its inventory table is your list of helpers for the frozen copy)
- The ledger's entry and rulings of 27 November 2026; the ruling of 26 November that a guard change is run on Windows by the orchestrator before it is called reviewed
- `joybot-engine/addon/joybot/folder.py` (`_resolved`, `inside`, `long_form`, `_network`, `_one_look`, `READING_LIMIT`), `system.py` and the seam test in `tests/test_system.py`, `own_places.py` (`_unfiled`)
- `docs/process/known-issues.md`: "Three files still reach the system by themselves"; the Vault's share lookup (you do not fix it here; your module must never do it)

## In scope

- New: `joybot-engine/addon/joybot/paths.py`; `joybot-engine/tests/test_paths.py`, `path_oracle.py`, `path_spellings.py`, `test_paths_old_and_new.py`
- `joybot-engine/addon/joybot/system.py`: only the additions the plan names for 237a (file id, long name, final path of a file by name), with their tests in `test_system.py` added, none changed
- `joybot-engine/addon/joybot/VERSION` raised by one
- "Report" in this file

## Not in scope

Every caller and every existing helper (they stay word for word). Every existing test: `git diff --stat main -- joybot-engine/tests` may show only new files and added lines in `test_system.py`. The engine's folders. The app. Any dependency. Known issues, the ledger, the board.

## Constraints

- Windows is where this runs and you are on Linux. Every test that needs Windows is written to run there and skips elsewhere with a reason (`pytest.mark.skipif`, as `test_tool_lines.py` does). Do not guess Windows's behaviour into an assertion: where the plan says "read, not run" (its D5 to D12 and D14, steps 5, 6 and 10), write the test so that it **prints what Windows did** and asserts only what the plan's hard checks need. The orchestrator runs them on Windows and sends you the exact output.
- The module never opens a share, a drive mapped to one, a link that leads to one, or a device. It never reads a file's contents and never writes. It never raises: any error inside is `UNKNOWN`.
- `UNKNOWN` makes `allows()` false and `reaches()` true.
- No use of `os.path.isjunction`, `realpath`'s missing-path mode, or anything newer than Python 3.11.
- The frozen copy (`path_oracle.py`) is today's helpers copied word for word, each marked allow-list or deny-list from its caller. It says at its top that it is never edited.
- The two hard checks of part 4 have no exceptions list. If one fails, that is a finding: report it, do not weaken the check.
- Tests first: the old-and-new test and `test_paths.py` fail before `paths.py` exists.

## Threat note

A wrong `INSIDE` here will later let an Agent's action into Joyfillia's own files, another Agent's home or the Vault; a wrong `OUTSIDE` on a deny-list does the same. This slice ships no caller, so nothing can be reached through it yet; its job is to make such a fault visible before a caller leans on it. Abuse to think about while writing the generator: a spelling the old helpers refuse and the new one allows. The first hard check proves there is none in the generated set; it proves nothing about spellings the generator does not make, so say in the Report which kinds it makes and which it does not.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`.

## Done when

From the root, with the tools active:

- `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests/test_paths.py joybot-engine/tests/test_paths_old_and_new.py joybot-engine/tests/test_system.py -q -p no:cacheprovider` passes on Linux (yours) and on Windows (the orchestrator's), with the count of generated cases and the table "newly refused, by kind of spelling" printed.
- Hard check 1 (nothing refused before is allowed now) and hard check 2 (ordinary work is not refused) pass with no exceptions list.
- `git diff --stat main -- joybot-engine/addon` shows only `paths.py`, `system.py` and `VERSION`; `git diff main -- joybot-engine/tests` removes or changes no existing line.
- `& $env:__HERMES_TEST_PYTHON -m ruff check joybot-engine` passes; the engine check prints nothing.
- The time of one `where()` call on an ordinary path and on the longest ordinary command's paths is measured by a test and printed.
- The Report (30 lines at most): the two questions; the kinds of spelling the generator makes and does not; each "read, not run" question of the plan with the test that will answer it on Windows.

## Stop and report if

- the same error or failed check comes a second time
- the plan's function cannot be built as written, or a hard check fails
- something outside the scope must be touched

## Report

(The worker writes this.)

## Verification

(The orchestrator writes this.)
