# 132: the script that measures 100 Agents (stage 7, phase 8)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 2. A measuring script; it makes and deletes data
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), medium effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 8, "100 Agents, and proofs 1 to 6": the script only; the orchestrator runs it on the real app** of `docs/plan/stage-7-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-7-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). You write `joybot-engine/tests/measure_hundred.py` beside `measure_recall.py` (read that one for the pattern) and a test of its own parts. The script refuses to run unless it is given a data folder made only for it: it checks a marker file it wrote itself in that folder at its first run, refuses any folder that holds anything else, and never takes the folder from the environment by default (the development data folder must be impossible to hit by accident: prove that with tests). It registers 100 Agents through the same doors the hire flow uses, measures what the card lists, prints one table, and deletes only what it made (by the ids it recorded), even after a failure halfway. It reads no key and prints none. Where a measurement needs the app's window, the script says exactly what the orchestrator must do by hand and what to write down.

The two questions. Today's problem: this part of stage 7 does not exist. The next change: the plan gives each rule one owner module and fixes the names several phases share; keep to them, so the phases that follow yours (named in the plan's last section) build on your interface without reading your insides. Say in your report what that interface is.

## Read first

- `docs/plan/stage-7-plan.md`: its opening sections (how every phase is worked, where the rules live, the files several phases touch, the names and layouts fixed now) and your phase
- `docs/plan/stage-7-design.md`: what the stage builds, its threat model if it has one, and the choices made for the Owner
- `docs/engineering/stage-7-ground.md`: where things are today, with line numbers
- The files your phase names

## In scope

The files your phase names in the plan, their tests, and "Approach" and "Report" in this file.

## Not in scope

- The engine's folders, always. An edit to the engine's app outside the plugin only with a `JOYBOT:` comment and only where the plan says so.
- Existing tests: add, do not change. Ask first if one must change.
- The locked drawings. Files of other phases.

## Constraints

- You run in the cloud, on Linux, in a fresh copy of the repository. There is no real app, no data folder and no Windows here. Set up the add-on's tests (about a minute, writes nothing into the repository): `HERMES_HOME=/tmp/hh HERMES_RUNTIME_DIR=/tmp/hrt scripts/run-in-hermes-env python -c "import os;print(os.environ.get('__HERMES_TEST_PYTHON'))"`; the python to use is the test environment's venv (`/tmp/hh/installs/*/test-environment/*/venv/bin/python`, the one that has pytest), then `HERMES_HOME=/tmp/hh <that python> -m pytest joybot-engine/tests/<files> -q -p no:cacheprovider`. Run the whole add-on suite before you report and compare its failures with `origin/main`'s in the same place (some git, junction and Windows-path tests fail or flip on Linux on main too; say which failures are yours).
- What only Windows can prove: write the test, let it skip off Windows with a reason, and list every such test under "Not done": the orchestrator runs them on Windows. A test id must stay short (Windows refuses an environment variable over 32767 characters: give long parameters an id). A timing test measures the process's CPU time, not the wall clock. Never delete or weaken a test.
- If your phase has a part in the app or the plugin (TypeScript), build it only if `pnpm install --frozen-lockfile` and the joybot vitest project run for you in under 15 minutes; else build the add-on part and say under "Not done" exactly what is left.
- A security review by a different model follows: write the rule's owner module so that a thing it cannot fully read or understand is refused or asked about, never let through (ledger, 23 November 2026, the rulings on briefs 058 and 063).
- Commit on your branch and push the branch. Never push to `main`.
- No two files in one folder may differ only by case: Windows keeps one of them.
- A test that needs more than a minute on a slow Windows disk does not belong in the everyday suite: prove the rule at a small size.
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases at the same time. The plan's rule for shared files holds: append your own step to the store's `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase, the design's threat model and its choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different thread follows where the plan says so.

## Skills to load

`tdd`

## Done when

- The script's own tests: the refusals (no folder, a folder without its marker, a folder with other things in it), the clean-up after a failure; `python joybot-engine/tests/measure_hundred.py --help` shows how to run it; ruff clean; show the last lines.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

Owner module, file and check as the plan says. Only where the plan is silent:

- **Three steps, one script.** `claim --folder D` (D missing or empty: makes it and writes the marker `.joyfillia-measure-hundred.json`, which names D's resolved path), `register --folder D [--agents N]` (hires, measures, prints the table and the steps by hand), `clean --folder D` (deletes the recorded ids). Between claim and register the orchestrator installs the add-on into D and starts the app on it once; between register and clean he measures in the window and runs proofs 1 to 6. `register` and `clean` refuse a folder whose marker is missing, unreadable, not a file, or names another path (a copied folder). The platform's default data folder is refused at every step. `--folder` is required; the environment is never read for it, and the script sets `HERMES_HOME` to D for itself before it imports the engine.
- **The doors.** In process, the same code the hire flow reaches (`hire.ts` order): `/staff/soul`, the engine's `profiles.create` (same parameters as `hermes.tsx`), `profiles.configure` (record, unfinished), `/agents/attach`, `profiles.configure` (finished). Through `tui_gateway.server.dispatch` and the installed add-on's `plugin_api` functions. Left out, said in the code: the key step (it reads keys; a folder made for this has no Agent mail key to drop), the Workspace step (hired with no Workspace, as the dialog allows; there is no door to delete a Workspace), and thinking/hello (a model call per Agent). Deletion: the engine's `delete_profile`, the code behind the app's delete door, only for ids matching `measure-NNN`, recorded in the marker before each create, and whose folder is inside `D/profiles`.
- **Clean-up after a failure.** Any exception or Ctrl+C during register deletes what was recorded, then the error stands (exit 1). An id that already exists stops the run and is never recorded. Exit 2 is a refusal.
- **Measured by the script:** time per hire (median, slowest, first and last ten), the reads Home and the staff list make (`profiles.list`, `/staff`, `/summary`) with 100 registered, the Agents' folders on disk. **By hand**, printed as steps: the app's start to Home drawn (< 5 s), opening an Agent (< 2 s), the staff list, memory in use, proofs 1 to 6.
- **Tests** (`test_measure_hundred.py`): the refusals with fake doors; the clean-up after a failure and after Ctrl+C; clean leaves what it did not make; one end-to-end run with the real engine at 2 Agents in a temporary folder, with a canary in its `.env` that must not appear in the output.

## Report

- **Built:** `joybot-engine/tests/measure_hundred.py`: `claim` (missing or empty folder only, writes the marker), `register` (hires through `/staff/soul`, `profiles.create`, `profiles.configure`, `/agents/attach`, in `hire.ts`'s order; measures; prints one table and the steps by hand), `clean` (deletes only recorded `measure-NNN` ids inside `D/profiles`). Any failure or Ctrl+C during register or the measuring deletes what was recorded. A read that does not see every Agent made stops the run. `--folder` is required; the platform's own data folder is refused, empty or not.
- **Interface for phase 17 and the orchestrator:** `measure_hundred.py {claim,register,clean} --folder D [--agents N≤100]`; exit 0 done, 1 failed (cleaned), 2 refused; marker `D/.joyfillia-measure-hundred.json` `{kind, folder, agents}`; ids `measure-001`…; the table's rows marked `by hand` are the window's (start < 5 s, an Agent opens < 2 s, staff list, memory, proofs 1 to 6).
- **Commands run:**
  - `pytest joybot-engine/tests/test_measure_hundred.py -q`: `32 passed in 5.13s` (refusals: no folder even with `HERMES_HOME` set, no marker, a busy folder, a copied/unreadable marker, the platform folder; clean-up after a failure at each step, after Ctrl+C, after a failed measurement; one real-engine run at 2 Agents with a canary key in `.env` absent from the output).
  - `python joybot-engine/tests/measure_hundred.py --help`: shows the module's how-to, then `{claim,register,clean}`, `claim  make a missing or empty folder this script's own` …
  - A real run at 100 in a temporary folder (Linux): `hire one Agent, median of 100  0.45 s`, `slowest 0.84 s`, `first ten / last ten 0.21 s / 0.68 s`, `profiles.list 35 ms`, `/staff 25 ms`, `/summary 1 ms` (empty Brain), `folders on disk 373 MB`; `clean`: `Deleted 100 Agents this script made.`; a second register on the same folder worked. 49 s wall.
  - `ruff check` on both files: `All checks passed!` (`ruff format` is not kept in `joybot-engine/`: 136 files differ; not applied).
  - `git diff --stat v0.23.1 -- agent gateway … ":(top,glob)*.py"`: prints nothing.
  - Whole add-on suite: `18 failed, 4624 passed, 93 skipped in 428.15s`. None mine. Of the 18, 13 fail on `origin/main` too, run alone (long-path, junction, `cmd`, git push). The other 5 are git-merge tests in `test_history_copies`, `test_session_copies`, `test_team_api`: a different set fails on every run, on main too (`9 failed, 126 passed` for those three files on main; `10 failed` on this branch, a different set).
- **Files changed:** `joybot-engine/tests/measure_hundred.py`, `joybot-engine/tests/test_measure_hundred.py` (new); this brief.
- **Branch and commit:** `room/132-stage-7-the-100-agents-script-builde-5ahr`, code `de95511d34`, approach `5cd47151ac`.
- **Not done:** the run on the real app and Windows (orchestrator: `claim`, install, start the app once, `register`, by hand, `clean`). No test skips off Windows; on Windows, run `test_measure_hundred.py` once (the real-engine test copies 44 skills per Agent; check it stays under a minute). Left out of each hire on purpose, said in the code: the key step (it reads keys), the Workspace step (no door deletes a Workspace), thinking and hello (a model call each).
- **Surprising:** importing `tui_gateway.server` points `sys.stdout` at stderr (`server.py:221`); the script keeps the original stream. Each hire's attach walks every Agent, so hire time grows with the count (0.21 s → 0.68 s). `delete_profile` leaves tombstones in `profiles/.deleted` (the engine's; they do not stop a rerun). Attach also writes Company settings in `D`; they stay, in a folder that is only for this.
- **Next change:** easier. Phase 17 runs the same three commands on the release build. No debt.

## Verification

(The orchestrator writes this.)