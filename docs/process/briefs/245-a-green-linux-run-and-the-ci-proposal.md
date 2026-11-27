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

(The worker writes this. 30 lines at most: built, commands run with the last lines of their real output, files changed, branch and commit, not done, surprising, and the two questions.)

## Verification