# 026: a Boss on the plan can make a Plan

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. What tools an Agent on the plan gets, and the plan's settings
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** yes. Write it under "Approach" and stop for the orchestrator's yes before any code

## Goal

A Mission whose Boss is on the plan never gets a Plan. On 21 November 2026, Stella (the Chief of Staff, on the plan) was the Boss of Mission 24. She said `mission_plan` "isn't available in this session". On the plan an Agent gets only the engine's fixed list of tools (`agent/transports/hermes_tools_mcp_server.py`, `EXPOSED_TOOLS`), and Joyfillia's own tools are not on it. Make a Boss on the plan able to hand over a Plan, as a Boss on a key does.

## What is known

- **The small server pattern.** Briefs 023 and 025 gave a board Task on the plan a small tool server of Joyfillia's own (`joybot/plan_board_server.py`). It is added per launch by Joyfillia's starter (`plans/plan.cmd`), only when a flag is set. It is `required`, and its calls go through Joyfillia's guard. Read `docs/process/briefs/023-plan-tasks-on-joyfillias-own-board.md` and `025-plan-tasks-two-gaps.md`, Reports and Approaches.
- **The 15 s limit.** The engine gives a plan turn 15 s to start (`agent/transports/codex_app_server_session.py:292,308`). A `required` server must answer well inside that. The engine's whole server took 7.6 to 23 s, so it must never be `required`.
- **Where a Boss's turn runs.** Session turns and a Plan's hand-over run inside the engine's gateway, which loads the add-on when it starts (known issue: "A change to Missions shows only after the engine restarts").
- **Which tools a Boss needs.** At least `mission_plan` (`joybot/missions.py:362`). Find whether a Boss also needs others, such as reading the Workspace's Members, the roadmap, or a team's split, and name them.

## Questions the approach must answer

1. How does a Boss's planning turn on the plan reach a Joyfillia tool? Options to weigh:
   - the same starter, with a second flag for a Boss's turn, adding a small server of Joyfillia's offering `mission_plan`;
   - Joyfillia's server always offered, but not `required`, to every plan Session;
   - another way you find.
2. How is the flag set only for the right turn, and not by an Agent, a Task's text or a Session?
3. Is `mission_plan` asked through Joyfillia's guard, and is it approved without asking? Who could call it?
4. What a Session on the plan gets today stays the same, except for what you name.
5. How long the server takes to answer `initialize` on this computer.
6. The files, the slices, the tests, the real-app proof.

## In scope

The add-on and its tests (add tests). The plugin only if a screen must change; ask first. `VERSION`: one above `origin/main`'s. "Approach" and "Report" in this file.

## Not in scope

- The engine's folders, always.
- The data folder: never read, copied or printed (`D:\VIBE CODING\GwizaBot\gwizabot-dev-home`). The board's own commands may be used. No token in any output.
- Existing tests: add, do not change. Ask first if one must change.
- Signing in or out of the plan.

## Constraints

- The app and the gateway are the orchestrator's. Tell it before a real-app proof, so it closes its app. At most 2 gateway restarts, with Approvals checked empty before each. Put back `main`'s add-on at the end.
- At most 4 tiny Tasks and 1 Mission on the real app.
- Run the full add-on suite only when the orchestrator says no other runs.
- **Set up first,** in PowerShell, from your worktree's root:
  1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
  2. Put Git's bash first on the PATH.
  3. `. .\activate.ps1`
  4. `pnpm install --frozen-lockfile` only if `node_modules` is missing. After it, tell the orchestrator: it rewrites the shared commit hook (known issue).
- A test must never print or keep the process environment.

## Threat note

- A Boss on the plan gains only the tools named in the approach, not the engine's others.
- `mission_plan` keeps every check it has on a key: the Boss, the Mission, the Workspace's Members, the Budget.
- No Agent can set the flag, and no Task's text can reach the launch.
- The plan's sandbox for a Session is unchanged.
- The review is done by a different model.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`

## Done when

1. **On the real app,** a Mission started from New Mission with Stella (on the plan) as Boss gets a Plan that the Owner sees and can accept. The Mission's number and the Plan's Tasks are named in "Report".
2. A Session on the plan with Frank still answers.
3. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests -q -p no:cacheprovider` passes, with the new tests.
4. If the plugin changed: `pnpm run typecheck`, `pnpm run lint` with no error, and `pnpm exec vitest run --project ui src/plugins/joybot` pass.
5. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the only way needs the engine changed
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

**What decides it (found in the code, 22 November 2026)**
- The plan's program for a Session is started once per conversation and kept for all its turns (`agent/codex_runtime.py:600-663`). The brief goes into the Boss's own conversation (`missions/actions.ts:44`), which is often already running. So anything given at launch, a flag or a value, is fixed before the Mission exists. The engine's per-Session values for children (`ctx.register_session_env`, `tools/environments/local.py:245-272`) are also read only at launch. A flag cannot reach "the Boss's turn" without changing the engine.
- Without `required`, the program asks the model before the server is up, and the tool is missing from the first request (022, finding 3, case G, with a small server). A new conversation whose first turn is the brief would miss the tool at random.
- The text layout (`plan_as_text`, `POST /missions/{id}/plan`) is in the add-on, but the plugin never uses it. Using it would mean the plugin catching the Boss's reply, and every refusal would cost a new paid turn instead of a retry in the same turn. Rejected.
- At launch the engine gives the plan's program the Agent's own folder (`HERMES_HOME`, `local.py:234-242`) and the Session's id (`HERMES_SESSION_ID`, `:245-265`). The program hands variables named in `env_vars` on to a server (checked on 0.171.0 with `codex mcp get --json`).

**1. The way: a third one.** A small server of Joyfillia's own, `joyfillia`, in the settings file Joyfillia already writes for the plan's program (`plan.write_settings`), beside the engine's server:
- `command` is the engine's Python (as the engine writes for its own server); `args = ['-P', '<data folder>/plugins/joybot/plan_session_server.py']`; `env_vars = ['HERMES_HOME', 'HERMES_SESSION_ID', 'JOYFILLIA_BOARD_TASK']`; `required = true`; `startup_timeout_sec = 10`; `approval_mode = 'approve'` on `mission_plan` only. No `env` table.
- Written only when that file is in the data folder. A folder without it stays exactly as today, so no existing test changes.
- It offers one tool, `mission_plan`. In a board Task's launch (the flag `1`, set only by `mark_board_task`) it offers none.
- It uses the standard library only until the first call. Then it loads the add-on lying beside it, as `plan_board_server` does.
- Written again for the Agents on the plan when the app attaches the Agents (`_give_plan_starter`), keeping the lock the folder has. So Stella gets it after the add-on is installed.
- The starter (`plan.cmd`) and the reads-only starter are not changed.

The brief's two options fail: the flag cannot reach the turn, and "always offered, not `required`" loses the race in a new conversation (both above).

**2. The flag.** None is needed. What decides who calls is the caller's identity, not a flag:
- The server acts for the Agent whose folder the engine gave the program at launch. That folder must be one of the Agents of the data folder the server lies in (`attach.agent_homes`); otherwise the call is refused. The Session's id comes the same way. No tool argument names the Agent.
- An Agent, a Task's text or a Session cannot set these. The model's commands run as children of the program, inside its lock, and cannot change the program's environment or the server's.
- A copy of the server started by hand from inside the lock also runs inside the lock, so its writes to the store and the board are refused. The reviewer should check this point.

**3. The guard: yes.**
- Before the call, the server asks Joyfillia's guard for that Agent's folder, as `board_call_refusal` does for a Task. A new `guard.session_call_refusal` runs the hook (`before_tool`) and refuses on any answer but "go ahead". A guard that will not load, a folder that is no hired Agent's, or anything raising also refuses.
- On a key, `mission_plan` passes the hook with no card: it is not a send, it changes no file, and it is in `READERS`. So it is approved without asking. On the plan, `approve` keeps the program from refusing it under `approval_policy = "never"`.
- Then the same code runs as on a key: `BrainProvider._plan`, then `MissionBooks.hand_over`. That means: a Helper is refused; only the Mission's Boss; not a stopped Mission; only while it waits for a Plan; at most `REFUSALS_MOST` refusals; its Workspace must exist; every Agent named must be a Member or the Boss. The hook's Budget block runs before.
- **Who could call it:** any Agent on the plan, in a Session, just as every Agent on a key is offered `mission_plan`. Only the Mission's Boss gets a Plan accepted.

**The tools a Boss needs:** only `mission_plan`.
- The brief already lists the Members, with names and roles (`missions.plan_brief`).
- The Roadmap is not used to plan.
- A team's split is written as text (`teams.SPLIT_BRIEFING`).
- Not added: `brain_search`, `brain_remember`, `roadmap`.
- Seen, but not in scope: after Accept, the Boss is asked to email the result with its tool for sending email. An Agent on the plan does not have that tool either.

**4. What a Session on the plan gets.**
- The same as today, plus one process started before its first turn (timed below) and the one tool `mission_plan`. Its lock, its folder, the network and the engine's server do not change.
- `shut_in` accepts the `joyfillia` entry only exactly as Joyfillia writes it. Anything more, such as an `env` table, another tool approved or another path, is not shut in.
- If the server cannot start, the plan Session does not start (it fails closed), and the Owner sees the engine's error.
- Board Tasks are unchanged: the server offers nothing there.

**5. Start time on this computer** (`initialize` then `tools/list`, `python -P`, an empty home; CPU at 13 to 80 %, with Defender busy):
- standard library only: 0.06 to 0.32 s (5 runs);
- the same server on the engine's server library, as `plan_board_server` is built: 1.15 to 1.91 s, with outliers of 4.5 s and 15.3 s under load;
- 023's board server, in the same run: 26.7 s.

So the server uses the standard library only. That is about 50 times inside the 15 s.

**6. Files, slices, tests, proof**

Files:
- `plan_session_server.py` (new);
- `plan.py`: `session_server`, the entry in `write_settings`, and `shut_in`;
- `guard.py`: `session_call_refusal`;
- `__init__.py`: the provider's plan call for a given folder and Session, without the side effects of loading;
- `dashboard/plugin_api.py`: `_give_plan_starter` writes the settings again;
- `VERSION`: 65;
- tests in `test_plan_session_server.py` (new).

The plugin does not change.

Slices, each test-first:
1. **The server.** It answers `initialize` and lists exactly `mission_plan`, with the key's schema. With the board flag it lists none. It answers `ping`. An unknown method gets an error, and a broken line does not stop it. Tested on the real process.
2. **A call.** Through the real server process, from a copied add-on in a temporary data folder, with a real store and board:
   - the Boss hands over a Plan, and the Mission has its Tasks;
   - another Agent gets the key's refusal;
   - a stopped Mission is refused;
   - each of these is refused and nothing is made: a folder that is no Agent's, a missing `HERMES_HOME`, a guard that refuses, a broken `guard.py`.
3. **The settings.**
   - The entry is written when the server file is there, and not written without it.
   - `shut_in` is true for both, and false for each change.
   - With the real program (the test is skipped where it is absent): `codex mcp get joyfillia --json` shows the entry.
   - Also, a real `codex app-server` with that folder lists `mission_plan` from the server, if a thread can be started without a sign-in. If not, the real app shows it.
4. **Attach.** It writes the settings again when Agents are on the plan, and keeps the lock.

Real app:
- Before it: your app closed, Approvals checked empty, at most 2 gateway restarts.
- My add-on goes in, and the app's start runs attach.
- A Mission from New Mission, with Stella as Boss and two tiny Tasks. The Plan is seen on the Mission page, and accepted after the Review.
- Then Frank's Session answers one short message.
- At the end, `main`'s add-on goes back in.

**Risks**
- Every plan Session now depends on one more server: a bug in it would stop every plan Session, not just a Boss's. It is kept small, uses the standard library only, and is tested through the real program.
- The program shows a server's tool under a name of its own. A Boss told "call mission_plan" must find it under that name. The real app will show this; if it fails, I stop and report.
- If the gateway's plan program does not carry the Agent's own folder, every call is refused (fail closed). The real app will show this.
- The protocol is written by hand. Only what the program sends gets an answer (`initialize`, `tools/list`, `tools/call`, `ping`). A change of protocol in the program would need it updated.

**Existing tests:** none change.

## Report

- **Status: done.** Done when 1, 2, 3 and 5 met; 4 not run (the plugin is unchanged). Commits: `dc38037dce` (server, guard, call), `3dd2caf89f` (settings, `shut_in`), `9b57985962` (attach rewrites the settings; `VERSION` 65).
- **Built as approved:** `plan_session_server.py` (standard library until the first call; only `mission_plan`; none in a board Task's launch). It acts for the hired Agent whose folder the engine hands the program (`guard.serve_session`), asks the guard (`session_call_refusal`), then runs the key's code (`BrainProvider.serving` → `_plan` → `hand_over`). The `joyfillia` entry is written only when the server file is installed; `shut_in` accepts it only exactly as written. **One addition:** the entry carries the engine entry's own `PYTHONPATH`, when that has one, or the server cannot import the engine on its first call (seen with the test Python).
- **Conditions:** (1) through the real program 0.171.0, started by the engine's own `CodexAppServerSession` through `plan.cmd`, with a fake model: a plan Session is offered `mission_plan` in namespace `mcp__joyfillia`, calls it, and the Mission gets its Tasks; a board Task is offered no `mission_plan`, only `kanban_block` and `kanban_complete`, and starts inside 15 s; with the server file missing, the settings are `main`'s and the Session answers. These three were written after the code; with the entry's allowed tool broken, the Session test failed. (2) a folder of no Agent, an unhired profile, no folder and an empty one are refused with nothing made; a non-Boss gets the key's words "Only the Boss of Mission 1 hands over its Plan. You are not its Boss." (3) the server's start, 78 times during the full suite: 0.06 to 0.55 s; worst 0.55 s (`tools/list`) at CPU 94 %. (4) **Not built:** after Accept the Boss is asked to email the result, and an Agent on the plan has no tool for sending email.
- **Real app, in order:** Approvals 0. Gateway stopped 16:19:10. My add-on (v65) in 16:19:27. App from my worktree; attach rewrote the plan settings (checked: `joyfillia` beside the engine's server, same Python, `required`, only `mission_plan`). **Mission 29** from New Mission at 16:23:11: Workspace Zz check, Boss Stella (on the plan), two tiny Tasks for Frank, Teta reviews. Stella's program started 16:23:24 and my server under it 16:23:28. Plan accepted 16:23: "Write the apple file" and "Write the pear file", both Frank. Stella said "Mission 29's plan was accepted…", marked "on your plan". Both Tasks done (each launch started the board server and my server, which offers nothing there); Teta: Pass. **Mission 29 is left "Yours to decide"**, Accept showing, not pressed. **Frank's plan Session** answered "ready" at 16:26 (his program started 16:26:41, my server under it). App closed 16:27:42; Approvals 0; gateway stopped 16:27:51 and left down. Tasks used: 2 of 4. Pictures: `%TEMP%\j026\mission29.png`, `frank-session.png`.
- **Put back:** `main`'s add-on (`7a41a3df83`, v64) in at 16:28:45, checked equal by fingerprint; my server file gone. `main`'s install leaves my entry in the plan settings, and `main`'s `shut_in` refuses it, so I rewrote them at 16:30:09 with `main`'s own `write_settings`: only the engine's server, `:workspace`, `main`'s `shut_in` true. **Not byte-equal to before** (fingerprint `7d12f9a84ce6` before, `eb7ef5aaa2bf` now): the earlier file matched none of 66 `PYTHONPATH` candidates. The engine entry now names the orchestrator's checkout, in its activated form. Nothing was printed but fingerprints and yes/no.
- **Commands:** full suite at `9b57985962`: `2462 passed, 7 skipped in 1677.44s (0:27:57)`. New file plus `test_plan.py`, `test_plan_board_task.py`, `test_guard.py`: `314 passed, 5 skipped`; with `test_api.py`: `294 passed, 5 skipped`. Engine check: printed nothing.
- **Files:** `plan_session_server.py` (new), `plan.py`, `guard.py`, `__init__.py`, `dashboard/plugin_api.py`, `VERSION`; tests in `test_plan_session_server.py` (new). No existing test changed.
- **Surprising:** `pnpm install` here repointed the shared commit hook at this worktree (known issue; orchestrator told). A Mission's brief goes into the Boss's existing conversation, and the plan program lives as long as that conversation, so a per-turn flag could never reach it. Frank's reply shows the time of his earlier reply (10:30 PM) beside the 4:26 PM message.

### Send back 1

From review 028 (22 November 2026). Fix in commit `93d10f3d93`: `plan.py`, `guard.py` and four new tests in `test_plan_session_server.py`. No existing test changed. `VERSION` stays 65.
- **1. Server file gone:** `_session_server_as_written` now says "not shut in" when the `joyfillia` entry is there and `plan_session_server.py` is not. The turn then stops with Joyfillia's words (`NOT_SHUT_IN`), and putting the Agent on the plan again writes the settings without the entry. Test red on `909cca9447` (`assert True is False`). **Slow server:** through the real program, a server file that sleeps 40 s: the Session fails to start inside the limit and the model is never asked. This test was green on `909cca9447` too, because the program already fails closed. It now guards that behaviour.
- **2. Budget unreadable:** `session_call_refusal` reads the Budget itself before the hook, as `board_call_refusal` does. Books that cannot be read raise, and the server refuses. Test (the `spend` table replaced by one that cannot be read): red on `909cca9447`, where the Plan was accepted; now refused, and the Mission is still planning.
- **3. Helper:** settled by reading, pinned by one test. The server cannot tell a Helper from its parent: both hand the program the same folder and Session (`HERMES_SESSION_ID` comes from the gateway's session context). No Helper can run on the plan, for three reasons:
  - An Agent on the plan is never offered `delegate_task`: the engine's server for the plan leaves it out (`hermes_tools_mcp_server.EXPOSED_TOOLS`).
  - A Helper takes its parent's provider and settings. An Agent on a key has no `openai_runtime` and is never on provider openai (`plan.to_key`), so its Helper never runs on the plan.
  - A delegation route in the settings could change that, but Joyfillia writes none.

  Codex's own sub-agents share the Boss's program and server: they are the same Agent. Nothing to refuse, so nothing was built.
- **Note, rollback to `main`:** `main`'s `shut_in` refuses a settings file that holds `joyfillia`, so every plan Session stops with `NOT_SHUT_IN` until each Agent is put on the plan again. The quicker way back is the one used after the proof: rewrite the settings with `main`'s own `write_settings` (`main`'s attach does not).
- **Note, session id:** `HERMES_SESSION_ID` is fixed when the program starts. If a conversation's id changes under a running program, the Mission's `lead_session` keeps the old one. That only decides which calls count toward the Mission. It is no authority check. Not shown.
- **Commands:** before the fix, the first three new tests on `909cca9447` code: 2 failed, 1 passed (the slow server). The Helper test pins what is already true. After: `test_plan_session_server.py` 34 passed; with `test_plan.py`, `test_plan_board_task.py`, `test_guard.py`: `320 passed, 5 skipped`; `test_api.py` 127 passed; ruff check passed; engine check printed nothing. Full suite at `78a3579f07`, on your word after 027's had ended: `2466 passed, 7 skipped in 1498.90s (0:24:58)`. Real app: not run, because no fix changes what a working Session meets.

## Verification

22 November 2026, orchestrator, on `076a0ff441`:
- Read the diff: in scope (add-on and its tests, 951 lines added, 2 removed, none from an existing test); no key, no debug code.
- Review 028 (Sonnet high): should-fix (a missing server file still read as shut in; an unreadable Budget let through; the Helper question). Fixed in send back 1; re-check 1: pass. The Helper claim is accepted as read (known issue).
- Full add-on suite, run by me on `076a0ff441`: 2466 passed, 7 skipped. Engine check: printed nothing. Plugin unchanged.
- Real app: the builder's run, Mission 29 (Stella on the plan as Boss, Plan accepted, both Tasks done), not run again by me.
- Merged to `main`, `VERSION` 65.


## Send back 1 (22 November 2026, from review 028, commit `21cd6884f4`)

Test-first, each test red on `909cca9447`:
1. `shut_in` says "not shut in" when the `joyfillia` entry is in the settings but `plan_session_server.py` is missing (`plan.py:460`, `522`). Add the tests for a missing server and a slow server, as the brief's constraints asked.
2. A Budget that cannot be read inside the `mission_plan` hook refuses the call, as the board path does (fail closed).
3. Settle whether a Helper's own plan program would reach the server as its parent, with one test or a reading of `delegate_task`. If it could, refuse a Helper.

The review's other notes go in "Report". No real-app run unless a fix changes what a Session meets. This is the first of at most two send-backs.
