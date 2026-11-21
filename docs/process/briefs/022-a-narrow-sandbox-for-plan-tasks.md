# 022: a narrow sandbox for board Tasks on the plan (an investigation, then an approach)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The plan's sandbox, the board's own tool, and the place a worker may write
- **Way of working:** turn-based. Find out, propose; build nothing yet
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief, with 021's branch (`room/021-board-tasks-run-on-the-plan-builder-8iew`, at `af8d0cafae`) to read
- **Approach first:** yes. This job ends with the approach

## Goal

Board Tasks on the plan stay off (ledger, 21 November 2026). Brief 021 found two things on the real board:

1. **The sandbox is too wide.** The engine gives the plan's program the folder that holds the board's file as the one place it may write outside its work (`agent/transports/codex_app_server.py:128-136`). For the default board that is the data folder's root: other Agents' folders, the Brain, and the plan's own sign-in.
2. **A Task cannot report done.** The board's own tool (`kanban_complete`) needs an approval, and Joyfillia's settings for the plan's program say `approval_policy = "never"` (`joybot-engine/addon/joybot/plan.py`, near lines 203 to 207). So every Task's report is refused.

Find a way, from Joyfillia's side and without editing the engine, for board Tasks on the plan to work with a narrow place to write. Propose it.

## What to look at

- **A board of Joyfillia's own.** The engine keeps a named board in its own folder (`<root>/kanban/boards/<slug>/`, `hermes_cli/kanban_db.py` lines 1 to 10). If Joyfillia's Missions ran on such a board, the sandbox's folder would be that board's folder only.
  - What it would take: Joyfillia's board code (`board.py`, `mission_books.py`, `teams.py`, the doors), the dispatcher (does it serve every board?), moving or keeping today's Missions, and the screens.
  - Prove on the real board, from the command line (`hermes kanban --board <slug> ...`), that a Task for Frank (`keza`, on the plan) on a named board gets a sandbox folder of only that board's folder. Use 021's respelling installed, and the watcher 021 used to capture the launch settings.
- **The board's own tool without an approval nobody can give.** Find whether the plan's program can be told, narrowly, that the engine's own tool server needs no approval, or only its board calls, while everything else keeps today's rules. Read the plan program's settings as Joyfillia writes them (`plan.py`), and the engine's launch line. Never weaken the sandbox or the network rule to get there.
- **The one-line engine fix**, for comparison only: what it would change, and whether it narrows anything. It needs the Owner.

## Read first

- `docs/process/briefs/020-plan-tasks-crash.md` and `docs/process/briefs/021-plan-tasks-run.md`, "Report" (on 021's branch)
- `docs/decisions/ledger.md`, the last three rulings of 21 November 2026
- `joybot-engine/addon/joybot/plan.py`, `board.py`, `mission_books.py`

## In scope

- Reading, and probe Tasks on the real board: at most 6, each tiny, on a named board you make for the job (`--board j022`). Archive it when done.
- Installing 021's add-on only for a probe, then `origin/main`'s again. Say in "Report" when you did both.
- "Approach" in this file: the options found, with evidence; the one you recommend; its files, slices, risks and the check; and what it costs if wrong.

## Not in scope

- Any change to code on a branch meant to be merged
- The engine's folders, always
- The data folder: never read, copied or printed (`D:\VIBE CODING\GwizaBot\gwizabot-dev-home`). The board's own commands may be used. No token in any output.
- Signing in or out of the plan

## Constraints

- The app runs from the orchestrator's checkout, with the engine's gateway. Do not stop the gateway or start another app.
- Another worker (016c) may run the add-on's full test suite. Run none.
- **Set up first,** in PowerShell, from your worktree's root:
  1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
  2. Put Git's bash first on the PATH.
  3. `. .\activate.ps1`

## Threat note

The plan's program runs with the Owner's sign-in. Any option must keep:
- the network off for board Tasks;
- writes outside the Task's own folder limited to one board's folder, which holds no sign-in, no other Agent's files and no Brain;
- every other approval rule as today.

A probe that shows a wider folder ends the probe; say so.

## Skills to load

`diagnosing-bugs`, `agent-skills:security-and-hardening`

## Done when

"Approach" holds:
- the sandbox folder captured for a plan Task on a named board, with its Task id;
- whether the board's tool can be allowed narrowly, with evidence;
- one recommended plan, with its files, slices and check.

## Stop and report if

- a probe shows the sandbox wider than one board's folder
- the only way needs the engine changed
- a secret or a permission is needed

## Approach

### What was found, with evidence

**1. A named board narrows the folder to that board's folder.** On the real board, with 021's add-on, board `j022`, Frank (`keza`) on the plan. The watcher kept only the sandbox settings of each launch:
- `t_d689cb22` (probe A), runs 1 and 2, 17:23:37 and 17:24:37: `writable_roots=["D:/VIBE CODING/GwizaBot/gwizabot-dev-home/kanban/boards/j022"] | network_access=false`.
- `t_a16c457a` (probe B), runs 3 and 4, 17:29:38 and 17:30:43: `sandbox_mode="workspace-write" | writable_roots=[".../kanban/boards/j022"] | network_access=false`. With its file tool, `../../j022-inside.txt` (inside the board's folder) was written (`{}`). `../../../j022-outside.txt` (just outside) gave `patch rejected: writing outside of the project; rejected by user approval settings`. Both runs said the same.
- The dispatcher serves every board that is not archived (`gateway/kanban_watchers_dispatcher.py:217`).
- What the folder still holds (`hermes_cli/kanban_db.py:485-560`): the board's `kanban.db`, `board.json`, `workspaces/` (each scratch Task's working folder), `attachments/`, `logs/`. No sign-in, no Brain, no Agent's home folder. But a Task may write into the other Tasks' scratch folders, attachments and logs on the same board, and into the board's file itself. Today's default board allows the same, and the whole data folder besides.

**2. The board's tool can be allowed narrowly.** The plan's program (0.171.0) has a per-tool setting, `mcp_servers.<server>.tools.<tool>.approval_mode`. Its own error message lists the values: `auto`, `prompt`, `writes`, `approve`. An offline harness (a fake model, a throwaway settings folder, no sign-in, `approval_policy = "never"`; scripts in `%TEMP%\j022h`) gave:
- A, no setting: `MCP tool call requires approval, but approval policy is never`, the same words as 021's real run.
- B, `approve` on `kanban_complete`: the call ran (`completed`).
- C, the same setting, another tool of the same server (`web_search`): still refused, with the same words.
- I, the engine's own tool server with board `j022`'s settings and a made-up Task: `kanban_complete` was called, and the engine's own fence refused it (`cannot resolve its HERMES_KANBAN_RUN_ID, so it cannot prove ownership`). So `approve` does not get past the board's own checks.

**3. New: the program does not even show the board's tool.** The real runs of A and B ended with `the kanban_complete tool isn't available in this session` and `this session doesn't expose kanban_complete`. Cause: the program asks the model before the engine's tool server is up. Offline, without `required` (G with a small server, H with the engine's server), `kanban_complete` was missing from the model's first request. With `required = true` (I, J) it was offered. 021's run saw the tool only because the timing happened to fall right. The fix is `required = true` on `[mcp_servers.hermes-tools]`. The program then waits for the server, up to the `startup_timeout_sec = 30` the engine already writes, and refuses to start if the server never comes up. That fails closed.

**4. The engine's one-line fix**, for comparison: quoting the path at `agent/transports/codex_app_server.py:135`. It would make 021's respelling unnecessary, and it narrows nothing. The default board's file sits at the data folder's root, and the engine gives the folder that holds the file. Narrowing needs a named board either way.

### Options

| | Option | Verdict |
|---|---|---|
| 1 | Joyfillia's own named board, plus `required`, plus `approve` on only `kanban_complete` and `kanban_block` | **Recommended** |
| 2 | One board per Mission | Narrower, but a board made and archived per Mission, and more dispatcher work. Later, if 1's shared folder is not enough |
| 3 | `approval_policy = "on-request"`, which lets the engine auto-accept its own server's questions (`codex_app_server_session.py:704-708`) | Rejected: every shell and file request would then go to the engine's approval path. That changes every other rule |
| 4 | `default_tools_approval_mode = "approve"` for the whole server | Rejected: it also lets through `web_search`, `image_generate` and `kanban_create` |
| 5 | Point the board path at a folder that holds only a link to the board's file | Rejected: how the sandbox treats a link is untested and fragile |

### Recommended plan: files and slices, test first

1. **The program's settings** (`plan.py`, `write_settings` and `shut_in`).
   - After the engine's writer has run, insert `required = true` under `[mcp_servers.hermes-tools]`. Then append `[mcp_servers.hermes-tools.tools.kanban_complete]` and `[...tools.kanban_block]`, each with `approval_mode = "approve"`. These are the two tools a Mission Task is told to use (`guard.py:343-346`, `board.py:69,91`).
   - Never before the writer: it would take `hermes-tools` as the user's own and drop its entry (`codex_runtime_plugin_migration.py:245-259, 486-490`).
   - `shut_in` also requires `required` to be true, no `default_tools_approval_mode`, and exactly those two `approve` entries. Anything more means not shut in.
   - Agents already on the plan have the old file, so `shut_in` would stop every plan turn. When the add-on loads, it rewrites a file that is in the old form and otherwise shut in, with the same lock.
   - Tests: render the file, parse it with `tomllib`, compare the exact keys. The program accepts the file (`codex mcp list` in a throwaway folder, skipped where the program is missing). The harness's cases A, B, C and I as a script, run by hand.
2. **Joyfillia's own board** (`board.py`).
   - `BOARD = "joyfillia"`, made with the engine's own board function before the first write.
   - A Mission's ids are read, stopped and released on that board first and on `default` second, for Missions made before the change. No change to the books.
   - Find out whether the limit on Tasks at once applies to each board or to all of them together.
   - Tests use the engine's real board code in a temporary home.
3. **Decision for you: the other Tasks' working folders.** Mission Tasks run in scratch folders inside the board's folder, so a plan Task could write in another Agent's Task folder on the same board. The threat note says "no other Agent's files". If that must hold, Missions use `workspace_kind="dir"` with a folder of Joyfillia's own outside the board, as Teams already do with copies. The board's file, attachments and logs stay writable in any case: they are the board itself.
4. **Merge 021's respelling** (`af8d0cafae`). Without it the program does not start on Windows. Raise `VERSION` once.

**The check, on the real board.**
- A Mission Task for Frank on the plan ends `done`, with its summary.
- The watcher shows `writable_roots=[".../kanban/boards/joyfillia"]` and `network_access=false`.
- A write just outside that folder is refused.
- A board Task's `web_search` is still refused.
- Then the fast loop and the engine-untouched check.

**Risks.**
- `required` applies to Sessions too. If the tool server cannot start, a plan Session fails to start instead of running without the engine's tools. That fails closed, but each plan turn waits a few seconds for the server.
- A program older than these settings refuses the file, so plan turns fail closed.
- If anything else re-runs the engine's writer on Joyfillia's folder (`hermes_cli/codex_runtime_switch.py:102`), the `hermes-tools` entry is dropped and plan turns fail closed. `shut_in` should then report it.
- A Task's shell can still change its own board's file, and other Tasks on it. That is true today on the default board.
- Reads are not narrowed by any option: not checked.

**Cost if wrong.**
- The `approve` list too wide: an Agent on the plan reports or parks its Task without asking. Nothing else.
- The fallback misses old Missions: they show as stopped.
- The folder still wider than one board: the check on the real board catches it before release.

## Report

- **Status: approach written; nothing built.** No stop rule hit. The narrow folder and the narrow approval both work from Joyfillia's side, with no engine change.
- **Add-on:** 021's (`af8d0cafae`, v63) installed at 17:21:53. `origin/main`'s (`fa08a8cbce`, v62) back at 17:31:41, attached to all three Agents (`keza`, `shema`, `teta`; `default: unchanged`). Worktree clean.
- **Real board:** board `j022`, 2 Tasks of 6, 4 runs. The board gives every retry a new run id.
  - `t_d689cb22` (A), runs 1 and 2: folder `.../kanban/boards/j022`, network off. Ended with `this session doesn't expose kanban_complete`. Blocked.
  - `t_a16c457a` (B), runs 3 and 4: the same folder and `workspace-write`. The write inside the folder went through; the one just outside was refused (`patch rejected: writing outside of the project`). Blocked.
  - My file `j022-inside.txt` was removed both times; `j022-outside.txt` never existed. Board archived to `_archived\j022-1795249899`.
- **Offline, the plan's program 0.171.0 with a fake model:** cases A to J as in "Approach". `approve` on one tool lets that tool through and no other. `required = true` is needed before the model sees the tool at all.
- **Done when:**
  - The sandbox folder for a plan Task on a named board was captured, for `t_d689cb22` and `t_a16c457a`.
  - The board's tool can be allowed narrowly: yes, with evidence.
  - One recommended plan is written, with its files, slices and check.
- **Not run:** the fast loop and the tests (no code changed; 016c may be running the full suite).
- **Surprising:**
  - Blocking a running Task did not stop its program: run 4 finished its turn and wrote its file after the block.
  - The board's run ids count across the whole board, not per Task.
  - A broken harness case left two log files of the fake model in the worktree, holding only tool names. Removed.

## Verification

21 November 2026, orchestrator: the approach read; the evidence is the captured sandbox settings of `t_d689cb22` and `t_a16c457a` and the offline cases A to J, not run again by me. Accepted. Decision 3: Mission Tasks work in folders outside the board. Built by brief 023.
