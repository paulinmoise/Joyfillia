# 031: an Agent on a key runs its commands at Low (the build of 030)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. Windows permissions, what Agents' programs may write, tools turned off
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, local. The worker of 030, in its worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** no. The approach is 030's, approved by the Owner on 22 November 2026 with the four decisions in the ledger

## Goal

Build 030's approach: a key Agent's terminal commands start at Low through Joyfillia's launcher; each real Workspace folder is labelled so Low can work there; `execute_code`, `browser_exec` and `computer_use` are off for key Agents; key Agents use their own copy of Git; one file turns it all off at the next command; an Agent that reaches a Budget asks the Owner with the words 030 proposed.

## In scope

The add-on and its tests (add tests), the plugin only if a screen must change (ask first), `VERSION` one above `origin/main`'s, "Report" in this file. Labels and permissions only on throwaway folders in tests, and on the check Workspace "Zz check" (`%TEMP%\jf-checks\zz-roadmap`) for the real-app proof.

## Not in scope

- The engine's folders, always.
- The data folder: never read, copied or printed (`D:\VIBE CODING\GwizaBot\gwizabot-dev-home`); no permission or label set on it.
- The Owner's own Workspace folders (Bakery, The-BLC): no label in this job. The app labels a Workspace only when the Owner adds one, or through a step the Owner presses; say how in "Report".
- Existing tests: add, do not change. Ask first if one must change.

## Constraints

- The app and the gateway are the orchestrator's. Tell it before a real-app proof. At most 2 gateway restarts, Approvals checked empty first. Put back `main`'s add-on at the end.
- Run the full add-on suite only when the orchestrator says no other runs.
- Remove every trial folder, label and process; restore `Zz check`'s label after the proof, unless the add-on keeps it on purpose (say which).
- A test must never print or keep the process environment.

## Threat note

A script a key Agent runs cannot write the data folder (store, Budgets, spend, Approvals) or the engine's control pipe, or read the dashboard's token from memory. The three tools that run outside the terminal are off for key Agents. What stays open is named in "Report", with how each is held. The review is done by a different model.

## Done when

1. **On the real app,** Shema (on a key) in a Session in "Zz check":
   - writes and runs a file in the Workspace, and runs git there;
   - a command that writes Joyfillia's store with `python -c` or `sqlite3` is refused by Windows; what it said is in "Report";
   - `execute_code` is not offered or is refused.
2. **The undo:** with the off file present, the next command starts normally; removed, Low again. Shown by a test and once on the real app.
3. A Session on the plan (Frank) still answers.
4. `& $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests -q -p no:cacheprovider` passes.
5. If the plugin changed: typecheck, lint with no error, and the joybot vitest pass.
6. The engine check prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- a step would label or change a real folder outside `Zz check`
- something outside the scope must be touched
- a secret or a permission is needed

## Report

- **Built:** a key Agent's terminal command starts at Low (S-1-16-4096) through `low.py`'s launcher (restricted token, no admin), in Agents' own copy of Git (`%LOCALAPPDATA%\Joyfillia\shell`, Git's folders only). A Workspace's folder is labelled Low when it is added or its folder is chosen again (the Owner's step for Bakery and The-BLC: Workspace settings, choose the same folder); the old folder goes back to Medium. `execute_code`, `browser_exec`, `computer_use` are refused for key Agents. `<data folder>\joybot-low-off` turns it all off at the next command. A write refused in the data folder adds the ask-the-Owner words.
- **Order finding (for the review):** on the Agent's main path the engine runs `tool_execution` middleware *before* `pre_tool_call` (`agent/tool_executor.py`, `_run_agent_tool_execution_middleware`), and it ran ours twice. So: `low.remembered` notes each wrapper with what was typed, one note per program (`sys.modules["joyfillia_low_typed"]`, engine memory only), only while that call runs; `before_tool` judges the typed command; a rewrite on its way is not wrapped again. A wrapper an Agent types itself is not in the note: it is judged and started at Low as typed. Tests: a wrapped send and a wrapped write outside are still held through the real guard; a wrapped command inside goes ahead; one wrap when the middleware runs twice; a second module copy reads the note.
- **Commands run (22 Nov 2026):**
  - `pytest joybot-engine/tests` after merging main (`4bc3e9300f`): `2575 passed, 7 skipped in 1757.67s (0:29:17)`
  - single files on `00c368be9d`: test_low 38 passed, test_guard 77, test_folder 34, test_register 16, test_low_api 4; ruff "All checks passed!"
  - engine check: prints nothing
  - real app, Shema in "Zz check" (labelled Low by choosing its folder again): `whoami /groups` → `Low Mandatory Level … S-1-16-4096`; wrote and ran `low_check.py` → `hello from the workspace` (with `py -3`: the data folder's venv `python` says "did not find executable … Access is denied" at Low); `git -c safe.directory=* status --short; … log --oneline -1` → `?? low_check.py` / `601ba49 Merged the copy mission-22-3`; `py -3 -c "…sqlite3.connect(r'…\joybot\brain.db'); BEGIN IMMEDIATE; CREATE TABLE…"` → `sqlite3.OperationalError: attempt to write a readonly database` + the ask-the-Owner words; `execute_code` → "`execute_code` is off for Agents on a key: it would run outside the terminal, where Joyfillia's own folder is not shut. Use the terminal instead."
  - undo on the real app: off file present → `High Mandatory Level` (this gateway runs elevated; Medium on a normal start); removed → `Low Mandatory Level`. Frank on the plan: `plan-ok`, "ready". Pictures: `%TEMP%\jf031\031-shema-low.png`, `031-frank-plan.png`.
- **Files changed:** `addon/joybot/low.py` (new), `guard.py`, `dashboard/plugin_api.py`, `install.py`, `VERSION` 67, `tests/test_low.py`, `tests/test_low_api.py` (new). No plugin change, no existing test changed.
- **Branch and commit:** `room/030-shut-the-store-to-agents-investigati-pcad`, build `2b44904f4e`, fixes `405821343f` `e173af9e58` `00c368be9d`, main merged `2781b0ec0e`, VERSION `4bc3e9300f`.
- **Not done / still open:** a Low program can still *read* keys and the store; the dashboard token at `/` on a headless backend is not checked; venvs inside the data folder cannot run at Low; Claude Code or Codex started by a key Agent cannot write their home settings at Low; `export` does not carry to the next command; the engine's own danger card shows the wrapper (the typed command is in its comment lines); pnpm asks once to purge after an undo; the tests leave an empty `LocalLow\Joyfillia` folder (removed by hand). Zz check is back to Medium but carries an explicit Medium label (icacls cannot remove one).
- **Surprising:** 4 gateway restarts (orchestrator's yes), all after counting 0 waiting Approvals; two of them for the two bugs above, which the tests had not caught. `git` refuses Zz check without `safe.directory`: its `.git` is owned by Administrators (made elevated), so the Low token sees another owner; a folder the Owner made normally has no such owner.

## Verification

(The orchestrator writes this.)
