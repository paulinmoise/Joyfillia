# 130: the first Library (stage 4, phase 10)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 1. Words and files on a shelf
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), medium effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 10, "The first Library"** of `docs/plan/stage-4-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-4-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). On `main`: the shelf (`library.py`, phase 6) and its format, the Library's screen (095), Guided Sessions (113: a guided instruction is sent to the Agent exactly as the shelf holds it, so it is written for an Agent to follow and for a person who writes no code to read). Read the design's paragraph 9 for the list and `docs/GLOSSARY.md` for the words. Every item is written new, in plain English a non-technical person understands; no other product and no earlier name of the app is named; nothing is copied from anywhere. A kit's files must work when opened as they are. The orchestrator reads every item: list them in the Report with one line each.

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

- `pytest joybot-engine/tests/test_library_shelf.py` and `test_library.py`: every item loads through `library.py`, the counts match the design (3, 2, 2, 3, 8), the refused-words test passes; show the last lines.
- The whole add-on suite compared with `origin/main`'s in the same place: nothing fails that passes there.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

(The worker writes this, when asked above.)

## Report

Found already built on `main` (commit 63d6089af0, brief 046): all 18 items, `library.py` (phase 6), `test_library.py`. I rewrote no item. I added one test, `test_library_py_reads_every_item_the_plain_reader_reads` in `test_library_shelf.py`: `library.read_shelf` reads all 18, leaves none out, and each item equals the plain reader's.

- Commit: see `git log` (test commit, then this brief).
- `pytest test_library_shelf.py test_library.py`: `104 passed, 1 skipped`; with `test_library_guided.py`: 112 passed before my test.
- Whole add-on suite: mine 19 failed, 4592 passed; `origin/main` in the same place 16 failed, 4594 passed. The failures are git, junction and Windows-path tests, and the sets differ between runs (flaky). None name the library. None are mine.
- `git diff --stat v0.23.1 -- agent gateway ...` prints nothing.
- Interface for later phases: `library.read_shelf(path) -> Shelf(items, left_out)`; `Item.as_dict()`, `Item.instruction` (guided, byte for byte), `Item.source(path)`.
- Not done: nothing on Windows. The 1 skip is not mine. No TypeScript part in this phase.

Items (kind, id: line):
- skill check-before-done: opens and checks its work before saying it is finished
- skill decision-log: writes down what was decided and why
- skill plain-words: writes for a busy reader who does not know the field
- starter-kit a-one-page-business-plan: one-page plan and a sheet of numbers
- starter-kit a-shop-page: one-page shop with products, prices, order button
- design-pack calm-and-plain: quiet colours, clear type for serious documents
- design-pack warm-and-bright: friendly colours, rounded shapes for shops and events
- guided plan-a-launch-week: few questions, then a seven-day plan in the folder
- guided tidy-this-folder: proposes where things go, moves nothing until yes
- guided turn-a-spreadsheet-into-a-dashboard: numbers from a spreadsheet into one readable page
- prompt break-it-into-steps: cuts a big job into small ordered steps
- prompt check-my-work: lists what is unclear, wrong or missing, changes nothing
- prompt explain-it-simply: explains the last step in plain words
- prompt find-whats-missing: lists what is not done and what was forgotten
- prompt make-it-shorter: halves a text and says what went
- prompt summarise-this-folder: folder state in ten lines or fewer
- prompt what-should-i-do-next: the one next step, and what can wait
- prompt write-the-reply: short reply in two versions


## Verification

(The orchestrator writes this.)