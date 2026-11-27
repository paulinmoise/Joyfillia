# 245: a Linux run is green: tests that need Windows skip elsewhere, with a reason; and the CI proposal

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 2. Tests and a proposal. A wrong skip hides a failure, so each one is justified
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), medium effort, cloud, its own branch
- **Base:** `main`
- **Approach first:** no

## Goal

The Owner's direction of 27 November 2026, item 14: tests that need Windows skip elsewhere with a reason, so a Linux run is green; then two CI jobs are proposed for every branch (Linux now: typecheck, lint, the screens' tests, the add-on suite; and a Windows runner for the guard, Low and the Vault), with their cost, for his yes. **No CI file is made in this job.**

Today's problem: a Linux run of the add-on suite and of the app's checks has failures that are only "this is not Windows", so a red run says nothing. The next change: easier; a green Linux run can gate every branch.

## Read first

- `JOYFILLIA.md`, "Checks"; `CLAUDE.md`, "Checks"
- `docs/engineering/what-is-built.md`, the baseline with the failures that are known and not ours
- `docs/process/known-issues.md`: the clock-bound and whole-run-only failures (they are not Windows-only: leave them, list them)
- How the suite already skips: search `joybot-engine/tests` for `skipif` and `is_windows`; copy the pattern most used

## What to do

1. Run the whole add-on suite on Linux (`python -m pytest joybot-engine/tests -q -p no:cacheprovider`; it is long: write it to a file) and, from `apps/desktop`, `pnpm run typecheck`, `pnpm run lint`, `pnpm exec vitest run --project ui src/plugins/joybot`. One at a time.
2. For every failing test, decide and write in a table: **needs Windows** (it calls a Windows API, a drive letter, an integrity level, junctions, `icacls`, a `.cmd`), **a real fault on Linux** (the code is wrong for Linux, or the test assumes something it should not), or **flaky** (passes alone or on a second run).
3. Only for "needs Windows": add a skip with a reason that says what Windows thing it needs. Never for the other two: list them.
4. The CI proposal, in the Report or a section of `docs/engineering/foundations.md`: the two jobs, what each runs, minutes per run measured here, runs per day guessed from the last week's branch pushes (`git log`), and the cost per month at the runner prices you can find stated publicly today (give the source and its date; if you cannot find one, say so and give minutes only). What a Windows runner cannot do that the Owner's computer can (the real app, Low).

## In scope

Skip marks in `joybot-engine/tests` and in the app's tests under `apps/desktop/src/plugins/joybot`, each with a reason. The proposal's text. "Report" in this file.

## Not in scope

Any test's body or assertion. Deleting a test. The add-on's code, the app's code, `.github/`, lint and type settings, the lock files, the engine's folders. Known issues, the ledger, the board.

## Constraints

- A skip is conditional on the system (never unconditional) and carries its reason. On Windows every test you touched must still run: the orchestrator counts passed tests on Windows before and after, and the number may not fall.
- No new dependency.

## Skills to load

None.

## Done when

- The add-on suite on Linux: 0 failed that are "needs Windows"; the Report lists every remaining failure with its class. The three app checks: their result, with any failure classed the same way.
- `git diff origin/main --stat` shows only test files and the proposal; `git diff origin/main | grep -c "^-[^-]"` is small and every removed line is a decorator or import line (say the number).
- The engine check prints nothing; ruff passes.
- The Report: the table's counts, the list of skips by file with their reasons, the proposal with its numbers and sources.

## Stop and report if

- the same error or failed check comes a second time
- the approach has to change
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

(The worker writes this when "Approach first" is yes.)

## Report

- **Built.** 234 add-on tests that need Windows skip off Windows with a reason, all on `os.name != "nt"` (or the file's own `WINDOWS`, `plan._on_windows()`), so on Windows each still runs and its test ID is unchanged. The app's three checks needed no skip. The proposal and the full table of classes: `docs/engineering/foundations.md`, "Checks on every branch".
- **Table (the 244 failures of the first Linux run).** Needs Windows 234, skipped. Real fault on Linux 6, not skipped: `history_copies._in_use` moves a file aside and back, which changes its ctime on Linux, so git refuses the merge (`test_team_api` clash tests, 3 in the first run, 7 to 9 in later runs); `plugin_shelf._same` tells a swapped file by inode, which Linux reuses (`test_plugin_shelf`, swapped file); `test_history_online` finding 6 writes a hook without the run bit; `test_handed_ordinary_review199[9]` assumes there is no `~/.bashrc`. Flaky 4: `test_history_copies` ×2 and `test_session_copies` ×2 pass alone, and a different 4 or 5 tests fail in those files on each run: most likely the same ctime fault. The clock-bound and whole-run issues of known issues did not show up.
- **How "needs Windows" was proved.** For the Vault, a throwaway pytest plugin outside the repo recorded every test that raised the Vault's `ONLY_WINDOWS` (197). The other 27 test the caller's level (`plugin_api._below_medium` returns False off Windows) or a program at Low. Each of the rest was read, and its traceback or a tracer showed the Windows call (`ctypes.WinDLL`, `cmd /c mklink /J`, `low.is_on` reading `os.name`).
- **Skips by file, with their reasons.** `test_vault.py` 45 and `test_vault_source.py` 15 and `test_vault_keys.py` 56 and `test_vault_api.py` 5: "the Vault keeps values with Windows' own data protection: off Windows it refuses every value". `test_vault_api.py` 1 + `test_vault_keys.py` 2 (24 cases): "a caller's integrity level is Windows'…". `test_vault.py` 1 + `test_vault_api.py` 1: "a program at Low… runs only on Windows". `test_vault.py::test_the_low_tests_run_on_this_computer`: "it fails off Windows on purpose…". `test_team_api.py` 1 and `test_team_hold.py` 2: junction with `mklink /J`. `test_folder_history.py` f11: Windows long-path prefixes. `test_own_places.py`: `del %VAR%` and backslash paths; Low on only on Windows. `test_plan_board_path.py`: Windows path backslashes. `test_guard_fails_closed.py`: `ctypes.WinDLL`. `test_handed.py`: the `.\clean.cmd` case, through `pytest.param(marks=…)`.
- **Commands, last lines.** Before: `pytest joybot-engine/tests -q -p no:cacheprovider` → `205 failed, 11950 passed, 244 skipped, 39 errors in 1316.60s`. After: `13 failed, 11947 passed, 478 skipped in 1226.19s` (the 13: the 6 faults and the flaky merge family above; 0 needs Windows). After rebasing onto `32b2d46ab2`, `test_guard_hooks.py` (new from 244): `84 passed, 3 skipped, 1 xfailed`. `pnpm run typecheck`: Node ran out of memory (exit 134); with `NODE_OPTIONS=--max-old-space-size=6144`, exit 0 in 58 s. `pnpm run lint`: `431 problems (0 errors, 431 warnings)`, 57 s. `vitest run --project ui src/plugins/joybot`: `Tests 2269 passed (2269)`, 103 s. Ruff, both configs, on the 11 files: `All checks passed!`. Engine check: prints nothing.
- **Diff.** `git diff origin/main --stat`: 12 files, 199 insertions, 1 deletion: 11 test files and `foundations.md`. `git diff origin/main | grep -c "^-[^-]"` = **1**: the `parametrize` decorator line of `test_handed.py`, rewritten to mark the `.cmd` case.
- **Branch and commit.** `room/245-a-green-linux-run-and-the-ci-proposa-26ns`, `862cc8f1da` (rebased onto `origin/main` `32b2d46ab2`), and this Report.
- **Not done.** No Windows run here: the orchestrator's count of tests passed on Windows is still owed. Windows job minutes are a guess (15), not measured. The 6 faults and the flaky family are not fixed (out of scope): a Linux run is not green until they are.
- **Surprising.** `test_the_low_tests_run_on_this_computer` exists to fail off Windows, on purpose; I skipped it as the brief asks, but that removes a deliberate fence on Linux. The commit hook needs `just` and ruff 0.15.22 on PATH; it passed once the test environment's ruff was on PATH. The 20 to 27 November history: 27 branches a day with commits of their own (1 to 82), 49 commits a day on `main`.
- **Question 1.** Is skipping `test_the_low_tests_run_on_this_computer` off Windows acceptable now that a Windows job is proposed to run Low, or should it stay red on Linux until that job exists?
- **Question 2.** Which CI shape for the Owner: both jobs on every push (guess $585 a month at 50 runs a day), or Linux on every push with older runs cancelled and Windows only on pull requests to `main` (under about $30 a month for Windows)? And should a brief fix `_in_use` and `_same` on Linux first, so the Linux job can gate at all?

## Verification

27 November 2026, by the orchestrator, on Windows, in the verification checkout.

- **The eleven touched test files on `main`:** 1,930 passed, 1 skipped (14.5 min). **The same files with this branch joined:** 1,929 passed, 1 failed, 1 skipped (30 min, this computer under load). The same 1,931 tests ran: no test stopped running on Windows. The one failure, `test_vault_keys.py` `test_a_sweep_that_cannot_finish_in_its_time_holds_the_turn`, is clock-bound; its whole file alone on the join: 142 passed.
- **Ruff:** all checks passed.
- **The diff read:** eleven test files, `docs/engineering/foundations.md` and this brief. 17 skip marks added, every one conditional (`not WINDOWS`, `os.name != "nt"`, `not plan._on_windows()`), none unconditional; one line removed (a `parametrize` list in `test_handed.py`, rewritten to mark only the `.cmd` case). No test body or assertion changed. No add-on or engine file.
- **Not checked by me:** the Linux numbers (205 failed and 39 errors before, 13 failed after), the app's three checks on Linux, the minutes and prices in the CI proposal. All are the worker's.
- **"Done when" is met in part:** no failure left on Linux "needs Windows", by the worker's run; the Linux run is not green: 13 failures stay, classed as real faults on Linux or flaky, listed and not skipped, as the brief required.

The CI shape and its cost, and whether the Linux faults are mended, are the Owner's (the day's page, decisions 10 and 11). Merged to `main`.
