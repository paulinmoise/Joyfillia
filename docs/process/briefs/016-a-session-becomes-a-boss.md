# 016: a Session becomes a Boss (stage 3, phase 4)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. Workers run in copies of the Owner's folder, and merging writes into it
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** yes. This phase is large. Your approach cuts it into thin slices that each work end to end, and says which slices you build in this job and which you propose as later briefs.

## Goal

In any Session, the Owner asks for workers. The dialog of JF-12 opens, filled in with the Agent's proposed split, and starts a Mission:

- The Session's Agent is the Boss.
- Each worker's Task runs in its own copy of the Workspace's folder, made by `history_copies.py`.
- The Session is marked BOSS, with its workers folded under it, and each worker has one terminal pane, as on JF-02.
- "Merge what is done" brings each finished copy back one at a time. A clash shows the yellow card, as drawn.

## Read first

- `docs/plan/stage-3-design.md`, items 1, 2, 4 and 8, and `docs/plan/stage-3-plan.md`, "Phase 4"
- `design/screens/JF-12-set-up-a-team.png` and `JF-02-team-terminal.png`: approved and locked; match them
- `docs/engineering/stage-3-ground.md`:
  - section 2: Missions today
  - section 4: the task board
  - section 7: a worker on a plan
- `joybot-engine/addon/joybot/board.py`, line 120: a Mission Task runs in `scratch` today
- `joybot-engine/addon/joybot/history_copies.py`, whole: make, list, merge and throw away a copy. Read its brief's "Report" and review 013 for what it refuses, and why
- `apps/desktop/src/plugins/joybot/screens/Mission.tsx` with its test, and the Sessions list in `shell/Sessions.tsx`
- `docs/process/briefs/011-history-check-after-a-turn.md`: copies under `.worktrees/` are watched; a worker's copy must not raise a card by itself
- `design/README.md` "Rules for a new screen", `ui/tokens.css`, `docs/GLOSSARY.md`

## In scope

- The add-on: `board.py`, Mission code, new doors, and their tests
- The plugin: the dialog, the Session list's BOSS marking and folding, the terminal panes, "Merge what is done", the clash card, their words and tests
- `joybot-engine/addon/joybot/VERSION`: raise it to 62 (015 takes 61)
- "Approach" and "Report" in this file

Your approach names every file. Anything outside the plugin, the add-on or the files named here: stop and ask.

## Not in scope

- Phase 5 (reports and the Boss acting on them), phase 6 (a Mission's Budget, problems to the Chief of Staff) and phase 8 (a Session on its own copy). The dialog shows the Budget field as drawn, but it is kept and shown only: phase 6 makes it count. Say so on the screen honestly, or leave the field out; your choice in the approach.
- `history_copies.py`'s rules: use them. If a door is missing, stop and report.
- The engine's folders, the engine's app outside the plugin (each edit there needs a `JOYBOT:` comment and my yes).
- Existing tests: add, do not change.
- CI config, lint and type rules, the locked drawings.

## Constraints

- **Nothing starts without the Owner's press of "Start N workers".** The Agent's proposal only fills the dialog.
- **One copy per worker**, named from the Mission and the worker. A worker reads and changes only its copy, and the guard's hold on the folder still covers it.
- **Merge what is done** merges finished copies one at a time, through `history_copies`:
  - It stops at the first clash, with the yellow card ("Keep the …", "Show me both").
  - A copy with unmerged work is never thrown away without the Owner's "Throw this away" and yes.
- **Each worker's program and effort** come from the dialog's row: "On your plan" or "On a key", and how hard it thinks. Use the existing ways the plugin sets them.
- **The terminal panes** show each worker's commands, read-only, one pane each.
- **Nothing on sample data.** A Workspace whose folder has no history is told to start one first, in Save and share's words.
- No new dependency. No other product named.
- **Set up first,** in PowerShell, from your worktree's root:
  1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
  2. Put Git's bash first on the PATH.
  3. `. .\activate.ps1`
  4. `pnpm install --frozen-lockfile`

  Other workers run tests on this computer: never run the full `test:ui`.

## Threat note

What could go wrong:

- A worker's Task runs in the real folder, or in another worker's copy.
- A worker's copy lies outside the Workspace's folder.
- Workers start without the Owner's press.
- "Merge what is done" merges an unfinished copy, or keeps going past a clash.
- A copy with work is removed.
- The history check (011) holds the copies' own normal files, and so blocks every worker with cards.

The tests must show that none of these happens.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`, `agent-skills:planning-and-task-breakdown`

## Done when

For the slices this job builds, as agreed in the approach:

1. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests -q -p no:cacheprovider` passes: what `main` has, plus yours, with a test for each line of the threat note that your slices touch.
2. From `apps/desktop`:
   - `pnpm run typecheck` passes.
   - `pnpm run lint` shows no error.
   - `pnpm exec vitest run --project ui src/plugins/joybot` passes, with tests of the dialog and the list.
3. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

The look and the end-to-end run on the real app are checked by the orchestrator: three workers, three copies, each changing only its own, and "Merge what is done" bringing all three in. Pictures go beside JF-02 and JF-12.

## Stop and report if

- the same error or failed check comes a second time
- the approach has to change
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

Builder, Opus 5.5 high, 21 November 2026. Written after reading everything under "Read first", the engine's board (`kanban_db.create_task`, `resolve_workspace`, `gateway/session_kanban.py`) and the guard's hold (`folder.outside`). Nothing built yet.

### What I found that shapes it

1. **A Task can run in a Joyfillia copy as it is.** The board's kind `dir` with an absolute `workspace_path` runs the Task with that folder as its working folder (`kanban_db_workspace.py:812`, `session_kanban.py` `chdir`). Kind `worktree` would make the engine's own copy on a `wt/` branch, so I use `dir`, pointed at the copy `history_copies.make_copy` made. A Task can also carry its own `reasoning_effort` (`kanban_db.py:629`), so "how hard it thinks" is per worker.
2. **"On your plan / On a key" is the Agent's own setting** (`PUT /agents/{id}/thinks`, the chip under the message box). There is no per-Task program. So an Agent is at most one worker in a team, and the dialog sets the program the existing way, before starting.
3. **The hold does not narrow to a copy today.** Work in `.worktrees/x` counts as work in the Workspace's folder, so a worker could write the real folder or another copy without being asked. That is threat line 1. `folder.outside` must hold work that runs inside `<folder>/.worktrees/<name>` to that copy.
4. **The history check (011) looks only at hooks, settings and pointers**, not ordinary files, so a worker's file changes raise no card. Making a copy adds `.git/worktrees/<id>`; the copy doors do not call `history_watch.taken_in` today. The team door will, right after it makes the copies.
5. **"Keep the price list" needs a door `history_copies` does not have.** 010's report left it for phase 4. The brief says: if a door is missing, stop and report. **I ask for a yes to add one function:** `history_copies.keep_folders_version(folder, name, paths)`. It writes the folder's last-saved version of each clashing path into the copy (or removes it there, if the folder removed it), then saves the copy, so the next merge of that copy is clean on those paths. It uses the module's own rules: `_copy`, `one_at_a_time`, `leads_outside`, `_refuse_unsafe_settings`; only paths the clash named; never touches the folder. "Keep the worker's version" is not offered: it needs a merge inside the copy, which is a bigger door. The card offers "Keep the folder's …" and "Show me both", as drawn.
6. **A worker's commands are in its Task's own conversation**, kept by the engine in that Agent's store (`session_kanban.run_task`), not in the worker log. The plugin can reach only its own add-on doors, so the add-on would have to read another Agent's transcript through the engine's session store: a second import of engine internals, never tried. **I propose that as a later brief (016b).** In this job each worker's pane shows its state, its copy and its summary; the Boss's pane shows the Boss's own commands, which exist today.

### Choices

- **A team is a Mission with no Review Task.** Its Boss is the Session's Agent, `lead_session` is the Session, each worker is one Task. `missions.state_of` already treats a Mission with no Review as `for_owner` when every Task is done. No paid call is made at start: the dialog is the Plan.
- **Copy name:** `mission-<number>-<worker's position>`, e.g. `mission-12-1`.
- **The proposal.** The Agent writes its split in a fixed layout, which the add-on teaches every Agent in one short paragraph of its system block (about 80 tokens a turn). It works on a key and on the plan, with no tool:
  ```
  WORKERS: <the job in one line>
  WORKER: <Agent id> | <its job in a few words> | quickly / it through / hard
  ```
  When the Session's own Agent ends a reply with that layout, the dialog opens by itself, filled in, once per reply. Nothing starts until "Start N workers" is pressed. No new card is drawn for it.
- **The dialog, honestly.** Phase 5 and 6 are not built, so I leave out the "acts on reports by itself" row, the line "Each one reports to … when it is done" and the Budget field. The sub-line's last sentence becomes "You bring each one back with Merge what is done." Everything else is as drawn. "Add a worker" offers the Workspace's Members who are not yet in the dialog, never the Boss. 1 to 6 workers.
- **Unsaved changes in the folder:** the dialog says "Your folder has changes that are not saved. Starting saves them first, so every worker starts from them." The press passes the line "Saved before the workers started". **No history:** the dialog says Save and share's own words ("This folder has no history yet." / "Start keeping its history" in the Files tool) and the Start button is off.
- **Where the clash card goes:** above the Boss Session's message box (the composer's top area). In the drawing it sits in the conversation; the plugin has no place inside the engine's transcript.
- **A team Mission ends** when every worker is merged or thrown away: it is marked finished, with no email brief. Its Mission page shows the workers and no Accept / Send back.
- **Ledger ruling 310** says "the phase 4 screen shows" copies that are kept. So the pane of a worker that is stopped, failed, or merged but kept for ignored files, shows "Throw this away", then an inline yes ("Throw away Frank's work? It cannot be brought back." / "Yes, throw it away" / "Keep it"). No browser dialog.
- **Workers are told** in their Task: work only in your copy at `<path>`, do not run git (Joyfillia saves and merges your work), finish with `kanban_complete`, naming the files you changed. A git command that writes the history would otherwise put an Approval card in front of the Owner.

### Slices

Each slice: failing tests first, seen failing, then the code, then the fast loop.

**S1. A team starts, each worker in its own copy** (add-on and dialog; the first slice that works end to end).
- `POST /teams` with `{workspace_id, session_id, lead, sentence, workers: [{agent, job, effort}], line?}`. It checks everything first. Then it opens the Mission, makes one copy per worker (the first with `line` when there are unsaved changes), calls `taken_in`, and puts one `dir` Task per worker on the board with its effort.
- If anything fails part-way: the board's Tasks are stopped, the fresh copies are removed through `merge_copy` (a copy with no work merges as nothing and is removed), and the Mission is stopped. Nothing is left that runs.
- The hold narrows to the copy the work runs in.
- Plugin: the proposal parser, the dialog of JF-12, opened by a proposal, with "On your plan / On a key" set through the existing door.
- Tests, by threat line:
  - Workers start without the press: the proposal alone calls no door; the door refuses without workers from the dialog.
  - A Task runs in the real folder or another copy: each Task's `workspace_path` is its own copy; a worker's write to the folder or to another copy is "outside" and asks.
  - A copy outside the folder: every path is under `<folder>/.worktrees/`, resolved.
  - The history check holds copies: making three copies and a worker's file changes in one raise no history card.
  - Plus a board check: with a temporary board, the engine's own `resolve_workspace` gives the copy.

**S2. The BOSS mark and the workers folded under it.**
- `GET /missions` lines carry `team: {boss_session, workers: [{position, agent, title, status, copy_ended}]}` for team Missions only.
- `Sessions.tsx` marks that Session BOSS, with its workers under it as on JF-02: face, job, and a status of working dot, done tick or "!". A worker's row opens the Terminal tool.

**S3. The team's Terminal panel and "Merge what is done."**
- When the open Session is a BOSS, the Terminal tool shows the Boss's pane ("main folder", its own commands) and one pane per worker ("its own copy", "Merged" or "Needs you"), with the foot of JF-02: "3 workers in this team.", "1 merged · 1 needs you", "Merge what is done".
- `POST /teams/{id}/merge` merges, one at a time through `merge_copy`, every worker whose Task is done and not yet merged, with the line "Work of <name>: <job>". It skips the others and stops at the first clash.
- Tests: an unfinished copy is never merged; after a clash nothing more is merged and the folder is as it was; a merged copy is marked and removed by `merge_copy` itself.

**S4. The clash card** (needs the yes in point 5).
- The yellow card: "<Worker> needs you before its work is merged", the clashing files named, "Keep the folder's <file>" (or "…versions" for several) and "Show me both", which shows the two versions side by side from the clash answer.
- `POST /teams/{id}/keep-folders` runs `keep_folders_version`; the Owner then presses Merge what is done again.
- Tests: keeping writes only inside that copy, refuses a path the clash did not name, a link out, or a copy that is not the worker's; the folder is untouched.

**S5. "Throw this away"** for a worker that is stopped, failed, or merged but kept.
- `POST /teams/{id}/throw-away` with `{position, yes}` goes through `history_copies.throw_away`, and only when that worker's Task is not running.
- Tests: refused without `yes: true`; refused while the Task runs; stopping a team Mission removes no copy.

**Proposed later briefs.** 016b: each worker's commands in its pane, read from its Task's own conversation (point 6). Phases 5, 6 and 8 as planned.

### Files

- **Add-on:**
  - `teams.py` (new: the team rules, the worker's Task text, the copy name, the efforts)
  - `board.py` (`create_team`: `dir` on the copy, effort, no Review)
  - `mission_books.py` (start a team, mark a copy merged or thrown away, close a team)
  - `store.py` (one migration: `mission_tasks` gains `copy` and `copy_ended`)
  - `folder.py` (the hold narrows to a copy)
  - `history_copies.py` (only `keep_folders_version`, if approved)
  - `dashboard/plugin_api.py` (the four `/teams` doors, team fields on Mission lines and pages)
  - `__init__.py` (the layout paragraph in the system block)
  - `VERSION` (62)
- **Add-on tests, all new files:** `tests/test_teams.py`, `tests/test_team_api.py`, `tests/test_team_hold.py`.
- **Plugin**, under `apps/desktop/src/plugins/joybot/`:
  - `team/proposal.ts`, `team/api.ts`, `team/BossStrip.tsx` (opens the dialog on a proposal; the clash card)
  - `screens/SplitDialog.tsx`
  - `shell/Sessions.tsx`, `shell/TeamPanes.tsx`, `shell/ToolPanel.tsx`
  - `screens/Mission.tsx`, `missions/api.ts`, `missions/model.ts`
  - `i18n/en/team.ts` and the i18n index
  - `plugin.tsx` (registers the strip above the message box)
- **Plugin tests, all new files:**
  - `team/proposal.test.ts`, `team/api.test.ts`, `team/BossStrip.test.tsx`
  - `screens/SplitDialog.test.tsx`, `screens/MissionTeam.test.tsx`
  - `shell/SessionsTeam.test.tsx`, `shell/TeamPanes.test.tsx`
- **This brief:** "Approach" and "Report".

Nothing outside the plugin, the add-on and this brief. No dependency.

### Risks

- **A board Task on the plan's program, in a copy, was never run** (ground section 7). The tests prove the folder it gets, not that the plan's program honours it or its effort. That is for the orchestrator's real-app run; I cannot start the real app from this worktree without replacing the running engine.
- The narrower hold also covers the engine's own copies under `.worktrees/`. It is stricter, never looser.
- A worker that runs git anyway meets an Approval card. The Task text tells it not to.
- The dialog opening by itself could surprise. It opens only for the open Session's own Agent, once per reply, and only for the exact layout.

### The check

"Done when" 1 to 3 as written, then the fast loop. The add-on's tests run once at the end of each slice, never two runs at once.

## Report

Built the five slices as approved. Commits: S1 `a9ac2126e6` (start from the press, a copy per worker, the hold narrowed to a copy), S2 `e5cf7ba113` (BOSS mark, workers folded under it), S3 `a34b01882c` (team panes, `POST /teams/{id}/merge`), S4 `cd7660ce43` (clash card, `keep_folders_version`, `POST /teams/{id}/keep-folders`), S5 `3e6d1bc002` (`POST /teams/{id}/throw-away`, the inline yes; a team's Mission page has no Accept or Send back), plus fix `204f126c81`. VERSION 62.

Fix: the first full pytest run failed one test, `test_store.py::test_a_store_from_before_folders_gains_them…` (`duplicate column name: copy`). Commit `da2b8b7a44` says migrations after 11 must survive a store put back to version 10. Migration 13 now adds each column only when it is missing (`_NewColumn` in `store.py`), and a new test covers both cases.

Done when, run on 21 November 2026, last lines of the real output:
1. pytest joybot-engine/tests (after the fix): `2036 passed, 2 skipped in 722.14s (0:12:02)`.
2. typecheck: `tsc -p . --noEmit && … electron-builder.config.cjs`, no error printed. lint: `✖ 380 problems (0 errors, 380 warnings)`, the same count as before S2. vitest src/plugins/joybot: `Test Files 78 passed (78)`, `Tests 1132 passed (1132)`.
3. The engine diff printed nothing.

Threat note, one test each: the copy and the hold (`test_the_engine_runs_each_workers_task_in_its_copy…`, `test_team_hold.py`: no write to the folder or another copy without a card), copies inside the folder, nothing starts without Start (`SplitDialog.test.tsx`, only `POST /teams` starts), an unfinished copy is never merged and a clash stops the merge, stopping keeps every copy and throwing away needs `yes: true`, no history card for the copies.

Outside the approach's file list (please check):
- `team/useTeams.ts`: one shared poll of the Missions list. `Sessions.tsx` cannot use `useMissions` without a QueryClient, which the existing Sessions and Sidebar tests do not give.
- `team/clash.ts`: the last clash, shared by the panes and the card.
- `shell/Sidebar.tsx`: passes the team to ToolPanel.
- One `describe` added at the end of `ToolPanel.test.tsx`. No existing test line changed.
- `history_copies.merge_copy`: its merge-tree call moved into `_merge_tree`, shared with `keep_folders_version`. All 62 tests in `test_history_copies.py` still pass.

Choices to check:
- Throw away is allowed only when the board says the worker is done, failed or stopped. That is stricter than "not running", because a ready Task could start in a removed copy.
- The pane offers "Throw this away" only for failed or stopped workers. A copy merged but kept for ignored files can be thrown away through the door, but the team data does not say it was kept: the merge's note does.
- A merge refused after some copies merged returns `refused` along with what was merged.

Not seen red before the code: `proposal.ts` and `team/api.ts` (S1), `TeamPanes.test.tsx` (written with the module), the S4 add-on tests. All other new tests failed first.

Not run: the real app, `test:ui` (forbidden here), build. Not tried: whether merging also needs `taken_in`. Merging does not call it, because it adds no hook or setting.

Left for later as agreed: each worker's own commands (016b), the drawing's "New terminal" button, and the Boss switch.

### Send back 1 (21 November 2026, from review 018)

Read `docs/process/briefs/018-review-a-session-becomes-a-boss.md`, "Report". Fix, test-first with the review's own trials:

1. **Finding 1, the reader.** For work running in a copy, a git command is held when any of these points outside its own copy:
   - `-C`, `--work-tree`, `--git-dir`, `GIT_DIR` or `GIT_WORK_TREE`
   - `git worktree` in any form
   - `git branch` with `-f`, `-d`, `-D` or `-m`
   - `git update-ref`
   - `git push` to `.` or to a local path

   Every one of the review's examples is held.
2. **Finding 1, the wall** (ledger, 21 November 2026). Before and after each tool call of work running in a copy, Joyfillia notes:
   - the Workspace folder's own state, leaving out `.worktrees/`: what `git status --porcelain` says, and `HEAD` and the branch tips
   - each other copy's state, the same way

   If any of these changed during the call, one card on Approvals says "A worker changed something outside its own copy", with what and where, in the same way as the history check's cards. Nothing is undone by itself.

   A test for each, including `python -c "open('<folder>/x','w')"`, which the reader cannot see.
3. **Finding 2.** Both sides of every comparison between a path and a Workspace's folder or a copy are resolved first. That covers a junction, a link, a `subst` drive, a mapped drive and a short name. A test with the review's junction trial.
4. **Finding 3.** At a team's start, the history check takes in only `.git/worktrees/*` that this start made, and only after a look has run. A test with the review's planted hook.
5. **Finding 4.**
   - The Mission's sentence is shown in the dialog, editable, and cut to 200 characters.
   - A Task's text is built only from what the Owner saw and could change.
6. **Finding 5.** A worker's call whose base cannot be found is held, never let through. A test with no base.
7. **Finding 6.** A copy kept after a merge, because it held ignored files, is shown in its worker's pane, with the files named and "Throw this away" (ruling of 21 November 2026).
8. **Finding 7.** "Keep the folder's version" uses `--literal-pathspecs`, and refuses a worker that has not ended.
9. **Finding 8.**
   - A start that fails never merges. A copy with work is kept and named.
   - "Merge what is done" skips a worker whose copy is gone, with a note, and goes on.
   - A parked worker (`blocked`, `triage`, `scheduled`) cannot be thrown away.

`VERSION` stays 62. Done when is unchanged. This is the first of at most two send-backs. Commit from the activated PowerShell, with Git's bash first on the PATH.

#### Report, send back 1

Merged origin/main in (`2b94d33a9f`). Commits:
- `5a2d5d83b9`: items 1, 3 and 6.
- `1882fc6852`: item 2.
- `d6e9129be0`: items 4 and 5.
- `c65817340d`: items 7, 8 and 9.

VERSION 62.

What each item does:
1. **The reader** (`folder._reaches_out`). For work held to a copy, these are held:
   - `-C`, `--git-dir` or `--work-tree` naming a place outside the copy, and `GIT_DIR` or `GIT_WORK_TREE` naming one
   - `git worktree` in any form, and `git update-ref`
   - `git branch` with `-f`, `-d`, `-D`, `-m`, `-M` or `-c`/`-C`, long forms included
   - `git push` to `.`, `..`, a path, `file:` or a folder that exists

   Each of the review's examples is a case in `test_team_hold.py`. Ordinary git in the copy still runs.
2. **The wall** (new file `worker_wall.py`, called from `guard.before_tool` and `after_tool` for a worker only). It notes:
   - the folder's `git status` files, each with its size and time, leaving out `.worktrees/`
   - `HEAD` and every branch tip except the worker's own
   - each other copy, or that it is gone

   When any of these changed, one "folder" card with the headline, what and where, and "Nothing was undone". It is answered through the history card's door and an answer only closes it. Tests in `test_worker_wall.py` cover the `python -c "open(...,'w')"` trial, a file changed twice, another copy changed or removed, a branch moved, the folder's history moved, a call inside the copy giving no card, and the card answered without undoing anything.
3. **Resolving paths.** Every comparison in `folder.outside` resolves both sides with `_real`: the workspaces, the base, the copy and each named path. Tested with the review's junction trial (`mklink /J`).
4. **The history check at start.** `teams.start` runs `look()` (`history_watch.before`) before it makes anything. It then hands `taken_in` only the `.git/worktrees/<name>` and `.worktrees/<name>` that this start made (`history_watch.taken_in(..., only=)`). The test plants a hook before the start and finds it still reported.
5. **The whole job.** The dialog shows "The whole job", editable and capped at 200 letters, and Start needs it. The add-on refuses a sentence that is empty or over 200 letters after squeezing spaces. A Task's text is built only from that sentence and the jobs the Owner left in the dialog.
6. **No base.** A worker is known from its Mission (`teams.worker_copy`), not from where its work seems to run. Its call is held:
   - when its base is unknown
   - when its base is outside its copy
   - when its Workspace has no folder (`NoCopy`)
   - when reading where it runs fails

   Nothing else changed: other work still fails open on an error, as before.
7. **Kept copies.** The team data gives `kept_files` for a merged copy that is still there (`history_copies.kept_files`). The pane names them, "Its copy was kept for files its history leaves out: …", and offers "Throw this away".
8. **Keep the folder's version.** Refused unless the board says done. `--literal-pathspecs` was already on in `history._run`; a test with a file named `[ab].md` now proves it.
9. **Edge cases.**
   - A failed start never merges: it throws away only a copy with no saves and no unsaved work, and names any copy it kept in its refusal.
   - "Merge what is done" skips a gone copy with the note "…'s copy is no longer there, so its work was not merged." and goes on.
   - `teams.ended()` means done, stopped, or failed because the Task is gone. A parked Task (`blocked`, `triage`, `scheduled`, all read as failed) cannot be thrown away.

Done when, run on 21 November 2026, last lines of the real output:
1. pytest joybot-engine/tests: `2093 passed, 2 skipped in 889.48s (0:14:49)`.
2. typecheck: no error printed. lint: `✖ 380 problems (0 errors, 380 warnings)`, the same count as before. vitest src/plugins/joybot: `Test Files 78 passed (78)`, `Tests 1141 passed (1141)`.
3. The engine diff printed nothing.

Please check:
- The pane still offers "Throw this away" for any failed worker, as before: the existing test for a crashed worker expects it, and existing tests may not change. For a parked Task, which is most failed ones, the door refuses, and the pane shows its sentence: "… is still on this job, or may be set going again. Stop the team first." Hiding the button there would mean changing that test.
- The wall is a second check, after the call. It sees, it does not stop, as the ruling says. A worker program that changes something and puts it back within one call is not seen.
- The wall looks at each call of a worker: `git status` in the folder and in every other copy, before and after. With six workers in a large folder that is slow. It is not measured.
- New file `worker_wall.py`. `history_watch.py` and `history_copies.py` were touched, outside the first file list.
- `test_team_api.py::test_when_the_board_makes_no_tasks…` (from the first round) and the new `test_a_start_that_fails…` fail when run alone (`No module named 'joybot_owner_api'`). The module is loaded by earlier tests in the file, and both pass in the whole-file run and in the full run. This was there before. Not changed, since existing tests may not change.

Not seen red before the code: the add-on's sentence test, the `[ab].md` test (it already passed), and the kept-files test on the add-on side. All the others failed first, including the three screen tests for item 7.

Not run: the real app, `test:ui` (forbidden here), build.

### Send back 2 (21 November 2026, from review 018's re-check). The last

Read `docs/process/briefs/018-review-a-session-becomes-a-boss.md`, "Re-check of send back 1" (commit `53a813120f` on the reviewer's branch, `room/018-review-of-016-reviewer-sonnet-high-mcxq`). Fix, test-first with the review's own trials:

1. **The wall blames no one it cannot know** (ledger, 21 November 2026, the second ruling on the wall).
   - **Where it counts.** A change counts against a worker's call only in two places: the Workspace's folder, and each other copy whose own worker had no call running during that call.
   - **The card's words.** "Something changed outside <worker>'s copy while it worked." Then what changed and where. Then: if it was you or another Agent, nothing needs doing.
   - **The card's look.** It is not the history check's card: no "Hidden history" tag and no history head. Give it its own tag, for example "Outside its copy".
   - **One card per team.** A team has at most one open card from the wall; later changes join it.
   - **A look that takes too long.** The card, or a note, says the wall could not watch that call. It never switches itself off in silence.
   - **Tests:** two workers writing in their own copies at the same time raise no card; the Owner's edit in the folder raises one card, without blame; a slow look says so.
2. **The reader, the rest.** For work running in a copy, these are held:
   - `git -C ~/…` and `git -C $HOME/…`, and every spelling of home the review names
   - `git -c alias.<x>=…` and `git -c core.worktree=…`
   - `git tag`, `git stash` and `git gc` when they would act outside the copy
   - If a short allow-list of `-c` settings is simpler than a deny-list, use it, and say so in the report.
3. **`taken_in`.** It takes in only the copies this start made, from a look taken after they were made. The review's trial is a hook planted between the look and `taken_in`; it must be held.
4. **A Session through a link.** An ordinary Session whose folder is reached through a link or junction is held for a write outside the folder, as it was before this job. Use the review's trial: `HELD` on `e81e01c687`, `FREE` on `ae7540aeca`, and `HELD` again after the fix.
5. **`worker_copy`.** When reading the store fails, the call is held, never let through.
6. **Your two new tests that fail when run alone.** `test_when_the_board_makes_no_tasks…` and `test_a_start_that_fails…` pass when run on their own, by loading what they need themselves. They are your new tests, so changing them is in scope.

**Notes, no work:** the wall cannot see a change and its undoing within one call, ignored files such as `.env`, tags, stash, reflog, or anything outside the folder and its copies. Write this as a known limit in the report.

First merge `origin/main` into your branch, keeping both send-back sections. `VERSION` stays 62. Done when is unchanged. Write "Report, send back 2" below this section. This is the second and last send-back.

#### Report, send back 2

Merged origin/main in (`8e23bf464d`), with both send-back sections kept. VERSION 62.

Commits:
- `963c9af088`: items 2, 4 and 5.
- `871a15e1aa`: items 3 and 6.
- `d125d07ee6`: item 1.
- `ce038aaa9f`: a fix to `963c9af088`. The first full run failed one existing test, `test_folder_history.py::…[Set-Content -LiteralPath:.git/config x]`. My new helper `_place_of` had the same name as the history check's own and replaced it. Mine is now `_git_place`. No other name in the files I touched is defined twice (checked).

What each item does:
1. **The wall blames no one it cannot know** (`worker_wall.py`, rewritten).
   - **Where it counts.** Each worker call marks itself as running in the store's settings (`wall_running:<copy>|<call>`) and notes when it ended (`wall_ended:<copy>`). Every worker's program reads the same store. After a call, a change counts only in the folder itself, and in a copy whose worker had no call running at any time since this call began. A sibling's branch tip is left out the same way.
   - **The card's words.** "Something changed outside Frank's copy while it worked:", then what and where, then "If it was you or another Agent, nothing needs doing." and "Nothing was undone…". The worker's name comes from its own record (`staff.member`); its id stands in when that cannot be read.
   - **The card's look.** `GET /approvals` marks a wall card with `wall: true`, and keeps `hold: true` so it is still answered through the history door, where an answer only closes it. On screen it has its own tag, "Outside its copy", and its own head, "Something changed outside <name>'s copy while it worked". No "Hidden history" tag or head.
   - **One card per team** (`wall_card:<mission>`). Later changes join the open card (`Books.change_waiting_request`). With two workers' calls on it, the headline becomes "Something changed outside the workers' copies while they worked". Once the card is answered, the next change opens a new one. A card tells of its first 20 calls and counts the rest.
   - **A look that takes too long.** All git runs of one look together get at most 10 seconds (`LOOK_MOST`; `history._run` takes a `timeout` now). When a look runs out of time or fails, the team's card says "The wall could not watch one of Frank's calls: looking took longer than 10 seconds."
   - **A call refused before it ran** is not left counted as running (`guard.before_tool` tells the wall to forget it).
   - **Tests** (`test_worker_wall.py`):
     - two workers writing in their own copies at once raise no card
     - a sibling's whole call inside a worker's call is not blamed
     - a change in an idle sibling's copy still counts
     - the Owner's edit gives one card without blame, and a later change joins it
     - a new card after an answer
     - a slow look says so
     - a refused call is forgotten
     - the list marks the card `wall`
     - the cap on calls
     - screen tests in `books/model.test.ts` and `books/api.test.ts` for the tag and head
2. **The reader, the rest** (`folder._reaches_out`, `_shares`).
   - **Home.** `-C`, `--git-dir`, `--work-tree` and a push or fetch target are read with every spelling of home that `_as_path` knows (`~`, `$HOME`, `${HOME}`, `%USERPROFILE%`, `$env:USERPROFILE` and the rest).
   - **`-c` settings.** I chose an allow-list over a deny-list. `-c` passes only for `user.name`, `user.email`, `commit.gpgsign`, `core.quotepath`, `core.autocrlf`, `core.safecrlf`, `core.pager`, `init.defaultbranch`, `merge.conflictstyle`, `color.*` and `advice.*`. Any other `-c`, and `--config-env`, is held.
   - **Shared state.** Held:
     - `git tag` that is not a listing or a check
     - `git stash` except `list`, `show`, `apply` and `create`
     - `git gc`, `prune`, `repack`, `pack-refs`, `replace` and `notes`
     - `git reflog expire` and `git reflog delete`
     - `git remote` changes
     - `git fetch` into a local place, like `push`
   - **Tests.** Each of the review's examples is a case in `REACHING_OUT_TOO`. I moved `git stash` out of my own send-back-1 list of ordinary commands, because a bare `git stash` writes the shared list. In its place: `stash list`, `stash apply`, tag listings, `-c user.name` and `-c color.ui`.
3. **`taken_in`.** It now remembers the earlier look plus only what is under the places this start made, not the whole fresh look. A hook planted between the look and `taken_in` is therefore new to the next look, which holds it. The test plants it from inside `make_copy`.
4. **A Session through a link.** For work that is no worker's, `folder.outside` first checks every path as written, as before this job (`_outside_as_written`), and then as resolved. The review's trial (`Cakes\linkdir` a junction, a write beside the folder) is a test, for `write_file` and `echo >`: HELD.
5. **`worker_copy`.** In `guard._outside_workspace`, a Task counts as a worker until the store has said it is not. A store read that fails holds the call. Tested with `database is locked`.
6. **The two tests.** They now load the doors' board themselves (`doors_board()` in `test_team_api.py`). Each passes when run alone (`1 passed`, both).

Done when, run on 21 November 2026, last lines of the real output:
1. pytest joybot-engine/tests: `2136 passed, 2 skipped in 946.58s (0:15:46)`, after `ce038aaa9f`.
2. typecheck: no error printed. lint: `✖ 380 problems (0 errors, 380 warnings)`, the same count as before. vitest src/plugins/joybot: `Test Files 78 passed (78)`, `Tests 1143 passed (1143)`.
3. The engine diff printed nothing.

Known limits of the wall, as the brief asks. It cannot see:
- a change and its undoing within one call
- an ignored file such as `.env` (`git status` does not list it)
- tags, the list of stashes, or the reflog (it reads only `refs/heads`)
- anything outside the folder and its copies, such as the Owner's home

Also, by the ruling: a worker that writes into a sibling's copy while that sibling is also running goes unseen until the merge.

Please check:
- **The card's buttons.** It still shows the usual Approve and Decline, and both only close it. New words for those buttons would need a drawing.
- **A crashed worker program.** Its running mark stays until two hours have passed (`STALE_S`, like the hand-offs). Until then, changes in its copy are not blamed on others.
- **Store writes.** Every worker call now writes three or four store settings.
- **The reader, still not held:** `git checkout -B`, `git symbolic-ref`, and `git push origin` when that remote is a local path set up earlier. The wall is the second line for these.
- **Files touched outside the earlier list:** `books.py` (`change_waiting_request`), `history.py` (`timeout`), and in the plugin `books/api.ts`, `books/model.ts` and `i18n/en/approvals.ts`.

Not seen red before the code: the cap on calls (written after the cap), and the wording change in my own owner's-edit test, which first expected one worker's name after a second worker joined. All the other new tests failed first.

Not run: the real app, `test:ui` (forbidden here), build.

## Verification

21 November 2026, orchestrator: verified together with 016c, which holds its fixes; see the Verification of `016c-a-team-works-on-the-real-app.md`. Merged to `main` together, `VERSION` 63.
