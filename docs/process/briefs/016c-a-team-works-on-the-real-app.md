# 016c: a team's workers can work on the real app (stage 3, phase 4, the fix)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The guard's check before every tool call, and a team's workers in copies of a folder
- **Way of working:** goal-based, at most 4 rounds. One round is: try, see it on the real app, write one line in "Report"
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `room/016-a-session-becomes-a-boss-builder-opu-vcgn` at `827a941a11`, with `origin/main` merged in first (it brings 015 and 019; `VERSION` becomes 63)
- **Approach first:** yes, after the cause is found (step 1 below), before the fix

## Goal

Brief 016's workers start, but cannot work. The orchestrator's run on the real app, 21 November 2026, Mission 19:
- three workers on a key, each in its own copy;
- every tool call of every worker was refused with "pre_tool_call plugin callback timed out or is still running" (the engine gives that check 30 seconds);
- so no file was written and no Task could report done; each Task was tried 3 times and parked.

Make a team of three workers write their files, and "Merge what is done" bring them into the folder, on the real app.

## What is known

- **Not on its own.** With `main`'s add-on, a board Task (not a team) on a key finished, terminal command included (probe H).
- **Probe I.** With 016's add-on, a board Task that is not a team also finished (probe I).
- **Probe G.** One earlier run of probe G timed out the same way while a full test run loaded the computer.
- **Outside the engine it is fast.** Calling `guard.before_tool` and `guard.after_tool` in a plain Python process, with `HERMES_KANBAN_TASK` set to a real worker's Task, took about 3 s for the first call and under 1 s after. Three such processes at once were just as fast. The harness is `%TEMP%\jf-probe\time_guard2.py` and `%TEMP%\jf-probe\three.ps1`.
- **So** the stall happens only inside the engine's real worker process, in a team's copy.
- **Suspects**, not proven:
  - The wall's `git status` runs in the folder and in each other copy while other workers' git runs there. Before 019, `history._run` could wait forever on Windows when git started a child; 016's branch does not have 019.
  - Something the hook does from the engine's hook thread that blocks there and not in a plain process: a lock, a store connection, a subprocess.
- **Board Tasks on the plan crash at once in the engine** ("codex app-server stdout closed"). That is not yours (`docs/process/known-issues.md`; brief 020). Run every worker on a key.

## Read first

- `docs/process/briefs/016-a-session-becomes-a-boss.md`: the approach, both send-backs and both reports
- `docs/process/briefs/018-review-a-session-becomes-a-boss.md`: both re-checks
- `docs/process/known-issues.md`, the last six sections
- `joybot-engine/addon/joybot/guard.py`: `before_tool`, `_wall_before`, `_outside_workspace`, `_look_before`
- `joybot-engine/addon/joybot/worker_wall.py`, `history_watch.py`, `history.py` (`_start_and_wait`, from 019)
- `hermes_cli/plugins_dispatch.py`, around line 300: how the engine runs the hook in a thread with its time limit. Read it; never edit it.
- `docs/process/briefs/patches/016c-stopped-team.patch`: a fix by the orchestrator, see "In scope"

## In scope

1. **Find the cause first**, the way a person meets it (`diagnosing-bugs`).
   - Start a team of three on the real app, as below.
   - Show where the hook waits, with evidence: for example, the hook's own timing written to a file under `%TEMP%` (never the data folder), or a stack dump of the stuck thread.
   - Write the cause and the evidence under "Approach", and stop for the orchestrator's yes.
2. **The fix**, test-first: a test that fails the way the real app did, then the code. The check before a call must stay well under the engine's 30 seconds on a busy computer, and a slow look must never fail open (the wall's ruling: say so, never be silent).
3. **The orchestrator's patch:** apply `docs/process/briefs/patches/016c-stopped-team.patch`. A stopped team stays on screen while a worker's copy is still there, so "Throw this away" can be pressed. It was seen working on the real app.
4. **The dialog takes an Agent by its name.** Agents write the split with the names they know: Stella's split named "Frank", whose id is `keza`. The dialog then said "Left out, not Members of Zz check: frank", which is false: Frank is a Member. Accept a worker named by its id or by its name, without regard to capitals. Words for a name that matches no Member: "Left out, no Member of Zz check is called <name>."
5. `VERSION` 63. "Report" in this file.

## Not in scope

- The engine's folders, and the engine's app outside the plugin
- The plan's crash (brief 020)
- Existing tests: add, do not change. Ask first if one must change
- CI config, lint and type rules, the locked drawings

## How to see it on the real app

- **Only one copy of the app runs at a time.** The orchestrator stops its own before you start. Start yours from your worktree with `pnpm run dev`, and look at Approvals first (`docs/process/known-issues.md`).
- **The add-on:** install it with `python joybot-engine/install.py`. Close the app before `gateway stop`, or the gateway gets stuck draining.
- **The check Workspace** is "Zz check", folder `%TEMP%\jf-checks\zz-roadmap`. Its Members are Shema, Teta, Frank (`keza`) and Stella (`default`).
- **Starting a team:**
  - Open a new Session with Stella and ask for three workers by name.
  - In the dialog, keep each worker "On a key" and "Thinks quickly".
  - Workers on a key cost money: keep each job to one small file. At most 4 team runs in this job.
- **Their settings:** when you are done, put Frank (`keza`) and Stella (`default`) back "On your plan", and Shema and Teta "On a key", as they were.
- **Clean up:** stop a failed team from its Mission page ("Stop", then "Stop the Mission"), then throw away each copy in its pane.

## Constraints

- Never read, copy or print anything in the data folder (`D:\VIBE CODING\GwizaBot\gwizabot-dev-home`). The board's own command (`hermes kanban show <id>`) may be used.
- No new dependency. No other product named.
- **Set up first,** in PowerShell, from your worktree's root:
  1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
  2. Put Git's bash first on the PATH.
  3. `. .\activate.ps1`
  4. `pnpm install --frozen-lockfile`

## Threat note

The check before a call is the guard. A fix that makes it faster by skipping work must not let a worker's call through unchecked:
- A check that cannot finish says so on a card and holds the call.
- The hold on a worker's copy, the reader of commands and the history look keep every case their tests cover.
- The review of this job is done by a different model.

## Skills to load

`diagnosing-bugs`, `tdd`

## Done when

1. On the real app, a team of three workers on a key each writes its own file in its own copy. "Merge what is done" brings all three into the folder, and each copy is removed. Pictures of the dialog, the panes and the foot, saved under `%TEMP%\jf-checks\016c-*.png`, and named in "Report".
2. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests -q -p no:cacheprovider` passes, with a test that failed the way the real app did.
3. From `apps/desktop`: `pnpm run typecheck` passes; `pnpm run lint` shows no error; `pnpm exec vitest run --project ui src/plugins/joybot` passes, with tests of item 4.
4. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the cause is in the engine and cannot be met from the add-on or the plugin
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

(The worker writes this after step 1.)

## Report

(The worker writes this. 30 lines at most, plus one line per round.)

## Send back 1 (21 November 2026, from review 018's "Review of 016c")

Read `docs/process/briefs/018-review-a-session-becomes-a-boss.md`, "Review of 016c" (commit `15dfad25c2` on `room/018-review-of-016-reviewer-sonnet-high-mcxq`). Fix, test-first with the review's own trials:

1. **The block.** A time-out while putting a dangerous setting out of action (`_aside`, `_unset`) must count as a look that ran out. The call is then held, and the card says so. The review's trial: `core.fsmonitor` and an alias set, with git made slow on that step only. Today the call runs with both settings live.
2. **The should-fix.** A git that ends with an error leaves the wall blind, yet the look counts as made. A look whose git fails holds the call and says so, the same way as one that runs out. The review's trial: a broken `.git/index` in the real folder, and a write from a worker's copy.
3. **A name that matches the Boss** is said in the dialog's "Left out" line, not dropped without a word.

The review's other notes stay notes; write them in "Report". In this branch, `VERSION` stays 63. Done when is unchanged, but with no new team run on the real app unless the fix changes what a worker meets. This is the first of at most two send-backs.

## Verification

(The orchestrator writes this.)

## Send back 2 (21 November 2026, from review 018's "Re-check 2 of 016c", commit `81ef4ed94f`)

Items 1, 2, 3 and 5 pass. One block:

- **`a244b212bf` fails open.** A folder with no `.git` of its own is now "nothing to watch". A team cannot start without a history, so the only way to that state is a call that removes `.git` after the start. The review did it in one call with `python -c "…os.rename(…)"`, and every later call ran unwatched. Before that commit those calls were held.
- **The fix:** for a team worker, a folder with no `.git` is a look that failed. The call is held and the card says so, as in item 2.
- **The test:** first a test that removes `.git` in one call and expects the next call held. It must fail on `a244b212bf`.
- **The existing test** `test_team_hold.py::test_a_worker_in_its_copy_still_works_freely_with_its_task_known` builds a team in a folder with no history, which the product cannot do. You may change only its set-up, giving that folder a real history. Its assertions stay as they are. Name the changed lines in "Report".

Done when is unchanged. This is the second and last send-back. A third failure comes to the orchestrator.
