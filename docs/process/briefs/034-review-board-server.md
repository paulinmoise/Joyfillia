# 034: security review of 033, the board server on the standard library

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The server is the guard's only door for a board Task on the plan
- **Way of working:** turn-based
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local, its own worktree. A different model from the builder's
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** no

## Goal

Find what is wrong in brief 033's code before it reaches `main`: any way a plan Agent, a Task's text or a malformed message makes the board server call a tool other than `kanban_complete` or `kanban_block`, skip Joyfillia's guard, run a call the guard refused or could not check, write anything but the protocol on its standard output, or fail to start within the plan's 15 seconds.

The work is on the local branch `room/033-board-server-on-the-standard-library-xqb4` (commit `b0af1f192d`, in the shared repository). Read it with git (`git diff origin/main...<branch>`, `git show`). Do not check it out over your own tree.

## Read first

- `docs/process/briefs/033-board-server-on-the-standard-library.md` and its Report (in the thread's message; the brief on the branch may not hold it)
- `joybot-engine/addon/joybot/plan_board_server.py` on main and on the branch; `plan_session_server.py` (the pattern)
- `joybot-engine/tests/test_plan_board_server.py` on the branch
- `docs/decisions/ledger.md`: the rulings on the small server (21 November) and 026's server (22 November)
- Read only: how the plan's program calls an MCP tool and how long it waits for a call (to judge the first call's cost: the engine's tool layer loads then)

## In scope

"Report" in this file only.

## Not in scope

Every other file. Do not fix anything. **Run no tests**: another worker's full suite is running on this computer. Reading only. The data folder is never read (`D:\VIBE CODING\GwizaBot\gwizabot-dev-home`). No real app.

## Constraints

Check each by name: the tool list; an unknown or non-string name; arguments that are not an object; extra arguments; the guard's three failures (refuses, cannot load, raises); `board_call_done` failing; a result that is not a string; standard output (the `_wire` copy, a library or child that prints); a malformed line, a notification, a batch; the first call's load time against the plan's call timeout; that the written-out words match the engine's registry and the test that guards them; `build()` kept for one old test.

## Skills to load

`agent-skills:security-and-hardening`

## Done when

A finding list in "Report", most serious first, each with file and line, what goes wrong, how it was shown (reading), and how sure. Then a table with one row per name in "Constraints". Then a one-line verdict: block, should-fix, or pass.

## Stop and report if

- something outside the scope must be touched
- a secret or a permission is needed

## Report

Reviewed `b0af1f192d` by reading only (no tests run, no checkout, no data folder). Line numbers are the branch's `plan_board_server.py` (PBS). I found no path that calls a tool other than the two, skips the guard, or makes a call the guard refused or could not check.

1. **Should fix. `hermes_bootstrap` now runs in the middle of a session, not at the start.** PBS:158-163 imports it in `_engine()`, so it runs after `_wire()` (PBS:264) and after the guard has loaded (PBS:175). Before, it ran before anything else. Three effects, all from `hermes_bootstrap.py`. (a) `activate_dependencies` (line 612; `pm/environments.py:504-512`) rewrites `sys.path` after the guard has already imported `agent` (which preloads `jiter`), `hermes_cli.kanban_db`, `utils` and `hermes_yaml` from the path before activation. On an install whose dependencies the engine's package manager picks, packages can then come from two places. (b) Its `SystemExit(1)` and `RelaunchExit` (lines 597, 602, 616, 619) are not `Exception`s. `_dispatch` and `_reply` do not catch them, so the server dies during a call the guard approved, without `board_call_done`. (c) Its relaunch (597/598) starts the server again after fd 1 has been turned to stderr. The new copy answers on stderr, and the call hangs until the 600 s timeout. Every case fails closed. None makes an unguarded call. Sure of how it happens; not sure how often (it needs a self-updating checkout or a package-manager install; step 5 on the real app settles the usual case). Fix: in `_dispatch`, before `_guard()`, import the bootstrap once inside `try/except BaseException`, and refuse with `REFUSED` if it fails.
2. **Note. Argument values are not type-checked.** The old engine library checked them against the signature. Read through: the engine checks them again. `task_id` is turned into a string and must equal `HERMES_KANBAN_TASK` (`tools/kanban_tools.py:189-194, 250-262`). `board` stays pinned for a dispatched worker (`hermes_cli/kanban_db.py:552-555`). `kind` must be one of its values, and `metadata` must be an object. No gap. Certain.
3. **Note. `"arguments": null` is refused (PBS:200-202).** The session server treats it as `{}`. This fails closed. A client that leaves the field out is still served. Likely harmless.
4. **Note. The fallback in `_wire` (PBS:252-255)** points only Python's `sys.stdout` away, so fd 1 stays the wire and a child's output would reach it. It runs only when stdout or stderr has no file number, for example when stderr is closed. Unlikely.
5. **Note, also on main.** The engine's exception text goes back to the Agent (PBS:186). When the guard approves a call and the engine raises, `board_call_done` is skipped, so a team worker's call stays counted on the wall (`guard.py:1047-1110`).
6. **Note. Tests missing for some paths.** No test covers a `tools/call` sent as a notification (not run, PBS:228), a child or `os.write(1)` printing, a result that is not a string, or a batch. Reading shows each one handled.

| Constraint | Verdict, and where |
|---|---|
| Tool list | Pass. `TOOLS` holds the two only (PBS:57-136); a wire test checks it equals `plan.BOARD_TOOLS` |
| Unknown or non-string name | Pass. Refused before the guard and the engine (PBS:197-199); tests cover case, space, other types |
| Arguments not an object | Pass, fails closed (PBS:200-202); `null` too (finding 3) |
| Extra arguments | Pass. Names not in the schema, and `None` values, are dropped before the guard; the guard and the engine see the same dict (PBS:204) |
| Guard refuses | Pass. Its words go back; no call (PBS:180-181); tested |
| Guard cannot load | Pass. `REFUSED`; a failed package load is undone (PBS:148-153, 177-179); tested, also on the real server |
| Guard raises | Pass for `Exception` (PBS:177). A `BaseException` kills the server: fails closed |
| `board_call_done` fails | Pass. Logged; the result is kept (PBS:187-190); tested |
| Result not a string | Pass. `json.dumps(default=str)` (PBS:191); not tested |
| Stdout, the `_wire` copy | Pass on the main path: dup, then `dup2(stderr→1)` before any load (PBS:248-251). Fallback: finding 4 |
| A library or child prints | Library: pass, tested. Child: pass by reading (fd 1 is stderr); not tested. The relaunch: finding 1c |
| Malformed line | Pass. `-32700`, the server lives (PBS:271-272); tested |
| Notification | Pass. No `id`: not answered, not run (PBS:228); not tested |
| Batch | Ignored, with no answer (PBS:228). The 2025-06-18 protocol has no batches. Note |
| First call's load vs. timeout | Pass. Start uses the standard library only; tested under 2 s with a 5 s engine. The engine's writer gives `tool_timeout_sec` 600 (`hermes_cli/codex_runtime_plugin_migration.py:414-415`), and the starter changes only `args` and `required` (`plan.py:201-205`). Loading the guard, the bootstrap and `model_tools` under load (~30 s) fits in that |
| Words match the registry | Pass. Server name, descriptions and `inputSchema` are compared with `registry.get_entry(...).schema` and `HERMES_TOOLS_MCP_SERVER_NAME` (test file:109-129) |
| `build()` kept | Pass. No longer loads the engine's tools; never runs at runtime (PBS:298-307). The 023 test (`test_plan_board_task.py:1003`) now tests code that does not run. Remove both later |

**Verdict: should-fix** (finding 1). No blocker: no guard bypass, no other tool, nothing but the protocol on stdout on the main path.

## Verification

(The orchestrator writes this.)
