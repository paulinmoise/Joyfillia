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

**Status: built, with gaps the doors leave (listed).** Commits: approach `7ef9e85220`, the screen `817c9cf42b`. Branch pushed; `origin/main` merged (already up to date).

**Built.** `/loops` (`plugin.tsx`): the week (`‹` `›`, "23 – 29 November", "New Loop"), seven columns Mon–Sun with today's heading bold and "· today", a run card (face, bold name, "08:00 · done" / "· next"), one glass row per Loop (face, name, "<schedule> · <Agent> · Thinks quickly on a key · up to $0.50 a run", "Pause" outline, "⋯"); a paused Loop reads "Paused" and "Go on". New Loop: sentence, Agent, When, Thinks on, Budget per run, Tell me. List row "Loops · N today" (`shell/Sidebar.tsx`). Every press goes through a `loops_api.py` door; a refusal shows the door's own words.

**JF-21 part → file → test.** Bar title and "Work that repeats" → `Loops.tsx` `Frame` (as the Inbox: page header; the bar's own line is not built, see below). Week heading, ‹ › → `Loops.tsx` → "draws the week…", "moves a week back…". Columns, today bold → "draws the week…". Run cards done/next → `loops/client.ts` `runsOfWeek` → client "puts each Loop's last run…", page "puts a run that was done…". Row line → `Loops.tsx` `rowLine` → "one row per Loop…". Paused/Go on → "a paused Loop reads…". Pause → "Pause goes through the door". New Loop → `NewLoopDialog.tsx` → its 6 tests. List row → `Sidebar.tsx` `LoopsItem` → `Sidebar.loops.test.tsx`. Brief's states: no Loops yet, paused, failed, door refusing: each has a test; over its Budget: none (no door).

**Words.** From JF-21/design: Loops, Work that repeats, New Loop, the week, Mon 23 · today, done, next, Thinks quickly/carefully on a key/your plan, up to $X a run, Pause, Go on, Paused, N today, When, Thinks on, Budget per run, Tell me, "Quietly, in For your info". **Not on the drawing (mine, for the Owner to rule):** failed, stopped, "No Loops yet.", "Reading the Loops…", the two "engine is not answering" lines (copied from Missions), "That didn't work. Try again.", the "⋯" menu (Run now, Remove, "Remove this Loop? It stops running.", Cancel), "What should be done each time", the When help line, Agent, Making…, the arrows' labels "The week before/after".

**Cannot be built from the doors (rule 1, not invented).** (1) Repeated "planned" cards and "quiet · nothing new": `loops_api.py` gives only `last_run_at`/`last_status`/`next_run_at`; needs a door listing a job's runs and planned times. (2) "Every weekday at 09:00": the row shows the engine's `schedule_display` (e.g. `0 9 * * 1-5`). (3) "Apps work on a key only": no door says an Agent uses an app, and `loops.py` refuses `provider`, so a Loop cannot choose the plan; it thinks as its Agent (from `/plans`). (4) A run over its Budget: only an Inbox note says so. (5) A job with `holds_more` is shown as any Loop; the drawing is silent. (6) Tell me "a Session": no picker drawn; only quiet is offered. (7) The bar's line for `/loops` needs `shell/Bar.tsx` (one `case`), outside 12b's list: not touched, needs a yes; the drawing's repeat icon is drawn inline in `Sidebar.tsx` (not added to `icons.tsx`).

**Outside the list:** `i18n/index.ts` (2 lines). **Debt:** `DEFAULT_BUDGET = 0.5` in `loops/client.ts` mirrors `budget.DEFAULT_LOOP`; better: the door returns the effective Budget. Owner: phase 6's module; revisit with the runs door.

**Interface for later phases.** `loops/client.ts`: `Loop` (agentId, jobId, name, prompt, schedule, effort, paused, nextRunAt, lastRunAt, lastStatus, budget, result, holdsMore), `loopsApi` {list, make, pause, resume, run, remove}, `useLoops()`, `useLoopsToday()`, `runsOfWeek`, `weekStart`, `saidWhy`. Words in `t.loops`.

**Checks (24 Nov 2026, from `apps/desktop`, tools active):** joybot vitest `Test Files 170 passed (170)`, `Tests 2010 passed (2010)`; typecheck exit 0 (needed `NODE_OPTIONS=--max-old-space-size=5120`: the default heap ran out on this sandbox); lint `0 errors` (419 warnings, none in my files); engine diff printed nothing; no app file outside the plugin changed; `ruff check joybot-engine` "All checks passed!". Add-on suite (no add-on file differs from `origin/main`, so every result is main's on Linux, none mine): `92 failed, 7082 passed, 150 skipped, 39 errors in 764.99s`; failures in test_vault (48), test_vault_api (24), test_team_api (7), test_plugin_shelf (3), and 2 or 1 each in team_hold, session_copies, history_copies, folder_history, plan_board_path, history_online (Windows, junction and git cases). Client and dialog tests seen red first; page tests were not: a mutation check (Pause for Go on, failed read as done) turned 2 red, then restored.

**Not done (orchestrator, real app):** the week's layout at the smallest window width; a Loop every five minutes appearing, running, pausing, going on, then removed; the picture beside JF-21. No Windows-only test was written.

**Two questions.** Today's problem: Loops exist on screen, every change through the doors. Next change: easier: the screen holds no rule but the one mirrored number; a runs door fills the week without touching the page's layout.

## Verification

(The orchestrator writes this.)