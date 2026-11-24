# 147: The rules for Loops (stage 5, phase 6)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The guard: what runs with nobody watching
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, in the cloud
- **Base:** the branch `room/129-the-hidden-save-on-windows-builder-o-5thy` (it holds phase 3's seam, not yet on `main`: brief 129 is under review; merge it again before you report and say its head)
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 6. The rules for Loops** of `docs/plan/stage-5-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-5-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). Phase 3's seam is on your base branch; the refusals of spending and installing in a Loop join here, as the plan says. Brief 146 builds phase 4 at the same time on the same base: you share `guard.py`; add your own block under a comment with your phase and never reorder.

The two questions. Today's problem: this part of stage 5 does not exist. The next change: the plan gives each rule one owner module and fixes the names several phases share; keep to them, so the phases that follow yours (named in the plan's last section) build on your interface without reading your insides. Say in your report what that interface is.

## Read first

- `docs/plan/stage-5-plan.md`: its opening sections (how every phase is worked, where the rules live, the files several phases touch, the names and layouts fixed now) and your phase
- `docs/plan/stage-5-design.md`: what the stage builds, its threat model if it has one, and the choices made for the Owner
- `docs/engineering/stage-5-ground.md`: where things are today, with line numbers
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
- This brief's file is on `main`, not on your base branch: take it from `origin/main` (`git checkout origin/main -- docs/process/briefs/147-stage-5-the-rules-for-loops.md`) and write your Approach and Report in it.
- No two files in one folder may differ only by case: Windows keeps one of them.
- A test that needs more than a minute on a slow Windows disk does not belong in the everyday suite: prove the rule at a small size.
- What cost a wave on 24 November: run `python -m ruff check joybot-engine` with the repository's settings before you report; a test that writes a text file whose bytes matter writes it with `newline="\n"`; a test that must own a process starts it with `getattr(sys, "_base_executable", None) or sys.executable` (on Windows the environment's Python is a launcher); merge `origin/main` before you report.
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases at the same time. The plan's rule for shared files holds: append your own step to the store's `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase, the design's threat model and its choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different thread follows where the plan says so.

## Skills to load

- `tdd`
- `superpowers:verification-before-completion` before you report
- `agent-skills:security-and-hardening`

## Done when

- The phase's "Check", its test part, each refusing line a test that fails when the rule is removed; show the last lines.
- The whole add-on suite compared with your base branch's in the same place: nothing fails that passes there.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's phase 6 as written: owner `loops.py` (and `budget.py` for the fourth kind), its files, its check. Where it is silent or I depart:

1. **Which job a run belongs to (measured by reading).** The engine binds the run's identity in a context variable, `cron/execution_identity.py` (`current_cron_execution()`, published to plugins as `ctx.current_cron_execution()`); it follows the run onto its tool threads (`agent/tool_executor.py` copies the context) and reads `None` in a delegated child. `loops.py` reads it: job id and execution id. A run is a Loop's run when that is set, or when the engine's own unwatched contexts (`tools.approval._unattended_contexts`, the name the guard already leans on) say "cron" without it (a child of a run): that one is a run of an unknown job, counted by its own conversation under the default Budget. A Task or any other unwatched work is not a Loop's run, so a Mission's workers get no Loop Budget. A test with the real engine fails when either name disappears.
2. **The Budget per run is counted per execution, not per conversation:** the engine can change a run's conversation id when it compresses, so `loops.py` keeps which conversations each execution used (migration `loops`) and adds their spend; a run on the plan counts $0.05 per run, unpriced calls as for a Mission. Reached once: one For your info note, every later call refused.
3. **`guard.py` gets my block in three places, not one line:** the entry in `RULES`; one line in the refusal branch, so a call refused in a run nobody watches (send, spend, delete, install) becomes a For your info note (`loops.note_refused`); and one line in `on_api_request` (the `post_api_request` hook it already has: a new hook would break the existing tests that pin nine), so a quiet Loop's run leaves its "is ready" note when a model call asks for no tool (the real-app proof needs one). Same file, each under a phase 6 comment.
4. **The card for an Agent's `cronjob_manage`:** create and update are judged by the allow-list (refused if any other field, or a `deliver` not `local`), else a card naming every field; resume, remove and run ask; list, pause and cancel pass; any other action is refused. Where nobody can answer, `loops.py` refuses in its own words. The kind is `loop`; `actions.KINDS` and the plugin's labels are phase 3's and 12's files, so the card renders through the general layout until a label is added (named under "Not done").
5. **The door** `dashboard/loops_api.py` takes only the allow-list (plus Joyfillia's row: Agent, Budget per run, quiet or a Session), sets `deliver` to `local` itself, and calls the engine's own route functions (`hermes_cli/web_routers/cron.py` and `web_server_cron.py`) through one small adapter, so tests hand it a fake engine. Handing a run's result into a Session is not built here (named under "Not done").

## Report

- **Built:** `loops.py` owns a Loop's rules: the job allow-list (`job_problem`; what cannot be read is refused), an Agent's `cronjob_manage` on a card naming every field (refused unwatched, in its own words), a Budget per run counted over all of a run's conversations (`budget.loop_reached`, kind `loop`, $0.50 default, plan run $0.05), and For your info notes: refused unwatched, Budget reached, quiet "is ready". Doors in `dashboard/loops_api.py` go through the engine's own cron route functions.
- **Commands run** (merged base head `682dcb2645`, then `origin/main` `a9934a7e2f`):
  - `pytest test_loops.py test_loop_budget.py test_loops_api.py test_budget.py test_mission_budget.py` → `213 passed in 9.20s`; my three files after the last fix → `145 passed in 6.73s`
  - Each rule removed in turn makes its tests fail: no `loops.check` in `RULES` 31 failed; no refusal note 2; allow-list off 43; run Budget off 6; door skips `job_problem` 15; no card 6; delivery elsewhere allowed 8; `_unattended_contexts` gone 1; door's owner check lax 1.
  - Whole add-on suite, my branch: `21 failed, 6109 passed, 120 skipped in 729.72s`. Base branch, same place: `14 failed, 5749 passed, 114 skipped`. The 7 extra are in `test_history_copies.py` and `test_team_api.py`, git merge tests that flip on Linux: run alone, base fails 8 and then 10 of them, and my branch fails 10, a different set. No failure is in a file I touched.
  - `ruff check joybot-engine` → `All checks passed!`; the engine check `git diff --stat v0.23.1 -- agent … "*.py"` prints nothing.
- **Files changed:** `loops.py`, `budget.py`, `guard.py` (phase 6 block: `RULES` entry, refusal-note line, one line in `on_api_request`), `store.py` (migration `loops`, after main's), `dashboard/loops_api.py`, `dashboard/plugin_api.py` (one line), `tests/test_loops.py`, `test_loop_budget.py`, `test_loops_api.py`, `VERSION` 90.
- **Branch and commit:** `room/147-stage-5-the-rules-for-loops-jeae`; code `4f305ef1eb`, `e0828cbf99`, `4e5c450a6b`, `fe94dded73`; merges `c9a31f1a5f`, `16d87e7535`.
- **Not done:** the real-app proof (no app here). No Windows-only test was needed (the below-Medium test runs everywhere by stubbing the level). There is no `loop` label in `actions.KINDS` or `approvals.ts`, which are phase 3's and 12's files: the card reads "cronjob_manage to a Loop: …" with its headline as the first body line, and the plugin tags it "Connected app". Nothing hands a run's result into a Session yet: the row keeps `result=session` and its Session, and such a Loop leaves no note.
- **Surprising:** the engine publishes the run's identity to plugins (`cron/execution_identity.py`), so no measuring trick was needed. It renames a run's conversation when it compresses, so a Budget counted per conversation would reset mid-run. Adding a `post_llm_call` hook broke three existing tests that pin nine hooks, so the note rides on `post_api_request`.
- **Next change:** easier. The interface for the phases that follow: `loops.current_run(session_id)` says whether a call is in a Loop's run (phases 8 and 16 refuse with it), `loops.note_refused(books, agent, what)`, `loops.job_problem`/`JOB_FIELDS`, `loops.Loops(store)` (`keep`, `get`, `all`, `forget`, `check_row`), `budget.DEFAULT_LOOP`/`loop_reached`. Doors: `GET`/`POST /loops`, `PUT`/`DELETE /loops/{agent}/{job_id}`, `POST …/pause|resume|run`. Each Loop comes back as the engine's shown fields plus `agent`, `loop` (or null) and `holds_more`. Debt, owner the orchestrator (guard seam), revisit at phase 16: a plugin action (`plugin_door.USE_TOOL`) returns before `RULES`, so a Loop's Budget is not checked on that call (the daily Budgets are). Also an Agent sending `paused`, `repeat` or `pinned` is refused by the strict allow-list.
- **Send back 1 (review 154):**
  - The card shows the whole Loop or is refused (`CARD_TOO_LONG` sends the Agent to a shorter prompt or the Loops screen), via one new helper `outside.fits_on_card`, which publish now uses too. Measured: the desktop card shows the whole text, scrolling (`approval.tsx:358`); the cut is Joyfillia's own `CARD_BODY_MAX`, 600.
  - Unseen characters: `plugin_door.shows_as_is` reads its one list (`_UNSEEN` and `_UNSEEN_CODES`). Every field is checked, and only the prompt may hold new lines, its later lines set in on the card.
  - A child counts as its parent's run: the engine hides the run from children, but its context variable `_CURRENT` is copied to them. That is a private read, guarded by a real-engine test. Not proved on a real child run.
  - A plugin's action passes the Loop check after the daily Budgets and before `judge`; its unwatched refusal is noted.
  - `current_run` is `unread` (fails closed) only when both engine reads raise. Then an ordinary Session's conversation is held to $0.50, in a Loop's words; a card raised in a real run is still refused by the engine's own cron gate.
  - Refused notes: 3 per run, then one note with the count when the run answers. `repeat` gets a one-time-schedule sentence.
  - Each rule removed fails its tests. My three test files with the Budget tests: 266 passed. Wider set: 1000 passed. ruff clean; engine check empty. VERSION 97.

## Verification

Verified by the orchestrator on 24 November 2026, joined with two others in `jf-verify` (the eleventh wave of the day). Run there on Windows: typecheck exit 0; lint 0 errors; our screens' tests 1,970 passed; the whole add-on suite 7,472 passed and 2 failed, both the seam test of brief 168 meeting system calls built beside it (`actions.py`'s command words; five in `history.py`): named in the test's list with their counts and written as debt in known issues; the file run again, 64 passed and 5 skipped; platform tests 42 in 26 as `main`. Diff read: the engine untouched, no package changed, no test deleted or skipped but by platform or behind `JOYFILLIA_SLOW_TESTS`, no key. On `main` as `e8c9138f7a5`, add-on 113. Not run: the 17 slow tests (the computer was not quiet); the real app.
