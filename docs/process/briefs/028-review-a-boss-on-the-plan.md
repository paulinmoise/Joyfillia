# 028: security review of 026, a Boss on the plan makes a Plan

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. A new tool server in every plan Session's settings, which writes Joyfillia's store
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, local, its own worktree. A different model from the builder's
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** no

## Goal

Find what is wrong in brief 026's code before it reaches `main`. Look for any way an Agent, a Session, a board Task, a Task's text or a file makes Joyfillia:

- accept a Plan from anyone but that Mission's Boss, or for a Mission that is not waiting for one
- act for an Agent other than the one whose folder the engine handed the plan's program
- give a board Task `mission_plan`, or any tool but the two it had
- change a plan Session's sandbox, or let a copy of the server started from inside the sandbox write the store or the board
- stop plan Sessions when it should not, or let them run without the server when it should be there
- skip Joyfillia's guard on `mission_plan`

The work is on the branch of brief 026 (`room/026-…`, pushed after its report). Read it with git (`git fetch`, `git diff origin/main...<branch>`, `git archive` into a temporary folder). Do not check it out over your own tree.

## Read first

- `docs/process/briefs/026-a-boss-on-the-plan-makes-a-plan.md`: the brief, the threat note, the approach and the report
- `docs/decisions/ledger.md`, 22 November 2026: the ruling on 026
- `joybot/plan_session_server.py`, `plan.py` (`write_settings`, `shut_in`), the attach step, `missions.py` (`mission_plan`), `guard.py`
- Briefs 023 to 025, for the board Task's starter and server, which 026 must not weaken
- Read only, never edit: `agent/codex_runtime.py` around lines 600 to 663, `agent/transports/codex_app_server.py` lines 110 to 140

## In scope

"Report" in this file. Temporary folders outside the repository for trials.

## Not in scope

Every file in the repository except this brief's "Report". Do not fix anything. The data folder is never read, copied or printed (`D:\VIBE CODING\GwizaBot\gwizabot-dev-home`). No real board Task, no real app.

## Constraints

Check each of these by name:

- **Identity:** where the server learns its Agent; can the model, a Task or an argument change it; an unhired Agent, a missing or empty folder, a folder of another Company.
- **The Boss check:** a non-Boss, a stopped or finished Mission, a Mission already planned, a Plan naming non-Members, a Plan over the Budget.
- **The guard:** asked before every call; what happens when it cannot load or raises.
- **The board Task:** sees no `mission_plan`; its sandbox and its two tools exactly as after 025.
- **The sandbox:** a copy of the server started by hand from inside the plan's sandbox; what it can write.
- **The settings:** written only when the server's file exists; `shut_in` accepts only Joyfillia's exact entry; the `PYTHONPATH` copied from the engine's entry; an Agent's read-only lock kept.
- **Start time:** the server's own timing; a test of a slow or missing server.
- **Secrets:** no key or token in the server's output, logs, errors or tests; a test that keeps the environment.

Set up first, in PowerShell, from your worktree's root:

1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
2. Put Git's own bash first on the PATH.
3. `. .\activate.ps1`

Run only single test files, never the full suite.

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

**Reviewed:** branch `room/026-a-boss-on-the-plan-makes-a-plan-buil-ihbp` at `909cca9447` (code at `9b57985962`), read with `git archive` into a temporary folder outside the repository. Run there: `test_plan_session_server.py` alone (30 passed, 52 s, the real program 0.171.0 on this PC) and my own trial file `test_r028_trials.py` (not in the repository). No real app, no real board Task, the data folder never touched.

### Findings, most serious first

No finding blocks. Four are worth fixing or noting.

**1. A stale `joyfillia` entry, with the server file gone, is "shut in" and stops every plan Session** — should fix
- Where: `plan.py` `_session_server_as_written` (line 460) and `shut_in` (line 522); the entry is `required = true`.
- What goes wrong: `shut_in` compares only the entry's text. It never checks that `plan_session_server.py` exists. If the file goes (an add-on swap, a virus scanner, the data folder moved or restored), the settings still say `required`. `shut_in` says yes, the starter lets each Session start, and the program cannot start the required server. Every plan Session then fails with the engine's raw error, not Joyfillia's words. Settings are rewritten only when the app starts and an Agent is on the plan (`_give_plan_starter`), so it lasts until the next restart.
- How shown: trial T12. Wrote the settings with the file present, deleted the file, and `shut_in` returned `True`. Not shown with the real program; the brief's own Report says a server that cannot start stops the Session. The brief's Constraints ask for "a test of a slow or missing server" and none exists: the missing-file test covers only the settings written without the file.
- Sure: certain of the gap; likely that it stops Sessions (reading of `required`).
- Fix: have `shut_in` (or `_plan_run`) say "not shut in" when the entry is present and the file is not, or have it drop the entry. Add the test.

**2. Rolling the add-on back to `main` stops every plan Session until each Agent is put on the plan again** — note
- Where: `plan.py:516` `NOT_SHUT_IN`, `plan.py:522` `shut_in`.
- What goes wrong: `main`'s `shut_in` accepts only `hermes-tools`. A settings file written by 026 holds `joyfillia`, so `main` refuses it. The words shown ("put this Agent on your plan again") are the only way out. 026's own Report saw this when it put `main` back.
- How shown: reading, plus 026's Report.
- Sure: certain. Matters only if a rollback happens.

**3. The server never marks the caller a Helper** — note, unsure
- Where: `__init__.py:117` `BrainProvider.serving` (`_helper` stays False); `plan_session_server.py` acts for whatever `HERMES_HOME` the program was started with.
- What goes wrong: on a key, "a Helper cannot plan a Mission" and the add-on is not loaded for a Helper. On the plan, if a Helper (a `delegate_task` child) starts its own plan program under its parent's folder, its server acts as the parent, who may be the Boss. The Codex sub-agents of the program (`multi_agent_v1`, seen in the offered tools in trial T10) share the Boss's server, but they are the same Agent, so that is no change.
- How shown: reading only. I could not tell from the engine's code (`codex_runtime.py` `_ensure_codex_session`, read only) whether a Helper starts a program of its own on the plan.
- Sure: unsure. Settled by one `delegate_task` from an Agent on the plan, printing the child's `HERMES_HOME` and `HERMES_SESSION_ID` as its program sees them.

**4. A Budget read that fails inside the hook is let through, where the board path refuses** — note, unsure
- Where: `guard.py:795` `session_call_refusal` → `before_tool` → `_reached_now` (line 232).
- What goes wrong: `board_call_refusal` reads the Budget itself and refuses if it raises. `session_call_refusal` relies on the hook, and the hook logs a Budget read error and goes on. The gateway remembers an earlier "reached" in `_REACHED`; the small server is a new process, so there is nothing to remember. A Boss over its Budget could still hand over a Plan if the spend books cannot be read. The same books must open for the Plan to be written, so this is narrow. The brief says "anything raising also refuses"; that holds for what escapes, not for what the hook swallows.
- How shown: reading. Trial T9 (dropped the `spend` table) still accepted the Plan, but the store may re-create the table when it opens, so T9 does not prove it.
- Sure: unsure.

**5. `HERMES_SESSION_ID` is fixed when the program starts** — note, unsure
- Where: `plan.py:406` `_SESSION_PASSED_ON`; `mission_books.py` `lead_session` (used about line 655 to pick the Boss's calls).
- What goes wrong: the brief says the program lives as long as the conversation. If the conversation's id changes under a running program, `lead_session` is the old one. Not an authority check, only which calls count toward a Mission.
- How shown: reading. Sure: unsure.

### What was tried and found sound

- A second call for a planned Mission: "This Mission already has its Plan.", nothing added (T1; same words as on a key).
- A Plan naming a non-Member: refused, no Tasks (T2).
- `HERMES_HOME` spelled `..`, with a trailing slash, in capitals: acts as the same Agent. A relative path, and a sub-folder of an Agent's folder: refused (T4).
- A fake key in the environment and a broken guard: the server's output and its error stream hold no secret (T6). The only file with the text is the `guard.py` I wrote for the trial.
- Odd input on the wire (`[]`, `5`, `"x"`, `null`, no method, bytes that are not UTF-8, `arguments` as a list): the server stays up (T8).
- Start time: `initialize` + `tools/list`, 6 runs, 0.08 to 0.10 s (T7).
- Not shown: a hand-started copy inside the real sandbox. I tried twice with the real program and a model on this PC calling `exec_command`; both turns hung to the 180 s limit with no output (the engine refuses exec approvals), so I stopped on the second. By reading, a copy started inside the lock can do no more than the model already can by opening the store with `sqlite3` itself; the server adds no power there. If the Owner's Workspace folder holds the data folder, the lock does not keep the store out at all, which is true of `main` too.

### The constraints, one by one

| Constraint | Result |
|---|---|
| Identity | None found. The Agent comes only from `HERMES_HOME`, which the engine gives the program. It is checked against `agent_homes(ROOT)`, the server's own data folder. No argument names an Agent. Unhired, missing, empty and other-Company folders are refused (tests, T4). Not shown for a Helper: finding 3. |
| The Boss check | None found. A non-Boss, a stopped Mission and a non-Member are refused, and a planned Mission is not planned again. Same code as on a key (`hand_over`). I did not run a Plan over a Mission's Budget through the server. |
| The guard | Asked before every call; a guard that cannot load or raises is refused (test, T6). Finding 4: the hook's own swallowed Budget error is let through. |
| The board Task | None found. With the flag the server lists no tool and refuses a call. The starter and `_board_words` are not changed. The real-program test shows `kanban_block` and `kanban_complete` only. The flag is set by `mark_board_task` alone. Without the flag the server offers `mission_plan` (T5), but then the board Task does not start either (`board_launch_refusal`). |
| The sandbox | None found in code: the lock, the folder and the engine's server are not changed. A hand-started copy: not shown in the real sandbox (see above). |
| The settings | Finding 1 (file absent), finding 2 (rollback). Otherwise sound: written only when the file exists; `shut_in` demands the entry equal to what is written, so any added key, tool or path fails; `PYTHONPATH` is copied from the engine's own entry, and a change to the engine's entry alone gives "not shut in" (T13). The Owner's read-only lock lives in the reads-only starter, which is not touched; `lock_of(...) or WORKS_IN_FOLDER` is the line already used by `start_sign_in`. |
| Start time | One gap: no test of a slow or missing server (finding 1). Measured start 0.08 to 0.10 s; the brief's own runs 0.06 to 0.55 s, against 10 s set and 15 s allowed. |
| Secrets | None found. The server gets only `HERMES_HOME`, `HERMES_SESSION_ID`, `JOYFILLIA_BOARD_TASK` besides the program's defaults. No print, no log with the environment. The tests copy the environment into a child process and never print or keep it. |

**Verdict: should-fix** (finding 1). Nothing blocks the merge. Finding 3 should be settled by the one `delegate_task` check before the Helper question is closed.

Not mine, left alone: `docs/process/progress.md` shows as modified in this worktree; I did not edit it.

### Re-check 1

Scope: 026's send back 1, fix `93d10f3d93`, report `78a3579f07`. The code diff since `909cca9447` is `guard.py`, `plan.py` and tests. Read it, then ran `test_plan_session_server.py` alone on `78a3579f07` in a temporary copy (34 passed, 50 s) and my earlier trials again on the fixed code.

- **Finding 1, `shut_in` with the server file gone: fixed.** `_session_server_as_written` now returns False when the entry is there and `session_server(addon_folder)` is not a file (`plan.py:460`). Trial T12 now prints `False` (it printed `True` before). The new test also shows that writing the settings again drops the entry and `shut_in` is True again. The missing-server test with the real program (the file replaced by a script that sleeps 40 s) passes: the Session gives up in under 20 s and the model is never asked. This closes the "no test of a slow or missing server" gap. The Session still stops while the file is gone, but with Joyfillia's words, not the engine's.
- **Finding 4, an unreadable Budget: fixed.** `session_call_refusal` (`guard.py:795`) now reads the books and the Budget itself, as `board_call_refusal` does, before it asks the hook. Anything that raises there leaves the server's `except` and refuses. Trial T9 (the `spend` table dropped) now returns "Joyfillia could not check this call", the Mission stays "planning". It was accepted before. A reached Budget still refuses with the Budget's own words (the existing test passes). Parity note, not a new fault: a Budget setting that is only garbage text still reads as "no Budget", on the board path too (T3 still accepts).
- **Finding 3, "no Helper reaches the plan": the claim holds; the test is a thin pin.** My own reading agrees with its three steps:
  - An Agent on the plan is never offered `delegate_task`, since the engine's plan server carries no such tool (`EXPOSED_TOOLS`). The test asserts it.
  - A Helper takes its parent's provider and settings, and the runtime overlay needs `model.openai_runtime` (`runtime_provider.py:345`). `plan.to_key` removes that key, and `to_key` refuses to move an Agent that is already on provider openai. So the Helper of an Agent on a key is never on the plan.
  - The program's own sub-agents (`multi_agent_v1`) are the same Agent in the same program, which I said in finding 3.
  The test pins `EXPOSED_TOOLS` and `to_key`, not a Helper actually started. It would stay green if the engine's runtime overlay changed. Two ways it could still happen, both outside Joyfillia's own settings: the Owner hand-edits an Agent's config to give a key Agent `openai_runtime`, or a `delegation.provider` override. I did not run a `delegate_task`, so this is read, not shown. Accept the claim.
- **Finding 2 (rollback), 5 (session id): not addressed, as agreed in the scope.** Unchanged, notes only.
- **Regressions looked for:** none seen. The Budget pre-read opens the store a second time in the same call, as the board path does; the call still works for the Boss in every earlier trial (T1, T2, T4, T8 same results). Commands: `test_plan_session_server.py` 34 passed; my trial file, the same lines as before apart from T9 and T12.

**Re-check verdict: pass.**

## Verification

22 November 2026, orchestrator: finding 1 and the two notes fixed in 026's send back 1; re-check 1 passed. Accepted.

