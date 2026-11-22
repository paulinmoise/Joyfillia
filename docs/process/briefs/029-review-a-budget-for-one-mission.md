# 029: security review of 027, a Budget for one Mission

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. Budgets and the guard
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, local, its own worktree. A different model from the builder's
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** no

## Goal

Find what is wrong in brief 027's code before it reaches `main`. Look for any way a worker, the Boss, an Agent, a Task's text or a screen makes Joyfillia:

- let a worker go on past its Mission's Budget, or raise, remove or reset that Budget
- let anyone but the Owner raise it, or raise it without the Owner's press
- loosen the Company's or an Agent's Budget in any case
- fail open when a Mission's Budget cannot be read
- show a problem line twice, or never, for a worker that failed twice; or retry a worker more than once
- count spend on a key or runs on the plan wrongly, or against the wrong Mission

The work is on the local branch `room/027-a-budget-for-one-mission-builder-opu-p4qi` (report at `8c724cd406`, in the shared repository). Read it with git (`git diff origin/main...<branch>`, `git archive` into a temporary folder). Do not check it out over your own tree.

## Read first

- `docs/process/briefs/027-a-budget-for-one-mission.md` on that branch: the brief, the threat note, the approach and the report
- `docs/decisions/ledger.md`, 22 November 2026: the ruling on a Mission's Budget
- `budget.py`, `guard.py`, `mission_books.py`, `teams.py`, `dashboard/plugin_api.py` (the new door), the dialog and the Mission page in the plugin

## In scope

"Report" in this file. Temporary folders outside the repository for trials.

## Not in scope

Every file in the repository except this brief's "Report". Do not fix anything. The data folder is never read, copied or printed (`D:\VIBE CODING\GwizaBot\gwizabot-dev-home`). No real app, no real board.

## Constraints

Check each of these by name:

- **Where the Budget lives:** `budget.mission:<id>` in the settings table. Can a worker, an Agent's tool or a Task write that key? Can another Mission's key be read for this one?
- **The guard:** before a worker's turn and before each tool call; the order with the Company's and an Agent's checks; a Mission with no Budget (made before).
- **Fail closed:** a Budget that cannot be read; the store that cannot be opened at all. 027 lets a worker through when the store cannot be opened and the guard had not held it before, as the Company's Budget does. Judge whether that is safe here.
- **Counting:** spend on a key per Mission; $0.05 per run on the plan; a run counted twice or not at all; the overrun by one call.
- **The raise door:** the Owner only; its input checked; the amounts allowed; what restarts.
- **Retries and problems:** at most one retry whatever the engine's setting; a stall told from a failure; one line per worker failed twice; the Chief of Staff's fixed words hold no text from a Task or an Agent.
- **The screens:** the dialog's row, the Mission page's question, Needs you; text from Agents shown as text only.
- **Secrets:** none in logs, errors or tests.

Set up first, in PowerShell, from your worktree's root:

1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
2. Put Git's own bash first on the PATH.
3. `. .\activate.ps1`

Run only single test files, never the full suite (026 runs one now).

## Skills to load

`agent-skills:security-and-hardening`

## Done when

A finding list in "Report", most serious first. Each finding gives:

- where it is (file and line)
- what goes wrong
- how it was shown (a trial that was run, or a reading, said which)
- how sure you are

Then a table with one row per heading in "Constraints", saying what was found or "none found". Then a one-line verdict: block, should-fix, or pass.

## Stop and report if

- the same error or failed check comes a second time
- something outside the scope must be touched
- a secret or a permission is needed

## Report

Reviewed 22 November 2026: `room/027-a-budget-for-one-mission-builder-opu-p4qi` at `8c724cd406` against `origin/main` at `5b8cee364c` (its merge base). Read from `git diff` and a `git archive` in `%TEMP%\rev029`. Trials were run only on that copy, on temporary data folders, one test file at a time (`test_mission_budget.py`: 19 passed; my own `test_review029_trials.py`: 8 passed, kept outside the repository). No real app, no real data folder, nothing fixed.

### Findings, most serious first

**1. A worker with `terminal` can write the store, so it can raise or remove its Mission's Budget. Should fix (not 027's alone).**
- Where: the Budget is the setting `budget.mission:<id>` in `brain.db` (`mission_books.py:292`, `:347`); the claim that "the folder guard already holds a write for Approval" is in the brief's approach. The hold is `guard._outside_workspace` → `folder.outside` (`folder.py:867`).
- What goes wrong: the hold reads a command for the writes it knows (redirects, `touch`, `cp`…). It does not see a program that writes a path. A key worker (no sandbox; 022's sandbox is for the plan only) can run `sqlite3 <store> "UPDATE settings SET value='10000' WHERE key LIKE 'budget.mission:%'"` or a one-line `python` that builds the path from `HERMES_HOME`. It can also `DELETE` its `spend` rows, or remove the key (no key means no Budget, trial 5). The same hole opens the Company's and an Agent's Budgets, and the Approvals.
- How shown: trial, on the real `folder.outside` with a team worker's copy. Held: `echo x > <data>/f`, `touch <data>/f`. Not held: `sqlite3 <store> "update settings…"`, `python -c "…sqlite3.connect(r'<store>')…"`, the same with the path built from `os.environ`. This shows the hold, not a whole worker run.
- Sure: certain the hold misses them; likely that a worker model could do it; whether it does is untested.
- Also, same cause, unsure: `outside.py:72` and `:217` treat `localhost` and `127.0.0.1` as not a send, so `curl -X PUT http://127.0.0.1:<port>/api/plugins/joybot/missions/N/budget` is not held either. It then needs the dashboard's session token (`hermes_cli/web_server.py:459`), which the dashboard puts into the page it serves. Reading only. Settle it with one worker on the real app that runs `curl` on the dashboard's own page. This door has no check of its own that the caller is the Owner (as `PUT /budgets`); it leans wholly on that token.

**2. Unpriced calls never count, so a Mission can go on past its Budget for ever. Should fix.**
- Where: `mission_books.py:381` (`WHERE … cost_usd IS NOT NULL`) and `:383` (runs need `provider = plan.PROVIDER`, which is "openai").
- What goes wrong: a worker on a key whose model has no known price (`guard._record` stores `billing='unknown'`, `cost_usd NULL`) adds $0 to the Mission. A call on a plan that is not the plan's own provider (`on_plan` with another provider) adds nothing either. The dialog's Budget row looks like a limit, and for these workers it is none.
- How shown: trial 3: a $0.10 Budget and 500 unpriced calls, `budget_reached` is None. Trial 4: 100 `on_plan` calls of another provider, spent `(0.0, 0)`.
- Sure: certain of the arithmetic. How often a worker's model is unpriced is unknown. The Company's Budget does the same on purpose ("apart, not as $0"), but there is also the Owner's Home line that says some calls are unpriced; a Mission's Budget says nothing. Settle by: count an unpriced call at a fixed amount, as a run is, or refuse an unpriced model to a team's worker.

**3. When the store cannot be opened, a worker goes on. Should fix.**
- Where: `guard.py:430` (`if books is None: return _MISSION_HELD.get(task)`); called from `before_turn` (`:453`) and `_before_tool` (`:831`).
- What goes wrong: `_MISSION_HELD` lives in the program's memory, and each try of a Task is a new program, so it is empty at the start of every try. "Not held before" is nearly always true, and `before_turn` and `_before_tool` pass. Calls made then are not recorded either (`_record` skips with no books), so the Mission's total stays low after. The threat note says a Budget that cannot be read holds the workers.
- How shown: trial 2: a Mission $5.00 spent on a $0.10 Budget, `_books` patched to yield None: `before_turn` None, `_before_tool` None. In the same file `_missions_task` (`guard.py:372`) answers True when books is None, with the words "a check that cannot be made fails towards stopping", so the precedent is both ways.
- Is it safe here? No. A Task is never watched; refusing costs one retry and a park, letting through costs money. The Company's Budget lets a Task through too, but that does not make it safe. Fix: with a Task (`task` set) and books None, hold. It reads the engine's open-failure only: `BrainStore` retries a busy file for 5 s (`store.py:527`), so I think it is rare. Sure: certain of the behaviour, unsure how often.

**4. A Budget that is kept but garbled is read as $2.00, which may be looser than the Owner's. Note, should fix with 3.**
- Where: `mission_books.py:354-357`.
- What goes wrong: a value that does not parse, or an empty one, gives `DEFAULT_MISSION` ($2.00), and so a $0.10 Budget becomes $2.00. Not "unlimited", but it is loosened, and not held and said, as the threat note asks. (The Company's `_read` does the same.) Deleting the row means no Budget at all (trial 5), which is also how "made before" reads: no way to tell the two apart.
- How shown: trial 5: `oops` and `''` both read 2.0; the row deleted, $99 spent, `budget_reached` None.
- Sure: certain.

**5. The overrun is one call for each worker running, not one in all. Note.**
- Where: `guard.py:430-446`; the spend is written after a call (`post_api_request`), the check is before a turn and before a tool call.
- What goes wrong: up to 6 workers start together, each passes `before_turn` at $0, and each may run a long call before any is counted. The report's "one call ran over" was one worker on the plan. A plan worker's own steps are not hooked (the report says so), so a worker on the plan is only held at its next turn or board call. Also, a refused worker is refused every board tool, `kanban_complete` too: work done and unreported is lost, and the try is repeated after a raise.
- How shown: reading. Sure: likely.

**6. "Tried once more" is not always twice, and a stall or a rate wall is told apart only partly. Note.**
- Where: `board.py:19-22` (`WORKER_TRIES = 2`), `teams.py:453` and `:462`, `hermes_cli/kanban_db_dispatch.py:1255-1300` (read only).
- What goes wrong: the engine trips a Task at its first failure when the error is a terminal provider error (revoked key, model gone), when three Tasks fail with the same text in one tick, or when a spawn fails with exit code 78 (`kanban_db.py:314`). Then the Chief of Staff says "stopped twice" or "could not start twice" of a worker that was tried once. A rate-limited run is released without counting a failure, so a plan worker at its quota is tried again and again; only the $0.05 for each run (and the Budget) end it. A clean exit with no `kanban_complete` is a protocol violation; it trips at `max_retries` too, and reads as `crashed`, so a Task that was only held by a Budget but not yet noted is told as a problem (the note is written by the guard before; `note_pause` failing is swallowed, `guard.py:398`).
- "At most one retry": holds as far as the engine's own retries go (per-Task `max_retries` wins over `kanban.failure_limit`, `kanban_db.py:2042`). The orchestrating Boss can still `kanban_unblock` a parked worker, which resets `consecutive_failures` (`kanban_db.py:3692`), as can `_release` (only for Budget-paused). Reading only. Unsure.
- One line per worker failed twice: yes. `problems()` is worked out from the board on every read, never stored, and Home gives one line per worker (key `<mission>-problem-<position>`), and no "cannot go on" line for the same team (`asksOf`, `missions/model.ts`). The cost: if one worker failed twice and another was parked for help or `parked`, the second is not on Home (it is on the Mission page).

**7. The Chief of Staff's fixed words hold a Task's job and an Agent's name. Note.**
- Where: `i18n/en/missions.ts` `failedTwice.*`, `Home.tsx` `NeedsYou`.
- What goes wrong: nothing runs: the sentence is chosen by `reason` (an enum), and the Agent's name and the job (`kept.title`, the Boss's text, 120 characters at most) are put in as React text, so they are shown as text. They sit inside the quotes of a sentence that says "I can try it another way…". A job text could argue in the Chief's voice. Not a fault in the code; say if the constraint means no interpolation at all.
- Sure: certain it is text only; the words themselves are the Owner's call.

**8. The dialog's footer is now untrue. Note.** `i18n/en/team.ts` `costs: 'Work on your plan costs nothing.'` (drawn on JF-12), but a plan run counts $0.05 of the Budget; the builder noted it too. An Owner who picks $0.10 will see a plan worker stop after 2 runs.

### By heading of "Constraints"

| Heading | Result |
|---|---|
| Where the Budget lives | Finding 1: a key worker with `terminal` can write `budget.mission:<id>` (and the spend). No Agent tool or Task text writes it as a tool. Another Mission's key is not read for this one: trial 8, a Task finds its Mission by `board_id` (unique), and its key by that Mission's number. |
| The guard | Order holds: Mission check first (only adds a refusal), then the Company's and the Agent's; they are untouched (`budget_block`, `_reached_now`, `board_call_refusal`'s own `reached` call). Trial 1: turn refused; trial 8: Mission B held by the Agent's Budget while A passes. `board_call_refusal` gets the Mission check through its call to `before_tool`. A Mission with no Budget is not touched. A plan worker's own steps are not hooked (finding 5). |
| Fail closed | A read that raises holds (trial 7), and a Mission page shows "cannot be read" with Stop. Findings 3 and 4. 027's choice for a store that cannot open is not safe here. |
| Counting | Findings 2 and 5. Per Mission: only that Mission's `board_id`s count (trial 8). The run is $0.05 (`budget.py:19`), counted once per turn by a new `<session>:<turn>:plan` id, `INSERT OR IGNORE`; an equal `turn_id` with an empty session would drop a run, which I think does not happen (the engine gives both). Not run. |
| The raise door | Input: only an amount from $0.01 to $10,000 (trial 6: `nan`, `inf`, `True`, lists, negatives refused; `"1e2"` is $100; `0.005` is $0.01), never `null`; a Mission that is not a team is 409. The door lets the Owner lower or raise to $10,000 where the screen steps to the next choice. Who may call: only the dashboard's token (finding 1, curl). What restarts: `look()` after the PUT sets going the Tasks parked for the Budget, and only when the Mission is under it. A press on "Raise it to $X" is one press, no second question. |
| Retries and problems | Finding 6, 7. |
| The screens | The dialog row, the Mission page's question and Needs you show Agent text as text only (React). The Mission page's "Raise it" button is the Owner's press. Finding 8 for the footer. A Mission with `limit: null` shows no raise button, only Stop. |
| Secrets | None found. The diff has no key, token, path of a data folder or environment printing; the tests use fake ids. |

### Verdict

Should-fix: no block for the code as the brief describes it, but findings 1 (the Owner should decide about the exposure, which is the engine's and holds for every Budget), 2 and 3 should be settled before the Budget is trusted as a limit. Finding 4 goes with 3.

### Re-check 1 (22 November 2026, 027's send back 1: branch at `28bbcb1bb7`)

Read the commits `9bb93eac0c`, `f75b378326`, `737ef16e78`, `109aae46fe`, `0394cd0a53` and ran trials on a `git archive` of the branch in `%TEMP%ev029b` (my trial file kept outside the repository). Single files, from that copy: `test_mission_budget.py` 32 passed, `test_mission_budget_api.py` 20 passed, `test_team_problems.py` 15 passed, `test_mission_guard.py` 33 passed, `test_task_folders.py` 6 passed, and my own `test_review029b_trials.py` 6 passed. The screens' tests (vitest) are not run by me: the branch cannot be checked out over this tree; the orchestrator's full run covers them.

| Finding | Closed? | How shown |
|---|---|---|
| 2. Unpriced calls | Closed | Trial: two unpriced calls (one a helper) count 2 runs; 10 calls on another provider's plan count 10 more: `(0.0, 12)`, a $0.10 Budget reached at $0.60. A $0 priced call adds nothing (a free model, fine). The Boss's own Session and another Mission's Task are not counted. The plan's own helper calls are left out so a run is not counted twice. A proxy: an unpriced call counts $0.05, not what it cost. |
| 3. No store | Closed | Trial, a Mission under its Budget and `_books` yielding None: the turn and `read_file`, `terminal`, `kanban_heartbeat`, `kanban_comment` are refused with the unread words; `kanban_complete` and `kanban_block` pass (as ruled); a chat turn (no Task) passes as before. `_MISSION_HELD` is gone from the code. A held-up worker cannot heartbeat then; a stall may follow, which I take to be fine. |
| 4. Garbled or missing Budget | Closed for a marked Mission | Trial: marked, row deleted: turn refused with the unread words. `oops`, `''` and a deleted row all raise `LookupError`, so they hold (and the page shows "cannot be read", `_held` is True). Made before the mark, no row: no Budget, as today (existing test). Remaining, noted: (a) a worker able to write the store can still set `has_budget = 0` and delete the row, which is finding 1, known and open; in my trial the Company's Budget still stopped it, at $99 spent. (b) The Mission page has no raise button when the amount cannot be read (`limit` is null), so the Owner can only Stop; the door `set_budget` mends it (trial 4, and a test), but no screen calls it then. |
| 6. The Chief of Staff's words | Closed | `GIVEN_UP`, `stopped`/`hasStopped`: "has stopped on “job” and will not try again on its own", true after one try or two. No "twice" is left in the plugin or the add-on (searched). The Home test's words match. A note: the words say "I can try it another way: give the job to another worker, or try it once more", but nothing in the app does that yet (the "Try again" is for a later design). |
| Migration 15 | Fine | Trial: fresh store at 15 with `has_budget` (test too); a store at 14 with a team and a Budget row but no mark opens at 15, mark 0, the row still read (0.10); put back to 14 with the column kept, reopened twice: opens at 15, no error; the older schema (14 steps) over a store at 15 opens and leaves 15; put back to 13 with the column kept also opens at 15. `_NewColumn` adds the column only when it is missing. |

Also, finding 8 is closed (the footer says "Work on your plan counts as $0.05 a run against this Budget."). Findings 1, 5 and 7 are as before (1 is known and open by the orchestrator's ruling).

Verdict: pass for the four findings; 1 stays open as ruled.

## Verification

22 November 2026, orchestrator: findings 2 to 4, 6 and 8 fixed in 027's send back 1 and passed re-check 1; finding 1 goes to 031 by the Owner's ruling. Accepted.

