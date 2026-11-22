# 027: a Budget for one Mission, and problems to the Chief of Staff (stage 3, phase 6)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. Budgets and the guard
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** yes. Write it under "Approach" and stop for the orchestrator's yes before any code

## Goal

Stage 3, phase 6, as approved on 21 November 2026 (`docs/plan/stage-3-design.md`, items 8 and 9; `docs/plan/stage-3-plan.md`, phase 6):

- **8. A Budget for one Mission.** Set in the dialog "Split this into workers", $2.00 unless changed, as drawn on `design/screens/JF-12-set-up-a-team.png` ("Budget for this Mission"). Work on a key counts against it; work on a plan counts as runs. When it is reached, every worker of that Mission pauses and the Owner is asked, as with the Company's Budget.
- **9. Problems go to the Chief of Staff.** A worker whose run fails or stalls is tried once more. If it fails again, the Chief of Staff says so in plain words in Needs you, and says whether it can try another way or what only the Owner can fix.

## Read first

- `docs/plan/stage-3-design.md` and `stage-3-plan.md`, phase 6
- `joybot-engine/addon/joybot/budget.py`, and where `guard.py` checks the Company's and an Agent's Budgets
- How a Mission is made from the dialog: `screens/SplitDialog.tsx`, the team door in `dashboard/plugin_api.py`, `teams.py`, `board.py`
- How the board retries a Task and parks it (the engine's dispatcher: read only), and how Needs you is fed today
- The ledger, 20 and 21 November 2026, on Budgets and runs on a plan

## Questions the approach must answer

1. Where a Mission's Budget is kept, and how a Task finds its Mission's Budget.
2. How spend on a key is counted per Mission, and what "runs" on a plan are and how many the Budget allows. If the design leaves this open, propose it.
3. What "pauses" means for a worker already running, and for one waiting to start; and how the Owner raises the Budget or stops.
4. How a second failure is told apart from the first, so one line reaches Needs you and not two; and who writes the Chief of Staff's words (an Agent turn, or a fixed sentence). Prefer the cheapest that meets the design.
5. That the Company's and an Agent's Budgets still hold, as today.
6. The dialog's new row, as drawn. Missions made before have no Mission Budget: what then.
7. Files, slices, tests, the real-app proof.

## In scope

The add-on and its tests, the plugin's dialog and what shows a paused Mission, the store migration if one is needed (the store is at 14 on `main`, from 025), `VERSION` one above `origin/main`'s. "Approach" and "Report" in this file.

## Not in scope

- The engine's folders, always.
- The data folder: never read, copied or printed (`D:\VIBE CODING\GwizaBot\gwizabot-dev-home`). The board's own commands may be used. No token in any output.
- Existing tests: add, do not change. Ask first if one must change.
- The locked drawings. Anything on screen not drawn on JF-12 or already built: ask first.

## Constraints

- Another builder (026) works on the plan's tools at the same time. If you both must change the same function, say so in the approach.
- The app and the gateway are the orchestrator's. Tell it before a real-app proof, so it closes its app. At most 2 gateway restarts, Approvals checked empty before each. Put back `main`'s add-on at the end.
- On the real app, Workers on a key cost money: at most 2 Missions, each with tiny Tasks and a Budget of a few cents.
- Run the full add-on suite only when the orchestrator says no other runs.
- **Set up first,** in PowerShell, from your worktree's root:
  1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
  2. Put Git's bash first on the PATH.
  3. `. .\activate.ps1`
  4. `pnpm install --frozen-lockfile`, then tell the orchestrator: it rewrites the shared commit hook (known issue).
- A test must never print or keep the process environment.

## Threat note

- A worker cannot raise or remove its Mission's Budget, or escape it by its tool calls.
- A Budget that cannot be read holds the Mission's workers (fail closed) and says so.
- The Company's and an Agent's Budgets are never loosened.
- The review is done by a different model.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`

## Done when

1. Tests: a Mission over its Budget is held while the Company's and an Agent's Budgets still hold; a Task failed twice raises one line for the Chief of Staff, not two.
2. **On the real app,** a Mission with a Budget of a few cents pauses and asks the Owner; a picture of the dialog's Budget row and of the question, saved under `%TEMP%\jf-checks\027-*.png`, named in "Report".
3. **On the real app,** a worker made to fail twice reaches the Chief of Staff in Needs you; a picture.
4. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests -q -p no:cacheprovider` passes.
5. From `apps/desktop`: `pnpm run typecheck`, `pnpm run lint` with no error, and `pnpm exec vitest run --project ui src/plugins/joybot` pass.
6. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the only way needs the engine changed
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

Written 22 November 2026, on `origin/main` at `5b8cee364c`. Four points need the orchestrator's yes; they are marked **(yes?)**.

**What is there already.** A Task held back by a Budget is noted `paused_for = 'budget'` (`guard._note_held_back`), shown as paused, and set going again by `MissionBooks._release` once `may_run` says so. The engine already tries a failed Task once more: its default limit is 2 failures, then it parks the Task with `gave_up` (`hermes_cli/kanban_db_dispatch.py:37`, read only). `board._why_failed` turns that into `crashed`, `timed_out` or `could_not_start`. A team with a failed worker is `failed`, and Home's Needs you already shows "Mission N cannot go on: a Task failed".

**1. Where the Budget is kept.** Store step 15: `missions.budget_usd REAL`, NULL for none. `Mission.budget` carries it. A Task finds its Mission with `MissionBooks.mission_of(task)` (`HERMES_KANBAN_TASK`, as `_stopped_mission` does today). Only a team gets one, from the dialog. `/teams` takes `budget`: missing means $2.00, otherwise `budget.checked_amount`, and null is refused (a Mission always has a limit).

**2. What counts.** Only the workers' own Tasks: every `spend` row whose `task` is one of the Mission's board ids, from every round (`spend_by_task` index). Priced dollars, plus each run on the plan counted at a fixed **$0.05** (one turn is one run, as `_plan_run` records today). So $2.00 allows 40 runs when every worker is on the plan. **(yes? the rate)** The Boss's own Session is left out: it is the Owner's conversation, under the Company's and the Agent's Budgets as now. `MissionBooks.cost()` on the page stays as it is. A call with no known price counts as it does for the Company: apart, not as $0, and it stops nothing.

**3. Pausing.** In `guard.py` there is one new check, `_mission_budget_refusal(task, books)`, called in `before_turn` (before the plan and key branches), in `_before_tool`, and in `board_call_refusal`. It only adds refusals. When a worker's Mission has reached its Budget:
- *A worker that is running* gets its next tool call refused ("This Mission's Budget of $X is used up… end your turn"). The model call already under way finishes, so a running worker can go over by at most one model call. Its Task ends without a report, the engine tries it once, `before_turn` refuses that try, and the engine parks it.
- *A worker waiting to start* has its first turn refused.
- Both are noted `paused_for = 'budget'`, so they show as paused, never as failed, and never reach the Chief of Staff.

The Owner raises the Budget with a new door, `PUT /missions/{id}/budget`. Then `look()` releases the parked Tasks: `_release` now also needs the Mission under its Budget. Stopping uses the existing `/missions/{id}/stop`.

*Fail closed:* inside a board Task, books that cannot be opened, or a Mission or Budget that cannot be read, refuse with "JoyBot cannot read this Mission's Budget, so its workers wait". A Task that is no Mission's, and a Mission with no Budget, are not touched. *A worker cannot raise its Budget.* The door is the Owner's dashboard API, like `PUT /budgets`. The store sits in the data folder, outside the worker's copy, where the folder guard already holds a write for Approval. No Agent tool sets a Budget.

**4. One line, not two.** The engine parks a Task only after its second failure. After the first, the Task is back to ready, so a line can only come from a parked Task: `failed` with `crashed`, `timed_out` or `could_not_start`, and not paused for a Budget. I pin "once more" for our Tasks: `board.create_team` passes `max_retries=2`, so the Owner's engine settings cannot change it. A stall the engine reclaims (`reclaimed`) is mapped to `timed_out` in `_GAVE_UP` (a key is added; no test asserts it today). The line is worked out on every read, never stored, so it cannot be raised twice. `teams.problems(seen, names)` gives one entry per worker that failed twice. Home shows these in Needs you in place of the general "cannot go on" line for that team, so there is one line per failed worker and no second one for the Mission. The words are **a fixed sentence, chosen by the reason**: no paid Agent turn, and it cannot fail in its turn. They are said by the Chief of Staff, with Stella's face:
- crashed or timed out: "Frank stopped twice on "the pricing page". I can try it another way: try it once more, or give the job to another worker."
- could not start: "Frank could not start twice. Only you can fix this: Frank's key or plan sign-in does not work. Look at it in AI accounts."

**5. The other Budgets hold.** `reached()`, `read_budgets`, `_reached_now`, `_plan_run` and their calls are unchanged. The Mission check runs before them and returns only a refusal, so it can never let through what they refuse. Tests: the Company's Budget reached with the Mission under its own still refuses; the same for the Agent's; a Mission with no Budget behaves exactly as today.

**6. On screen.** As drawn on JF-12: under the workers, the rounded group with "Budget for this Mission" and a chip that has the dialog's `Pick` look. The choices are $0.10, $0.25, $0.50, $1.00, $2.00 (the default), $5.00, $10.00 and $20.00 **(yes? the choices; $0.10 is the "few cents" of the real-app proof)**. The "acts on reports" switch in the same group waits for phase 5. A Mission made before has `budget = null` and shows no Budget anywhere. Things that are not drawn and need a yes **(yes?)**:
- In Needs you, a line about the Budget in the shape of the existing Mission line: "Mission N's Budget, $0.10, is used up ($0.11 spent). Its workers wait." with "Open the Mission".
- On the Mission page's team part, the same chip, "Budget for this Mission", shown with "used up" when it is reached. Changing it is how the Owner raises the Budget, and Stop is already there.
- The Chief of Staff's line, with a "Try again" button (`POST /teams/{id}/workers/{pos}/again`, which calls `board.release` on that Task alone) beside "Open the Mission". Without that yes, only "Open the Mission".
- In the dialog's notes, when a worker is on the plan: "On your plan each run counts as $0.05 of this Budget."

**7. Files, slices, tests, proof.**
- Files: `store.py`, `budget.py`, `mission_books.py`, `guard.py`, `teams.py`, `board.py`, `dashboard/plugin_api.py`, `VERSION` 64 → 65. In the plugin: `SplitDialog.tsx`, `team/api.ts`, `screens/Home.tsx`, the team part of `screens/Mission.tsx`, `i18n/en/{team,home,missions}.ts`. New tests: `test_mission_budget.py`, `test_team_problems.py`, plus additions to the plugin's test files. No existing test is changed.
- Slices, each test first: (a) store step 15, and `Mission.budget` kept by `open_team`. (b) `budget.mission_reached` and the Mission's spend and runs. (c) The guard refuses a turn and a tool call, fails closed, and the Company's and the Agent's Budgets still hold. (d) `_release` waits for the Mission, and the raise door. (e) `max_retries=2` and `reclaimed`; `teams.problems`: one line after the second failure, none after the first, none for a paused Task. (f) The `/teams` budget and the `_team` fields. (g) The dialog row. (h) Needs you and the Mission page.
- *Overlap with 026:* I add one call line in each of `guard.before_turn`, `_before_tool` and `board_call_refusal`, and touch `mission_books._release`. If 026 changes those functions, the conflict is a line or two, and I rebase on whichever lands first.
- *Real-app proof* (after telling the orchestrator; at most 2 gateway restarts, Approvals empty before each; `main`'s add-on put back at the end):
  - Mission A: one worker on a key with a cheap model, a Budget of $0.10, and a small job that reads files over several turns. It pauses, and Needs you asks. Pictures: `027-dialog-budget.png` and `027-budget-asks.png`.
  - Mission B: one worker that cannot work. Through the app's own screens, a test Agent is set to a model its provider refuses, so each try crashes at the first call and costs nothing. After the second try, the Chief of Staff's line shows: `027-chief-of-staff.png`.
  - Then every Done-when command, one at a time.

Setup (the env script, `pnpm install`) is done after the yes, and the orchestrator is told then about the commit hook.

## Report

Commits: `98afd6e8f5`, `7fec889c8d` and `38429dcee0` (the build), `8c724cd406` (first Report). Send back 1: `9bb93eac0c` (items 1 and 2), `f75b378326` (3), `737ef16e78` (4), `1dd4ae50db` (the send-back copied here), merge of `origin/main` `d00876f3e4` (clean), VERSION 66 `cd99ca80ad`, migration 15 made safe for a store put back a step `109aae46fe` (the first suite after the merge failed `test_store.py:449` and `test_teams.py:79` on it), footer `0394cd0a53`.

- **Budget (8).** Kept as the setting `budget.mission:<id>`, with a mark `missions.has_budget` written in the same write when a team starts (store migration 15). Spend = the dollars of the Mission's board Tasks + $0.05 for each call counted as a run. A run is a plan run, any call with no price, or a call on another provider's plan. The plan's own helper calls are not counted twice. The guard checks in `before_turn` (before the plan branch) and in `_before_tool`, one call each. The Company's and an Agent's Budgets are checked unchanged. Only the Owner's PUT raises a Budget, and it also mends a garbled one.
- **Fail closed.** These hold the worker with "JoyBot cannot read this Mission's Budget…": a Budget that cannot be read, a marked Budget that is garbled or gone, or a store that cannot be opened. With no store, only `kanban_complete` and `kanban_block` still pass, since they spend nothing (`test_mission_guard.py:390` unchanged, orchestrator's yes). A Mission made before has no mark and runs as today.
- **Problems (9).** `max_retries=2` on every team Task. `problems()` gives one line per worker that stopped for good: crashed, got stuck, or could not start (Owner only, sent to the AI accounts page). The Chief of Staff now says "{name} has stopped on "{job}" and will not try again on its own", true after one try or two. A Task paused for the Budget is never a problem.
- **Screens.** The dialog's Budget row as on JF-12. Its footer now reads "Work on your plan counts as $0.05 a run against this Budget." (the Owner's words). The Mission page asks with the Company's box ("Raise it to $X" or Stop), or says it cannot be read. In Needs you, both lines use the existing Mission line.
- **Existing tests changed, each with the orchestrator's yes:** `SplitDialog.test.tsx:101` (Budget assertion dropped, renamed), `SplitDialog.test.tsx:98` (the footer's new words), `test_task_folders.py:84,95` (14 to 15). My own new tests of this brief that held the old rules were changed to the new ones.
- **Still open (notes, not built):** the overrun is up to one call per running worker, not one in all. A plan worker's own program steps are not hooked, so it is held at its next turn or board call. An Agent's script can write the store, so it can raise or remove any Budget (known issue). Proposal: a "Try again" button on the Chief of Staff's line.

Real app (Mission 30, Budget $0.10, now stopped). The Budget was reached at $0.114 and the page asked. Keza's double crash was the board server failing its handshake under load (known issue), not a planted failure. Pictures in `%TEMP%\jf-checks\`: `027-dialog-budget.png`, `027-budget-asks.png`, `027-budget-home.png` (= `027-chief-of-staff.png`). Send back 1: `027-budget-garbled.png`, the Mission page of a garbled Budget, from a test data folder (needed `hermes pm repair` once; deleted after). Its "A Task failed" is because the test Task is not on any board.

Checks, 22 Nov 2026, after send back 1: every new rule's test was red first. Single files and the fast loop below are green.
- add-on suite (after the merge and the store fix): `2533 passed, 7 skipped in 1389.21s (0:23:09)`
- vitest `src/plugins/joybot` (with the footer): `Test Files 82 passed (82) / Tests 1185 passed (1185)`
- typecheck exit 0; lint `0 errors`; engine diff prints nothing

## Verification

22 November 2026, orchestrator, on `28bbcb1bb7`:
- Read the diff: in scope; no key, no debug code. Existing test lines changed, each approved: the dialog's footer words (the Owner's), its Budget field, the store version 14 to 15 (two lines). The Company's Budget box on the Mission page is kept.
- Review 029 (Sonnet high): should-fix (unpriced calls never counted; a store that cannot open let workers go on; a garbled Budget read as $2.00; the words "twice"). Fixed in send back 1; re-check 1: pass. The script hole is the Owner's ruling of 22 November 2026, built as 031.
- Run by me on `28bbcb1bb7`: add-on suite 2533 passed, 7 skipped; typecheck exit 0; lint 0 errors, 380 warnings (baseline); joybot screens 1185 passed in 82 files; engine check printed nothing.
- Real app: the builder's run, Mission 30 ($0.10, paused and asked; the Chief of Staff's line), and the picture of a garbled Budget on a test data folder; not run again by me.
- Merged to `main`, `VERSION` 66, store step 15.


## Send back 1 (22 November 2026, from review 029, commit `0e930afd79`)

Read "Report" in `docs/process/briefs/029-review-a-budget-for-one-mission.md` on `main`. Fix, test-first, each test red on `8c724cd406`:

1. **Unpriced calls count.** A worker's call with no price, or on the plan from a provider other than the plan's, counts like a run on the plan ($0.05). A Budget of $0.10 with unpriced calls is reached.
2. **Fail closed for a Mission's worker.** When the store cannot be opened at all, a worker of a Mission is held, as `_missions_task` already does. The Company's Budget for work that is not a Mission's stays as it is. If an existing test must change for this, ask first.
3. **A garbled or missing Budget holds and says so.** Keep a mark on the Mission itself that it has a Budget, written when the team starts. A Mission with that mark whose Budget value is garbled or gone holds its workers and says so on the Mission page. A Mission made before has no mark and runs as today.
4. **The Chief of Staff's words** do not claim "twice" when the engine parked the worker after one failure. Use words that are true either way, such as "Frank has stopped and will not try again on its own".

Notes for "Report", not to build: the overrun of one call per running worker, and the script hole (known issue "An Agent's script can write Joyfillia's own store"). Leave the dialog's footer as drawn; the Owner decides it.

No new real-app run unless a fix changes what the Owner sees; item 3's words do, so one picture of the Mission page with a garbled Budget, made with a test store, is enough. This is the first of at most two send-backs.
