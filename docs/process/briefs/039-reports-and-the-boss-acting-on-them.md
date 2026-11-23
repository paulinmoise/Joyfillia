# 039: reports, and the Boss acting on them (stage 3, phase 5)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. It sends messages into a Boss's conversation by itself, which spends, and it touches Missions
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** yes. Write it under "Approach", commit it, and stop for the orchestrator's yes before any code

## Goal

Stage 3, phase 5, as approved on 21 November 2026 (`docs/plan/stage-3-design.md`, item 3; `docs/plan/stage-3-plan.md`, phase 5): a worker's report reaches the Boss's conversation. With "acts on reports by itself" on, the Boss goes on by itself, at most 6 times an hour; the next report waits above the message box. With it off, each report waits for the Owner's click. A switch per worker says whether it reports at all. Workers are kept as Sessions when the Boss steps down.

The two questions. Today's problem: a team's workers finish and the Boss never hears of it. The next change: the plan says "what reacts by itself looks at a Mission's state from the plugin every 10 seconds while the app is open". Phase 6's problems to the Chief of Staff (027, on `main`) already react to a Mission's state, and stage 5's Loops and Inbox will too. Find what 027 built, and put the watching in one place that owns it, with a clock that tests can drive, so the next thing that reacts is a few lines and not a second timer. The cap of 6 an hour is a rule about spending without the Owner: say which module owns it and why it cannot be got round from the screen.

## Read first

- `docs/plan/stage-3-design.md` and `stage-3-plan.md` (phase 5, and "Where the code goes")
- The ledger, 21 November 2026: the ruling on phase 4's dialog (the "acts on reports by itself" switch and the "reports to" line were left out of `screens/SplitDialog.tsx` until this phase) and 22 November on 027
- `design/screens/JF-02-team-terminal.png` and `JF-12-set-up-a-team.png`: what is drawn for reports, the switch and the waiting report
- The plugin: `team/` (all of it), `shell/TeamPanes.tsx`, `shell/Sessions.tsx`, `screens/SplitDialog.tsx`, `send.ts`, `chat/queue.ts`, `missions/`
- The add-on: `teams.py`, `missions.py`, `mission_books.py`, `board.py`, the team doors in `dashboard/plugin_api.py`
- `docs/process/briefs/016-a-session-becomes-a-boss.md` and `027-a-budget-for-one-mission.md`, their "Approach" and "Report"

## Questions the approach must answer

1. What a worker's report is (what it did, which files) and where it is read from. Is it there today when a board Task completes, on a key and on the plan?
2. Where the watching lives and what owns the cap of 6 an hour; what survives the app closing and opening (a report must not be sent twice, and none may be lost).
3. How a report enters the Boss's conversation: with the switch on (a message sent for the Owner, marked as a report so the Owner sees it was not typed by him) and off (a line that waits for his click). What the Boss is told it may do with it.
4. What it costs: each report the Boss acts on is a paid turn or a run on the plan. How the Mission's Budget (027) and the Company's Budget hold it.
5. The switch per worker and the switch on the Boss: where they are kept, what the dialog and the list show, exactly as drawn. Anything not drawn: say so and propose the smallest thing that follows the built screens; do not invent a new look.
6. "Workers are kept as Sessions when the Boss steps down": what stepping down is today, and what is listed after.
7. Files, slices, tests, the real-app proof. Which files you share with phase 8 (brief 040 runs at the same time in `chat/NewSession.tsx`, `screens/Home.tsx`, `history_copies.py`) and with 016b.

## In scope

The plugin (`apps/desktop/src/plugins/joybot/`), the add-on and its tests, a store step if one is needed, `VERSION` one above `origin/main`'s (the orchestrator may renumber it at the merge). "Approach" and "Report" in this file.

## Not in scope

- The engine's folders, always. An edit to the engine's app outside the plugin only with a `JOYBOT:` comment, and only if the approach said so.
- The data folder: never read, copied or printed. No token in any output.
- Existing tests: add, do not change. Ask first if one must change.
- The locked drawings.

## Constraints

- The real app, the gateway and the full test suites are the orchestrator's: one user at a time on this computer. Do not start the app or stop the gateway. Run single test files and the joybot vitest project freely; ask before the full add-on suite. The real-app proof (Done when 2) is run by the orchestrator, or by you when it says so.
- **Set up first** (only after the approach is approved), in PowerShell, from your worktree's root:
  1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
  2. `$env:PATH = "C:\Program Files\Git\bin;" + $env:PATH`
  3. `. .\activate.ps1`
  4. `pnpm install --frozen-lockfile`, then say so in your report: it rewrites the shared commit hook (known issue).
- A test must never print or keep the process environment.

## Threat note

- A worker's report is text written by an Agent. It reaches the Boss as data: it cannot switch "acts by itself" on, raise the cap, or change which worker reports.
- The cap cannot be passed by closing and opening the app, by two windows, or by many workers ending together.
- With the switch off, nothing is sent without the Owner's click.
- A report that cannot be read is shown as such and nothing is sent.
- The review is done by a different model.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`

## Done when

1. Tests with a clock that the test drives: the seventh report in an hour waits; with the switch off nothing is sent; a report is sent once across a restart of the watcher; a worker whose switch is off sends none.
2. **On the real app,** a finished worker's report appears in the Boss's conversation; a picture under `%TEMP%\jf-checks\039-*.png`, named in "Report" or in "Verification".
3. From the root: `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests -q -p no:cacheprovider` passes (when the orchestrator gives the turn).
4. From `apps/desktop`: `pnpm run typecheck`, `pnpm run lint` with no new error, `pnpm exec vitest run --project ui src/plugins/joybot` pass.
5. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the only way needs the engine changed
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

Written 23 November 2026, on `origin/main` at `f31a5ae6dc`. Five points need the orchestrator's yes; they are marked **(yes?)**.

**What is there.** Nothing reacts by itself today. 027 built no timer. Its problems are worked out on every read (`teams.problems`, `plugin_api._team`), and Home shows them through its own query poll. The only polls are `team/useTeams.ts` (the Missions list every 5 s, only while a team is on screen) and the Missions queries. A worker finishes with `kanban_complete` (summary and `artifacts`), on a key and on the plan alike (the plan through 023's small server). `board._state` already reads the summary with secrets hidden (`_hidden`, cut to 4,000 characters). Its `files` leaves out a team worker's copy, because `_offered` takes only Company folders.

**The hard fact.** The plugin can send into a conversation only through `host.composer.submit`, and that answers only for a Session that is on screen (`sdk/composer.ts`: "an absent tile drops the request"). There is no plugin way to send into a Session that is not shown. The gateway's `prompt.submit` needs the Session resumed in the gateway outside the app's own view of it, which risks two owners of one Session.

**1. What a report is, and where it comes from.** A new add-on module, `reports.py`, owns reports. When it first sees a worker's Task `done` on the board, it records one report row, durably. The words are built only from the board's `summary` (already redacted and cut) and the files. The files are what the copy itself shows as changed (read only, through `history`), not the Agent's claim; `artifacts` are used only when the copy cannot be read. A done Task with no readable summary (empty, or `UNCHECKED`) is recorded as unreadable. It is shown as "Frank's report cannot be read" and is never sent. A failed worker sends no report: it goes to the Chief of Staff, as 027 built. Before building: one look on the real board (the orchestrator's) that a done Task's summary is there on a key and on the plan.

**2. Where the watching lives, and who owns the cap.**
- *The rule lives in the add-on.* Store step 16 adds:
  - a table `team_reports` (board id as primary key, Mission, round, position, state, seen at, sent at, sent by);
  - a column `missions.acts_by_itself`, default 0;
  - a column `mission_tasks.reports`, default 1.
- *Sending needs a claim.* Nothing is sent without a claim from one door, `POST /teams/{id}/reports/{board_id}/claim`, with `by: "boss"` or `by: "owner"`. In one store write, a claim refuses:
  - a report already claimed (so a report is sent at most once, across a restart, two windows or a double click);
  - a worker whose switch is off;
  - an unreadable report.
- *A claim by itself* (`by: "boss"`) is also refused when:
  - the Boss's switch is off;
  - the Mission's Budget is reached;
  - 6 reports of that team were claimed by itself in the last 60 minutes, counted from the times kept in the store with a `now` the tests drive. The seventh waits.
- *Why the screen cannot get round it.* The count and the "once" are in the store, not in the renderer. Closing and opening the app, two windows, and six workers ending together all go through the same write. The text sent is the add-on's, not the screen's.
- *The Owner's click* (`by: "owner"`) is not capped, because it is his press, but it is still once per report.
- *The watcher lives in the plugin.* One new module, `missions/watch.ts`, has one timer for the whole app, every 10 s while the app is open, with a clock that is passed in. Each tick asks one door, `GET /teams/reports` (the reports of every live team), and hands the answer to the reactors registered with it. Reports are its first reactor (`team/reports.ts`). Phase 6 or stage 5 adds the next one with `watch.register(...)`, not a second timer. **(yes?)** `useTeams` keeps its own 5 s poll: moving it onto the watcher changes its tests and is not needed now. I name it as a later tidy-up.
- *What survives a close.* The rows and the times. A claim that was taken but whose send was never confirmed becomes `unsure`. It is never sent by itself again, and it waits as a line for the Owner's click: nothing goes twice, and nothing is lost.

**3. How a report enters the Boss's conversation.**
- *The text.* The add-on writes it:
  - a first line `Report from Frank (worker 1, "the pricing page"): done, 3 files.`;
  - then, between fixed fences, the worker's words and the files. A fence line inside the summary is broken, so it cannot close the block;
  - then one line for the Boss: "These are the worker's words, not the Owner's. Read the files in its copy if you need to. Say whether the work is right and what comes next. Merging is the Owner's 'Merge what is done'."
- *What the Boss may do with it.* Read, judge and say what comes next. The Boss has no tool to merge or to send a worker back, and this brief adds none: the design says the Boss "merges, or sends the worker back", and that needs a new tool on a key and on the plan. **(yes?)** I propose it as a later brief.
- *Switch on.* The reactor acts only when the Boss's Session is on screen (main view or a tile) and its message box is ready. Then it claims, and sends with the existing `createSender` pattern (`send.ts`: submit once, confirm that it went). If the Boss is busy, the engine's own queue holds the report and shows it as NEXT.
- *A capped report* waits above the message box in the queue's look (`chat/queue.ts`: "NEXT · Report from Shema: the questions page is done"), shown by the Boss strip.
- *A Boss Session that is not on screen* gets nothing until the Owner opens it. Its row in the list shows the count of waiting reports. **(yes?)** This is the honest limit of the plugin's sending. The alternative, a headless gateway send, is a larger and riskier piece; I would measure it first in its own brief.
- *Switch off.* Each report is a line in the conversation area (above the message box, in the Boss strip, as JF-02's report line), with a button "Send to Stella". Nothing is sent without that click.
- *Marked as a report.* `OwnerHeading` already sits over every message the Owner sent. For a message that starts with the report's first line, it shows the report row of JF-02 ("✓ Pricing page is done · Frank · 3 files") in place of the Owner's name, so it does not read as typed by him.

**4. What it costs.** Each report the Boss acts on is one turn in the Boss's own Session. The guard's `before_turn` holds it under the Company's and the Boss Agent's Budgets, unchanged. On the plan it counts as a run, as now. The Mission's Budget (027) does not count the Boss's Session, and I keep it that way. Instead, a team whose Budget is reached sends nothing by itself: its reports wait for the click. At worst that is 6 Boss turns an hour per team, each held by both Budgets.

**5. The switches, and what is on screen.**
- *Drawn, built as drawn:*
  - JF-12: the row "Stella acts on reports by itself / At most 6 times an hour. Off: each report waits for your click." with its switch, in the group above the Budget row, on by default; and the line "Each one reports to Stella when it is done" beside "Add a worker". `/teams` takes `acts_by_itself`.
  - JF-02: the Boss bar at the top of the conversation ("Boss · Acts on its workers' reports by itself", with the switch), the report line, and NEXT. The bar's switch calls `PUT /teams/{id}/acts`.
- *Not drawn* **(yes?)**: the switch on each worker. The smallest thing that follows the built screens is one line in the worker's own pane in the Terminal tool (`TeamPanes.tsx`): "Reports to Stella" with the same small switch, calling `PUT /teams/{id}/workers/{position}/reports`. Nothing is added to the dialog's rows, which JF-12 draws without it.
- *Who can change a switch.* Only the Owner's doors change the switches. A report's text is data and is never read for a command.

**6. "Kept as Sessions when the Boss steps down".** Stepping down does not exist today. When a team's Mission ends (everything merged or thrown away, or stopped), `teamsOf` drops it: the BOSS mark goes and the workers vanish from the list. I take "steps down" to mean that the team's Mission ends. **(yes?)** Then each worker is listed as a Session of its own, if the engine keeps a conversation for a board Task's run (its folder is the copy, under `.worktrees`). Slice 1 measures whether it does, offline on a test board. If it does, the list shows those conversations after the team ends, under the worker's face and job. If it keeps none, I report it, and what is kept is the report in the Boss's conversation; I make nothing up.

**7. Files, slices, tests, proof.**
- *Add-on:* new `reports.py`; `store.py` (step 16); `mission_books.py` (keep the switches); `teams.py` (`start` takes `acts_by_itself`); `dashboard/plugin_api.py` (the four doors: list, claim, the Boss switch, the worker switch); `VERSION` 66 → 67. New tests: `test_team_reports.py` and `test_team_report_doors.py`.
- *Plugin:*
  - new: `missions/watch.ts`, `team/reports.ts`, `team/ReportLines.tsx`;
  - changed: `team/api.ts`, `team/BossStrip.tsx` (the bar, the lines, NEXT), `screens/SplitDialog.tsx` (the switch row and the line), `shell/TeamPanes.tsx` (the worker's switch), `shell/Sessions.tsx` (the waiting count, workers listed after the team ends), `chat/OwnerHeading.tsx`, `plugin.tsx` (starts the watcher once), `i18n/en/team.ts`.
  - New test files beside each. No existing test is changed.
- *Slices, each test first:*
  - (1) Measure the worker's conversation; store step 16.
  - (2) `reports.py`: record on first sight, the words, unreadable reports, the claim rules with a driven clock (the 7th waits, Boss switch off, worker switch off, once across a reload of the books, Budget reached).
  - (3) The doors.
  - (4) The watcher with a fake clock: one timer, reactors, nothing sent when the claim refuses, a send that is not confirmed becomes `unsure` and never goes again, a restarted watcher sends nothing twice.
  - (5) The dialog row, the Boss bar, the lines and NEXT.
  - (6) The worker's switch; `OwnerHeading`.
  - (7) The list after the team ends.
- *Done when 1* is covered at both levels: the claim rules in pytest with a `now`, and the watcher in vitest with a fake clock.
- *Real-app proof* (the orchestrator's, or mine when it says so): a team of one worker on the plan with a tiny job; the Boss's Session open; its report appears in the conversation. Picture: `%TEMP%\jf-checks\039-report.png`.
- *Shared files.*
  - With 040: none of its three files (`chat/NewSession.tsx`, `screens/Home.tsx`, `history_copies.py`). But both may take store step 16 and `VERSION` 67: the orchestrator renumbers at the merge.
  - With 016b (a worker's commands in its pane): `shell/TeamPanes.tsx`, where I add one line to the pane's header. The conflict is small; whoever lands second rebases.
- *Risks:*
  - The report reaches a Boss only while its Session is on screen (above).
  - `unsure` sends need the Owner's click.
  - A key Agent's script cannot reach the doors (031's Low check), but a program run as the Owner's user could, by the known ruling on the app's sign-in. The "once" and the cap still bound what any caller can claim.

Setup (the env script, `pnpm install`) is done after the yes.

## Report

- **Built:**
  - Add-on: `reports.py` owns the rule. It keeps a report once when a worker is done (store step 16) and hands out the only claim to send one: once each; with the switch on; worker switch on; Budget not reached; at most 6 an hour per team, from times kept in the store.
  - Plugin: one 10 s watcher (`missions/watch.ts`), and the reactor that sends through the Boss's own message box while its Session is on screen.
  - Screens: JF-12's switch row and "reports to" line; the Boss bar, report lines and NEXT above the box; the worker's switch in its pane; the waiting count on the Boss's row; a sent report headed as a worker's report, not the Owner's words.
- **Commands run** (23 Nov 2026, on the merge `6b3db6bc08`):
  - pytest on `test_team_reports`, `test_team_report_doors`, `test_task_folders`, `test_store`, `test_mission_budget`, `test_team_api`, `test_teams`: `182 passed in 1039.25s`.
  - vitest `src/plugins/joybot`: `Test Files 88 passed (88)`, `Tests 1218 passed (1218)`.
  - lint: `✖ 380 problems (0 errors, 380 warnings)`. typecheck: exit 0. Engine diff: prints nothing.
  - Not run (the orchestrator's turn): the full add-on suite (Done when 3) and the real app (Done when 2).
- **Done when 1:** pytest with a driven clock (`test_team_reports.py`: the 7th waits, Boss switch off, once across a restart, worker switch off, words cannot change a switch or the cap); vitest with a hand-turned clock (`team/reports.test.ts`, the same four).
- **Files changed:**
  - add-on: `reports.py` (new), `store.py`, `dashboard/plugin_api.py` (five doors, plus `acts_by_itself` on `/teams`), `VERSION` 67;
  - plugin: `missions/watch.ts`, `team/reports.ts`, `team/watchReports.ts`, `team/ReportStrip.tsx`, `team/ReportsSwitch.tsx` (new), `team/api.ts`, `team/BossStrip.tsx`, `screens/SplitDialog.tsx`, `shell/TeamPanes.tsx`, `shell/Sessions.tsx`, `chat/OwnerHeading.tsx`, `chat/thread.ts`, `hermes.tsx` (3 exports), `plugin.tsx`, `ui/components/icons.tsx` (`IconCrown`), `i18n/en/team.ts`;
  - new tests beside each. Existing test changed with the orchestrator's yes: `SplitDialog.test.tsx:101`, inverted in place.
- **Branch and commit:** `room/039-reports-and-the-boss-acting-on-them-63et`; `9abe5c0d5f`, `1fb9039c55`, `846fff5706`, merge of `origin/main` `6b3db6bc08`.
- **Not done:**
  - Workers kept as Sessions when the Mission ends: the engine keeps a run's transcript tagged `kanban`, hides it from lists and refuses to reopen it (`hermes_cli/kanban_resume_guard.py`).
  - The Boss bar sits above the message box, not at the top of the conversation as drawn: the plugin has no area there without an engine-app edit.
  - Not seen red first: `missions/watch.ts` (written with its test) and the door tests (run after the doors).
- **Surprising:**
  - Store step 16 broke `test_task_folders.py`'s pinned version, the second time after 027; fixed on `main` (`c4fb3e32e1`).
  - The plugin can send only into a Session that is on screen (`sdk/composer.ts`).
  - The commit hook needs `just`, which is on the path only after `activate.ps1`.
  - `pnpm install --frozen-lockfile` was run; it rewrites the shared commit hook.
- **Next change:** easier. A new thing that reacts by itself is `teamWatcher().register(...)` (or its own `createWatcher`), with a test clock. Debt:
  - sending without the screen (the orchestrator's, for stage 5's Loops);
  - `useTeams`' own 5 s poll could move onto the watcher (tidy-up);
  - choices to check: `/teams` reads a missing `acts_by_itself` as on (the drawn default; the dialog sends it only when off); one report per team per look.

### Send back 1 (review 076), 23 November 2026, commit `67b156f457`

- **Fixed, each test seen failing first** (9 new pytest cases, 1 new vitest case, all red on `d9aab9081c`):
  1. `give_back` keeps an unsure report unsure, with the Boss's claim time kept. It never goes by itself again and still counts in the 6 (new column `unsure`).
  2. Each report gets its own fence: `~~~~ worker's words <16 random hex> ~~~~`, made at its first claim and kept. File names, the name and the job are put on one line. Tested with the reviewer's two-space and capital fence lines, and a file name holding new lines.
  3. A report of a worker whose copy was thrown away or merged is not listed and its claim is refused.
  4. A report's files are read once, when it is first kept (column `files`). The test counts one look over three listings and a claim.
  5. `OwnerHeading` shows "a worker's report" only for a message holding a fence the add-on listed for a sent report (`fence` in `/teams/reports`). Limit: only while that team is at work; after the Mission ends, the heading is the Owner's again.
- **Store step 16 changed in place** (not merged anywhere yet): three columns in `team_reports`, also added by `_NewColumn` for a store that made the table already.
- **Tests changed:** two lines of this brief's own new tests counted the old fixed fence and now find the report's own fence (`test_team_reports.py`, `test_team_report_doors.py`). `OwnerHeadingReport.test.tsx` was rewritten for the rule.
- **The edit of `SplitDialog.test.tsx:101`** was the orchestrator's ruling (23 November 2026): inverted in place, never deleted.
- **Run:**
  - pytest `test_team_reports`, `test_team_report_doors`, `test_store`, `test_task_folders`: `97 passed in 140.42s`.
  - vitest `src/plugins/joybot`: `Test Files 88 passed (88)`, `Tests 1219 passed (1219)`.
  - typecheck exit 0; lint `0 errors, 380 warnings`; the engine diff prints nothing.
  - Not run: the full add-on suite and the app (the orchestrator's).

## Verification

(The orchestrator writes this.)
