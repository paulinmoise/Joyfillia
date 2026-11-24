# 169: The first set, A: Board, Data table, Timeline (stage 6, phase 9.1, 9.4, 9.9)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 2. Each runs inside the box and reaches nothing
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), medium effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 9. The first set** of `docs/plan/stage-6-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-6-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). You build three of the nine: **Board (9.1), Data table (9.4) and Timeline (9.9)**, one after the other, each a thin slice that passes the check before the next starts (the plan gives one worker a plugin; three workers take three each, to stay inside the number of workers that may run: the orchestrator's choice, 24 November). Two other workers build the other six at the same time: each of you adds its own lines to `joybot-engine/tests/test_first_set.py` under a comment with its plugins' names, never reordering; if the file does not exist yet, make it so that a plugin is one line in a list. Read the box's kit first (`/kit/joyfillia.js` as the box serves it, its tokens, and the starting points brief 136 made for an Agent: the same shape). If the kit lacks something your plugin needs (`kit.icons`, `kit.qr`), do not add a package and do not copy another project's code: build what the kit's own files allow, and write exactly what is missing under "Not done". Each plugin holds what was typed in the plugin's own data (phase 3's door), reaches nothing, and every action's answer is framed by the door as someone else's words.

The two questions. Today's problem: this part of stage 6 does not exist. The next change: the plan gives each rule one owner module and fixes the names several phases share; keep to them, so the phases that follow yours (named in the plan's last section) build on your interface without reading your insides. Say in your report what that interface is.

## Read first

- `docs/plan/stage-6-plan.md`: its opening sections (how every phase is worked, where the rules live, the files several phases touch, the names and layouts fixed now) and your phase
- `docs/plan/stage-6-design.md`: what the stage builds, its threat model if it has one, and the choices made for the Owner
- `docs/engineering/stage-6-ground.md`: where things are today, with line numbers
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
- What cost a wave on 24 November: run `python -m ruff check joybot-engine` with the repository's settings before you report; a test that writes a text file whose bytes matter writes it with `newline="\n"`; a test that must own a process starts it with `getattr(sys, "_base_executable", None) or sys.executable` (on Windows the environment's Python is a launcher); merge `origin/main` before you report.
- Never commit with the hook off, a docs commit included. In the cloud the hook's tools come from `scripts/run-in-hermes-env`; if the hook cannot find its linter, put the test environment's ruff on PATH and commit again.
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases at the same time. The plan's rule for shared files holds: append your own step to the store's `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase, the design's threat model and its choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different thread follows where the plan says so.

## Skills to load

- `tdd`
- `superpowers:verification-before-completion` before you report

## Done when

- The phase's "Check", its test part, for each of your three: `pytest joybot-engine/tests/test_first_set.py` and the shelf's own tests; the box's and kit's tests if you touch nothing of theirs still pass; `python -m ruff check joybot-engine`; what the orchestrator must look at on the real app, per plugin, as a list. `VERSION`: one above `origin/main`'s (the orchestrator renumbers).
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

(The worker writes this, when asked above.)

## Report

**Built** (commit 771e2eaa3b, merged with origin/main as 21455ac25e): `first_set/board`, `first_set/data-table`, `first_set/timeline`, each `plugin.json`, `index.html`, `style.css`, `logic.js` (its rules, no DOM, run by node in the tests) and `app.js` (the page). `joybot-engine/tests/test_first_set.py` (a list of ids, one per line, under "# 169"). VERSION 92.
**Interface for later phases:** each plugin is a shelf-valid folder named by its id; actions as the plan: board `list_cards{column?}` `add_card{title,note?,column?}` `move_card{title,column}`; data-table `list_rows{from?}` `add_row{cells[]}`; timeline `list_events{from?,to?}` `add_event{date,title,note?}`. Data keys: `board`, `table`, `timeline` (one JSON value each, under 1 MB). Lists come back as text lines (the contract has no list of objects). Names in `move_card` match by title, case-blind; two cards of one title are refused, not guessed.
**Checks:** `pytest test_first_set.py` 37 passed; ruff clean; full add-on suite 18 failed, 5663 passed, 116 skipped; the same 18 fail on origin/main (junction, git, Windows-path tests), none mine; `git diff --stat v0.23.1 -- agent gateway ...` prints nothing.
**Not done:**
- The kit has no `files.pick` or `files.save` (only data, actions, kit.qr, kit.icons). Data table's "Open a file" and "Save as CSV" are built (CSV read/write tested) but shown only if `window.joyfillia.files` exists; the shape of what `pick` returns is a guess (string, or object with text/bytes/data). Phase 3 must add `files` to the kit, or tell me its shape.
- No `look()` in the kit: colours are the token values written into each style.css.
- Nothing wires `install_first_set` to the add-on's start; not in my files.
- Not run on the real app (no app here): see the list below.
- No test needs Windows.
**For the orchestrator on the real app, per plugin:** installs at first start; opens as a tab; typed data survives closing and reopening; each action answers once from an Agent. Board: drag a card to another column, rename a column, "Move to" select. Data table: edit a cell, add a column and row, CSV buttons once the kit has files. Timeline: add a dated item, press it to edit, remove. A picture of each.
**Surprising:** none. **Debt:** logic.js helpers (serial queue, clip) are copied in three plugins; plugins cannot share files, so it stays.


## Verification

(The orchestrator writes this.)