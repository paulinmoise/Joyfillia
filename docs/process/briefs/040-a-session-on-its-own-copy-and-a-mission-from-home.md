# 040: a Session on its own copy, and a Mission from Home (stage 3, phase 8)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. It runs an Agent in a copy of a Workspace's folder and merges it back
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** yes. Write it under "Approach", commit it, and stop for the orchestrator's yes before any code

## Goal

Stage 3, phase 8, as approved on 21 November 2026 (`docs/plan/stage-3-design.md`, items 5 and 10; `docs/plan/stage-3-plan.md`, phase 8):

- **A Session on its own copy.** Under a new Session's message box a chip offers "In the folder" or "On a copy" (described in the design's table of screens: one more chip beside "On your plan" on the approved drawing of a new Session, `design/screens/JF-07-new-session.png`). On a copy, the Agent tries something without touching the real folder; "Merge into the folder" or "Throw it away" closes it.
- **A Mission from the box on Home.** The box sends to the Chief of Staff as today. When what is asked is a job for a team, the Chief of Staff answers with a card: "This is a job for a team. Start a Mission in <the Workspace>?", with the split proposed. Nothing starts, and nothing is paid for, until the Owner presses it.

The two questions. Today's problem: both are missing. The next change: copies, the hold on a copy, the wall and merging back already exist for a team's workers (`history_copies.py`, `teams.py`, `worker_wall.py`, the guard). A Session on a copy must use the same module and the same hold, as a team of one or as a second caller of the same functions, and not a second way of making and merging copies. The card on Home must reuse the proposal a Session's split already uses (`team/proposal.ts`, `screens/SplitDialog.tsx`), not a second proposal format. Say in the approach which module owns each rule.

## Read first

- `docs/plan/stage-3-design.md` and `stage-3-plan.md` (phases 2, 4 and 8)
- The ledger, 21 November 2026: the rulings on copies, the hold on a worker's copy, the wall, merged copies with ignored files, "Throw this away"
- `docs/process/known-issues.md`: "What the wall for workers does not see", "The engine's tidy-up can archive a copy"
- The add-on: `history_copies.py`, `teams.py`, `worker_wall.py`, `guard.py` (how a worker is held to its copy), `folder.py`, the doors in `dashboard/plugin_api.py`
- The plugin: `chat/NewSession.tsx`, `chat/AsksFirst.tsx`, `sessions.ts`, `send.ts`, `team/` (all of it), `screens/SplitDialog.tsx`, `screens/Home.tsx`, `home.ts`, `shell/SaveAndShare.tsx`
- `design/screens/JF-04-home.png`, `JF-07-new-session.png`, `JF-02-team-terminal.png` (the clash card)
- `docs/process/briefs/010-copies-and-merge.md` and `016-a-session-becomes-a-boss.md`, their "Report"

## Questions the approach must answer

1. How a Session's Agent is made to work in a copy: the Session's folder is the copy from its first message. How the guard holds it there, on a key and on the plan, and what the wall does for it.
2. Where "this Session is on a copy" is kept, what the list and the Session show, and what happens to the copy when the Session is closed, the app is restarted, or the Owner never merges.
3. "Merge into the folder" and its clash: the same card and the same rules as a team's merge. "Throw it away" with the Owner's yes.
4. The chip: its place and words beside the chips already built under the box. Anything not drawn: the smallest thing that follows the built screens.
5. The card on Home: how the Chief of Staff's answer becomes a card (a tool the Chief of Staff calls, as `mission_plan` and the split proposal do, or a marked answer). That nothing starts until the press; what the press opens (the built dialog, filled in) and in which Workspace.
6. Files, slices, tests, the real-app proof. Which files you share with phase 5 (brief 039 runs at the same time in `team/`, `shell/TeamPanes.tsx`, `shell/Sessions.tsx`, `screens/SplitDialog.tsx`).

## In scope

The plugin (`apps/desktop/src/plugins/joybot/`), the add-on and its tests, a store step if one is needed, `VERSION` one above `origin/main`'s (the orchestrator may renumber it at the merge). "Approach" and "Report" in this file.

## Not in scope

- The engine's folders, always. An edit to the engine's app outside the plugin only with a `JOYBOT:` comment, and only if the approach said so.
- The data folder: never read, copied or printed. No token in any output.
- Existing tests: add, do not change. Ask first if one must change.
- The locked drawings.

## Constraints

- The real app, the gateway and the full test suites are the orchestrator's: one user at a time on this computer. Do not start the app or stop the gateway. Run single test files and the joybot vitest project freely; ask before the full add-on suite. The real-app proof (Done when 2 and 3) is run by the orchestrator, or by you when it says so.
- **Set up first** (only after the approach is approved), in PowerShell, from your worktree's root:
  1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
  2. `$env:PATH = "C:\Program Files\Git\bin;" + $env:PATH`
  3. `. .\activate.ps1`
  4. `pnpm install --frozen-lockfile`, then say so in your report: it rewrites the shared commit hook (known issue).
- A test must never print or keep the process environment.

## Threat note

- An Agent on a copy cannot write the real folder, another copy, or the folder's hidden history, any more than a team's worker can.
- A merge never leaves the folder half changed; a clash leaves it byte for byte as before.
- A copy with unmerged work is never removed without the Owner's yes.
- The card on Home is made from an Agent's words: pressing it opens the dialog for the Owner to read and change. It starts nothing by itself, names only Workspaces and Agents that exist, and cannot set a Budget above what the dialog offers.
- The review is done by a different model.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`

## Done when

1. Tests: a Session on a copy leaves the folder's files unchanged until merged; merge and clash behave as for a team; "Throw it away" without the yes is refused; a request on Home that is a job for a team gives the card, and no Mission exists until it is pressed.
2. **On the real app,** a Session on a copy changes a file; the folder is untouched; "Merge into the folder" brings it in. A picture under `%TEMP%\jf-checks\040-*.png`.
3. **On the real app,** a request typed on Home gets the card, and no Mission exists until it is pressed. A picture beside `JF-04-home.png`.
4. From the root: `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests -q -p no:cacheprovider` passes (when the orchestrator gives the turn).
5. From `apps/desktop`: `pnpm run typecheck`, `pnpm run lint` with no new error, `pnpm exec vitest run --project ui src/plugins/joybot` pass.
6. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the only way needs the engine changed
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

Written 23 November 2026 by the worker (Opus 5.5, high). Nothing is built yet.

**Who owns which rule**

| Rule | Owner |
|---|---|
| Making, merging, clash, keeping the folder's version, throwing away a copy | `history_copies.py`, unchanged. A Session is its second caller, as `teams.py` is the first |
| What a Session on a copy may do: its copy's name (`session-<8 hex>`, made by the add-on, never the app), refusing merge or throw-away while its Agent has a call running, the line of the save before a merge | new `joybot-engine/addon/joybot/session_copies.py` (small, like `teams.py`) |
| Which copy a Session's call is held to | `folder.py`: one new pure function beside `held_to`, `session_copy(base, workspaces)`: the copy when the call's folder is `<Workspace folder>/.worktrees/session-*` |
| The hold and the wall on that call | `guard.py` calls the existing `folder.outside(..., held=copy)` and `worker_wall.before_call/after_call` with that copy. `worker_wall.py` gets one change: `_team()` keys a Session copy's card by its copy, so one Session has one card |
| "This Session is on a copy" in the app | `sessions.ts`: `copyOf(cwd, folder)` reads it from the Session's folder, as a Session's Workspace is read today. No store table |
| The split proposed from Home | `team/proposal.ts`: the same layout, one optional line more, `IN: <Workspace name>`. No second format |
| Teaching the Chief of Staff that line | `teams.py`: `HOME_MISSION_BRIEFING`, added in `__init__.py` beside `SPLIT_BRIEFING` for the Chief of Staff (`default`) only |

**1. How the Agent works in a copy.** The chip is only on a new Session (no first message yet). Choosing "On a copy" calls a new door, `POST /sessions/copies/make` (workspace id only). The add-on looks with the history check first, makes the copy with `history_copies.make_copy`, then takes in only what that copy made (`history_watch.taken_in(..., only=...)`), as `teams.start` does. The app then calls the existing `startSession(agent, copyPath, words)` again, so the draft's folder is the copy from the first message; the words already typed are kept. No engine app edit. The guard, for a call with no Task: `folder.session_copy(base, workspaces)` gives the copy; the call goes through `folder.outside(..., held=copy)`, which already holds anything outside the copy, the folder's `.git`, and git that reaches past the copy (`_reaches_out`). The wall runs before and after each call exactly as for a worker (key `session_id:tool_call_id`, already its key). On a key: commands run at Low, and the copy sits inside the folder that already carries the Low label; I will check in a test that a new copy inherits it, and the real-app proof checks it. On the plan: the plan's sandbox writes only to the Session's folder, which is now the copy. Each turn of a Session on a copy gets one line of context from the guard (where `CARRY_ON` is added today): "You work on a copy of the folder at <path>. The folder is not yours. Do not run git: the Owner merges your work."

**2. Where it is kept, and what happens to it.** The Session's own folder says it: the engine keeps the conversation's folder, git keeps the copy (read from git each time). Closing the Session keeps the copy: a copy with unmerged work is never removed without the yes. Opening a closed Session still shows its strip. A restart changes nothing. Never merged: it stays, listed; the engine's 72-hour tidy-up is already a known issue. The Session shows a strip above the message box: "On a copy of <Workspace>'s folder · N changes", with "Merge into the folder" and "Throw it away". The list row: a small "On a copy" note in `shell/Sessions.tsx`. That file is 039's, so I add that note last, after 039 is merged, or leave it out if you say so.

**3. Merge and its clash.** `POST /sessions/copies/merge` takes the workspace id and the copy's name. It accepts only `session-*` names, so it can never touch a team worker's copy (those go through the team doors, which check that the Task has ended). It refuses while the wall counts a call of that copy as running, then calls `merge_copy(folder, name, "Work of <Agent>: <Session title>")`. A clash gives back the same answer; the strip shows the same `ClashCard` (exported from `BossStrip.tsx` with an `onKeep` prop in place of its fixed team call), with "Keep the folder's version" (`POST /sessions/copies/keep-folders`, which calls `keep_folders_version`) and "Show me both". After a clean merge, or after throwing away, the Session is closed with the app's own `host.archiveSession`: it is done and its copy is gone, and its conversation stays readable under closed Sessions. A merged copy kept for ignored files keeps the strip with the add-on's note. "Throw it away" asks "Yes, throw it away" and sends `yes: true`. The add-on refuses anything else, and refuses while a call runs.

**4. The chip.** It goes in `chat/AsksFirst.tsx`, right after the "On your plan" chip, as the design says. It shows only for a draft whose folder is a Workspace's folder, using the same `Chip`. Words: "In the folder" (hint: "Works on <Workspace>'s files") and "On a copy" (hint: "Tries it on a copy. The folder is not touched until you merge"). Note: "Changes not yet saved in the folder are saved first, so the copy starts from them." If making the copy fails, the chip goes back with the add-on's words, like the chip's other failures. Once the first message is sent, there is no chip: the strip says it.

**5. The card on Home.** It is a marked answer, not a tool. A tool call would be a second way to propose; the split already rides on the reply's text (`proposalIn`). The Chief of Staff is taught: "When the Owner asks for a job that needs several Agents, do not start it: end with the WORKERS layout and a line `IN: <Workspace name>`." The Home box sends as today and opens the Chief's conversation. A new `team/MissionCard.tsx` in the composer's top slot shows only in the Chief's own conversation, only when its last finished reply has a proposal whose `IN:` names an existing Workspace (by name, ignoring capitals). Otherwise there is no card. It reads: "This is a job for a team. Start a Mission in <Workspace>?" with the workers listed, a "Set it up" button and "Not now". Nothing is called until the press. The press opens the built `SplitDialog`, filled in, for that Workspace, with the Chief of Staff as Boss. The dialog already drops Agents that do not exist or are not Members, and its Budget is the dialog's own list. Only its "Start N workers" calls `/teams`.

**Choices I made; say if you want them otherwise**

- (a) The Boss of a Mission from Home is the Chief of Staff, and the Boss's conversation is its own conversation, where the Owner asked. Rejected: opening a new Session first, which would cost a turn before the press.
- (b) "On a copy" with unsaved changes saves them first, with the line "Before a Session on a copy", as a team does. Rejected: a copy without them, which would make the later merge refuse until the folder is saved.
- (c) A folder with no history gets one first, said once (ledger, 21 November).

**Slices, test first**

1. Add-on: `session_copies.py` and its four doors. `tests/test_session_copies.py`: a file changed in the copy leaves the folder byte for byte; merge brings it in; two changes to the same lines give the clash and the folder (`git status`, bytes) stays as before; keep-folders, then a clean merge; throw-away without `yes is True` refused; merge and throw-away refused while a call runs; a non-`session-*` name refused at every door.
2. Add-on: guard and wall. Tests in `test_guard.py` style (new file `test_session_hold.py`): a Session call in its copy writing to the folder, another copy or `.git` is held; inside its copy it passes; a change outside it during a call raises the wall's one card; the note is in the turn. `VERSION` 66 → 67.
3. Add-on: the Chief's briefing (`test_session_copies.py` or `test_teams.py` additions: only `default` is taught `IN:`).
4. Plugin: `sessions.ts` `copyOf`, `chat/copies.ts` (the door calls), the chip in `AsksFirst.tsx`, and `chat/OnACopy.tsx` (the strip) in a new composer-top slot in `plugin.tsx`. Tests: `sessions.test.ts`, `chat/OnACopy.test.tsx`, `chat/AsksFirst.test.tsx` additions.
5. Plugin: `proposal.ts` `IN:`, `team/MissionCard.tsx`, its slot. Tests: `proposal.test.ts` additions; `team/MissionCard.test.tsx`: the card appears; `teamApi.start` and the Missions API are not called before the press; the press opens the dialog for the named Workspace; an unknown Workspace gives no card.
6. Fast loop; the engine diff is empty; Done when 2 and 3 run by you (or by me when you say).

**Shared with 039:** `team/BossStrip.tsx` (export `ClashCard`, `onKeep` prop: a few lines), `team/proposal.ts` (one optional field), `plugin.tsx` (two slot rows), `i18n/en/team.ts` and `shell.ts` (new keys at the end), `shell/Sessions.tsx` (the list note, last or not at all). `SplitDialog.tsx` is not touched.

**Risks.** The Low label inherited by a new copy (checked in slice 2 and on the real app). The engine's tidy-up archiving an old copy (known issue, unchanged). Proving the Home card on the real app depends on the Chief really writing `IN:`; the test covers the parsing, the real app covers the model.

## Report

23 November 2026, Opus 5.5 high. Commits `eb713446855` (add-on) and `7251a732a72` (app), on top of the approach `70fb72931f0`. VERSION 67. `pnpm install --frozen-lockfile` was run, which rewrites the shared commit hook (known issue).

**Built.** `session_copies.py` makes, merges, keeps the folder's version, throws away and drops a Session's copy by calling `history_copies`, and refuses while a call is running (`worker_wall.running`). Doors are under `/sessions/copies/`. `folder.session_copy` is the pure path rule. The guard holds a Session to its copy, the wall watches it (one card per copy), and each turn tells the Agent. The chip is in `AsksFirst.tsx`; the strip is `chat/OnACopy.tsx`. `proposal.ts` reads `IN:`, the card is `team/MissionCard.tsx`, and only the Chief of Staff is taught `HOME_MISSION_BRIEFING`.

**Changed from the approach, for a reason.**
- The engine's folder for a Session follows its Agent's `cd`, so a path alone would fail open. A Session is now bound in the store to its copy the first time it is seen working in one, and stays bound (`held_copy`).
- The make door also takes the new Session's folder, so the chip needs no Workspace list and the existing chip tests stay untouched.
- New door `drop-unused`: going back to "In the folder" removes the copy only when nothing in it can be lost and no Session is bound to it.
- `ClashCard` now lives in its own file `team/ClashCard.tsx`, and `startSession` moved to `draft.ts`; `hermes.tsx` re-exports it.

**Checks (run in this session).**
- `pytest test_session_copies.py`: `23 passed in 759.28s`. The tests added later passed when run alone: drop `3 passed`, folder door `1 passed`.
- `pytest test_session_hold.py test_home_mission.py`: `22 passed, 1 failed`. The failure was a bug in my test (the card's detail is a dict); after fixing it, `1 passed`. Point 1: the team door takes the Chief of Staff as Boss from its own conversation, and the copies go in the named Workspace's folder. Point 2: tests cover a fake copy, a junction, other capitals, a trailing dot or space, and a team worker's copy.
- Neighbouring files (guard, team_hold, worker_wall, teams, provider, folder): `258 passed, 1 failed`. The failure was "the folder's history took too long" while I had two test runs going at once. `test_worker_wall.py` run alone: `24 passed`.
- vitest joybot: `Test Files 85 passed (85)`, `Tests 1206 passed (1206)`. typecheck exit 0. lint `0 errors, 380 warnings`, none in my files. Engine diff: prints nothing.

**Not done.**
- The full add-on suite and Done when 2 and 3 on the real app: yours.
- The note in `shell/Sessions.tsx`: 039 is not on `main` (fetched at 19:58), so it was left out and no pull was made.
- The check that a new copy inherits the Low label: the launcher of 031 is not in my base.

**Debt.** The binding writes two settings without a transaction. Two Sessions taking one fresh copy at the same instant could both pass; nobody else knows the copy's name. The owner is `session_copies`; revisit when the store gets a compare-and-set. Copies are still not listed in Save and share.

**Surprising.** The Bash tool here collapses `\\` to `\` inside heredocs. Code containing backslashes was written with the file tools.

**The two questions.** Today's problem: both features exist and are tested. The next change: there is one copy module, one hold and one wall with a second caller, and one proposal layout. A Session's rules live in `session_copies.py` alone.

### Send-back after review 077 (23 November 2026, Opus 5.5)

**Fixed, each with a failing test first.**
1. Fails closed. In `guard._outside_workspace`, if the binding cannot be read, the Session's call is held (`NO_BASE`), the same as a worker's. At the first turn, a Session that starts in a place named like a Session's copy (`session_copies.named_like_one`) and cannot be bound does not run (`COPY_UNKNOWN`). If the store fails for a Session in the folder itself, its turn still runs.
2. Sub-agents. From reading the engine (not edited; a test pins it): `delegate_tool` builds the child with its own Session id and `parent_session_id=parent_sid`. Each of the child's turns passes that parent to `pre_llm_call`. The child's folder starts as its parent's. The guard records child → parent at each turn, first in this program and then in the store (`bind_child`). `held_copy` follows the chain up to 8 levels. A child never takes a copy itself. No new hook was needed, so the pinned list of nine hooks in `test_guard.py` is unchanged.
3. One owner, one write. A Session is bound only at its first turn (`is_first_turn`), and only to an unbound Session's copy it starts in. Tool calls never bind. The binding is one row, `session_copy_of:<copy>` = the Session, written with `INSERT OR IGNORE` on the primary key. The old second setting is gone, and with it my debt. The make door cannot record the Session, because the Session has no id until its first message. Being first at the first turn is what makes it the owner.
4. The strip follows the binding. New read-only door `/sessions/copies/bound` (up to 8 string ids). `OnACopy` asks it with the row's id and key. It stays after the Agent moves out, and it shows nothing for a Session that moved into someone else's copy.
5. Wall card test: seen failing with the session branch of `_team` removed (`1 != 1`), then restored. `chat/copies.test.ts`: seen failing with `yes: true` removed, then restored. Added a test for a Session on the plan.

**My own tests changed.** `test_session_copies.py`: the drop test now binds with `may_bind=True`. `test_session_hold.py`: the guard tests call `first_turn()` first. `OnACopy.test.tsx`: mocks `bound`. Tests written before 040 are untouched.

**Checks (this session, one at a time).** `test_session_hold.py` `34 passed`. `test_session_copies.py` `28 passed`. guard, mission_guard, team_hold, home_mission, folder: `226 passed`. `test_worker_wall.py` `24 passed`. vitest joybot `86 files, 1210 passed`. typecheck exit 0. lint `0 errors, 380 warnings`. Engine diff: prints nothing. ruff check is clean on the Python files I touched.

**New, for you (not fixed).** When the engine compresses a conversation it gives the Session a new id (`conversation_compression.py`, `agent.session_id = child_session_id`). It does not set `_parent_session_id` and fires no hook the add-on uses. After compression a Session on a copy is no longer held to it, and the strip may lose it. A fix could read the engine's session lineage, or bind on `on_session_switch`. It needs its own brief.

**Small leftover.** `sessions.copyOf` is now used only by its test.

### Merge of main (24 November 2026)

`origin/main` at `0d86e459884` was merged in. Three files conflicted:
- `VERSION`: set to 77.
- `__init__.py`: both import lines kept (`library` and `notes` from main, `CHIEF_OF_STAFF` from 040).
- `hermes.tsx`: main's `startSession`, which checks Free's limit, was kept. It now lives in its own `startSession.ts`, unchanged, and `hermes.tsx` re-exports it. The chip imports it from there, because importing `hermes.tsx` pulls in the whole app and the chip's test suites would not load. My copy of `startSession` in `draft.ts` is gone; `draft.ts` is main's again. When Free refuses a Session on a copy, the chip now drops the copy it just made. `CopyChip.test.tsx` has a fake list of Sessions, a fake licence, and a test for that refusal.

`plugin_api.py`, `guard.py`, `folder.py`, `plugin.tsx` and `shell.ts` merged by themselves. 040 adds no store step.

**Checks after the merge.** vitest joybot `106 files, 1343 passed`. typecheck exit 0. eslint on the four app files touched by the merge: clean. pytest session_hold + home_mission + guard `114 passed`. session_copies + worker_wall run together: `51 passed, 1 failed`. The failure was `test_a_siblings_whole_call_inside_a_workers_call_is_not_blamed_on_it`. The merge did not change `worker_wall.py` or that test. Run alone it passed (`1 passed`), and the whole file alone passed (`24 passed`). It looks like a timing flake when it runs after the slow git tests.

## Verification

(The orchestrator writes this.)
