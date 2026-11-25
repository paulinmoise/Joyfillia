# 185: Loops on screen (stage 5, phase 12b)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 2. A screen on doors that exist; the drawing JF-21 is approved and locked
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), medium effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 12. The Inbox and Loops on screen, part 12b (Loops)** of `docs/plan/stage-5-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-5-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). Phase 6 (the rules for Loops, brief 147: `loops.py` and its doors) is on `main` since 24 November; 12a (the Inbox, brief 080) is on `main` and shows how a stage 5 screen is built in the plugin: match it. The drawing is `design/screens/` JF-21, approved and locked: build what it shows, word for word; where the drawing is silent or the doors cannot give what it shows, stop and say so in your Report, do not invent a control or a sentence (rule 1). A press that changes a Loop goes through the add-on's doors only; the screen holds no rule of its own (a Budget per run, quiet or a Session, "Apps work on a key only" are `loops.py`'s answers, shown). Tests first, in the plugin's own test style; every state the drawing shows has a test (no Loops yet, a Loop paused, a run that failed, a run over its Budget, the door refusing). What only the real app can show (the week's layout at the window's smallest width, a real Loop's run appearing) goes in a list for the orchestrator.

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

- The joybot vitest project passes with your new tests; typecheck exit 0; lint 0 errors; no engine-app file outside the plugin changes.
- A list in the Report: each part of JF-21 and the file and test that hold it; each sentence on screen and where the drawing has it.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's phase as written; departures and silences only:

- **Two shared lines outside 12b's list.** `i18n/index.ts` registers `loops.ts` (as 12a did for `inbox.ts`). The bar's title "Loops · Work that repeats" is drawn in the bar, which is `shell/Bar.tsx`; 12b's list omits it. Not touched: without it `/loops` shows the bar of a conversation. Needs the orchestrator's yes (three lines, one `case`).
- **What the doors cannot give, so not built** (rule 1): `loops_api.py` returns each job's last run (`last_run_at`, `last_status`) and next run (`next_run_at`), no list of runs. The week shows those two runs per Loop; the drawing's repeated "planned" cards and "quiet · nothing new" need a door that lists a job's runs and planned times. No door says a run hit its Budget (that is a For your info note), and none says an Agent uses an app; a Loop cannot choose the plan either, since `loops.py` refuses `provider`: it thinks the way its Agent does. So "Apps work on a key only" has no door to come from.
- **Where the drawing is silent and something must be on screen**: the "⋯" menu, the dialog's words beyond its four row names, and the state of a failed run. Kept to the fewest words, each listed in the Report.

## Report

**Status: built; send-back 1 done but for one wiring line that waits on a yes (below).** Commits: approach `7ef9e85220`, screen `817c9cf42b`, report `cdad2adf0e`; send-back 1: doors `7826dcb8b1`, screen `8e20c61377`. `origin/main` merged; `VERSION` 123.

**The doors (read only).** `GET /loops` now also answers `schedule_words`, `budget_per_run` (the row's Budget, else `budget.DEFAULT_LOOP`), `uses_apps` (named on any app in `apps.py`; unreadable counts as yes) and a top-level `default_budget_per_run`. New `GET /loops/runs?day=…×8` (eight rising zoned times, each day 22–26 h, else 422, nothing read): per Loop `days` (≤3 cards a day, `loops.MOST_PER_DAY`), `more` (the rest, counted), `cut`. Past runs: the engine's own record (`cron.executions.list_executions`, in the Agent's profile via the engine's `_owner_home_scope`, ≤2500 rows) with `loops.py`'s per-run notes joined by run id ("budget" → over its Budget, "nothing-new"). Planned: from the job's `next_run_at`, each step by the engine's `cron.jobs.compute_next_run`, ≤2016 steps (a 5-minute Loop for 7 days); past the cap `cut` is true and the screen shows what was worked out, with "N more". Same router check as its neighbours (below Medium → 403, tested), every Agent's jobs as `/loops` already shows; no value from a run is taken. Rules in `loops.py`: `schedule_words`, `past_state`, `week_bounds`, `planned_runs`, `week_cards`, `Loops.run_notes`, `after_answer`, `uses_apps`. The sentence lives in `loops.py`: the add-on has no words file, each module keeps its sentences beside its rule.

**"Quiet · nothing new" is wired (the orchestrator's yes), commit `5b6b4d1d76`.** `guard.after_loop_answer` on `post_llm_call` does only this: outside a Loop's run it returns before opening anything (tested: no folder, no store, no note); in one it calls `loops.after_answer`, which, when the engine's `is_autonomous_silence_response` calls the answer silent, writes one `INSERT OR IGNORE` on its own `sqlite3` connection with `timeout=NOTE_WAIT_S` (2 s, one statement, so 2 s in all; not the store's writer, not brief 183's helper); a busy, missing or unmade store is given up quietly; any failure is noted with `_note`, never raised. **Changed with the orchestrator's yes, in `test_guard.py`:** `HOOK_NAMES` gains `post_llm_call`, which changes `test_the_add_on_registers_its_ten_hooks` (renamed from `…nine_hooks`), `test_registering_twice_does_not_make_a_hook_run_twice` and `test_the_add_on_registers_the_hooks_when_hermes_loads_it`. Each of 8 new rules taken out once turned a test red (3 tests tightened until they did).

**"Apps work on a key only": left out.** `loops.py` allows only `JOB_FIELDS` (name, prompt, schedule, schedule_display, timezone, model, reasoning_effort, catch_up, grace_minutes, deliver local) and refuses `provider`, so a Loop cannot choose the plan; it thinks as its Agent does (`/plans`). For the Owner: the sentence has no place until a Loop may choose. `uses_apps` is answered, unused on screen.

**The screen.** Cards: planned, next, done, failed, stopped, "quiet · nothing new", "over its Budget"; "<Loop> · N more" under a crowded day. Rows: plain sentence and the door's Budget; `DEFAULT_BUDGET` is gone, New Loop starts at the door's default (empty until known). Bar: "Loops · Work that repeats" (`shell/Bar.tsx`, `Bar.loops.test.tsx`). `IconLoop` moved to `ui/components/icons.tsx`. The "⋯" menu and the When help line are off; `loopsApi.run`/`remove` stay unused.

**Words on screen not on JF-21:** failed, stopped, over its Budget, "<Loop> · N more", No Loops yet., Reading the Loops…, the two "engine is not answering" lines, That didn't work. Try again., What should be done each time, Agent, Making…, The week before / The week after (button labels), "30 November – 6 December" (a week across two months).

**Tests first:** page 6, dialog 2, bar 1, client and the add-on's 88 new tests seen red, then green. Each new rule taken out once (11 mutations: budget first, nothing new, stopped, 3-a-day cap, step cap, day length, apps fail-closed, weekday words, month refused, paused not planned, door's Budget): each turned a test red, restored.

**Review 189, send-back (commit `2bd6ae25e0`, after merge `e6941bb78f`, `VERSION` 127: one above the 126 named).** 1. Each worded form is proved in `test_loop_week.py` against the engine's own `compute_next_run` fires over the spring and the autumn clock-change weeks (Europe/Paris), not against a string; 118 cron forms and 9 intervals tried. **Departure:** `*/N` is now never worded, not "when N divides 60 and ≤30": the proof shows the engine's fires for every `*/N` (even `*/5`) leave an uneven gap at a clock change (a 65-minute gap in autumn), so the sentence would be wrong that week. Proved and kept: daily, weekdays, named days at a time, one-time runs, intervals. Days of the month, hour steps, lists of hours: not worded. 2. `after_answer` returns in a delegated child (`is_delegated_child_process_context`; unknown counts as a child): the reviewer's case, with the real `enter_cron_execution` and `delegated_child_context`, is a test. 3. `cut` (a record not read, the 2016 planned steps, or the 2500 past runs reached) shows one line under the week: "Not every run of this week could be shown." (a sentence not on JF-21). 4. One clock: the cards' (this computer's). A time of day is said on the schedule's own zone (the engine's: the job's, else the profile's), and that zone is named ("…, Asia/Tokyo time") unless it matches this computer's clock on every day of the next year; a one-time run is said on this computer's clock; if the zone cannot be read, the schedule is not worded. 5. `MOST_RECORDS` pinned at 2500 with a test that reads past it. 6. Planned runs are kept in the door (`_PLANNED`), keyed by everything that sets them (schedule, zone, next run, state, the week's end), 600 s at most, 1000 weeks at most. Measured on the real engine, 200 five-minute Loops: 5.63 s CPU the first call, 0.45 s each call after (the page asks every 5 s while open: about 9% of a core; the list's count every 30 s). Each of 13 new rules taken out once turned a test red.

**Send-back 2 (the orchestrator's reversal of the `*/N` departure).** Worded again: "Every N minutes" for `*/N * * * *` with N in 1, 2, 3, 4, 5, 6, 10, 12, 15, 20, 30, and "Every N hours" for `0 */N * * *` with N in 1, 2, 3, 4, 6, 8, 12 (the same proof holds); any other step, a step with a day, an hour or a day of the week beside it, and days of the month stay unworded. Proof (`test_loop_week.py`): each form against the engine's own fires over an ordinary week (23 Nov 2026) and both clock-change weeks, the changed night left out by name (`CLOCK_CHANGE_NIGHTS`, 00:00–06:00 Paris on 29 Mar and 25 Oct 2026, commented); taking that constant out turns 61 tests red, and each of the 7 new rules taken out once turned a test red. The week's cards still come from the engine's times. I changed my own proof test of send-back 1 (`test_every_cron_form_worded_…`: steps go to the night-aware check) and took `*/15` out of my "cannot" list; no test from `main` changed.
**The gap, for known issues:** in the hour the clocks go back (25 Oct 2026 in Paris, local 02:00–03:00 run once), the engine runs every `*/N` minute step once only, leaving one gap of 60+N minutes (65 for `*/5`).
An hour step is an hour short or long across either change night (`0 */3` in spring: 00:00 then 03:00 local, 2 hours apart).

**Checks (24 Nov 2026, after send-back 2):** add-on `test_loop_week test_loop_week_api test_loops test_loops_api test_loop_budget test_guard`: `762 passed` (after review 189 the wider set gave `1047 passed, 6 skipped`). Joybot vitest `Test Files 177 passed (177)`, `Tests 2126 passed (2126)`. Typecheck exit 0 (`NODE_OPTIONS=--max-old-space-size=5120`). Lint `0 errors` (421 warnings, none mine; +2 came with `main`). `ruff check joybot-engine` "All checks passed!". Engine diff: nothing; no app file outside the plugin. Hook on for every commit.

**Not done (orchestrator, real app):** a five-minute Loop on the week (planned, then done), paused, gone on, removed; the smallest window width; the picture beside JF-21.

**Interface.** `loops/client.ts`: `Loop` (+ `scheduleWords`, `budgetPerRun`, `usesApps`), `Card`/`CardState`, `LoopWeek`, `Week`, `weekKey`, `weekDays`, `useLoops`, `useWeek(start)`, `useLoopsToday`, `loopsApi.week`. Two questions: today's problem solved; next change easier: the screen holds no rule, and a new run state is one word in `past_state` and one in `t.loops.run`.

## Verification

25 November 2026, orchestrator, in `jf-verify` on `verify/wave-16` with 193: full check, add-on 8,971 passed, 0 failed, after two fixes of mine named in the merge (the hook count nine to ten in a fourth test; `vault.py`'s two direct system checks moved onto the seam). The diff read: engine untouched, no package, no deleted test, no key. Merged as `88f5dc9edbd`, VERSION 129. The Loops page is not yet seen beside JF-21 on the real app: real-app round 5.
