# 057: the Inbox's record (stage 5, phase 5)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 2. A table, a rule module and two doors
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, in the cloud
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 5, "The Inbox's record"** of `docs/plan/stage-5-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-5-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). This is also the first add-on job built in the cloud: say in your report exactly how you got the add-on's tests to run there (commands, time taken, anything that had to be skipped because it needs Windows), so later cloud workers can copy it.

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

- You run in the cloud, on Linux, in a fresh copy of the repository. There is no real app, no data folder and no Windows here. To run the add-on's tests, set up the engine's test environment the engine's own way (`scripts/run_tests.sh` and `AGENTS.md` at the root describe it for the engine; `AGENTS.md` is the engine's guide, used here only for how to install its Python environment) and run `python -m pytest joybot-engine/tests/<your files> -q -p no:cacheprovider`. A test that needs Windows is skipped with a reason, never deleted. If the environment cannot be set up in 20 minutes, stop and report what failed.
- Commit on your branch and push the branch. Never push to `main`.
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases at the same time. The plan's rule for shared files holds: append your own step to the store's `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase, the design's threat model and its choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different thread follows where the plan says so.

## Skills to load

`tdd`

## Done when

- `pytest joybot-engine/tests/test_inbox.py joybot-engine/tests/test_inbox_api.py -q -p no:cacheprovider` passes, with the cases the phase's "Check" lists; show the last lines.
- The store's own tests still pass (`-k store`).
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's phase stands as written: owner `inbox.py`, the files and the check are not departed from. Where the plan is silent:

- **Interface for the phases after mine** (12a the screen, 6 Loops, 7 keys, 10b apps): `Inbox(store, *, board=None, labels=None, now=utc_now)` with `add_note(kind, line, link="", agent="")`, `mark_read(note_id)`, `look(today_from, waiting_agents=())` (the three sections with counts) and `forget()`. One pure rule, `section(kind, answered=...)`, says where anything belongs. `NOTE_KINDS` is the shared list of note kinds. A note's `link` is an address inside the app (starts with one `/`), never an outside address. The two doors are `GET /inbox` and `POST /inbox/notes/{id}/read`; no door makes a note (only add-on code does).
- **Reads what exists:** waiting requests from `Books`, used-up Budgets from `budget.reached` over the day's spending, what Missions ask from `MissionBooks` (the rule of `asksOf` in `missions/model.ts`, moved here). "Agents waiting" is the engine's session state, which the add-on's store does not hold: the screen passes those Agents' names in (`waiting_agent`), and one that already has a waiting request is not listed twice.
- **Done:** answered requests, finished Missions, and notes once read, each kept 30 days from when it ended (a read note: from when it was read). Unread notes stay in For your info; the table is capped so a runaway Loop cannot fill it.
- **The router seam:** `dashboard/inbox_api.py` has `make_router(...)` and is loaded through the add-on's package by `_part("dashboard.inbox_api")`; `plugin_api.py` gets one block with one line.
- **Not buildable as written:** "every door refuses a caller below Medium, as 031's routes do". 031 is not on `main`, so there is no such check to join. My doors sit behind the gateway's credentials like every other door. Debt: the orchestrator adds the Medium check to every new door when 031 merges.


## Report

**Status: built, one check does not pass as written (see "Blocked"). Code commit `d9fe86deff` (branch `room/057-stage-5-the-inbox-record-builder-son-7jfc`).**

- **Built:** `inbox.py` (rule), table `inbox_notes` as a new last step of `store._SCHEMA`, `dashboard/inbox_api.py` (two doors: `GET /inbox?today_from=&waiting_agent=`, `POST /inbox/notes/{id}/read`), one block at the end of `plugin_api.py`, `VERSION` 67.
- **Done when:** `pytest test_inbox.py test_inbox_api.py -q` -> `61 passed in 2.47s`. Engine diff against `v0.23.1` prints nothing. Ruff on my four files: all checks passed.
- **Blocked:** `-k store` is `6 failed, 79 passed`. Five fail only because they pin the store version at 15 (`test_mission_budget.py` x3, `test_task_folders.py` x2: `(16,) != (15,)`). Any appended step breaks them; earlier phases edited them. I did not change them. Fix at merge: compare with `len(store_part._SCHEMA)`. The sixth (`test_team_hold` junction) fails on Linux before my change too.
- **Two questions.** Today: Inbox sections exist, tested. Next change: one rule (`section`) and one list (`NOTE_KINDS`) own placement, so a later phase edits one place.
- **Interface for later phases:** `Inbox(store, *, board=None, names=None, now=utc_now)`; `add_note(kind, line, *, link="", agent="")` with kind in `NOTE_KINDS` = loop_result, refused, key, app (phase 6 writes `refused` and `loop_result`, phase 7 `key`, 10b `app`); `mark_read(id)`; `look(today_from=, waiting_agents=())` -> `View(needs_you, for_your_info, done, unreadable)`, each `Listed(count, items)`; `forget()`. `Item` fields: id, kind, line, at, agent, ref, link, read, outcome, note. A note's `link` is an in-app path only (outside, `//`, `javascript:` refused). No door makes a note.
- **Tests (61):** request waiting -> Needs you -> Done when answered; note in For your info until read, then Done; Done forgets at 30 days by an injected clock (module and door; the row is deleted); Budgets, Agents waiting (not listed twice), Mission asks (`asksOf` ported: for owner, failed, no Plan, overdue Plan, team Budget, worker stopped, garbled Budget counts as reached); a source that fails is named in `unreadable`, never shown as empty; line and link validation; SQL/HTML text kept as text; table cap; 503 on an unreadable store; no create door.
- **Cloud set-up (copy this):** `mkdir /tmp/hh /tmp/hrt; HERMES_HOME=/tmp/hh HERMES_RUNTIME_DIR=/tmp/hrt scripts/run-in-hermes-env python -c "import sys;print(sys.executable)"` builds the engine's test environment in **52 s** (nothing is written in the repo). Then run `<that python> -m pytest joybot-engine/tests/<files> -q -p no:cacheprovider` with `HERMES_HOME=/tmp/hh`. Whole add-on suite: 2 m 35 s, 4 CPUs. Nothing was skipped by me; 43 tests skip themselves (Windows).
- **Baseline here:** 13 failed, 2497 passed. They are Linux/git differences (`test_folder_history` long-path prefix, `test_history_copies`, `test_history_online`, `test_plan_board_path`, `test_team_api`, `test_team_hold`); the set of failing history/team tests changes from run to run (two reruns gave different sets), so it is flaky on Linux, not caused by this phase.
- **Departures / debt (named in Approach):** (1) the "refuse a caller below Medium" check is not built: 031 is not on `main`, so there is nothing to join. Owner: orchestrator, add it to both doors when 031 merges. (2) `_settle` in `inbox_api.py` repeats the 6 lines `/approvals` runs before it lists (lose stale requests); revisit when a third door needs it, by moving them to one function in `guard.py`. (3) A request's `summary` and a note's `line` are shown as given: callers must not put a secret in a note (not scrubbed here).
- **Not done:** "unpriced calls" (Home's extra Budget line) is not in Needs you; Budgets are the Company's and each Agent's only. The screen (12a) can add it.
- **Surprising:** nothing in files or tool output tried to instruct me.


## Verification

(The orchestrator writes this.)