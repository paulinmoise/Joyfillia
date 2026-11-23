# 096: the tidy-up and a Merge answer write the notes (stage 4, phase 5, slice b's wiring)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. It follows a deletion of Memories
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), medium effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 5, "The nightly tidy-up", slice b: only the note writing** of `docs/plan/stage-4-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-4-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). Found by brief 043 at its merge: nothing passes the note writer to `tidy.py`'s nightly run, so a run rewrites no notes; and nothing calls the note writer after a "Merge" answer deletes a Memory. Brief 043 names the fix: pass `write_notes=lambda w: notes.refresh(store, w.id)` where the run is started, and call `notes.after_change` after each answer that changes a Memory. Find every place a Memory is added, changed or deleted outside `notes.py` (routes, `tidy.py`, `tidy_night.py`, the guard) and make the note writing follow from one place, not from each caller remembering it: say in your Approach where that one place is. A failure to write a note never undoes or blocks the change to the Memory; it is noted.

The two questions. Today's problem: this part of stage 4 does not exist. The next change: the plan gives each rule one owner module and fixes the names several phases share; keep to them, so the phases that follow yours (named in the plan's last section) build on your interface without reading your insides. Say in your report what that interface is.

## Read first

- `docs/plan/stage-4-plan.md`: its opening sections (how every phase is worked, where the rules live, the files several phases touch, the names and layouts fixed now) and your phase
- `docs/plan/stage-4-design.md`: what the stage builds, its threat model if it has one, and the choices made for the Owner
- `docs/engineering/stage-4-ground.md`: where things are today, with line numbers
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
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases at the same time. The plan's rule for shared files holds: append your own step to the store's `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase, the design's threat model and its choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different thread follows where the plan says so.

## Skills to load

`tdd`

## Done when

- `pytest joybot-engine/tests/test_tidy.py joybot-engine/tests/test_notes.py`: after a nightly run that merges two Memories the Workspace's note holds the merged text and not the two; after a Merge answer the same; a note that cannot be written leaves the Memory change in place and a line in the log; each seen failing first; show the last lines.
- The whole add-on suite compared with `origin/main`'s in the same place: nothing fails that passes there.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan is silent on where the note writing lives once tidy's changes exist; this is that, and no departure from the plan's owner module, files or check.

**Every place a Memory changes outside `notes.py`** (read 23 November 2026): the Agent's tools in `__init__.py` (`brain_remember`, the Agent's own notes) and the Owner's doors in `plugin_api.py` (add, change, delete) already end in `notes.after_change`. The guard changes no Memory (it writes the books). `tidy.py` is the only door that does not: `run` (merges) and `answer` ("Merge", "Move to Company memory"). `tidy_night.py` does not exist yet (slice b's night) and nothing calls `tidy.run` today.

**The one place for the tidy-up is `tidy.py` itself.** `run` writes every Workspace's notes through `notes.refresh` by default; `answer` ends in `notes.after_change` with the Workspaces of the Memories it changed (none for "Keep both" and "Leave it"). So the route, and the night script still to come, call `tidy.run(store)` / `tidy.answer(...)` and remember nothing. `write_notes=` stays (existing tests pass their own); `None` still writes none. A failure to write a note is caught per Workspace, never undoes or stops the change, is kept in `Night.notes_failed` and noted as one line in the Brain's problem log (`store.note_problem`, operation `notes`), which keeps only the kind of error.

**Not done, and why:** making the store itself the one place (every `record`/`delete`/`move` writing notes) would put `notes` under `store`, the lowest layer, change what every store test does to a folder, and go against phase 1's rule ("by each door that changes one", `notes.after_change` as the one call). Phase 1's doors stay as they are.

**Files:** `tidy.py`, `tests/test_tidy.py`, `tests/test_notes.py` (added tests only), `VERSION`. No `_SCHEMA` step, no new route.

## Report

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)