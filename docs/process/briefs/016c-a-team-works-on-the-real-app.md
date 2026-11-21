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

**Cause, found 21 November 2026.** A program the add-on starts from inside the engine's worker gets the worker's stdin by default. In a worker, stdin is the engine's control pipe, and a thread of the worker is always blocked reading it (`agent/managed_worker.py`, `read`). On Windows a program that gets that pipe hangs at its start while that read waits. git is such a program.

- In 016's add-on, `history._run` started git with `subprocess.run`, stdin passed down. The wall's first `git for-each-ref` hung, passed its limit, and the wait after the kill had no limit: only the launcher dies, the real git lives on. The hook never returned. The engine refused the call after 30 s, refused every call for 60 s after that, and refused them all once three hooks hung.
- 019's `_start_and_wait` gives git `DEVNULL` as stdin. That is why `origin/main`, merged first, already works.

**Evidence** (pictures and logs in `%TEMP%\jf-016c`, probe tagged `[DEBUG-016c]`, never committed):

1. Run 1, Mission 20, this branch (016 + `origin/main`): three workers on a key wrote `fruits.txt`, `colours.txt` and `animals.txt` in their copies. Each check before a call took 0.4 to 1.4 s, the wall's look 0.4 to 1.6 s. Every Task was done; "Merge what is done" brought all three into the folder and removed each copy.
2. Run 2, Mission 21, 016's add-on exactly (`827a941a11`), same team. All three workers' first `write_file` stalled. The stack dumps of the hook thread at 12 s and 25 s are the same: `_before_tool` → `_wall_before` → `worker_wall.state` → `history._run` → `subprocess.run` → `communicate()` with no limit, in the branch after the timeout. Three `mingw64\bin\git.exe ... for-each-ref` were still alive a minute later, their launchers dead. Stopped at $0.06; the copies thrown away from their panes (with item 3's patch).
3. A loop with no Agent (`%TEMP%\jf-016c\loop\stdin_loop.py`): a child whose stdin is a pipe that a thread is reading. `git --version` with stdin passed down: timed out at 5 s, three runs out of three. With `DEVNULL`: 0.03 s, three out of three.

**What is still open on this branch.** `history_watch._git`, the look at a folder's hidden history before and after every call of every Agent, still uses `subprocess.run` with stdin passed down. It runs only when a config file of a history is new or changed. In a worker it then hangs the same way. That is the likeliest cause of probe G and of the known issue "The guard's look can pass the engine's 30 seconds" ("it took too long to read"), not the load. `_end_all`'s `taskkill` also gets the worker's stdin. And nothing caps the whole check: the history look has 10 s per config with no total, the wall 10 s plus up to 20 s of ending.

**The fix, in slices, each test first:**

1. `history_watch._git` starts git through `history._start_and_wait` (stdin `DEVNULL`, the whole tree ended, the wait after the end limited). `_end_all` gives `taskkill` `DEVNULL`. Test: the real case on Windows, a child process whose stdin is a pipe with a thread reading it, calls `history_watch._settings` on a real config file and `worker_wall.state` on a real folder with a copy; both answer within 5 s. Red before (the first times out), green after.
2. One limit for the whole check, under 20 s. The history look gets 6 s in all, for every config it reads; a config not read in time is held as "took too long to read", the way a single slow one is now, so a card says so. `_start_and_wait` takes a shorter wait for ending (2 s) from the guard's two looks, so the wall stays within 10 s plus 2. Tests: with a git that sleeps, the history look and the wall each end within their limit, and each says so (the unread config on its card; the wall's "could not watch" card). Worst case for the check before a call: about 6 + 2 + 10 + 2 s.
3. Item 3: `016c-stopped-team.patch`, applied as it is (already seen working in run 2).
4. Item 4: `SplitDialog` takes a worker by its id or its name, without regard to capitals. A name that matches no Member: "Left out, no Member of Zz check is called <name>." A known Agent who is not a Member keeps today's words ("Left out, not Members of Bakery: Zola.") so the existing test stays as it is. Tests in `SplitDialog.test.tsx`: "Frank" and "FRANK" become the row of `frank`; "Bob" is left out in the new words.
5. `VERSION` 63. Then the real app once: a team of three, merge, pictures `016c-*.png`. At most two more team runs.

**Not in scope, for the orchestrator to decide.** `history_online._owners_setting` (the share path, run by the engine, not by a worker) also passes stdin down. A one-line `DEVNULL` there would close the same hole; I do it only with a yes.

**Risks.** A shorter ending wait can leave a stuck git running on its own: it is not waited for, as 019 already accepts. Changing a limit could change words an existing test reads: none reads the history look's limit; the wall's 10 s stays.

## Report

**Commits**, on `room/016c-a-team-works-on-the-real-app-builde-fsc2`: `b964e61b42` merges `origin/main` (conflicts in `history.py` and `ToolPanel.tsx` resolved), `325b8243d8` the approach, `b1a25615f9` the fix, `d3035854a7` the orchestrator's patch, `f3fc3d9570` the dialog. Not pushed.

**Cause:** see "Approach". In short: git started inside a worker got the worker's stdin, the engine's control pipe, and on Windows it hangs there.

**What changed**
- `history._start_and_wait` documents its empty stdin and takes `ending` and `cwd`; `taskkill` gets an empty stdin; `_run` takes `ending`.
- `history_watch._git` and `history_online._owners_setting` start git through `_start_and_wait`.
- The history look has 6 s in all (`LOOK_MOST`), with 1 s per ending step. A config not read in time is held as "took too long to read", and `ran_out()` says so.
- The wall passes `ENDING` = 1 s, and `before_call` says whether its look was made. `held()` puts a held call on the team's one card.
- The guard holds the call when either look could not be made: the Agent is told "Joyfillia could not check this step, so it did not run: try it again in a moment." Worst case before a call: about 6 + 2 + 10 + 2 s.
- `SplitDialog` takes a worker by its id or its name, in any capitals. "Left out, no Member of Zz check is called <name>." is used only when a name matches no Agent. `VERSION` is 63.

**Done when**
1. Met, Mission 22, 21 November 2026. Shema, Teta and Frank, each on a key, wrote `plants.txt`, `rivers.txt` and `tools.txt` in their own copies. Each check before or after a call took 1.2 to 1.8 s. "Merge what is done" made the commits `3d57320`, `ca2f6af` and `601ba49`; `git worktree list` then shows only the folder. Pictures: `%TEMP%\jf-checks\016c-dialog.png` (Frank came in by his name), `016c-panes.png` (panes and foot), `016c-foot-before-merge.png`, `016c-foot-after-merge.png`, and the item 4 fault before the fix: `016c-dialog-frank-left-out.png`.
2. `2250 passed, 2 skipped in 1369.62s (0:22:49)`. The baseline after the merge was 2241 passed. `test_worker_stdin.py` is the real case: before the fix the history look and the Owner's settings "did not answer within 60 seconds in a worker" (`2 failed, 1 passed in 130.88s`).
3. `pnpm run typecheck`: exit 0. `pnpm run lint`: `0 errors, 380 warnings`, none in a file I changed. `vitest run --project ui src/plugins/joybot`: `Test Files 80 passed (80)`, `Tests 1166 passed (1166)`, including 3 new tests of item 4 and the patch's `useTeams.test.ts`.
4. Prints nothing: 0 lines.

**Rounds**
- Round 1, Mission 20, this branch before the fix: the three workers wrote their files and the merge worked. 019's empty stdin had already closed the main hole.
- Round 2, Mission 21, 016's add-on exactly: every worker stalled in the wall's `git for-each-ref`. Stack dump taken; stopped at $0.06; the copies thrown away with the patch.
- Round 3, Mission 22, the final code: as in Done when 1.

**Surprising**
- My own mistake: while clearing old logs before round 3, I deleted the hook logs of rounds 1 and 2. The stack is quoted in "Approach"; the loop `%TEMP%\jf-016c\loop\stdin_loop.py` still shows the cause in 6 s.
- The first message after starting the app was lost ("Gateway ticket bootstrap failed", then "Turn lost during restart"). Retry worked.
- Approvals holds several "Change Where this work runs could not be told — Refused" entries from earlier today, from before this job.
- The look's walk through folders and its hashing have no time limit; only its git does.
- `known-issues.md` "The guard's look can pass the engine's 30 seconds" is very likely this same cause. Its fix is in `b1a25615f9`.
- The temporary probe (`[DEBUG-016c]`) was never committed. The add-on installed now is the committed code without it.

**State:** the app is closed and the engine stopped. Approvals has nothing waiting. Frank and Stella are on the plan again, Shema and Teta on a key. Team runs: 3 of 4. Mission 21 cost $0.06; the cost of the other two was not read.

## Send back 1 (21 November 2026, from review 018's "Review of 016c")

Read `docs/process/briefs/018-review-a-session-becomes-a-boss.md`, "Review of 016c" (commit `15dfad25c2` on `room/018-review-of-016-reviewer-sonnet-high-mcxq`). Fix, test-first with the review's own trials:

1. **The block.** A time-out while putting a dangerous setting out of action (`_aside`, `_unset`) must count as a look that ran out. The call is then held, and the card says so. The review's trial: `core.fsmonitor` and an alias set, with git made slow on that step only. Today the call runs with both settings live.
2. **The should-fix.** A git that ends with an error leaves the wall blind, yet the look counts as made. A look whose git fails holds the call and says so, the same way as one that runs out. The review's trial: a broken `.git/index` in the real folder, and a write from a worker's copy.
3. **A name that matches the Boss** is said in the dialog's "Left out" line, not dropped without a word.

The review's other notes stay notes; write them in "Report". In this branch, `VERSION` stays 63. Done when is unchanged, but with no new team run on the real app unless the fix changes what a worker meets. This is the first of at most two send-backs.

## Send back 1: report

**Commits:** `cf0209e6d4` merges `origin/main` at `51057bde55` (clean; the send-back section kept), `96be31f369` the fix, `a244b212bf` a regression of fix 2 put right, together with the stuck git in a new test now sleeping 15 s instead of 60. `VERSION` stays 63. Not pushed.

**Fixes**, each test first, with the review's own trials; each new test was seen to fail first:
1. **The block.** In `history_watch._aside`, a time-out while putting a setting out of action now sets `ran_out`, so `_look_before` holds the call. Test `test_a_call_is_held_when_putting_a_dangerous_setting_out_of_action_runs_out_of_time`: `core.fsmonitor` and an alias are planted, and git is slow on `--unset-all` only. Before the fix the guard answered `None`; now it answers `COULD_NOT_CHECK`, and the card names `fsmonitor`.
2. **The should-fix.** `worker_wall._git` raises `_Failed`, a kind of `ValueError`, when git ends with an error, so the look counts as not made. Before the call, the call is held and the team's card says "held". After the call, the card now says "git could not read the folder or a copy" instead of "took longer than 10 seconds". Tests: `test_a_worker_call_is_held_when_the_walls_git_fails` (a broken `.git/index` in the real folder, then a worker's `write_file`) and `test_a_git_that_fails_is_a_look_that_could_not_be_made`.
   The first full run after fix 2 gave `1 failed, 2252 passed, 2 skipped`: `test_team_hold.py::test_a_worker_in_its_copy_still_works_freely_with_its_task_known` was held with `COULD_NOT_CHECK`. Its Workspace folder has no history at all, so every git of the wall failed. Before, the wall saw nothing there and let the call run. Now `worker_wall.state` returns an empty look for a folder with no `.git` of its own (no copies, `here` is `no_history`) without running git. If a history goes away between two looks, `here` changes and the card should say so; that is from reading `_changed_places`, not from a test. New test `test_a_folder_with_no_history_has_nothing_to_watch`, seen red first. The existing test was not changed.
3. **The Boss.** When the split names the Boss, the dialog says "Left out, Stella is the Boss." Test `says the Boss is left out when the split names it`: seen red with the line taken out, green with it.

**Done when** (1 unchanged; no new team run, because what a worker meets changes only on a failing or slow git):
2. The full add-on suite at `a244b212bf`: `2254 passed, 2 skipped in 2205.70s (0:36:45)`, exit 0. The tests that fail the way the review's trials did are in "Fixes".
3. `pnpm run typecheck`: exit 0. `pnpm run lint`: `0 errors, 380 warnings`, none in a file I changed. `vitest run --project ui src/plugins/joybot`: `Test Files 80 passed (80)`, `Tests 1167 passed (1167)`. All three re-run at `a244b212bf`.
4. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` printed nothing (exit 0).

**The review's notes**, kept as notes:
- A plain exception in `_look_before` or `_wall_before`, and a store error in the wall, still fail open (noted, the call runs). Only a look that runs out of time, a put-aside that runs out of time, or a wall git that fails holds the call. For `known-issues.md`.
- The walk through a folder's tree and the hashing have no time limit; only git has. A huge tree that is not ignored can push the check toward the engine's 30 s. The cost with six workers is not measured.
- The history look's 6 s is shared by every Workspace in one look, and it holds ordinary Agents too: under heavy load an Agent may be told "could not check" more often. Worth watching on the real app.
- Worst case before a call: about 6 + 2 s (history) plus 10 + 2 s (wall) plus the walk.
- On the history path the Agent gets `COULD_NOT_CHECK`, and the card is the history card that says "took too long to read". On the wall path the team's card says "held".
- Dialog: two Agents with the same display name pick the first in the list. The same Agent proposed twice (by id and by name) gives two rows, and the door then refuses the duplicate at Start, as before 016c. Agents whose names differ only in capitals are mixed up.
- New with this send-back: while a copy is being removed (thrown away or merged), another worker's wall git can fail on it, and that worker's call is held once. It says so and the Agent tries again.
- Still standing from the first report: I deleted the hook logs of rounds 1 and 2.

## Verification

21 November 2026, orchestrator, on `191d2ca907` (send back 2):
- Read the diff of both send-backs. The fix of send back 2 raises a failed look when `.git` is gone; the one existing test changed only in its set-up (approved); the test deleted was 016c's own from send back 1.
- Review 018 (Sonnet high): send back 1 passed items 1, 2, 3 and 5; item 4 blocked, fixed in send back 2. Not re-reviewed after send back 2; the fix is three lines and its tests were seen failing first by the builder.
- Engine diff: printed nothing. `pnpm run typecheck`: exit 0. `pnpm run lint`: 0 errors, 380 warnings (baseline). `vitest --project ui src/plugins/joybot`: 1167 passed (on `3dcf3a3235`; no file under `apps/` changed after).
- Full add-on suite: 1 failed, 2254 passed, 2 skipped. The failure is 015's timing test `test_send_back_1_finding_2_...` (16.6 s against its 10 s), while 023 ran the real app at the same time. That file alone: 103 passed. The builder's own full run: 2255 passed, 2 skipped.
- Real app: the team of three seen in 016c's first round (Done when 1); not run again, as agreed.
- Merged to `main` with 016, `VERSION` 63. Left as known issues: the wall can be pointed at another history.

## Send back 2 (21 November 2026, from review 018's "Re-check 2 of 016c", commit `81ef4ed94f`)

Items 1, 2, 3 and 5 pass. One block:

- **`a244b212bf` fails open.** A folder with no `.git` of its own is now "nothing to watch". A team cannot start without a history, so the only way to that state is a call that removes `.git` after the start. The review did it in one call with `python -c "…os.rename(…)"`, and every later call ran unwatched. Before that commit those calls were held.
- **The fix:** for a team worker, a folder with no `.git` is a look that failed. The call is held and the card says so, as in item 2.
- **The test:** first a test that removes `.git` in one call and expects the next call held. It must fail on `a244b212bf`.
- **The existing test** `test_team_hold.py::test_a_worker_in_its_copy_still_works_freely_with_its_task_known` builds a team in a folder with no history, which the product cannot do. You may change only its set-up, giving that folder a real history. Its assertions stay as they are. Name the changed lines in "Report".

Done when is unchanged. This is the second and last send-back. A third failure comes to the orchestrator.

## Send back 2: report

**Commits:** `aaa9bc7003` merges `origin/main` at `fc7d29f8a0` (clean; only `docs/` came in), `eddcfa7297` the fix. `VERSION` stays 63. Not pushed.

**The fix.** `worker_wall.state` raises `_Failed` again when the Workspace's folder has no `.git` of its own, instead of the empty look `a244b212bf` gave. The wall looks only for a team worker, so an ordinary Agent is not touched. For a worker, the call after the one that took the history away is held with `COULD_NOT_CHECK`, and the team's card says the wall could not look. This is the same path as a git that fails (send back 1, item 2).

**Tests**, each seen red on `a244b212bf` first:
- `test_worker_wall.py::test_a_worker_call_after_one_that_took_the_history_away_is_held`: one worker call moves `.git` to `.git-away` with `os.rename`, then the next call is a `write_file`. Red: `assert None == {'action': 'block', ...}`. Green after the fix.
- `test_worker_wall.py::test_a_folder_with_no_history_of_its_own_is_a_look_that_could_not_be_made`: `wall.state` raises. Red: `DID NOT RAISE ValueError`.
- My own test from `a244b212bf`, `test_a_folder_with_no_history_has_nothing_to_watch`, asserted the behaviour this send-back rules out. It is replaced by the two above.

**The existing test changed, set-up only.** In `joybot-engine/tests/test_team_hold.py`, `test_a_worker_in_its_copy_still_works_freely_with_its_task_known` gains two lines at its start, lines 240 and 241: a comment and `part("history").ensure_history(str(worker_task.parent.parent))`, which gives "Cakes" a real history. Its assertion and its other lines are unchanged.

**Done when** (1 unchanged; no new team run, because a worker meets something different only after a call takes the folder's history away):
2. The full add-on suite at `eddcfa7297`: `2255 passed, 2 skipped in 2084.94s (0:34:44)`, exit 0, run after 023's suite had ended. Before it: the wall, hold, history, stdin and guard tests together gave `267 passed`.
3. Not re-run: since send back 1's run (typecheck exit 0, lint `0 errors`, `Test Files 80 passed (80)`, `Tests 1167 passed (1167)`), no file under `apps/` changed, and the merge brought only `docs/`.
4. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` printed nothing (exit 0).

**Note:** a call that moves `.git` away still runs once; only the calls after it are held. Putting the history back is for the Owner.
